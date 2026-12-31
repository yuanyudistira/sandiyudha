"""One host-owned plan, fresh specialist runs, no delegated authority."""

from dataclasses import dataclass, fields, is_dataclass

from sandiyudha.contracts.agent import AgentManifest
from sandiyudha.personal.daily import SOURCES
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.feeds import Finding, verify_rows

from .host import PLAN, ROOT, Evidence, Host

AGENT = "personal.supervisor"


@dataclass(frozen=True)
class Message:
    correlation: str
    source: str
    rows: tuple[Finding, ...]
    evidence: Evidence


@dataclass(frozen=True)
class Summary:
    correlation: str
    messages: tuple[Message, ...]
    rows: tuple[Finding, ...]
    follow_up: tuple[str, ...]
    parent: Evidence | None = None


def validate(correlation, messages, *, parent_run=None):
    seen = set()
    if type(messages) is not tuple or len(messages) != len(PLAN):
        raise Rejected()
    if type(correlation) is not str or not correlation:
        raise Rejected()
    for key, msg in zip(PLAN, messages, strict=True):
        if (
            type(msg) is not Message
            or msg.correlation != correlation
            or msg.source != key
            or type(msg.rows) is not tuple
            or not 1 <= len(msg.rows) <= 4
            or any(type(row) is not Finding or row.source != key for row in msg.rows)
        ):
            raise Rejected()
        proof = msg.evidence
        if (
            type(proof) is not Evidence
            or proof.parent_mission != correlation
            or proof.parent_run is None
            or (parent_run is not None and proof.parent_run != parent_run)
            or proof.agent != "personal." + key
            or proof.grants != frozenset({"tool:" + key + ".read"})
            or proof.state != "COMPLETED"
            or proof.run in seen
            or proof.mission in seen
            or proof.tools != (2 if key == "email" else 1)
            or proof.models != 2 * int(key == "approval")
            or proof.audit[-1:] != ("MISSION_COMPLETED",)
        ):
            raise Rejected()
        parent_run = proof.parent_run
        seen.update((proof.run, proof.mission))
        verify_rows(key, msg.rows)
    rows = tuple(
        row for key in SOURCES for msg in messages if msg.source == key for row in msg.rows
    )
    return Summary(
        correlation,
        messages,
        rows,
        tuple(row.record for row in rows if row.label in ("high", "pending", "follow_up")),
    )


def verify_summary(candidate, mission_id, run_id, completed):
    """Compare against host-owned child results, including types that compare equal in Python."""
    canonical = validate(mission_id, completed, parent_run=run_id)

    def match(actual, expected):
        if type(actual) is not type(expected):
            raise Rejected()
        if is_dataclass(expected):
            if vars(actual).keys() != vars(expected).keys():
                raise Rejected()
            for field in fields(expected):
                match(getattr(actual, field.name), getattr(expected, field.name))
        elif type(expected) is tuple:
            if len(actual) != len(expected):
                raise Rejected()
            for value, reference in zip(actual, expected, strict=True):
                match(value, reference)
        elif type(expected) is frozenset:
            if any(type(grant) is not str for grant in actual) or actual != expected:
                raise Rejected()
        elif actual != expected:
            raise Rejected()

    match(candidate, canonical)
    return canonical


class Supervisor:
    def __init__(self, stop, delegate=None):
        self.delegate = delegate
        self.stop = stop

    @property
    def manifest(self):
        return AgentManifest(
            id=AGENT,
            name="Daily review supervisor",
            version="1.0.0",
            capabilities=[],
            requested_permissions=[],
        )

    def execute(self, context, input_data):
        self.guard.require(context)
        if input_data or context.granted_capabilities or context.agent_id != AGENT:
            raise Rejected()
        messages = []
        for key in PLAN:
            if self.stop.is_set():
                raise Rejected()
            messages.append(self.delegate(context, key))
        if self.stop.is_set():
            raise Rejected()
        result = validate(context.mission_id, tuple(messages), parent_run=context.run_id)
        if tuple(x.evidence for x in messages) != tuple(self.guard.host.children):
            raise Rejected()
        return self.guard.deliver(context, result)


def briefing(stop=None, *, protected=False):
    from dataclasses import replace

    host = Host(stop, protected=protected)
    report = host.execute(ROOT)
    return replace(report, parent=host.records[-1])
