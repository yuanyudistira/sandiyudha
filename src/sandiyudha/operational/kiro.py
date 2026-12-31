"""Mock-only Kiro subprocess contract. The operational executable is deliberately unavailable."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic

from sandiyudha.personal.extract import Rejected


@dataclass(frozen=True, slots=True)
class Task:
    name: str
    tools: tuple[str, ...]


CHECK = Task("review-contract", ())
PROMPT = b"Return a synthetic advisory contract check. No tools or external actions.\n"
MAX_OUTPUT = 8192
TIMEOUT = 3.0


def contract(task, executable, root):
    if task is not CHECK or not executable.is_absolute() or not root.is_absolute():
        raise Rejected()
    args = (
        str(executable),
        "chat",
        "--v3",
        "--no-interactive",
        "--workspace-trust=untrusted",
        "--agent",
        "oa-synthetic",
        "--trust-tools=",
        "--output-format",
        "stream-json",
    )
    env = {k: str(root) for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP")}
    return args, env


def simulate(task, stop: Event, *, spawn):
    """Exercise the fixed contract with a test double. There is no live dispatch path."""
    if task is not CHECK or stop.is_set() or not callable(spawn):
        raise Rejected()
    deadline = monotonic() + TIMEOUT
    with TemporaryDirectory(prefix="oa-kiro-") as directory:
        root = Path(directory).resolve()
        args, env = contract(task, root / "kiro-fixture.exe", root)
        process = spawn(
            args,
            cwd=root,
            env=env,
            shell=False,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        output = bytearray()
        read_ok = Event()

        def read():
            try:
                output.extend(process.stdout.read(MAX_OUTPUT + 1))
                read_ok.set()
            except OSError:
                return

        thread = Thread(target=read, daemon=True)
        try:
            thread.start()
            process.stdin.write(PROMPT)
            process.stdin.close()
            while process.poll() is None or thread.is_alive():
                if stop.is_set() or monotonic() >= deadline or len(output) > MAX_OUTPUT:
                    raise Rejected()
                thread.join(0.02)
                if not thread.is_alive():
                    stop.wait(0.02)
            if (
                stop.is_set()
                or monotonic() >= deadline
                or not read_ok.is_set()
                or process.returncode
                or len(output) > MAX_OUTPUT
            ):
                raise Rejected()
            # Only the exact fixture is accepted. No model instructions become commands.
            if bytes(output) != b'{"kind":"fixture","advisory":true}\n':
                raise Rejected()
            return json.loads(output)["advisory"]
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=1)
            thread.join(0.5)
            process.stdout.close()
