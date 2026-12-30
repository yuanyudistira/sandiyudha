"""One host-owned plan, fresh specialist runs, no delegated authority."""

from dataclasses import dataclass
from threading import Event

from sandiyudha.contracts.agent import AgentManifest, AgentResult, TrustLevel
from sandiyudha.contracts.mission import ExecutionLimits
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.personal.daily import SOURCES
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.feeds import FEEDS, Finding, project, run_feed
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.registry import AgentRegistry

AGENT = "personal.supervisor"
PLAN = ("email", "security", "approval", "calendar", "message")


@dataclass(frozen=True)
class Message:
    correlation: str
    source: str
    rows: tuple[Finding, ...]


@dataclass(frozen=True)
class Summary:
    correlation: str
    messages: tuple[Message, ...]
    rows: tuple[Finding, ...]
    follow_up: tuple[str, ...]


def validate(correlation, messages):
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
        expected = tuple(project(key, row, i) for i, row in enumerate(FEEDS[key], 1))
        if msg.rows != expected:
            raise Rejected()
    rows = tuple(
        row for key in SOURCES for msg in messages if msg.source == key for row in msg.rows
    )
    return Summary(
        correlation,
        messages,
        rows,
        tuple(row.record for row in rows if row.label in ("high", "pending", "follow_up")),
    )


class Supervisor:
    def __init__(self, stop):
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
        if input_data or context.granted_capabilities or context.agent_id != AGENT:
            raise Rejected()
        messages = []
        for key in PLAN:
            if self.stop.is_set():
                raise Rejected()
            rows = run_feed(key, cancel=self.stop)
            messages.append(Message(context.mission_id, key, rows))
        if self.stop.is_set():
            raise Rejected()
        return AgentResult.success(
            context.run_id, AGENT, {"messages": tuple(messages)}, step_count=5
        )


def briefing(stop=None):
    if stop is None:
        stop = Event()
    registry = AgentRegistry()
    registry.register(Supervisor(stop), trust_level=TrustLevel.BUILTIN)
    policy = Policy(
        config={"allowed_agents": [AGENT], "allowed_models": [], "allowed_capabilities": {}}
    )
    service = MissionService(policy, registry, Evaluator(), AuditLog(max_events=32))
    try:
        result = service.execute(
            "synthetic", AGENT, {}, ExecutionLimits(max_steps=5, timeout_seconds=10)
        )
        if not result.is_success or service.run_registry.active_count or stop.is_set():
            raise Rejected()
        run = service.run_registry.get(result.context.run_id)
        if (
            run.granted_capabilities
            or run.tool_operations
            or run.model_attempts
            or run.denied_operations
        ):
            raise Rejected()
        report = validate(result.context.mission_id, result.result.output["messages"])
        run.limit_enforcer.check_all()
        if stop.is_set():
            raise Rejected()
        return report
    except Exception:
        raise Rejected() from None
