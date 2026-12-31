"""Host-owned mock delegation. Proposals carry no privileges or executable parameters."""

import secrets
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from types import MappingProxyType

from sandiyudha.personal.extract import Rejected

from . import kiro

CAPABILITIES = MappingProxyType({"review-contract": kiro.CHECK})


@dataclass(frozen=True, slots=True)
class Proposal:
    capability: str
    source: str


@dataclass(frozen=True, slots=True)
class Ticket:
    operation_id: str
    expires: float


@dataclass(frozen=True, slots=True)
class Audit:
    operation_id: str
    capability: str
    outcome: str


class Delegation:
    def __init__(self, *, clock=monotonic):
        self.clock = clock
        self._lock = Lock()
        self._ticket = None
        self._closed = False
        self._running = False
        self.audit = []

    def approve(self, proposal, *, human=False):
        with self._lock:
            self._ticket = None
            if (
                self._closed
                or self._running
                or human is not True
                or type(proposal) is not Proposal
                or type(proposal.capability) is not str
                or proposal.capability not in CAPABILITIES
                or proposal.source != "synthetic-fixture"
            ):
                raise Rejected()
            self._ticket = Ticket(secrets.token_hex(16), self.clock() + 30)
            return self._ticket

    def close(self):
        with self._lock:
            self._closed = True
            self._ticket = None

    def simulate(self, ticket, stop, *, spawn):
        with self._lock:
            current, self._ticket = self._ticket, None
            if (
                self._closed
                or self._running
                or current is None
                or current is not ticket
                or self.clock() >= ticket.expires
                or stop.is_set()
            ):
                raise Rejected()
            self._running = True
        outcome = "FAILED"
        try:
            ok = kiro.simulate(CAPABILITIES["review-contract"], stop, spawn=spawn)
            with self._lock:
                if self._closed or stop.is_set() or ok is not True:
                    raise Rejected()
                outcome = "ADVISORY"
                return ok
        finally:
            with self._lock:
                self._running = False
                self.audit.append(Audit(ticket.operation_id, "review-contract", outcome))
                del self.audit[:-32]
