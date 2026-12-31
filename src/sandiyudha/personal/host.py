"""Host-owned composition for one bounded synthetic mission tree."""

from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Event
from time import monotonic

from sandiyudha.contracts.agent import AgentResult, TrustLevel
from sandiyudha.contracts.events import EventType
from sandiyudha.contracts.mission import ExecutionLimits
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.operational.gateway import AGENT_ID as PERSONAL_REVIEW
from sandiyudha.operational.profiles import PERSONAL
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.registry import AgentRegistry
from sandiyudha.runtime.review import ReviewAudit
from sandiyudha.runtime.run_registry import ActiveRunRegistry, RunState

from .extract import AGENT, Rejected, gateway, invoke
from .feeds import NAMES, ReadPolicy, capability

_ACTIVE = ContextVar("personal_host", default=None)
PLAN = ("email", "security", "approval", "calendar", "message")
ROOT = "personal.supervisor"
MANUAL = "personal.manual"
MAX_OPERATIONS = 8
MAX_CHILDREN = 5


@dataclass(frozen=True)
class Evidence:
    mission: str
    run: str
    parent_mission: str | None
    parent_run: str | None
    agent: str
    grants: frozenset[str]
    tools: int
    models: int
    state: str
    audit: tuple[str, ...]


class PersonalAudit(ReviewAudit):
    def finish(self, mission_id, run_id, duration, version):
        self.log_mission_completed(mission_id, run_id, duration, version)
        events = [e for e in self.get_all_events() if e.mission_id == mission_id]
        if (
            [e.event_type for e in events]
            != [EventType.MISSION_CREATED, EventType.MISSION_STARTED, EventType.MISSION_COMPLETED]
            or any(e.run_id != run_id for e in events[1:])
            or events[-1].decision != "completed"
        ):
            raise Rejected()


class Guard:
    """Single-use admission bound to the composition, service and registered object."""

    def __init__(self, host, agent, limits, grants, parent):
        self.host = host
        self.agent = agent
        self.limits = limits
        self.grants = grants
        self.parent = parent
        self.context = None
        self.run = None
        self.service = None
        self.ticket = object()
        self.output = None
        self.facade = None
        self.inputs = ()

    def check(self):
        if _ACTIVE.get() is not self.host or self.host.stop.is_set():
            raise Rejected()
        if self.parent is not None:
            self.parent.check()
            if self.host.current is not self and self.host.current is not self.parent:
                raise Rejected()
        if self.run is not None:
            if (
                not self.run.is_active()
                or self.service.run_registry.get_active(self.run.run_id) is not self.run
                or self.run.has_budget_violation()
            ):
                raise Rejected()
            self.run.limit_enforcer.check_all()

    def admit(self, service, goal, agent_id, data, limits):
        self.check()
        if (
            self.ticket is None
            or service is not self.service
            or goal != "synthetic"
            or agent_id != self.agent.manifest.id
            or limits is not self.limits
            or type(data) is not dict
            or set(data) != {"ticket"}
            or data["ticket"] is not self.ticket
        ):
            raise Rejected()
        self.ticket = None

    def bind(self, context, run, agent, manifest):
        if (
            self.ticket is not None
            or self.run is not None
            or agent is not self.agent
            or manifest.trust_level != TrustLevel.BUILTIN
            or manifest.id != context.agent_id
            or context.agent_id != run.agent_id
            or context.run_id != run.run_id
            or context.mission_id != run.mission_id
            or run.granted_capabilities != self.grants
            or context.granted_capabilities != self.grants
            or frozenset(manifest.requested_permissions) != self.grants
            or frozenset(x.id for x in manifest.capabilities) != self.grants
        ):
            raise Rejected()
        self.context = context
        self.run = run
        self.check()

    def require(self, context):
        self.check()
        if (
            self.run is None
            or context is not self.context
            or self.output is not None
            or self.host.current is not self
            or context.run_id != self.run.run_id
            or context.mission_id != self.run.mission_id
            or context.agent_id != self.run.agent_id
            or context.granted_capabilities != self.grants
            or self.run.granted_capabilities != self.grants
        ):
            raise Rejected()

    def deliver(self, context, value):
        self.require(context)
        self.output = value
        return AgentResult.success(
            context.run_id,
            context.agent_id,
            {"value": value},
            step_count=self.run.model_operations + self.run.tool_operations,
        )

    def verify(self, result, run):
        self.check()
        if (
            run is not self.run
            or self.output is None
            or type(result) is not AgentResult
            or result.output.keys() != {"value"}
            or result.output["value"] is not self.output
            or result
            != AgentResult.success(
                run.run_id,
                run.agent_id,
                {"value": self.output},
                step_count=run.tool_operations + run.model_operations,
            )
            or run.denied_operations
            or run.model_attempts != run.model_completed
            or run.model_failed
            or run.limit_enforcer.attempted_operations != run.model_operations + run.tool_operations
        ):
            raise Rejected()
        expected = self.host.expected(run.agent_id)
        if (run.tool_operations, run.model_operations) != expected:
            raise Rejected()
        if run.agent_id == PERSONAL_REVIEW:
            result = AgentResult.success(
                run.run_id, run.agent_id, {"value": self.agent.verify(self.output)}, step_count=1
            )
        if run.agent_id == MANUAL:
            from .manual import verify_advice

            verify_advice(self.agent.payload, self.output)
        elif run.agent_id == AGENT:
            from .extract import Facts, admit, ground

            if type(self.output) is not Facts or self.output != ground(admit(self.inputs[0])):
                raise Rejected()
        if run.agent_id == ROOT:
            if len(self.host.children) != MAX_CHILDREN or self.host.reserved != MAX_OPERATIONS:
                raise Rejected()
            from .supervisor import verify_summary

            completed = tuple(self.host._completed)
            if tuple(m.evidence for m in completed) != tuple(self.host.children):
                raise Rejected()
            canonical = verify_summary(self.output, run.mission_id, run.run_id, completed)
            self.check()
            return AgentResult.success(run.run_id, run.agent_id, {"value": canonical})
        elif run.tool_operations:
            from .feeds import verify_rows

            verify_rows(run.agent_id.removeprefix("personal."), self.output)
        return result

    def evidence(self, audit):
        run = self.run
        parent = self.parent.run if self.parent else None
        return Evidence(
            run.mission_id,
            run.run_id,
            parent.mission_id if parent else None,
            parent.run_id if parent else None,
            run.agent_id,
            run.granted_capabilities,
            run.tool_operations,
            run.model_operations,
            run.state.value,
            tuple(e.event_type.value for e in audit.get_all_events()),
        )


class Host:
    """Fixed graph. The caller selects a root, never a child grant or model alias."""

    def __init__(
        self, stop=None, *, protected=False, budget=None, personal_token=None, personal_check=None
    ):
        self._personal_check = personal_check
        self._personal_token = personal_token
        self.stop = stop if stop is not None else Event()
        self.protected = protected
        self.budget = budget
        self.root = None
        self.current = None
        self.children = []
        self._completed = []
        self.records = []
        self.used = False
        self.reserved = 0
        self._pending = None
        self.deadline = None
        self.started = None

    def expected(self, agent_id):
        if agent_id in (AGENT, MANUAL, PERSONAL_REVIEW):
            return (0, 1)
        if agent_id == ROOT:
            return (0, 0)
        return (2 if agent_id == "personal.email" else 1, 2 * int(agent_id == "personal.approval"))

    def execute(self, agent_id, payload=None):
        if self.used or _ACTIVE.get() is not None or self.stop.is_set():
            raise Rejected()
        self.used = True
        if type(agent_id) is not str or agent_id not in (
            ROOT,
            AGENT,
            MANUAL,
            PERSONAL_REVIEW,
            *("personal." + key for key in NAMES),
        ):
            raise Rejected()
        if agent_id == PERSONAL_REVIEW:
            from sandiyudha.operational.gateway import Approved
            from sandiyudha.operational.review import approve

            if (
                self.protected is not True
                or not self._personal_token
                or self._personal_check is None
                or type(payload) is not Approved
                or approve(payload.source) != payload
            ):
                raise Rejected()
        elif self._personal_token is not None or self._personal_check is not None:
            raise Rejected()
        if agent_id not in (AGENT, MANUAL, PERSONAL_REVIEW) and payload is not None:
            raise Rejected()
        if type(self.protected) is not bool:
            raise Rejected()
        self.started = monotonic()
        seconds = 30 if agent_id == PERSONAL_REVIEW else (10 if agent_id == ROOT else 5)
        if self.budget is not None:
            if (
                self.budget.is_cancelled
                or self.budget.remaining_seconds <= 0
                or self.budget.has_budget_violation
            ):
                raise Rejected()
            seconds = min(seconds, self.budget.remaining_seconds)
        self.deadline = datetime.now(UTC) + timedelta(seconds=seconds)
        token = _ACTIVE.set(self)
        try:
            self._pending = (agent_id, None)
            result = self._issue(agent_id, payload, None)
            if self.stop.is_set() or datetime.now(UTC) >= self.deadline:
                raise Rejected()
            return result
        except Exception:
            raise Rejected() from None
        finally:
            self._personal_token = None
            self._personal_check = None
            self._completed.clear()
            _ACTIVE.reset(token)

    def check_review(self):
        if self._personal_check is None:
            raise Rejected()
        self._personal_check()
        if self.current is not self.root or self.root is None or self.root.run is None:
            raise Rejected()
        self.root.require(self.root.context)

    def delegate(self, context, key):
        parent = self.root
        if (
            parent is None
            or self.current is not parent
            or parent.context is not context
            or context.agent_id != ROOT
            or type(key) is not str
            or len(self.children) >= MAX_CHILDREN
            or key != PLAN[len(self.children)]
            or parent.grants
            or parent.run.granted_capabilities
        ):
            raise Rejected()
        parent.require(context)
        if self.children and self.children[-1].state != "COMPLETED":
            raise Rejected()
        self._pending = ("personal." + key, parent)
        try:
            rows = self._issue("personal." + key, None, parent)
        except Exception:
            # A child admission error must not escape the parent's terminal lifecycle.
            raise Rejected() from None
        evidence = self.records[-1]
        self.children.append(evidence)
        from .supervisor import Message

        message = Message(context.mission_id, key, rows, evidence)
        # Keep the completed result private until the host has verified the parent.
        self._completed.append(message)
        return deepcopy(message)

    def _issue(self, agent_id, payload, parent):
        if self._pending != (agent_id, parent):
            raise Rejected()
        self._pending = None
        if _ACTIVE.get() is not self or (parent is None and self.root is not None):
            raise Rejected()
        if parent is not None:
            parent.check()
            if (
                parent is not self.root
                or self.current is not parent
                or parent.context.agent_id != ROOT
                or len(self.children) >= MAX_CHILDREN
                or agent_id != "personal." + PLAN[len(self.children)]
            ):
                raise Rejected()
        tools, models = self.expected(agent_id)
        count = tools + models
        if self.reserved + count > MAX_OPERATIONS:
            raise Rejected()
        self.reserved += count
        cap = 30 if agent_id == PERSONAL_REVIEW else 10
        remaining = min(
            (self.deadline - datetime.now(UTC)).total_seconds(), cap - (monotonic() - self.started)
        )
        if parent:
            remaining = min(remaining, parent.run.limit_enforcer.remaining_seconds)
        if remaining < 1:
            raise Rejected()
        limits = ExecutionLimits(
            max_steps=max(count, 1),
            timeout_seconds=min(remaining, 5 if parent else cap),
            deadline=self.deadline,
        )
        key = agent_id.removeprefix("personal.")
        grants = frozenset({capability(key)}) if tools else frozenset()
        policy = ReadPolicy(
            config={
                "allowed_agents": [agent_id],
                "allowed_models": [PERSONAL.alias if agent_id == PERSONAL_REVIEW else "mock"]
                if models
                else [],
                "allowed_capabilities": {agent_id: grants},
            }
        )
        audit = PersonalAudit(max_events=32)
        runs = ActiveRunRegistry()
        registry = AgentRegistry()
        if agent_id == PERSONAL_REVIEW:
            from sandiyudha.operational.gateway import gateway as personal_gateway
            from sandiyudha.operational.mission import ReviewAgent as PersonalAgent

            facade = personal_gateway(
                policy, runs, audit, self._personal_token, payload, self.check_review
            )
            agent = PersonalAgent(payload, facade)
        else:
            facade = gateway(policy, runs, audit, self.protected) if models else None
        if agent_id == PERSONAL_REVIEW:
            pass
        elif agent_id == ROOT:
            from .supervisor import Supervisor

            agent = Supervisor(self.stop, self.delegate)
        elif agent_id in (MANUAL, AGENT):
            agent = Extraction(agent_id, payload, facade)
        else:
            from .feeds import Feed, ReadDispatcher, ReviewAgent

            feed = Feed(key)
            dispatcher = ReadDispatcher(feed, policy, audit, runs)
            agent = ReviewAgent(key, dispatcher, self.stop, facade)
        guard = Guard(self, agent, limits, grants, parent)
        guard.inputs = (
            (payload,) if agent_id == PERSONAL_REVIEW else _expected_inputs(agent_id, payload)
        )
        if len(guard.inputs) != models:
            raise Rejected()
        agent.guard = guard
        if parent is None:
            self.root = guard
        registry.register(agent, trust_level=TrustLevel.BUILTIN)
        service = MissionService(
            policy,
            registry,
            Evaluator(),
            audit,
            runs,
            profile="personal_v1",
            stop_notice=self.stop,
            personal_guard=guard,
        )
        guard.service = service
        guard.facade = facade
        self.current = guard
        try:
            outcome = service.execute("synthetic", agent_id, {"ticket": guard.ticket}, limits)
            if (
                not outcome.is_success
                or self.stop.is_set()
                or runs.total_count
                or guard.run.state != RunState.COMPLETED
                or guard.run.completed_at is None
            ):
                raise Rejected()
            if self.budget is not None:
                self.budget.check_all()
            if tools and dispatcher.action_invocations:
                raise Rejected()
            return outcome.result.output["value"]
        finally:
            if tools:
                feed.revoke()
            if guard.run is not None:
                self.records.append(guard.evidence(audit))
            guard.ticket = None
            guard.output = None
            guard.context = None
            guard.agent = None
            guard.run = None
            guard.service = None
            guard.facade = None
            guard.inputs = ()
            self.current = parent


class Extraction:
    def __init__(self, agent_id, payload, facade):
        self.agent_id = agent_id
        self.payload = payload
        self.facade = facade

    @property
    def manifest(self):
        from sandiyudha.contracts.agent import AgentManifest

        return AgentManifest(id=self.agent_id, name="Synthetic review", version="1.0.0")

    def execute(self, context, input_data):
        self.guard.require(context)
        if input_data:
            raise Rejected()
        if self.agent_id == MANUAL:
            from .manual import assess_text

            result = assess_text(self.payload, self.facade, context)
        else:
            result = invoke(self.payload, self.facade, context)
        return self.guard.deliver(context, result)


def _expected_inputs(agent_id, payload):
    """Host derives adapter input before exposing an agent to its context."""
    from .extract import admit
    from .manual import projection

    if agent_id == AGENT:
        return (" ".join(admit(payload)),)
    if agent_id == MANUAL:
        return (projection(payload),)
    if agent_id == "personal.approval":
        from .feeds import FEEDS, REQUESTS

        return tuple(projection(REQUESTS[label]) for _, label in FEEDS["approval"])
    return ()


def authorized_model(context, facade, words):
    host = _ACTIVE.get()
    if host is None:
        raise Rejected()
    guard = host.current
    if guard is None or guard.facade is not facade or facade is None:
        raise Rejected()
    guard.require(context)
    index = guard.run.model_attempts
    if index >= len(guard.inputs) or " ".join(words) != guard.inputs[index]:
        raise Rejected()
