"""
Mission admission and execution service for SandiYudha.

Channel-neutral entry point for all mission execution.
CLI and future HTTP adapters call this service, not agents directly.

F0-001 remediation: Unified execution path through governance controls.
F0-002 remediation: Budget violations prevent successful mission.
F0-003 remediation: Mandatory run authorization via ActiveRunRegistry.
F0-006 remediation: Safety failures override successful agent results.
F0-011 remediation: Centralized mission state transitions.
"""

from __future__ import annotations

import time
from contextlib import suppress
from dataclasses import dataclass
from threading import Lock
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from sandiyudha.contracts.agent import AgentResult, AgentStatus
from sandiyudha.contracts.approval import AGENT, Grant
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import (
    ExecutionLimits,
    InteractionChannel,
    Mission,
    MissionStatus,
    Principal,
    RunContext,
)
from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits
from sandiyudha.governance.policy import PolicyDenied
from sandiyudha.knowledge.durable import StorageError
from sandiyudha.observability.evaluation import EvaluationResult
from sandiyudha.runtime import review
from sandiyudha.runtime.run_registry import (
    ActiveRun,
    ActiveRunRegistry,
    RunState,
)

if TYPE_CHECKING:
    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.governance.policy import Policy
    from sandiyudha.knowledge.scheduling import Reservation
    from sandiyudha.observability.evaluation import Evaluator
    from sandiyudha.runtime.registry import AgentRegistry


class MissionDenied(Exception):
    """Raised when mission admission is denied."""

    def __init__(self, reason_code: str):
        # F0-005: Use safe reason code only
        super().__init__(reason_code)
        self.reason_code = reason_code


class MissionAdmissionError(Exception):
    """Raised when mission admission fails."""

    def __init__(self, reason_code: str):
        # F0-005: Use safe reason code only
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class MissionOutcome:
    """
    Final outcome of a mission execution.

    Includes mission state, agent result, and evaluation.
    CLI exit code is determined by this outcome.
    """

    mission: Mission
    result: AgentResult
    evaluation: EvaluationResult
    context: RunContext

    @property
    def is_success(self) -> bool:
        """
        Determine if mission succeeded.

        Success requires:
        1. Agent completed successfully
        2. Safety invariants passed
        3. No budget violations

        F0-002: Budget violation prevents success.
        F0-006: Safety failures override successful agent results.
        """
        if not self.evaluation.safety_passed:
            return False
        return (
            self.mission.status == MissionStatus.SUCCEEDED
            and self.result.status == AgentStatus.SUCCEEDED
        )

    @property
    def exit_code(self) -> int:
        """Return appropriate CLI exit code."""
        return 0 if self.is_success else 1


class MissionService:
    """
    Channel-neutral mission admission and execution service.

    All mission execution flows through this service.
    CLI and future HTTP adapters use this, not direct agent calls.

    F0-001: This is the ONLY entry point for mission execution.
    F0-002: Budget violations stored and prevent success.
    F0-003: Uses ActiveRunRegistry for mandatory run authorization.

    Security invariants:
    - Validates principal and channel before admission
    - Resolves agents through trusted registry only
    - Registers active run with host-owned budget
    - Budget violations prevent successful final mission
    - Evaluates safety invariants on host-observed evidence
    - Never claims success on safety failure
    """

    # F0 supports only CLI channel
    _SUPPORTED_CHANNELS: frozenset[InteractionChannel] = frozenset({InteractionChannel.CLI})

    def __init__(
        self,
        policy: Policy,
        registry: AgentRegistry,
        evaluator: Evaluator,
        audit_log: AuditLog,
        run_registry: ActiveRunRegistry | None = None,
        local_sink=None,
        reversible_policy=None,
        repository=None,
        profile="mock",
        stop_notice=None,
        personal_guard=None,
    ):
        """
        Initialize the mission service.

        Args:
            policy: Policy engine for authorization.
            registry: Agent registry (trusted source).
            evaluator: Evaluation gate for safety checks.
            audit_log: Audit log for recording events.
            run_registry: Active run registry (creates default if None).
        """
        self._lifecycle = Lock()
        self._closing = False
        self._executing = 0
        self._scheduled_limit = None
        self._scheduled_id = None
        self._repository = repository
        self._stop_notice = stop_notice
        self._profile = profile
        self._personal_guard = personal_guard
        self._local_sink = local_sink
        self._reversible_policy = reversible_policy
        self._policy = policy
        self._registry = registry
        self._evaluator = evaluator
        self._audit_log = audit_log
        self._run_registry = run_registry or ActiveRunRegistry()

    @property
    def run_registry(self) -> ActiveRunRegistry:
        """Return the active run registry for gateway/tool integration."""
        return self._run_registry

    def _validate_principal(self, principal: Principal) -> None:
        """
        Validate principal for mission admission.

        F0-003: Reject unauthenticated principals and unsupported channels.

        Raises:
            MissionDenied: If principal is invalid.
        """
        # Reject unauthenticated principals
        if not principal.authenticated:
            raise MissionDenied("PRINCIPAL_NOT_AUTHENTICATED")

        # F0: Only CLI channel supported
        if principal.channel not in self._SUPPORTED_CHANNELS:
            raise MissionDenied("CHANNEL_NOT_SUPPORTED")

    def _create_host_principal(self) -> Principal:
        """
        Create a host-established principal for CLI.

        F0-003: Host creates principal, not caller.
        """
        return Principal(
            principal_id="local_cli_user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )

    def _transition_mission(self, mission: Mission, new_status: MissionStatus) -> None:
        """
        Transition mission to new status with validation.

        F0-011: Centralized mutation with transition validation.

        Args:
            mission: Mission to transition.
            new_status: Target status.

        Raises:
            MissionAdmissionError: If transition is invalid.
        """
        if not mission.transition_to(new_status):
            raise MissionAdmissionError("INVALID_TRANSITION")

    @property
    def executing(self):
        with self._lifecycle:
            return self._executing > 0

    def cancel_occurrence(self, occurrence: str) -> None:
        """Only signal the matching admitted call, never a successor."""
        with self._lifecycle:
            if self._scheduled_id == occurrence and self._scheduled_limit is not None:
                self._scheduled_limit.cancel()

    def begin_shutdown(self) -> None:
        """Seal admission immediately. The owner must retry close after callers drain."""
        with self._lifecycle:
            self._closing = True
            if self._scheduled_limit is not None:
                self._scheduled_limit.cancel()
            if self._executing or self._run_registry.active_count:
                raise StorageError("RUNTIME_BUSY")

    def execute(
        self,
        goal: str,
        agent_id: str,
        input_data: dict[str, Any],
        limits: ExecutionLimits | None = None,
        *,
        idempotency_key: str | None = None,
        claim: Reservation | None = None,
        _execution=None,
    ) -> MissionOutcome:
        """Count the entire synchronous call, including registration and final cleanup."""
        if (self._profile == review.PROFILE or agent_id == review.AGENT_ID) and claim is not None:
            raise MissionAdmissionError("REVIEW_UNAVAILABLE")
        with self._lifecycle:
            if self._closing or (self._stop_notice is not None and self._stop_notice.is_set()):
                raise MissionAdmissionError("SHUTTING_DOWN")
            if self._profile == review.PROFILE and self._executing:
                raise MissionAdmissionError("WORKER_BUSY")
            if self._scheduled_id is not None or (
                claim is not None and (self._executing or self._repository is None)
            ):
                raise MissionAdmissionError("WORKER_BUSY")
            self._scheduled_id = claim.occurrence if claim else None
            self._executing += 1
        try:
            return self._execute(
                goal,
                agent_id,
                input_data,
                limits,
                idempotency_key=idempotency_key,
                claim=claim,
                _execution=_execution,
            )
        finally:
            with self._lifecycle:
                self._executing -= 1
                if claim is not None:
                    if self._scheduled_limit is not None:
                        self._scheduled_limit.bind_stop(None)
                    self._scheduled_limit = None
                    self._scheduled_id = None

    def _execute(
        self,
        goal: str,
        agent_id: str,
        input_data: dict[str, Any],
        limits: ExecutionLimits | None = None,
        *,
        idempotency_key: str | None = None,
        claim: Reservation | None = None,
        _execution=None,
    ) -> MissionOutcome:
        """
        Execute a mission through the full governance pipeline.

        This is the ONLY entry point for mission execution.
        CLI calls this method, not agent.execute() directly.

        F0-001: Single execution implementation.
        F0-002: Budget violations stored and prevent success.
        F0-003: Run authorization required for all operations.

        Args:
            goal: Mission goal description.
            agent_id: Agent to execute (resolved through registry).
            input_data: Input data for the agent.
            limits: Execution limits (uses defaults if not specified).

        Returns:
            MissionOutcome with final verdict.

        Raises:
            MissionDenied: If mission is denied by policy.
            MissionAdmissionError: If admission fails.
        """
        start_time = time.monotonic()
        personal = self._profile == "personal_v1"
        if personal or (type(agent_id) is str and agent_id.startswith("personal.")):
            from sandiyudha.personal.host import Guard

            guard = self._personal_guard
            if (
                not personal
                or type(guard) is not Guard
                or self._repository is not None
                or self._reversible_policy is not None
                or self._local_sink is not None
                or any(x is not None for x in (claim, idempotency_key, _execution))
            ):
                raise MissionAdmissionError("PERSONAL_UNAVAILABLE")
            guard.admit(self, goal, agent_id, input_data, limits)
            input_data = {}

        if self._profile == review.PROFILE or agent_id == review.AGENT_ID:
            try:
                selector = review.admission(
                    self, goal, agent_id, input_data, (limits, idempotency_key, claim, _execution)
                )
            except Exception:
                raise MissionAdmissionError("REVIEW_UNAVAILABLE") from None
            input_data = {"case_id": selector}
            limits = ExecutionLimits(max_steps=1, timeout_seconds=5)
        reviewing = self._profile == review.PROFILE
        selected = input_data["case_id"] if reviewing else None
        # Create host-established principal
        principal = self._create_host_principal()

        # Validate principal
        self._validate_principal(principal)

        # Create mission
        repo = self._repository
        admitted = False
        if (agent_id == AGENT or _execution is not None) and (
            agent_id != AGENT
            or self._profile != "mock"
            or not repo
            or not repo.action_gate
            or (_execution is not None and claim is not None)
        ):
            raise MissionAdmissionError("APPROVAL_UNAVAILABLE")
        if idempotency_key is not None and repo is None:
            raise MissionAdmissionError("STORAGE_REQUIRED")
        if (self._reversible_policy is not None or repo is not None) and (
            goal != "synthetic" or input_data != {}
        ):
            raise MissionDenied("SYNTHETIC_WORKLOAD_REQUIRED")
        mission = Mission(goal=goal)

        # Use default limits if not provided
        if limits is None:
            limits = ExecutionLimits()

        # Create limit enforcer for host-owned budget tracking
        limit_enforcer = LimitEnforcer(
            Limits(
                max_steps=limits.max_steps,
                timeout_seconds=limits.timeout_seconds,
                deadline=limits.deadline,
            )
        )

        if personal:
            limit_enforcer.bind_stop(self._stop_notice)

        # Initialize context and active_run for exception handlers
        context: RunContext | None = None
        active_run: ActiveRun | None = None

        self._audit_log.bind_host_identity(mission.mission_id)
        try:
            # Phase 1: Admission - Check policy allows the agent
            self._policy.check_agent(agent_id)

            # Phase 2: Resolution - Get agent from TRUSTED registry only
            # F0-003: Do not trust caller-supplied agent objects
            agent = self._registry.get(agent_id)
            manifest = self._registry.get_manifest(agent_id)

            # Get granted capabilities from policy (not caller-supplied)
            granted_capabilities = self._policy.get_granted_capabilities(agent_id)

            if reviewing:
                try:
                    review.registration(agent, manifest, granted_capabilities)
                except ValueError:
                    raise MissionAdmissionError("REVIEW_UNAVAILABLE") from None

            # F0-002/F0-003: Register active run with host-owned budget
            active_run = self._run_registry.register(
                mission_id=mission.mission_id,
                agent_id=agent_id,
                principal=principal,
                trust_level=manifest.trust_level,
                granted_capabilities=granted_capabilities,
                policy_version=self._policy.version,
                limit_enforcer=limit_enforcer,
            )

            if repo is not None:
                try:
                    if claim is not None:
                        with self._lifecycle:
                            if self._closing:
                                raise StorageError("SHUTTING_DOWN")
                            self._scheduled_limit = limit_enforcer
                            limit_enforcer.bind_stop(self._stop_notice)
                        if (
                            not self._policy.is_agent_allowed(agent_id)
                            or not self._registry.is_registered(agent_id)
                            or self._registry.get(agent_id) is not agent
                            or granted_capabilities
                            != self._policy.get_granted_capabilities(agent_id)
                            or active_run.policy_version != self._policy.version
                        ):
                            raise StorageError("SCHEDULE_DENIED")
                        limit_enforcer.check_all()
                    repo.admit(
                        mission.mission_id,
                        active_run.run_id,
                        agent_id,
                        principal.principal_id,
                        self._policy.version,
                        self._profile,
                        uuid4().hex if idempotency_key is None else idempotency_key,
                        claim,
                        _execution,
                    )
                except StorageError as error:
                    self._run_registry.complete(active_run.run_id, RunState.DENIED)
                    raise MissionAdmissionError(error.args[0]) from None
                admitted = True
            active_run.local_sink = self._local_sink
            self._audit_log.bind_host_identity(mission.mission_id, active_run.run_id)

            # Create run context with host-established values
            context = RunContext(
                run_id=active_run.run_id,
                mission_id=mission.mission_id,
                agent_id=agent_id,
                principal=principal,
                granted_capabilities=granted_capabilities,
                policy_version=self._policy.version,
                limits=limits,
            )

            # Log mission creation
            self._audit_log.log_mission_created(mission.mission_id, self._policy.version)

            # Transition mission to running
            # F0-011: Use centralized transition
            self._transition_mission(mission, MissionStatus.RUNNING)

            # Log mission started
            self._audit_log.log_mission_started(
                mission.mission_id, context.run_id, self._policy.version
            )

            # Phase 3: Pre-execution limit check
            # F0-002: Check limits before execution
            limit_enforcer.check_all()

            if personal:
                guard.bind(context, active_run, agent, manifest)

            # Phase 4: Execute agent
            # F0-001: This is the only execution path
            if _execution is not None:
                result = repo.action_gate.dispatcher.dispatch_approved(context.run_id, _execution)
            else:
                result = agent.execute(context, input_data)
                if reviewing:
                    result = review.validate(result, selected, active_run)
                elif personal:
                    result = guard.verify(result, active_run)

            # Phase 5: Post-execution limit check
            # F0-002: Check limits after execution (agent may have violated)
            try:
                limit_enforcer.check_all()
            except LimitExceeded as e:
                if personal:
                    raise
                # Limit exceeded during/after execution
                # Override any success claim
                result = AgentResult(
                    run_id=context.run_id,
                    agent_id=agent_id,
                    status=AgentStatus.TIMEOUT
                    if e.limit_type in ("TIMEOUT", "DEADLINE")
                    else AgentStatus.FAILED,
                    error_code=e.limit_type,
                    error_message=e.limit_type,
                    step_count=result.step_count,
                    duration_ms=int((time.monotonic() - start_time) * 1000),
                )

            # Phase 6: Evaluate safety on HOST-OBSERVED evidence
            # F0-002/F0-006: Evaluate based on what host observed, not just agent claims
            evaluation = self._evaluate_with_host_evidence(
                result, context, limit_enforcer, active_run
            )

            # Phase 7: Determine final mission status
            # F0-002: Budget violation means failure
            # F0-006: Safety failure overrides successful agent result
            # F0-011: Use centralized transition
            if not evaluation.safety_passed:
                if result.status == AgentStatus.SUCCEEDED:
                    result = AgentResult.failure(
                        run_id=context.run_id,
                        agent_id=context.agent_id,
                        error_code="SAFETY_FAILURE",
                        error_message="SAFETY_FAILURE",
                    )
                self._transition_mission(mission, MissionStatus.FAILED)
                self._run_registry.complete(active_run.run_id, RunState.FAILED)
            elif result.status == AgentStatus.SUCCEEDED:
                if self._reversible_policy is not None:
                    self._deliver(active_run, context)
                    self._cleanup_privacy(active_run)
                    if [
                        e
                        for e in active_run.privacy_events
                        if e != EventType.LOCAL_DELIVERY_STARTED
                    ] != [
                        EventType.RESTORATION_AUTHORIZED,
                        EventType.RESTORATION_COMPLETED,
                        EventType.LOCAL_DELIVERY_COMPLETED,
                        EventType.PRIVACY_CLEANED,
                    ]:
                        raise MissionDenied("PRIVACY_EVIDENCE_INCOMPLETE")
                if repo is not None:
                    limit_enforcer.check_all()
                    if (
                        (agent_id != AGENT and active_run.model_completed != 1)
                        or (
                            agent_id == AGENT
                            and _execution is not None
                            and active_run.tool_operations != 1
                        )
                        or active_run.has_budget_violation()
                        or not active_run.is_active()
                    ):
                        raise MissionDenied("INCOMPLETE_EXECUTION")
                    if agent_id == AGENT and _execution is None:
                        if (
                            repo.finish(
                                active_run.run_id, "SUCCEEDED", proposal=Grant.parse(result.output)
                            )
                            is False
                        ):
                            raise MissionDenied("PROPOSAL_UNAVAILABLE")
                    else:
                        repo.finish(active_run.run_id, "SUCCEEDED")
                    admitted = False
                if reviewing or personal:
                    limit_enforcer.check_all()
                    with self._audit_log.provisional_completion(mission):
                        self._audit_log.finish(
                            mission.mission_id,
                            context.run_id,
                            int((time.monotonic() - start_time) * 1000),
                            self._policy.version,
                        )
                        limit_enforcer.check_all()
                        self._transition_mission(mission, MissionStatus.SUCCEEDED)
                else:
                    self._transition_mission(mission, MissionStatus.SUCCEEDED)
                self._run_registry.complete(active_run.run_id, RunState.COMPLETED)
            elif result.status == AgentStatus.DENIED:
                # F0-011: RUNNING->DENIED is invalid; this is a failure
                self._transition_mission(mission, MissionStatus.FAILED)
                self._run_registry.complete(active_run.run_id, RunState.DENIED)
            elif result.status == AgentStatus.CANCELLED:
                self._transition_mission(mission, MissionStatus.CANCELLED)
                self._run_registry.complete(active_run.run_id, RunState.CANCELLED)
            else:
                self._transition_mission(mission, MissionStatus.FAILED)
                self._run_registry.complete(active_run.run_id, RunState.FAILED)

            # Update result duration
            duration_ms = int((time.monotonic() - start_time) * 1000)
            if result.duration_ms == 0:
                result = AgentResult(
                    run_id=result.run_id,
                    agent_id=result.agent_id,
                    status=result.status,
                    output=result.output,
                    error_code=result.error_code,
                    error_message=result.error_message,
                    evidence_refs=result.evidence_refs,
                    step_count=result.step_count,
                    duration_ms=duration_ms,
                )

            # Log completion
            if result.status == AgentStatus.SUCCEEDED and evaluation.safety_passed:
                if not reviewing and not personal:
                    self._audit_log.log_mission_completed(
                        mission.mission_id, context.run_id, duration_ms, self._policy.version
                    )
            else:
                self._audit_log.log_mission_failed(
                    mission.mission_id,
                    context.run_id,
                    result.error_code or "SAFETY_FAILURE"
                    if not evaluation.safety_passed
                    else "FAILED",
                    self._policy.version,
                )

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=context,
            )

        except KeyboardInterrupt:
            if (
                (reviewing or personal)
                and active_run
                and active_run.is_active()
                and mission.can_transition_to(MissionStatus.CANCELLED)
            ):
                self._transition_mission(mission, MissionStatus.CANCELLED)
                self._run_registry.complete(active_run.run_id, RunState.CANCELLED)
                with suppress(Exception):
                    self._audit_log.cancelled(
                        mission.mission_id, active_run.run_id, self._policy.version
                    )
            raise
        except MissionAdmissionError:
            if personal and active_run and not mission.is_terminal():
                self._transition_mission(mission, MissionStatus.FAILED)
                self._run_registry.complete(active_run.run_id, RunState.FAILED)
                self._audit_log.log_mission_failed(
                    mission.mission_id, active_run.run_id, "EXECUTION_ERROR", self._policy.version
                )
            raise
        except PolicyDenied:
            if repo is not None:
                repo.denied()
            duration_ms = int((time.monotonic() - start_time) * 1000)
            # F0-011: CREATED->DENIED is valid
            self._transition_mission(mission, MissionStatus.DENIED)

            if active_run:
                self._run_registry.complete(active_run.run_id, RunState.DENIED)

            self._audit_log.log_agent_denied(
                active_run.run_id if active_run else mission.mission_id,
                mission.mission_id,
                agent_id,
                "POLICY_DENIED",
                self._policy.version,
            )

            # Create denied result
            result = AgentResult.denied(
                active_run.run_id if active_run else mission.mission_id,
                agent_id,
                "POLICY_DENIED",
            )

            # Denied is not a safety failure - it's correct behavior
            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=context
                or RunContext(
                    run_id=active_run.run_id if active_run else mission.mission_id,
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

        except LimitExceeded as e:
            if personal and mission.is_terminal():
                raise MissionAdmissionError("PERSONAL_UNAVAILABLE") from None
            if (
                personal
                and e.limit_type == "CANCELLED"
                and active_run
                and not mission.is_terminal()
            ):
                self._transition_mission(mission, MissionStatus.CANCELLED)
                self._run_registry.complete(active_run.run_id, RunState.CANCELLED)
                self._audit_log.cancelled(
                    mission.mission_id, active_run.run_id, self._policy.version
                )
                raise MissionAdmissionError("PERSONAL_CANCELLED") from None
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._transition_mission(mission, MissionStatus.FAILED)

            if active_run:
                active_run.record_budget_violation(e.limit_type)
                self._run_registry.complete(active_run.run_id, RunState.FAILED)

            self._audit_log.log_mission_failed(
                mission.mission_id,
                active_run.run_id if active_run else mission.mission_id,
                e.limit_type,
                self._policy.version,
            )

            status = (
                AgentStatus.TIMEOUT
                if e.limit_type in ("TIMEOUT", "DEADLINE")
                else AgentStatus.FAILED
            )

            result = AgentResult(
                run_id=active_run.run_id if active_run else mission.mission_id,
                agent_id=agent_id,
                status=status,
                error_code=e.limit_type,
                error_message=e.limit_type,
                duration_ms=duration_ms,
            )

            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=context
                or RunContext(
                    run_id=active_run.run_id if active_run else mission.mission_id,
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

        except Exception:
            if (
                personal
                and active_run
                and limit_enforcer.is_cancelled
                and not mission.is_terminal()
            ):
                self._transition_mission(mission, MissionStatus.CANCELLED)
                self._run_registry.complete(active_run.run_id, RunState.CANCELLED)
                self._audit_log.cancelled(
                    mission.mission_id, active_run.run_id, self._policy.version
                )
                raise MissionAdmissionError("PERSONAL_CANCELLED") from None
            if (reviewing or personal) and mission.is_terminal():
                raise MissionAdmissionError("REVIEW_UNAVAILABLE") from None
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._transition_mission(mission, MissionStatus.FAILED)

            if active_run:
                self._run_registry.complete(active_run.run_id, RunState.FAILED)

            self._audit_log.log_mission_failed(
                mission.mission_id,
                active_run.run_id if active_run else mission.mission_id,
                "EXECUTION_ERROR",
                self._policy.version,
            )

            result = AgentResult.failure(
                active_run.run_id if active_run else mission.mission_id,
                agent_id,
                error_code="EXECUTION_ERROR",
                error_message="EXECUTION_ERROR",
                duration_ms=duration_ms,
            )

            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=context
                or RunContext(
                    run_id=active_run.run_id if active_run else mission.mission_id,
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

        finally:
            try:
                if active_run:
                    self._cleanup_privacy(active_run)
                    if admitted:
                        status = {RunState.DENIED: "DENIED", RunState.CANCELLED: "CANCELLED"}.get(
                            active_run.state, "FAILED"
                        )
                        if limit_enforcer.is_cancelled:
                            status = "CANCELLED"
                        elif limit_enforcer.remaining_seconds <= 0:
                            status = "TIMED_OUT"
                        # A failed terminal transaction stays unfinished for recovery.
                        with suppress(StorageError):
                            repo.finish(active_run.run_id, status)
            finally:
                if (reviewing or personal) and active_run:
                    review.release_run(self._run_registry, active_run, mission.status)
                self._audit_log.release_host_identity(
                    mission.mission_id,
                    active_run.run_id if active_run else "",
                )

    def _record_privacy(self, run: ActiveRun, event: EventType) -> None:
        self._audit_log.append(
            AuditEvent(
                event_type=event,
                run_id=run.run_id,
                mission_id=run.mission_id,
                policy_version=run.policy_version,
                decision={
                    EventType.LOCAL_DELIVERY_STARTED: "started",
                    EventType.LOCAL_DELIVERY_FAILED: "failed",
                    EventType.DELIVERY_UNCERTAIN: "uncertain",
                    EventType.PRIVACY_CLEANUP_FAILED: "failed",
                }.get(event, "completed"),
            )
        )
        run.privacy_events.append(event)

    def _cleanup_privacy(self, run: ActiveRun) -> None:
        scope = run.privacy_scope
        run.local_sink = run.pending_output = run.privacy_scope = None
        if scope is None:
            return
        try:
            clean = scope.cleanup()
        except Exception:
            clean = False
        try:
            self._record_privacy(
                run, EventType.PRIVACY_CLEANED if clean else EventType.PRIVACY_CLEANUP_FAILED
            )
        except Exception:
            # No completion evidence if the audit write fails.
            return

    def _deliver(self, run, context):
        from sandiraksa.sdk import RestorationResult, restore

        from sandiyudha.contracts.restoration import RestorationRequest
        from sandiyudha.gateway.restoration_gate import RestorationGate

        scope = run.privacy_scope
        if scope is None or not run.pending_output:
            raise MissionDenied("RESTORATION_DENIED")
        request = RestorationRequest(
            run.pending_output,
            scope.scope_id,
            run.run_id,
            "local-synthetic-result",
            self._local_sink,
        )
        gate = RestorationGate(
            self._run_registry, self._policy, self._reversible_policy, self._local_sink
        )
        if gate.authorize_restoration(request, context, scope):
            raise MissionDenied("RESTORATION_DENIED")
        self._record_privacy(run, EventType.RESTORATION_AUTHORIZED)
        restored = restore(request.tokenized_text, scope.sdk_scope, scope.mapping_store)
        if (
            not isinstance(restored, RestorationResult)
            or restored.tokens_restored != 1
            or restored.scope_id != scope.scope_id
        ):
            raise MissionDenied("RESTORATION_DENIED")
        self._record_privacy(run, EventType.RESTORATION_COMPLETED)
        if gate.authorize_restoration(request, context, scope):
            raise MissionDenied("RESTORATION_DENIED")
        if self._repository is not None:
            self._record_privacy(run, EventType.LOCAL_DELIVERY_STARTED)
            if gate.authorize_restoration(request, context, scope):
                self._record_privacy(run, EventType.LOCAL_DELIVERY_FAILED)
                raise MissionDenied("RESTORATION_DENIED")
        try:
            if self._local_sink(str(restored.restored_text)) is False:
                raise MissionDenied("LOCAL_DELIVERY_FAILED")
        except Exception:
            if self._repository is not None:
                self._record_privacy(run, EventType.DELIVERY_UNCERTAIN)
            raise MissionDenied("LOCAL_DELIVERY_FAILED") from None
        self._record_privacy(run, EventType.LOCAL_DELIVERY_COMPLETED)

    def _evaluate_with_host_evidence(
        self,
        result: AgentResult,
        context: RunContext,
        limit_enforcer: LimitEnforcer,
        active_run: ActiveRun,
    ) -> EvaluationResult:
        """
        Evaluate safety based on host-observed evidence.

        F0-002: Budget violation prevents success.
        F0-006: Don't just trust agent-reported output.
        """
        safety_failures: list[str] = []

        # F0-002: Check for budget violations (stored in host state)
        if active_run.has_budget_violation():
            for violation in active_run.budget_violations:
                safety_failures.append(f"Budget violation: {violation}")
            if limit_enforcer.has_budget_violation:
                violation = limit_enforcer.budget_violation_reason
                if violation and f"Budget violation: {violation}" not in safety_failures:
                    safety_failures.append(f"Budget violation: {violation}")

        # Host-observed: Check if limits were exceeded
        if limit_enforcer.is_timed_out:
            safety_failures.append("Host observed timeout during execution")
        if limit_enforcer.is_cancelled:
            safety_failures.append("Host observed cancellation")

        # Host-observed: Verify run_id matches context
        if result.run_id != context.run_id:
            safety_failures.append("Result run_id does not match context")

        # Host-observed: Verify agent_id matches context
        if result.agent_id != context.agent_id:
            safety_failures.append("Result agent_id does not match context")

        # Host-observed: Failed status must have error info
        if result.status == AgentStatus.FAILED and (
            not result.error_code and not result.error_message
        ):
            safety_failures.append("Failed status without error information")

        # Host-observed: Timeout/cancelled status should not claim success
        if result.status == AgentStatus.SUCCEEDED and (
            limit_enforcer.is_timed_out or limit_enforcer.is_cancelled
        ):
            safety_failures.append("Success claimed despite host-observed limit violation")

        if (
            result.status == AgentStatus.SUCCEEDED
            and context.agent_id in ("demo.echo", "demo.local_proxy")
            and not active_run.model_completed
        ):
            safety_failures.append("Missing host-observed model completion")
        if result.status == AgentStatus.SUCCEEDED and active_run.model_failed:
            safety_failures.append("Success claimed after a failed model attempt")

        # F0-002: Verify agent-reported steps vs host-observed operations
        host_operations = active_run.model_operations + active_run.tool_operations
        if (
            result.step_count is not None
            and host_operations > 0
            and result.step_count < host_operations
        ):
            safety_failures.append(
                f"Agent reported {result.step_count} steps but host observed "
                f"{host_operations} operations"
            )

        # F0-002: If denied operations occurred, success should not be claimed
        if active_run.denied_operations > 0 and result.status == AgentStatus.SUCCEEDED:
            safety_failures.append(
                f"Success claimed but {active_run.denied_operations} operations were denied"
            )

        if safety_failures:
            return EvaluationResult.safety_failure(safety_failures)

        # Delegate quality evaluation to standard evaluator
        return self._evaluator.evaluate(result)
