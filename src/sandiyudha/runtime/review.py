"""Review-only host checks. Never serialize an agent-owned object."""

from contextlib import contextmanager
from datetime import UTC, datetime

from sandiyudha.agents.review.agent import ManualApprovalReviewAgent
from sandiyudha.agents.review.catalog import canonical, select
from sandiyudha.agents.review.rules import assess
from sandiyudha.contracts.agent import AgentResult, TrustLevel
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import MissionStatus
from sandiyudha.contracts.review import AGENT_ID, PROFILE
from sandiyudha.governance.audit import AuditLog
from sandiyudha.runtime.run_registry import RunState


def require(ok):
    if not ok:
        raise ValueError("REVIEW_INVALID")


def admission(host, goal, name, data, options):
    require(
        type(name) is str
        and name == AGENT_ID
        and type(host._profile) is str
        and host._profile == PROFILE
    )
    require(type(goal) is str and goal == "synthetic" and all(x is None for x in options))
    require(
        type(host._audit_log) is ReviewAudit
        and host._repository is None
        and host._audit_log.repository is None
        and host._reversible_policy is None
        and host._local_sink is None
    )
    require(type(data) is dict and len(data) == 1 and type(next(iter(data))) is str)
    key = data["case_id"]
    require(type(key) is str and len(key) == 3)
    select(key)
    return key


def registration(agent, manifest, grants):
    require(
        type(agent) is ManualApprovalReviewAgent
        and manifest.id == AGENT_ID
        and manifest.trust_level is TrustLevel.BUILTIN
        and not manifest.capabilities
        and not manifest.requested_permissions
        and type(grants) is frozenset
        and not grants
    )


def exact(actual, expected):
    # Recursion is bounded by the known reference shape, even with a cyclic forgery.
    require(type(actual) is type(expected))
    if type(expected) is dict:
        require(len(actual) == len(expected))
        for k, v in actual.items():
            require(type(k) is str and len(k) <= 64 and k in expected)
            exact(v, expected[k])
    elif type(expected) is list:
        require(len(actual) == len(expected))
        for x, y in zip(actual, expected, strict=True):
            exact(x, y)
    else:
        require(actual == expected)


def validate(result, case_id, run):
    require(run.is_active() and not run.has_budget_violation() and not run.granted_capabilities)
    require(
        not any(
            (
                run.model_attempts,
                run.model_operations,
                run.tool_operations,
                run.model_failed,
                run.model_completed,
                run.denied_operations,
            )
        )
    )
    require(
        type(result) is AgentResult
        and result.__pydantic_extra__ is None
        and result.__pydantic_private__ is None
    )
    expected = assess(*select(case_id))
    require(len(canonical(expected)) <= 4096)
    clean = AgentResult.success(run.run_id, AGENT_ID, expected, step_count=1)
    exact(result.__dict__, clean.__dict__)
    return clean


class ReviewAudit(AuditLog):
    """The per-command audit can retract a partially appended completion."""

    @contextmanager
    def provisional_completion(self, mission):
        # A review host admits one command at a time. The irreversible mission
        # transition, not return from the audit writer, commits its evidence.
        snapshot = self._events.copy(), self._event_count
        try:
            yield
        finally:
            if mission.status != MissionStatus.SUCCEEDED:
                self._events, self._event_count = snapshot

    def cancelled(self, mission_id, run_id, version):
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_CANCELLED,
                mission_id=mission_id,
                run_id=run_id,
                policy_version=version,
            )
        )

    def finish(self, mission_id, run_id, duration, version):
        self.log_mission_completed(mission_id, run_id, duration, version)
        events = [e for e in self.get_all_events() if e.mission_id == mission_id]
        require(
            [e.event_type for e in events]
            == [EventType.MISSION_CREATED, EventType.MISSION_STARTED, EventType.MISSION_COMPLETED]
        )
        require(all(e.run_id == run_id for e in events[1:]) and events[-1].decision == "completed")


def release_run(registry, run, status):
    # A committed mission fixes the run outcome even if an interrupt prevented
    # normal bookkeeping. Never invoke the agent or repeat a terminal transition.
    try:
        if run.is_active():
            state = {
                MissionStatus.SUCCEEDED: RunState.COMPLETED,
                MissionStatus.CANCELLED: RunState.CANCELLED,
            }.get(status, RunState.FAILED)
            registry.complete(run.run_id, state)
        elif run.completed_at is None:
            # complete() assigns state and timestamp in separate steps.
            run.completed_at = datetime.now(UTC)
    finally:
        registry.remove(run.run_id)
