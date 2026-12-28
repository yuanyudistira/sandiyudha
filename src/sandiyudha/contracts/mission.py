"""
Mission and execution context contracts for SandiYudha.

Defines missions, tasks, run contexts, and execution limits.
The host creates run contexts; agents cannot grant themselves permissions.

F0-011 remediation: Mission status uses controlled transitions only.
Direct assignment to status is blocked; use transition_to() method.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


class MissionStatus(StrEnum):
    """
    Mission lifecycle status.

    Valid transitions:
    - CREATED -> RUNNING (mission starts)
    - RUNNING -> SUCCEEDED (all tasks complete)
    - RUNNING -> FAILED (unrecoverable error)
    - RUNNING -> CANCELLED (user cancellation)
    - CREATED -> DENIED (policy denial before start)

    Invalid transitions are rejected.
    """

    CREATED = "CREATED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    DENIED = "DENIED"
    CANCELLED = "CANCELLED"


# Valid status transitions
VALID_TRANSITIONS: dict[MissionStatus, set[MissionStatus]] = {
    MissionStatus.CREATED: {MissionStatus.RUNNING, MissionStatus.DENIED},
    MissionStatus.RUNNING: {MissionStatus.SUCCEEDED, MissionStatus.FAILED, MissionStatus.CANCELLED},
    MissionStatus.SUCCEEDED: set(),
    MissionStatus.FAILED: set(),
    MissionStatus.DENIED: set(),
    MissionStatus.CANCELLED: set(),
}

# Terminal states cannot transition to any other state
TERMINAL_STATUSES: frozenset[MissionStatus] = frozenset(
    {
        MissionStatus.SUCCEEDED,
        MissionStatus.FAILED,
        MissionStatus.DENIED,
        MissionStatus.CANCELLED,
    }
)


class TaskType(StrEnum):
    """
    Task type classification.

    Determines how the task is processed and what capabilities apply.
    """

    AGENT_EXECUTION = "AGENT_EXECUTION"
    TOOL_INVOCATION = "TOOL_INVOCATION"
    MODEL_INFERENCE = "MODEL_INFERENCE"
    COMPOSITE = "COMPOSITE"


class Task(BaseModel, frozen=True):
    """
    A single task within a mission.

    Attributes:
        task_id: Unique task identifier.
        task_type: Type of task.
        description: Human-readable task description.
        agent_id: Agent to execute this task (if applicable).
        input_data: Task input data (no raw secrets).
        status: Current task status.
    """

    task_id: str = Field(default_factory=lambda: uuid4().hex[:12], description="Task ID")
    task_type: TaskType = Field(default=TaskType.AGENT_EXECUTION, description="Task type")
    description: str = Field(default="", description="Task description")
    agent_id: str | None = Field(default=None, description="Agent to execute")
    input_data: dict[str, Any] = Field(default_factory=dict, description="Task input")
    status: MissionStatus = Field(default=MissionStatus.CREATED, description="Task status")


class Mission(BaseModel):
    """
    A mission representing a user's goal.

    Missions contain one or more tasks and track overall progress.
    Status transitions are validated through transition_to() method.

    F0-011: Direct assignment to status is blocked.
    Use transition_to() for controlled state changes.

    Attributes:
        mission_id: Unique mission identifier.
        goal: User's goal description (no secrets).
        tasks: List of tasks in this mission.
        status: Current mission status (use transition_to to change).
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
        metadata: Additional metadata (no secrets).
    """

    mission_id: str = Field(default_factory=lambda: uuid4().hex, description="Mission ID")
    goal: str = Field(..., min_length=1, description="Mission goal")
    tasks: list[Task] = Field(default_factory=list, description="Mission tasks")
    _status: MissionStatus = MissionStatus.CREATED
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Created timestamp"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Updated timestamp"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Mission metadata")

    model_config = {"validate_assignment": True}

    @model_validator(mode="after")
    def _init_status(self) -> Mission:
        """Initialize private status field."""
        if not hasattr(self, "_status") or self._status is None:
            object.__setattr__(self, "_status", MissionStatus.CREATED)
        return self

    @property
    def status(self) -> MissionStatus:
        """
        Get mission status.

        F0-011: Status is read-only via property.
        Use transition_to() to change status.
        """
        return self._status

    def transition_to(self, new_status: MissionStatus) -> bool:
        """
        Attempt to transition to a new status.

        F0-011: This is the ONLY way to change mission status.

        Returns True if transition is valid and applied, False otherwise.
        """
        if new_status in VALID_TRANSITIONS.get(self._status, set()):
            object.__setattr__(self, "_status", new_status)
            object.__setattr__(self, "updated_at", datetime.now(UTC))
            return True
        return False

    def can_transition_to(self, new_status: MissionStatus) -> bool:
        """Check if transition to new_status is valid."""
        return new_status in VALID_TRANSITIONS.get(self._status, set())

    def is_terminal(self) -> bool:
        """Check if mission is in a terminal state."""
        return self._status in TERMINAL_STATUSES


class ExecutionLimits(BaseModel, frozen=True):
    """
    Execution limits for a run.

    Enforced by the runner to bound resource consumption.

    Attributes:
        max_steps: Maximum execution steps allowed.
        timeout_seconds: Maximum execution time in seconds.
        deadline: Absolute deadline timestamp (optional).
    """

    max_steps: int = Field(default=10, ge=1, le=1000, description="Maximum steps")
    timeout_seconds: float = Field(default=30.0, ge=1.0, le=3600.0, description="Timeout seconds")
    deadline: datetime | None = Field(default=None, description="Absolute deadline")


class InteractionChannel(StrEnum):
    """
    Interaction channel for mission submission.

    The channel identifies how the mission was submitted.
    Only CLI is enabled in F0.
    """

    CLI = "CLI"
    # Future channels (not enabled in F0)
    # LOCAL_API = "LOCAL_API"
    # REMOTE_API = "REMOTE_API"
    # MOBILE = "MOBILE"


class Principal(BaseModel, frozen=True):
    """
    Principal identity for a run.

    Established by the trusted host, NOT by user-supplied fields.

    Attributes:
        principal_id: Unique principal identifier.
        principal_type: Type of principal (e.g., "local_user").
        channel: Interaction channel used.
        authenticated: Whether principal is authenticated.
    """

    principal_id: str = Field(..., description="Principal identifier")
    principal_type: str = Field(default="local_user", description="Principal type")
    channel: InteractionChannel = Field(default=InteractionChannel.CLI, description="Channel")
    authenticated: bool = Field(default=True, description="Is authenticated")


class RunContext(BaseModel, frozen=True):
    """
    Execution context for an agent run.

    Created by the host, NOT by the agent. Contains granted capabilities
    (not requested), policy version, and execution limits.

    Attributes:
        run_id: Unique run identifier.
        mission_id: Parent mission identifier.
        agent_id: Agent being executed.
        principal: Principal identity (host-established).
        granted_capabilities: Capabilities granted by host (not requested).
        policy_version: Policy version governing this run.
        limits: Execution limits.
        created_at: Context creation timestamp.
        metadata: Additional context metadata.
    """

    run_id: str = Field(default_factory=lambda: uuid4().hex, description="Run ID")
    mission_id: str = Field(..., description="Mission ID")
    agent_id: str = Field(..., description="Agent ID")
    principal: Principal = Field(..., description="Principal identity")
    granted_capabilities: frozenset[str] = Field(
        default_factory=frozenset, description="Granted capability IDs"
    )
    policy_version: str = Field(..., description="Policy version")
    limits: ExecutionLimits = Field(default_factory=ExecutionLimits, description="Execution limits")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Created timestamp"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Context metadata")

    def has_capability(self, capability_id: str) -> bool:
        """Check if the context has a specific capability granted."""
        return capability_id in self.granted_capabilities
