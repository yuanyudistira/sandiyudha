"""Managed OA9 operator channel. No approved live wire digests in this build."""

import hashlib
import http.client
import json
import secrets
import threading
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
ENROLLED = frozenset()


def approved(wire):
    return hashlib.sha256(wire).hexdigest() in ENROLLED


class Pilot:
    def __init__(self, desk):
        from sandiyudha.operational.inference import Rehearsal

        self.desk = desk
        self.host = Rehearsal(
            desk, (ROOT / "tests/unit/oa9_pilot.json").read_bytes(), observe=self.active
        )
        self.token = None
        self.process = None
        self.observation = None
        self.online = False
        self.cancelled = threading.Event()
        self.lock = threading.Lock()
        self.bound = None
        self.usage = None
        self.running = False

    def cancel(self):
        self.cancelled.set()
        if self.observation:
            self.observation.close()

    def active(self):
        return (
            not self.cancelled.is_set()
            and self.process is not None
            and self.process.poll() is None
            and self.desk.active()
            and (not self.online or (self.observation is not None and self.observation.active()))
        )

    def prepare(self, case, *, online=False):
        if self.running:
            raise ValueError("BUSY")
        self.cancelled.clear()
        self.bound = None
        view = self.host.prepare(case)
        if online and not approved(view.body.encode()):
            raise ValueError("ACT_A")
        self.online = online
        self.revision = (self.desk.revision, self.desk.connections.revision)
        self.bound = view
        return view

    def run(self, view, *, human=False, key=""):
        from observation import Limits, start_observer
        from probe import spawn, start, stop, wait_ready

        from sandiyudha.operational.approval import encode

        if human is not True or not self.lock.acquire(False):
            raise ValueError("AUTH")
        self.running = True
        try:
            if view is None or view is not self.bound or self.cancelled.is_set():
                raise ValueError("PREVIEW")
            self.bound = None
            self.usage = None
            if (
                not self.desk.active()
                or monotonic() >= view.expires
                or self.revision != (self.desk.revision, self.desk.connections.revision)
            ):
                raise ValueError("STALE")
            wire = view.body.encode()
            if self.online:
                if not approved(wire) or not key or monotonic() >= view.expires:
                    raise ValueError("ACT_A")
            elif key:
                raise ValueError("KEY")
            self.token = secrets.token_hex(32)
            messages = json.loads(wire)["messages"]
            envelope = {
                "mode": "personal" if self.online else "simulated",
                "allow": [hashlib.sha256(encode(messages).encode()).hexdigest()],
                "token": self.token,
                "schema": {"pilot": view.body},
                "key": key,
            }
            interpreter = str(ROOT / ".venv-oa-proxy/Scripts/python.exe")
            if self.online:
                self.process = spawn(interpreter)
                self.observation = start_observer(self.process, Limits())
                if (
                    self.cancelled.is_set()
                    or not self.desk.active()
                    or self.revision != (self.desk.revision, self.desk.connections.revision)
                ):
                    raise ValueError("CANCEL")
                self.observation.release(envelope)
            else:
                self.process = start(envelope, interpreter)
            envelope.clear()
            wait_ready(self.process, self.token, self.active)
            return self.host.dispatch(view.preview_id, self.cancelled, human=human)
        finally:
            try:
                try:
                    if self.observation:
                        self.observation.finish()
                finally:
                    if self.process:
                        stop(self.process)
            finally:
                self.process = self.observation = self.token = None
                self.running = False
                self.lock.release()

    def exchange(self, body, timeout):
        from sandiyudha.operational.review import unique

        data = json.loads(body)
        if not self.active() or (self.online and not approved(body.encode())):
            raise ValueError("SESSION")
        payload = json.dumps(
            {"model": "personal-review-openai", "messages": data["messages"], "max_tokens": 512}
        ).encode()
        conn = http.client.HTTPConnection("127.0.0.1", 4000, timeout=timeout)
        try:
            conn.request(
                "POST",
                "/chat/completions",
                body=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + self.token,
                },
            )
            response = conn.getresponse()
            raw = response.read(16385)
            if response.status != 200 or len(raw) > 16384 or not self.active():
                raise ValueError("DELIVERY")
            result = json.loads(raw, object_pairs_hook=unique)
            (choice,) = result["choices"]
            msg = choice["message"]
            if (
                choice["finish_reason"] != "stop"
                or msg["role"] != "assistant"
                or msg.get("tool_calls")
                or msg.get("function_call")
                or msg.get("refusal")
                or result["model"] != "personal-review-openai"
            ):
                raise ValueError("RESPONSE")
            used = result["usage"]
            counts = (used["prompt_tokens"], used["completion_tokens"])
            if any(
                type(x) is not int or not 0 < x <= limit
                for x, limit in zip(counts, (2000, 512), strict=True)
            ):
                raise ValueError("USAGE")
            self.usage = counts
            return msg["content"]
        finally:
            conn.close()
