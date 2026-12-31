"""Session services for offline clients. No real credentials or network transports."""

import secrets
from dataclasses import dataclass
from enum import StrEnum
from threading import Lock, Thread
from time import monotonic

from sandiyudha.personal.extract import Rejected

from .gateway import privacy
from .profiles import CLAUDE, ENTERPRISE, MOCK, PERSONAL
from .routing import preflight


class State(StrEnum):
    NOT_CONFIGURED = "NOT_CONFIGURED"
    INITIALIZING = "INITIALIZING"
    READY = "READY"
    DEGRADED = "DEGRADED"
    UNAVAILABLE = "UNAVAILABLE"
    BLOCKED = "BLOCKED"
    STOPPED = "STOPPED"


@dataclass(frozen=True, slots=True)
class Binding:
    profile: str
    tenant: str
    account: str

    def __post_init__(self):
        if (
            self.profile not in ("personal", "enterprise", "office", "admin")
            or self.tenant not in ("lab-a", "lab-b")
            or self.account not in ("test-a", "test-b")
        ):
            raise Rejected()


class Broker:
    """The only credential material permitted here is generated synthetic data."""

    def __init__(self, clock=monotonic):
        self._clock = clock
        self._values = {}
        self._closed = False
        self._lock = Lock()

    def register(self, binding, *, ttl=900):
        if type(binding) is not Binding or type(ttl) is not int or not 1 <= ttl <= 3600:
            raise Rejected()
        with self._lock:
            if self._closed:
                raise Rejected()
            reference = "session-" + secrets.token_hex(12)
            self._values[binding] = (reference, self._clock() + ttl, secrets.token_bytes(32))
            return reference

    def check(self, binding, reference):
        with self._lock:
            record = self._values.get(binding)
            if record and self._clock() >= record[1]:
                del self._values[binding]
                raise Rejected()
            if (
                self._closed
                or not record
                or type(reference) is not str
                or record[0] != reference
                or len(record[2]) != 32
            ):
                raise Rejected()

    def disconnect(self, binding):
        with self._lock:
            self._values.pop(binding, None)

    def close(self):
        with self._lock:
            self._closed = True
            self._values.clear()


class Connections:
    """Closed catalog. Health probes for disabled routes never initiate transport."""

    def __init__(self, clock=monotonic):
        self.broker = Broker(clock)
        self.native = None
        self._refs = {}
        self._closed = False
        self.revision = 0

    def native_action(self, action):
        from .windows_store import Vault

        if self._closed or action not in ("check", "rotate", "delete"):
            raise Rejected()
        if self.native is None:
            self.native = Vault()
        ref = self.native.current()
        if action == "rotate":
            self.revision += 1
            ref = self.native.rotate(ref)
        if action == "delete":
            self.revision += 1
            self.native.delete(ref)
            return "Dihapus"
        if not ref:
            return "Kosong"
        if not self.native.check(self.native.lease(ref, "synthetic-check")):
            raise Rejected()
        return "Sintetis saja | generasi " + str(ref[0])

    def configure(self, binding):
        if type(binding) is not Binding or self._closed:
            raise Rejected()
        self._refs[binding] = self.broker.register(binding)
        self.revision += 1

    def disconnect(self, binding):
        self.broker.disconnect(binding)
        self._refs.pop(binding, None)
        self.revision += 1

    def check_fixture(self, binding):
        if self._closed or binding not in self._refs:
            raise Rejected()
        self.broker.check(binding, self._refs[binding])

    def status(self, binding):
        if self._closed:
            return State.STOPPED
        if binding not in self._refs:
            return State.NOT_CONFIGURED
        try:
            self.broker.check(binding, self._refs[binding])
        except Rejected:
            return State.UNAVAILABLE
        return State.BLOCKED

    def describe(self):
        state = State.STOPPED if self._closed else State.READY
        if not self._closed:
            preflight(MOCK, "PUBLIC")
        return (
            f"Offline | {state}",
            f"Personal | {PERSONAL.endpoint} | {PERSONAL.alias} | fixed cases only",
            f"Enterprise | {ENTERPRISE.destination} | BLOCKED",
            f"{CLAUDE.provider} | BLOCKED",
            "Graph / Entra / Kiro | BLOCKED",
            *sorted(
                f"{b.profile} {b.tenant} {b.account} | synthetic | {self.status(b)}"
                for b in self._refs
            ),
        )

    def close(self):
        self._closed = True
        if self.native:
            self.native.close()
        self.broker.close()
        self._refs.clear()


class PrivacyStartup:
    """Warm imports and policy locally, while all real previews still inspect fresh inputs."""

    def __init__(self):
        self.state = State.NOT_CONFIGURED
        self.lock = Lock()

    def start(self):
        with self.lock:
            if self.state != State.NOT_CONFIGURED:
                return
            self.state = State.INITIALIZING
            try:
                Thread(target=self._initialize, daemon=True, name="privacy-startup").start()
            except RuntimeError:
                self.state = State.UNAVAILABLE

    def _initialize(self):
        try:
            privacy()
            outcome = State.READY
        except Exception:
            outcome = State.UNAVAILABLE
        with self.lock:
            if self.state == State.INITIALIZING:
                self.state = outcome

    def stop(self):
        with self.lock:
            self.state = State.STOPPED
