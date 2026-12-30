"""
Audit event contracts for SandiYudha.

Defines metadata-only audit events. NEVER include raw payloads or secrets.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class EventType(StrEnum):
    """
    Types of audit events.

    Each event type represents a specific action in the system.
    """

    # Mission lifecycle
    MISSION_CREATED = "MISSION_CREATED"
    MISSION_STARTED = "MISSION_STARTED"
    MISSION_COMPLETED = "MISSION_COMPLETED"
    MISSION_FAILED = "MISSION_FAILED"
    MISSION_CANCELLED = "MISSION_CANCELLED"
    MISSION_DENIED = "MISSION_DENIED"

    # Agent execution
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    AGENT_FAILED = "AGENT_FAILED"
    AGENT_DENIED = "AGENT_DENIED"

    # Model gateway
    MODEL_REQUEST = "MODEL_REQUEST"
    MODEL_RESPONSE = "MODEL_RESPONSE"
    MODEL_DENIED = "MODEL_DENIED"
    MODEL_FAILED = "MODEL_FAILED"

    # Tool gateway
    TOOL_REQUESTED = "TOOL_REQUESTED"
    TOOL_COMPLETED = "TOOL_COMPLETED"
    TOOL_DENIED = "TOOL_DENIED"

    # Policy decisions
    POLICY_CHECKED = "POLICY_CHECKED"
    POLICY_DENIED = "POLICY_DENIED"

    # Privacy decisions
    PRIVACY_CHECKED = "PRIVACY_CHECKED"
    PRIVACY_DENIED = "PRIVACY_DENIED"

    RESTORATION_AUTHORIZED = "RESTORATION_AUTHORIZED"
    RESTORATION_COMPLETED = "RESTORATION_COMPLETED"
    LOCAL_DELIVERY_STARTED = "LOCAL_DELIVERY_STARTED"
    DELIVERY_UNCERTAIN = "DELIVERY_UNCERTAIN"
    LOCAL_DELIVERY_FAILED = "LOCAL_DELIVERY_FAILED"
    LOCAL_DELIVERY_COMPLETED = "LOCAL_DELIVERY_COMPLETED"
    PRIVACY_CLEANED = "PRIVACY_CLEANED"
    PRIVACY_CLEANUP_FAILED = "PRIVACY_CLEANUP_FAILED"

    # Limits
    LIMIT_EXCEEDED = "LIMIT_EXCEEDED"
    TIMEOUT_EXCEEDED = "TIMEOUT_EXCEEDED"


class AuditEvent(BaseModel, frozen=True):
    """
    Metadata-only audit event.

    SECURITY INVARIANT: Never include raw payloads, arguments, secrets,
    or sensitive data. Only metadata for audit and debugging.

    Attributes:
        event_id: Unique event identifier.
        timestamp: Event timestamp (UTC).
        event_type: Type of event.
        run_id: Associated run identifier.
        mission_id: Associated mission identifier.
        agent_id: Associated agent identifier (if applicable).
        capability: Capability involved (if applicable).
        decision: Decision made (allow/deny/etc.).
        reason: Safe reason code (no secrets).
        duration_ms: Duration in milliseconds (if applicable).
        policy_version: Policy version at time of event.
        metadata: Additional safe metadata (no secrets).
    """

    event_id: str = Field(default_factory=lambda: uuid4().hex[:16], description="Event ID")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Event timestamp"
    )
    event_type: EventType = Field(..., description="Event type")
    run_id: str = Field(default="", description="Run identifier")
    mission_id: str = Field(default="", description="Mission identifier")
    agent_id: str = Field(default="", description="Agent identifier")
    capability: str = Field(default="", description="Capability involved")
    decision: str = Field(default="", description="Decision made")
    reason: str = Field(default="", description="Safe reason code")
    duration_ms: int | None = Field(default=None, ge=0, description="Duration in ms")
    policy_version: str = Field(default="", description="Policy version")
    metadata: dict[str, str] = Field(default_factory=dict, description="Safe metadata (no secrets)")

    @classmethod
    def mission_created(cls, mission_id: str, policy_version: str) -> AuditEvent:
        """Create a mission created event."""
        return cls(
            event_type=EventType.MISSION_CREATED,
            mission_id=mission_id,
            decision="created",
            policy_version=policy_version,
        )

    @classmethod
    def agent_denied(
        cls, run_id: str, mission_id: str, agent_id: str, reason: str, policy_version: str
    ) -> AuditEvent:
        """Create an agent denied event."""
        return cls(
            event_type=EventType.AGENT_DENIED,
            run_id=run_id,
            mission_id=mission_id,
            agent_id=agent_id,
            decision="deny",
            reason=reason,
            policy_version=policy_version,
        )

    @classmethod
    def tool_denied(
        cls, run_id: str, capability: str, reason: str, policy_version: str
    ) -> AuditEvent:
        """Create a tool denied event."""
        return cls(
            event_type=EventType.TOOL_DENIED,
            run_id=run_id,
            capability=capability,
            decision="deny",
            reason=reason,
            policy_version=policy_version,
        )

    @classmethod
    def model_denied(cls, run_id: str, reason: str, policy_version: str) -> AuditEvent:
        """Create a model denied event."""
        return cls(
            event_type=EventType.MODEL_DENIED,
            run_id=run_id,
            decision="deny",
            reason=reason,
            policy_version=policy_version,
        )
