"""
Agent runner for SandiYudha.

Bounded agent execution with limits enforcement, error handling,
and audit logging.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from sandiyudha.contracts.agent import AgentProtocol, AgentResult, AgentStatus
from sandiyudha.contracts.mission import (
    ExecutionLimits,
    InteractionChannel,
    Mission,
    Principal,
    RunContext,
)
from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits
from sandiyudha.governance.policy import Policy, PolicyDenied

if TYPE_CHECKING:
    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.runtime.registry import AgentRegistry


class RunnerError(Exception):
    """Raised when runner encounters an error."""

    def __init__(self, message: str, error_code: str = "RUNNER_ERROR"):
        super().__init__(message)
        self.error_code = error_code
        self.message = message


class AgentRunner:
    """
    Bounded agent execution runner.

    Enforces limits, handles errors, and coordinates agent execution.
    Never claims success on failure.

    Security invariants:
    - Policy check before execution
    - Limits enforced (steps, timeout, deadline)
    - Errors caught and reported
    - No success on failure
    """

    def __init__(
        self,
        policy: Policy,
        registry: AgentRegistry,
        audit_log: AuditLog | None = None,
    ):
        """
        Initialize the agent runner.

        Args:
            policy: Policy engine for authorization.
            registry: Agent registry.
            audit_log: Audit log for recording events.
        """
        self._policy = policy
        self._registry = registry
        self._audit_log = audit_log

    def create_context(
        self,
        mission: Mission,
        agent_id: str,
        principal: Principal | None = None,
        limits: ExecutionLimits | None = None,
    ) -> RunContext:
        """
        Create a run context for an agent.

        The host creates the context, granting capabilities based on policy.

        Args:
            mission: The mission being executed.
            agent_id: Agent to execute.
            principal: Principal identity (defaults to local CLI user).
            limits: Execution limits (uses defaults if not specified).

        Returns:
            RunContext with granted capabilities.

        Raises:
            PolicyDenied: If agent is not allowed.
        """
        # Check policy allows the agent
        self._policy.check_agent(agent_id)

        # Get granted capabilities from policy
        granted_capabilities = self._policy.get_granted_capabilities(agent_id)

        # Use default principal if not provided
        if principal is None:
            principal = Principal(
                principal_id="local_user",
                principal_type="local_user",
                channel=InteractionChannel.CLI,
                authenticated=True,
            )

        # Use default limits if not provided
        if limits is None:
            limits = ExecutionLimits()

        return RunContext(
            mission_id=mission.mission_id,
            agent_id=agent_id,
            principal=principal,
            granted_capabilities=granted_capabilities,
            policy_version=self._policy.version,
            limits=limits,
        )

    def run(
        self,
        context: RunContext,
        agent: AgentProtocol,
        input_data: dict[str, Any],
    ) -> AgentResult:
        """
        Execute an agent with the given context.

        Args:
            context: Run context with granted capabilities.
            agent: Agent to execute.
            input_data: Input data for the agent.

        Returns:
            AgentResult with execution outcome.
        """
        start_time = time.monotonic()

        # Create limit enforcer
        limits = Limits(
            max_steps=context.limits.max_steps,
            timeout_seconds=context.limits.timeout_seconds,
            deadline=context.limits.deadline,
        )
        enforcer = LimitEnforcer(limits)

        try:
            # Check policy allows the agent
            self._policy.check_agent(context.agent_id)

            # Log start
            if self._audit_log:
                self._audit_log.log_mission_started(
                    context.mission_id, context.run_id, self._policy.version
                )

            # Check limits before execution
            enforcer.check_all()

            # Execute agent
            result = agent.execute(context, input_data)

            # Calculate duration
            duration_ms = int((time.monotonic() - start_time) * 1000)

            # Update result with duration if not set
            if result.duration_ms == 0:
                result = AgentResult(
                    run_id=result.run_id,
                    agent_id=result.agent_id,
                    status=result.status,
                    output=result.output,
                    error_code=result.error_code,
                    error_message=result.error_message,
                    evidence_refs=result.evidence_refs,
                    step_count=result.step_count or enforcer.step_count,
                    duration_ms=duration_ms,
                )

            # Log completion
            if self._audit_log:
                if result.status == AgentStatus.SUCCEEDED:
                    self._audit_log.log_mission_completed(
                        context.mission_id,
                        context.run_id,
                        duration_ms,
                        self._policy.version,
                    )
                else:
                    self._audit_log.log_mission_failed(
                        context.mission_id,
                        context.run_id,
                        result.error_message or result.status.value,
                        self._policy.version,
                    )

            return result

        except PolicyDenied as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)

            if self._audit_log:
                self._audit_log.log_agent_denied(
                    context.run_id,
                    context.mission_id,
                    context.agent_id,
                    e.message,
                    self._policy.version,
                )

            return AgentResult.denied(
                context.run_id,
                context.agent_id,
                e.message,
            )

        except LimitExceeded as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)

            if self._audit_log:
                self._audit_log.log_mission_failed(
                    context.mission_id,
                    context.run_id,
                    f"Limit exceeded: {e.limit_type}",
                    self._policy.version,
                )

            status = (
                AgentStatus.TIMEOUT
                if e.limit_type in ("TIMEOUT", "DEADLINE")
                else AgentStatus.FAILED
            )
            return AgentResult(
                run_id=context.run_id,
                agent_id=context.agent_id,
                status=status,
                error_code=e.limit_type,
                error_message=e.message,
                step_count=enforcer.step_count,
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)

            if self._audit_log:
                self._audit_log.log_mission_failed(
                    context.mission_id,
                    context.run_id,
                    f"Agent error: {type(e).__name__}",
                    self._policy.version,
                )

            return AgentResult.failure(
                context.run_id,
                context.agent_id,
                error_code="AGENT_ERROR",
                error_message=f"Agent execution failed: {type(e).__name__}",
                step_count=enforcer.step_count,
                duration_ms=duration_ms,
            )
