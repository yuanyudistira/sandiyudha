"""Synthetic enterprise route probe. The enrollment registry is empty."""

from dataclasses import replace
from threading import Lock
from time import monotonic

from sandiyudha.personal.extract import Rejected

from .profiles import ENTERPRISE
from .routing import Route, Trust, preflight

LAB = Trust(
    "https://gateway.invalid/v1", "gateway.invalid", "test-a", "fixture", "PUBLIC", "office"
)
PROFILE = replace(
    ENTERPRISE, endpoint=LAB.endpoint, destination=LAB.identity, upstream_model=LAB.model
)


class Probe:
    def __init__(self, desk, evidence, clock=monotonic):
        self.desk = desk
        self.evidence = evidence
        self.clock = clock
        self.lock = Lock()
        self.revision = (desk.revision, desk.connections.revision)
        self.used = False

    def check(self, stop):
        report = self.evidence()
        decision = preflight(PROFILE, "PUBLIC", trust=LAB, health=report, clock=self.clock)
        if (
            decision.route != Route.ENTERPRISE
            or decision.status != "BLOCKED"
            or not self.desk.active()
            or stop.is_set()
            or (self.desk.revision, self.desk.connections.revision) != self.revision
        ):
            raise Rejected()

    def simulate(self, stop, fixture):
        with self.lock:
            if self.used:
                raise Rejected()
            self.used = True
        self.check(stop)
        start = self.clock()
        status = fixture(
            LAB.endpoint + "/chat/completions",
            model=LAB.model,
            redirects=False,
            tls=True,
            timeout=10,
        )
        self.check(stop)
        if type(status) is not int or status != 200 or not 0 <= self.clock() - start < 10:
            raise Rejected()
        return "SIMULATED_BLOCKED"

    def dispatch(self, stop=None, grant=None):
        if stop is None or grant is None:
            raise Rejected()
        return self.desk.connections.enterprise().dispatch(stop, grant)
