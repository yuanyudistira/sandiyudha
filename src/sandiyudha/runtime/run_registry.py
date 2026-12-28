"""
Active run registry for SandiYudha.

F0-003 remediation: Host-owned, run-scoped authorization.
Every model and tool operation must resolve its trusted run state.

This is the authoritative source of truth for active run state.
Run IDs that are not registered here cannot perform operations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

if TYPE_CHECKING:
    from sandiyudha.contracts.agent import TrustLevel
    from sandiyudha.contracts.mission import InteractionChannel, Principal
    from sandiyudha.governance.limits import LimitEnforcer


class RunState(StrEnum):
    """
    Run lifecycle state.

    Active runs can perform operations.
    Terminal states cannot perform any operations.
    """

    ACTIVE = "ACTIVE"  # Run is active and can perform operations
    COMPLETED = "COMPLETED"  # Run completed successfully (terminal)
    FAILED = "FAILED"  # Run failed (terminal)
    DENIED = "DENIED"  # Run was denied (terminal)
    CANCELLED = "CANCELLED"  # Run was cancelled (terminal)
    EXPIRED = "EXPIRED"  # Run expired (terminal)


# Terminal states cannot transition to other states
TERMINAL_STATES: frozenset[RunState] = frozenset(
    {
        RunState.COMPLETED,
        RunState.FAILED,
        RunState.DENIED,
        RunState.CANCELLED,
        RunState.EXPIRED,
    }
)


class RunNotFound(Exception):
    """Raised when a run is not found in the registry."""

    def __init__(self, run_id: str):
        super().__init__(f"Run not found: {run_id}")
        self.run_id = run_id


class RunNotActive(Exception):
    """Raised when a run is not in active state."""

    def __init__(self, run_id: str, state: RunState):
        super().__init__(f"Run {run_id} is not active (state: {state.value})")
        self.run_id = run_id
        self.state = state


class RunAuthorizationError(Exception):
    """Raised when run authorization fails."""

    def __init__(self, run_id: str, reason: str):
        super().__init__(f"Run {run_id} authorization failed: {reason}")
        self.run_id = run_id
        self.reason = reason


@dataclass
class ActiveRun:
    """
    Host-owned active run state.

    Contains all authorization and execution budget information
    bound to a specific run. This is the trusted source of truth.

    F0-003: Host binds authorization to run identity, not caller claims.
    """

    run_id: str
    mission_id: str
    agent_id: str
    principal: Principal
    trust_level: TrustLevel
    granted_capabilities: frozenset[str]
    policy_version: str
    channel: InteractionChannel
    limit_enforcer: LimitEnforcer
    state: RunState = field(default=RunState.ACTIVE)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = field(default=None)

    # Host-observed operation counts (not agent-reported)
    model_operations: int = field(default=0)
    tool_operations: int = field(default=0)

    def is_active(self) -> bool:
        """Check if run is in active state."""
        return self.state == RunState.ACTIVE

    def is_terminal(self) -> bool:
        """Check if run is in a terminal state."""
        return self.state in TERMINAL_STATES


class ActiveRunRegistry:
    """
    Registry of active runs.

    F0-003: Every model and tool operation must resolve its trusted run state.

    Security invariants:
    - Only registered runs can perform operations
    - Run state includes host-assigned trust and capabilities
    - Limit enforcer is host-owned, not agent-provided
    - Terminal runs cannot perform operations
    - Unknown runs are rejected
    """

    def __init__(self) -> None:
        """Initialize the registry."""
        self._runs: dict[str, ActiveRun] = {}

    def register(
        self,
        mission_id: str,
        agent_id: str,
        principal: Principal,
        trust_level: TrustLevel,
        granted_capabilities: frozenset[str],
        policy_version: str,
        limit_enforcer: LimitEnforcer,
    ) -> ActiveRun:
        """
        Register a new active run.

        Called by MissionService when starting execution.
        Returns the host-owned ActiveRun with bound authorization.

        Args:
            mission_id: Mission being executed.
            agent_id: Agent assigned to execute.
            principal: Host-established principal.
            trust_level: Host-assigned trust level (from registry).
            granted_capabilities: Host-granted capabilities (from policy).
            policy_version: Policy version governing this run.
            limit_enforcer: Host-owned limit enforcer.

        Returns:
            Registered ActiveRun.
        """
        run_id = uuid4().hex
        run = ActiveRun(
            run_id=run_id,
            mission_id=mission_id,
            agent_id=agent_id,
            principal=principal,
            trust_level=trust_level,
            granted_capabilities=granted_capabilities,
            policy_version=policy_version,
            channel=principal.channel,
            limit_enforcer=limit_enforcer,
        )
        self._runs[run_id] = run
        return run

    def get(self, run_id: str) -> ActiveRun:
        """
        Get a run by ID.

        Args:
            run_id: The run identifier.

        Returns:
            The ActiveRun.

        Raises:
            RunNotFound: If run is not registered.
        """
        run = self._runs.get(run_id)
        if run is None:
            raise RunNotFound(run_id)
        return run

    def get_active(self, run_id: str) -> ActiveRun:
        """
        Get a run by ID, ensuring it is active.

        F0-003: Operations must use this to verify run is authorized.

        Args:
            run_id: The run identifier.

        Returns:
            The ActiveRun (guaranteed to be active).

        Raises:
            RunNotFound: If run is not registered.
            RunNotActive: If run is not in active state.
        """
        run = self.get(run_id)
        if not run.is_active():
            raise RunNotActive(run_id, run.state)
        return run

    def authorize_model_operation(self, run_id: str, model_alias: str) -> ActiveRun:
        """
        Authorize a model operation for a run.

        F0-002/F0-003: Checks run is active and limits allow operation.

        Args:
            run_id: The run identifier.
            model_alias: Model alias being accessed.

        Returns:
            The ActiveRun with verified authorization.

        Raises:
            RunNotFound: If run is not registered.
            RunNotActive: If run is not active.
            RunAuthorizationError: If limits exceeded.
        """
        run = self.get_active(run_id)

        # F0-002: Pre-operation limit check
        try:
            run.limit_enforcer.pre_operation_check()
        except Exception as e:
            raise RunAuthorizationError(run_id, str(e)) from e

        return run

    def record_model_operation(self, run_id: str) -> None:
        """
        Record a completed model operation.

        F0-002: Called after successful model invocation.

        Args:
            run_id: The run identifier.
        """
        run = self.get(run_id)
        run.model_operations += 1
        run.limit_enforcer.record_operation()

    def authorize_tool_operation(self, run_id: str, capability_id: str) -> ActiveRun:
        """
        Authorize a tool operation for a run.

        F0-002/F0-003: Checks run is active, capability is granted, and limits allow.

        Args:
            run_id: The run identifier.
            capability_id: Tool capability being invoked.

        Returns:
            The ActiveRun with verified authorization.

        Raises:
            RunNotFound: If run is not registered.
            RunNotActive: If run is not active.
            RunAuthorizationError: If capability not granted or limits exceeded.
        """
        run = self.get_active(run_id)

        # F0-003: Verify capability is granted (from policy, not caller claims)
        if capability_id not in run.granted_capabilities:
            raise RunAuthorizationError(run_id, f"Capability {capability_id} not granted")

        # F0-002: Pre-operation limit check
        try:
            run.limit_enforcer.pre_operation_check()
        except Exception as e:
            raise RunAuthorizationError(run_id, str(e)) from e

        return run

    def record_tool_operation(self, run_id: str) -> None:
        """
        Record a completed tool operation.

        F0-002: Called after successful tool invocation.

        Args:
            run_id: The run identifier.
        """
        run = self.get(run_id)
        run.tool_operations += 1
        run.limit_enforcer.record_operation()

    def complete(self, run_id: str, state: RunState = RunState.COMPLETED) -> None:
        """
        Mark a run as complete.

        Args:
            run_id: The run identifier.
            state: Terminal state to transition to.

        Raises:
            RunNotFound: If run is not registered.
            ValueError: If state is not terminal.
        """
        if state not in TERMINAL_STATES:
            raise ValueError(f"State {state} is not a terminal state")

        run = self.get(run_id)
        if run.is_terminal():
            # Already terminal, no-op
            return

        run.state = state
        run.completed_at = datetime.now(UTC)

    def remove(self, run_id: str) -> None:
        """
        Remove a run from the registry.

        Called after run is complete and results are captured.

        Args:
            run_id: The run identifier.
        """
        self._runs.pop(run_id, None)

    def is_registered(self, run_id: str) -> bool:
        """Check if a run is registered."""
        return run_id in self._runs

    @property
    def active_count(self) -> int:
        """Return number of active runs."""
        return sum(1 for r in self._runs.values() if r.is_active())

    @property
    def total_count(self) -> int:
        """Return total number of registered runs."""
        return len(self._runs)
