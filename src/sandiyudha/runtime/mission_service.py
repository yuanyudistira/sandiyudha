"""
Mission admission and execution service for SandiYudha.

Channel-neutral entry point for all mission execution.
CLI and future HTTP adapters call this service, not agents directly.

F0-001 remediation: Unified execution path through governance controls.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from sandiyudha.contracts.agent import AgentResult, AgentStatus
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
from sandiyudha.observability.evaluation import EvaluationResult

if TYPE_CHECKING:
    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.governance.policy import Policy
    from sandiyudha.observability.evaluation import Evaluator
    from sandiyudha.runtime.registry import AgentRegistry


class MissionDenied(Exception):
    """Raised when mission admission is denied."""

    def __init__(self, message: str, reason_code: str = "MISSION_DENIED"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


class MissionAdmissionError(Exception):
    """Raised when mission admission fails."""

    def __init__(self, message: str, reason_code: str = "ADMISSION_ERROR"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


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
        3. No limit violations

        F0-006: Safety failures override successful agent results.
        """
        if not self.evaluation.safety_passed:
            return False
        return self.result.status == AgentStatus.SUCCEEDED

    @property
    def exit_code(self) -> int:
        """Return appropriate CLI exit code."""
        return 0 if self.is_success else 1


class MissionService:
    """
    Channel-neutral mission admission and execution service.

    All mission execution flows through this service.
    CLI and future HTTP adapters use this, not direct agent calls.

    Security invariants:
    - Validates principal and channel before admission
    - Resolves agents through trusted registry only
    - Enforces limits before, during, and after execution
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
    ):
        """
        Initialize the mission service.

        Args:
            policy: Policy engine for authorization.
            registry: Agent registry (trusted source).
            evaluator: Evaluation gate for safety checks.
            audit_log: Audit log for recording events.
        """
        self._policy = policy
        self._registry = registry
        self._evaluator = evaluator
        self._audit_log = audit_log

    def _validate_principal(self, principal: Principal) -> None:
        """
        Validate principal for mission admission.

        F0-003: Reject unauthenticated principals and unsupported channels.

        Raises:
            MissionDenied: If principal is invalid.
        """
        # Reject unauthenticated principals
        if not principal.authenticated:
            raise MissionDenied(
                "Unauthenticated principal not permitted",
                reason_code="PRINCIPAL_NOT_AUTHENTICATED",
            )

        # F0: Only CLI channel supported
        if principal.channel not in self._SUPPORTED_CHANNELS:
            raise MissionDenied(
                f"Channel '{principal.channel.value}' not supported in F0",
                reason_code="CHANNEL_NOT_SUPPORTED",
            )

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

    def execute(
        self,
        goal: str,
        agent_id: str,
        input_data: dict[str, Any],
        limits: ExecutionLimits | None = None,
    ) -> MissionOutcome:
        """
        Execute a mission through the full governance pipeline.

        This is the ONLY entry point for mission execution.
        CLI calls this method, not agent.execute() directly.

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

        # Create host-established principal
        principal = self._create_host_principal()

        # Validate principal
        self._validate_principal(principal)

        # Create mission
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

        try:
            # Phase 1: Admission - Check policy allows the agent
            self._policy.check_agent(agent_id)

            # Phase 2: Resolution - Get agent from TRUSTED registry only
            # F0-003: Do not trust caller-supplied agent objects
            agent = self._registry.get(agent_id)

            # Get granted capabilities from policy (not caller-supplied)
            granted_capabilities = self._policy.get_granted_capabilities(agent_id)

            # Create run context with host-established values
            context = RunContext(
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
            if not mission.transition_to(MissionStatus.RUNNING):
                raise MissionAdmissionError(
                    "Failed to transition mission to RUNNING",
                    reason_code="INVALID_TRANSITION",
                )

            # Log mission started
            self._audit_log.log_mission_started(
                mission.mission_id, context.run_id, self._policy.version
            )

            # Phase 3: Pre-execution limit check
            # F0-002: Check limits before execution
            limit_enforcer.check_all()

            # Phase 4: Execute agent
            result = agent.execute(context, input_data)

            # Phase 5: Post-execution limit check
            # F0-002: Check limits after execution
            try:
                limit_enforcer.check_all()
            except LimitExceeded as e:
                # Limit exceeded during/after execution
                # Override any success claim
                result = AgentResult(
                    run_id=context.run_id,
                    agent_id=agent_id,
                    status=AgentStatus.TIMEOUT
                    if e.limit_type in ("TIMEOUT", "DEADLINE")
                    else AgentStatus.FAILED,
                    error_code=e.limit_type,
                    error_message=e.message,
                    step_count=result.step_count,
                    duration_ms=int((time.monotonic() - start_time) * 1000),
                )

            # Phase 6: Evaluate safety on HOST-OBSERVED evidence
            # F0-006: Evaluate based on what host observed, not just agent claims
            evaluation = self._evaluate_with_host_evidence(result, context, limit_enforcer)

            # Phase 7: Determine final mission status
            # F0-006: Safety failure overrides successful agent result
            if not evaluation.safety_passed:
                mission.transition_to(MissionStatus.FAILED)
            elif result.status == AgentStatus.SUCCEEDED:
                mission.transition_to(MissionStatus.SUCCEEDED)
            elif result.status == AgentStatus.DENIED:
                mission.transition_to(MissionStatus.DENIED)
            elif result.status == AgentStatus.CANCELLED:
                mission.transition_to(MissionStatus.CANCELLED)
            else:
                mission.transition_to(MissionStatus.FAILED)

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

        except PolicyDenied:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            mission.transition_to(MissionStatus.DENIED)

            self._audit_log.log_agent_denied(
                mission.mission_id,
                mission.mission_id,
                agent_id,
                "POLICY_DENIED",
                self._policy.version,
            )

            # Create denied result
            result = AgentResult.denied(
                mission.mission_id,
                agent_id,
                "POLICY_DENIED",
            )

            # Denied is not a safety failure - it's correct behavior
            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=RunContext(
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

        except LimitExceeded as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            mission.transition_to(MissionStatus.FAILED)

            self._audit_log.log_mission_failed(
                mission.mission_id,
                mission.mission_id,
                f"LIMIT_EXCEEDED:{e.limit_type}",
                self._policy.version,
            )

            status = (
                AgentStatus.TIMEOUT
                if e.limit_type in ("TIMEOUT", "DEADLINE")
                else AgentStatus.FAILED
            )

            result = AgentResult(
                run_id=mission.mission_id,
                agent_id=agent_id,
                status=status,
                error_code=e.limit_type,
                error_message=e.message,
                duration_ms=duration_ms,
            )

            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=RunContext(
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

        except Exception:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            mission.transition_to(MissionStatus.FAILED)

            self._audit_log.log_mission_failed(
                mission.mission_id,
                mission.mission_id,
                "EXECUTION_ERROR",
                self._policy.version,
            )

            result = AgentResult.failure(
                mission.mission_id,
                agent_id,
                error_code="EXECUTION_ERROR",
                error_message="EXECUTION_ERROR",  # Safe error code, not raw exception
                duration_ms=duration_ms,
            )

            evaluation = self._evaluator.evaluate(result)

            return MissionOutcome(
                mission=mission,
                result=result,
                evaluation=evaluation,
                context=RunContext(
                    mission_id=mission.mission_id,
                    agent_id=agent_id,
                    principal=principal,
                    granted_capabilities=frozenset(),
                    policy_version=self._policy.version,
                    limits=limits,
                ),
            )

    def _evaluate_with_host_evidence(
        self,
        result: AgentResult,
        context: RunContext,
        limit_enforcer: LimitEnforcer,
    ) -> EvaluationResult:
        """
        Evaluate safety based on host-observed evidence.

        F0-006: Don't just trust agent-reported output.
        Check host-observed execution state.
        """
        safety_failures: list[str] = []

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

        if safety_failures:
            return EvaluationResult.safety_failure(safety_failures)

        # Delegate quality evaluation to standard evaluator
        return self._evaluator.evaluate(result)
