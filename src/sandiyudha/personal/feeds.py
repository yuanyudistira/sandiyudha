"""Run-scoped synthetic sources. Dispatch remains behind the inherited tool gateway."""

from dataclasses import dataclass
from threading import Event

from sandiyudha.contracts.agent import AgentManifest, AgentResult, Capability, TrustLevel
from sandiyudha.contracts.approval import Decision
from sandiyudha.contracts.mission import ExecutionLimits
from sandiyudha.contracts.tool import ToolRequest, ToolStatus
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy
from sandiyudha.integrations.tools import MockToolDispatcher
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.manual import review
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.registry import AgentRegistry
from sandiyudha.runtime.run_registry import ActiveRunRegistry

FEEDS = {
    "email": (("E1", "pending"), ("E2", "meeting"), ("E3", "notice")),
    "calendar": (("M1", "follow_up"), ("M2", "review")),
    "approval": (("A1", "vpn"), ("A2", "priv")),
    "message": (("N1", "change"), ("N2", "retirement")),
    "security": (("S1", "high"), ("S2", "low")),
}
NAMES = {
    "email": "Email Review",
    "calendar": "Meeting and Action Tracker",
    "approval": "Approval Review",
    "message": "Message Center Review",
    "security": "Security Alert Triage",
}
ACTIONS = {
    "email": {
        "pending": "Review pending request",
        "meeting": "Check meeting agenda",
        "notice": "Read notice",
    },
    "calendar": {"follow_up": "Confirm action owner", "review": "Check meeting notes"},
    "message": {"change": "Assess change impact", "retirement": "Review retirement deadline"},
    "security": {"high": "Prioritize human triage", "low": "Review after high priority alerts"},
}
REQUESTS = {"vpn": "minta vpn selama 4 jam", "priv": "request priv for 3 hours"}


class Feed:
    def __init__(self, key):
        if type(key) is not str or key not in FEEDS:
            raise Rejected()
        self.key = key
        self.offset = 0
        self.closed = False

    def revoke(self):
        self.closed = True

    def page(self, arguments):
        if (
            self.closed
            or type(arguments) is not dict
            or set(arguments) != {"offset"}
            or type(arguments["offset"]) is not int
            or arguments["offset"] != self.offset
        ):
            raise Rejected()
        source = FEEDS[self.key]
        if type(source) is not tuple or not 1 <= len(source) <= 4:
            raise Rejected()
        rows = source[self.offset : self.offset + 2]
        self.offset += len(rows)
        self.closed = self.offset >= len(source)
        return {"rows": rows, "more": not self.closed}


class ReadPolicy(Policy):
    """Allow a single explicitly granted read in this isolated synthetic composition."""

    def decide_tool(self, agent_id, capability_id):
        if self.is_capability_allowed(agent_id, capability_id) and any(
            agent_id == "personal." + key and capability_id == capability(key) for key in NAMES
        ):
            return Decision.ALLOW
        return Decision.DENY


class ReadDispatcher(MockToolDispatcher):
    def __init__(self, feed, policy, audit, runs):
        self.feed = feed
        super().__init__(policy, audit, runs)

    def _register_builtin_tools(self):
        self._tools[capability(self.feed.key)] = self.feed.page


def capability(key):
    return "tool:" + key + ".read"


@dataclass(frozen=True)
class Finding:
    source: str
    record: str
    label: str
    advisory: str
    missing: tuple[str, ...] = ()


def project(key, row, position):
    allowed = REQUESTS if key == "approval" else ACTIONS[key]
    if (
        type(row) is not tuple
        or len(row) != 2
        or any(type(v) is not str for v in row)
        or row[0] != key_prefix(key) + str(position)
        or row[1] not in allowed
    ):
        raise Rejected()
    record, label = row
    if key == "approval":
        advice = review(REQUESTS[label])
        return Finding(key, record, label, advice.disposition, advice.missing)
    return Finding(key, record, label, allowed[label])


def key_prefix(key):
    return {"email": "E", "calendar": "M", "approval": "A", "message": "N", "security": "S"}[key]


class ReviewAgent:
    def __init__(self, key, dispatcher, cancel):
        self.key = key
        self.dispatcher = dispatcher
        self.cancel = cancel

    @property
    def manifest(self):
        cap = capability(self.key)
        return AgentManifest(
            id="personal." + self.key,
            name=NAMES[self.key],
            version="1.0.0",
            capabilities=[
                Capability(
                    id=cap, name=NAMES[self.key], description="Synthetic read", risk_level="LOW"
                )
            ],
            requested_permissions=[cap],
        )

    def execute(self, context, input_data):
        cap = capability(self.key)
        if input_data or context.granted_capabilities != frozenset({cap}):
            raise Rejected()
        findings = []
        for step in (1, 2):
            if self.cancel.is_set():
                raise Rejected()
            result = self.dispatcher.invoke(
                ToolRequest(
                    capability_id=cap, arguments={"offset": len(findings)}, run_id=context.run_id
                ),
                context.run_id,
            )
            page = result.result
            if (
                result.status != ToolStatus.SUCCESS
                or set(page) != {"rows", "more"}
                or type(page["rows"]) is not tuple
                or not 1 <= len(page["rows"]) <= 2
                or type(page["more"]) is not bool
                or self.cancel.is_set()
            ):
                raise Rejected()
            for row in page["rows"]:
                findings.append(project(self.key, row, len(findings) + 1))
            if not page["more"]:
                return AgentResult.success(
                    context.run_id, context.agent_id, {"findings": tuple(findings)}, step_count=step
                )
        raise Rejected()


def run_feed(key, *, grants=None, cancel=None):
    feed = Feed(key)
    agent_id = "personal." + key
    granted = {capability(key)} if grants is None else grants
    policy = ReadPolicy(
        config={
            "allowed_agents": [agent_id],
            "allowed_models": [],
            "allowed_capabilities": {agent_id: granted},
        }
    )
    audit = AuditLog(max_events=32)
    runs = ActiveRunRegistry()
    registry = AgentRegistry()
    stop = cancel if cancel is not None else Event()
    dispatcher = ReadDispatcher(feed, policy, audit, runs)
    agent = ReviewAgent(key, dispatcher, stop)
    registry.register(agent, trust_level=TrustLevel.BUILTIN)
    service = MissionService(policy, registry, Evaluator(), audit, runs)
    try:
        outcome = service.execute(
            "synthetic", agent_id, {}, ExecutionLimits(max_steps=2, timeout_seconds=5)
        )
        if (
            not outcome.is_success
            or stop.is_set()
            or runs.active_count
            or dispatcher.action_invocations
        ):
            raise Rejected()
        run = runs.get(outcome.context.run_id)
        if (
            run.tool_operations != outcome.result.step_count
            or run.model_attempts
            or run.denied_operations
            or run.has_budget_violation()
        ):
            raise Rejected()
        rows = outcome.result.output["findings"]
        if (
            type(rows) is not tuple
            or len(rows) != len(FEEDS[key])
            or any(
                type(x) is not Finding or x != project(key, row, i)
                for i, (x, row) in enumerate(zip(rows, FEEDS[key], strict=True), 1)
            )
        ):
            raise Rejected()
        return rows
    except Exception:
        raise Rejected() from None
    finally:
        feed.revoke()
