"""Lifecycle for an observed, foreground-only gateway. No credentials in observer argv or env."""

import json
import os
import re
import subprocess
from contextlib import suppress
from pathlib import Path
from threading import Event, Lock, Thread
from time import monotonic

DEFAULT_IDLE = 1800
DEFAULT_MAX = 28800
HEARTBEAT_LIMIT = 15


class Limits:
    def __init__(self, idle=DEFAULT_IDLE, maximum=DEFAULT_MAX, *, clock=monotonic):
        if type(idle) is not int or type(maximum) is not int or not 1 <= idle <= maximum <= 86400:
            raise ValueError("INVALID_SESSION_LIMITS")
        self.clock = clock
        self.idle = idle
        self.started = self.last = clock()
        self.deadline = self.started + maximum
        self.reason = None

    def check(self, *, activity=False):
        now = self.clock()
        if self.reason is None:
            if now >= self.deadline:
                self.reason = "MAXIMUM_LIFETIME"
            elif now >= self.last + self.idle:
                self.reason = "IDLE_TIMEOUT"
            elif activity:
                self.last = now
        return self.reason is None


class Observation:
    """The first sample precedes key release. A bound listener is required for admission."""

    def __init__(self, process, observer, limits):
        self.process = process
        self.observer = observer
        self.limits = limits
        self.lock = Lock()
        self.initial = Event()
        self.bound = Event()
        self.closed = Event()
        self.last_seen = limits.clock()
        self.reason = None
        self.summary = None
        self.started = False
        self.heartbeat = False
        self.reader = Thread(target=self._read, daemon=True)
        self.watchdog = Thread(target=self._watch, daemon=True)

    def _valid(self, *, activity=False):
        if self.closed.is_set():
            return False
        if not self.limits.check(activity=activity):
            self._revoke(self.limits.reason)
        elif (
            self.observer.poll() is not None
            or self.process.poll() is not None
            or self.limits.clock() - self.last_seen >= HEARTBEAT_LIMIT
        ):
            self._revoke("OBSERVATION_LOST")
        return not self.closed.is_set()

    def _revoke(self, reason):
        if self.closed.is_set():
            return
        self.reason = reason
        self.closed.set()
        self.initial.set()
        self.bound.set()
        for pipe in (self.observer.stdin, self.process.stdin):
            with suppress(OSError, ValueError):
                pipe.close()

    def close(self):
        with self.lock:
            self._revoke("CLOSED")

    def active(self):
        with self.lock:
            return self._valid() and self.bound.is_set() and self.started

    def touch(self):
        with self.lock:
            return self._valid(activity=True) and self.bound.is_set() and self.started

    def _watch(self):
        while not self.closed.wait(0.1):
            with self.lock:
                self._valid()

    def _read(self):
        try:
            while True:
                line = self.observer.stdout.readline(100).strip()
                with self.lock:
                    if self.closed.is_set():
                        if re.fullmatch(rb"SAMPLES [0-9]+ HTTPS [0-9]+", line):
                            self.summary = line.decode("ascii")
                            return
                        if line in (b"WAIT", b"BOUND"):
                            continue
                        return
                    if (
                        line not in (b"WAIT", b"BOUND")
                        or (self.bound.is_set() and line != b"BOUND")
                        or (line == b"BOUND" and not self.started)
                        or not self._valid()
                    ):
                        self._revoke("OBSERVATION_LOST")
                        return
                    self.last_seen = self.limits.clock()
                    self.initial.set()
                    if line == b"BOUND":
                        self.bound.set()
                    if self.started and self.heartbeat:
                        self.process.stdin.write(b"+")
                        self.process.stdin.flush()
        except (ValueError, OSError):
            with self.lock:
                self._revoke("OBSERVATION_LOST")

    def release(self, payload):
        self.reader.start()
        self.watchdog.start()
        if not self.initial.wait(HEARTBEAT_LIMIT):
            raise ValueError("OBSERVATION_START")
        with self.lock:
            if not self._valid() or self.started or self.bound.is_set():
                raise ValueError("OBSERVATION_START")
            self.heartbeat = payload["mode"] == "personal"
            self.process.stdin.write(json.dumps(payload).encode() + b"\n")
            if self.heartbeat:
                self.process.stdin.write(b"+")
            self.process.stdin.flush()
            self.started = True
        if not self.bound.wait(90) or not self.active():
            raise ValueError("OBSERVATION_BIND")

    def finish(self):
        self.close()
        try:
            self.observer.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.observer.kill()
            self.observer.wait(timeout=5)
            raise ValueError("OBSERVATION_TIMEOUT") from None
        self.reader.join(timeout=2)
        self.watchdog.join(timeout=2)
        if self.observer.returncode or not self.summary or self.reason == "OBSERVATION_LOST":
            raise ValueError("OBSERVATION_FAILED")
        print("TCP", self.summary, flush=True)


class ProxyLease:
    """Gate external traffic at the proxy, including the final HTTP dispatch."""

    def __init__(self, *, clock=monotonic):
        self.clock = clock
        self.deadline = None
        self.closed = Event()

    def active(self):
        return (
            not self.closed.is_set() and self.deadline is not None and self.clock() < self.deadline
        )

    def accept(self, marker):
        if (
            marker != b"+"
            or self.closed.is_set()
            or (self.deadline is not None and not self.active())
        ):
            self.closed.set()
            return False
        self.deadline = self.clock() + HEARTBEAT_LIMIT
        return True

    def read(self, pipe):
        try:
            while self.accept(pipe.read(1)):
                pass
        finally:
            self.closed.set()


def start_observer(process, limits):
    script = Path(__file__).resolve().with_name("Observe-N005.ps1")
    ps = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = [
        str(ps),
        "-NoProfile",
        "-NonInteractive",
        "-File",
        str(script),
        "-ClientPid",
        str(os.getpid()),
        "-ProxyPid",
        str(process.pid),
    ]
    observer = subprocess.Popen(  # noqa: S603 - fixed observer and own process IDs
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        env={
            k: os.environ[k]
            for k in ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "PATH")
            if k in os.environ
        },
    )
    return Observation(process, observer, limits)
