"""
Agent contracts for SandiYudha.

Defines agent manifest, capabilities, trust levels, execution protocol,
and result structures.
"""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext


class TrustLevel(StrEnum):
    """
    Agent trust designation.

    Trust level is assigned by the host, not declared by the agent.
    - BUILTIN: Trusted built-in agents shipped with SandiYudha.
    - TRUSTED: Externally verified trusted agents (future).
    - UNTRUSTED: Unknown or unverified agents (blocked in F0).
    """

    BUILTIN = "BUILTIN"
    TRUSTED = "TRUSTED"
    UNTRUSTED = "UNTRUSTED"


class Capability(BaseModel, frozen=True):
    """
    A capability that an agent may request or be granted.

    Capabilities represent actions the agent can perform (e.g., tools, resources).
    Requested capabilities are not granted capabilities — the host decides.

    Attributes:
        id: Unique capability identifier (e.g., "tool:char_count").
        name: Human-readable capability name.
        description: Description of what the capability allows.
        risk_level: Risk classification (informational only).
    """

    id: str = Field(..., min_length=1, description="Unique capability identifier")
    name: str = Field(..., min_length=1, description="Human-readable name")
    description: str = Field(default="", description="Capability description")
    risk_level: str = Field(default="LOW", description="Risk level: LOW, MEDIUM, HIGH")


class AgentManifest(BaseModel, frozen=True):
    """
    Agent manifest declaring identity and requested capabilities.

    The manifest is provided by the agent but trust_level is assigned by the host.
    Requested permissions are NOT granted permissions.

    Attributes:
        id: Unique agent identifier (e.g., "demo.echo").
        version: Agent version string.
        name: Human-readable agent name.
        description: Agent description.
        capabilities: List of capabilities the agent declares it can use.
        trust_level: Trust designation (assigned by host, not agent).
        requested_permissions: Permissions the agent requests (not granted).
    """

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9._-]*$", description="Agent ID")
    version: str = Field(..., min_length=1, description="Agent version")
    name: str = Field(..., min_length=1, description="Human-readable name")
    description: str = Field(default="", description="Agent description")
    capabilities: list[Capability] = Field(
        default_factory=list, description="Declared capabilities"
    )
    trust_level: TrustLevel = Field(
        default=TrustLevel.UNTRUSTED, description="Trust level (host-assigned)"
    )
    requested_permissions: list[str] = Field(
        default_factory=list, description="Requested permissions (not granted)"
    )


class AgentStatus(StrEnum):
    """
    Agent execution status.

    Tracks the lifecycle of an agent execution within a run.
    """

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    DENIED = "DENIED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"


class AgentResult(BaseModel, frozen=True):
    """
    Result of agent execution.

    Contains the outcome of an agent run, including structured output
    and any error information. Never contains raw sensitive data.

    Attributes:
        run_id: The run identifier this result belongs to.
        agent_id: The agent that produced this result.
        status: Execution status.
        output: Structured output data (agent-specific, no secrets).
        error_code: Machine-readable error code if failed.
        error_message: Human-readable error message (no secrets).
        evidence_refs: References to evidence artifacts (paths, IDs).
        step_count: Number of steps executed.
        duration_ms: Execution duration in milliseconds.
    """

    run_id: str = Field(..., description="Run identifier")
    agent_id: str = Field(..., description="Agent identifier")
    status: AgentStatus = Field(..., description="Execution status")
    output: dict[str, Any] = Field(default_factory=dict, description="Structured output")
    error_code: str | None = Field(default=None, description="Error code if failed")
    error_message: str | None = Field(default=None, description="Error message (no secrets)")
    evidence_refs: list[str] = Field(default_factory=list, description="Evidence references")
    step_count: int = Field(default=0, ge=0, description="Steps executed")
    duration_ms: int = Field(default=0, ge=0, description="Duration in milliseconds")

    @classmethod
    def success(
        cls,
        run_id: str,
        agent_id: str,
        output: dict[str, Any],
        step_count: int = 0,
        duration_ms: int = 0,
    ) -> AgentResult:
        """Create a successful result."""
        return cls(
            run_id=run_id,
            agent_id=agent_id,
            status=AgentStatus.SUCCEEDED,
            output=output,
            step_count=step_count,
            duration_ms=duration_ms,
        )

    @classmethod
    def failure(
        cls,
        run_id: str,
        agent_id: str,
        error_code: str,
        error_message: str,
        step_count: int = 0,
        duration_ms: int = 0,
    ) -> AgentResult:
        """Create a failed result."""
        return cls(
            run_id=run_id,
            agent_id=agent_id,
            status=AgentStatus.FAILED,
            error_code=error_code,
            error_message=error_message,
            step_count=step_count,
            duration_ms=duration_ms,
        )

    @classmethod
    def denied(cls, run_id: str, agent_id: str, reason: str) -> AgentResult:
        """Create a denied result."""
        return cls(
            run_id=run_id,
            agent_id=agent_id,
            status=AgentStatus.DENIED,
            error_code="DENIED",
            error_message=reason,
        )


class AgentProtocol(Protocol):
    """
    Protocol that all agents must implement.

    Agents receive a run context with granted capabilities and must
    return a structured result. Agents cannot grant themselves permissions.
    """

    @property
    def manifest(self) -> AgentManifest:
        """Return the agent's manifest."""
        ...

    def execute(self, context: RunContext, input_data: dict[str, Any]) -> AgentResult:
        """
        Execute the agent with the given context and input.

        Args:
            context: Run context with granted capabilities and limits.
            input_data: Input data for the agent (validated, no raw secrets).

        Returns:
            AgentResult with execution outcome.
        """
        ...
