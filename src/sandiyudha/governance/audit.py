"""
Audit logging for SandiYudha.

Implements append-only metadata logging. NEVER logs payloads or secrets.
In-memory adapter for F0 - durable storage in later milestones.

F0-005 remediation: Allowlisted metadata fields only.
"""

from __future__ import annotations

import logging
import re
from collections import deque
from typing import TYPE_CHECKING

from sandiyudha.contracts.events import AuditEvent, EventType

if TYPE_CHECKING:
    from datetime import datetime

logger = logging.getLogger(__name__)


class AuditLog:
    """
    Append-only audit log for security events.

    SECURITY INVARIANTS:
    - Metadata only - no payloads, arguments, or secrets
    - Append only - no deletion or modification
    - Bounded memory - oldest events evicted when full
    - F0-005: Only allowlisted metadata keys accepted

    F0 uses in-memory storage. Not tamper-resistant.
    Future milestones implement durable, tamper-evident storage.
    """

    # F0-005: Allowlisted metadata keys
    _ALLOWED_METADATA_KEYS: frozenset[str] = frozenset(
        {
            "model_alias",
            "step_count",
            "policy_version",
            "channel",
            "agent_trust_level",
        }
    )

    # F0-005: Allowlisted reason codes (safe to include in audit)
    _ALLOWED_REASON_CODES: frozenset[str] = frozenset(
        {
            "created",
            "started",
            "completed",
            "failed",
            "denied",
            "POLICY_DENIED",
            "POLICY_NOT_GRANTED",
            "CAPABILITY_NOT_GRANTED",
            "TOOL_NOT_FOUND",
            "TOOL_ERROR",
            "PRIVACY_DENIED",
            "UNKNOWN_CLASSIFICATION",
            "SECRET_DENIED",
            "RESTRICTED_DENIED",
            "EXTERNAL_DENIED",
            "UNKNOWN_DESTINATION",
            "CLASSIFICATION_NOT_ALLOWED",
            "MODEL_NOT_AVAILABLE",
            "POLICY_VERSION_MISMATCH",
            "RUN_ID_MISMATCH",
            "RUN_AUTHORIZATION_FAILED",
            "RUN_REGISTRY_NOT_CONFIGURED",
            "CONFIGURATION_ERROR",
            "TIMEOUT",
            "MAX_STEPS",
            "DEADLINE",
            "CANCELLED",
            "LIMIT_EXCEEDED",
            "EXECUTION_ERROR",
            "SAFETY_FAILURE",
            "AGENT_ERROR",
            "INVALID_INPUT",
            "[REDACTED]",  # Safe placeholder for non-allowlisted reasons
        }
    )

    # F0-005: Pattern for valid identifiers (alphanumeric + hyphens + underscores)
    _VALID_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_\-.:]+$")

    def __init__(self, max_events: int = 1000):
        """
        Initialize the audit log.

        Args:
            max_events: Maximum events to retain in memory.
        """
        if max_events < 1:
            raise ValueError("max_events must be >= 1")

        self._max_events = max_events
        self._events: deque[AuditEvent] = deque(maxlen=max_events)
        self._event_count = 0

    def _sanitize_identifier(self, value: str, field_name: str, max_length: int = 64) -> str:
        """
        Sanitize an identifier value.

        F0-005: Only allow safe identifier characters.

        Args:
            value: The value to sanitize.
            field_name: Name of the field (for logging).
            max_length: Maximum allowed length.

        Returns:
            Sanitized value or "[INVALID]" if not safe.
        """
        if not value:
            return ""

        # Truncate to max length
        if len(value) > max_length:
            value = value[:max_length]

        # Check if it matches allowed pattern
        if not self._VALID_ID_PATTERN.match(value):
            logger.warning("Audit: Invalid characters in %s, replacing", field_name)
            return "[INVALID]"

        return value

    def _sanitize_reason(self, reason: str) -> str:
        """
        Sanitize a reason string.

        F0-005: Only allow known reason codes.

        Args:
            reason: The reason to sanitize.

        Returns:
            Sanitized reason or "[REDACTED]" if not allowlisted.
        """
        if not reason:
            return ""

        # Check if it's an allowlisted code
        if reason in self._ALLOWED_REASON_CODES:
            return reason

        # Allow LIMIT_EXCEEDED prefix with valid suffix
        if reason.startswith("LIMIT_EXCEEDED:"):
            suffix = reason[len("LIMIT_EXCEEDED:") :]
            if suffix in ("TIMEOUT", "MAX_STEPS", "DEADLINE", "CANCELLED"):
                return reason

        # Not allowlisted - return safe placeholder
        logger.warning("Audit: Non-allowlisted reason code, redacting")
        return "[REDACTED]"

    def _sanitize_metadata(self, metadata: dict[str, str]) -> dict[str, str]:
        """
        Sanitize metadata dictionary.

        F0-005: Only allow allowlisted keys with safe values.

        Args:
            metadata: The metadata to sanitize.

        Returns:
            Sanitized metadata with only allowlisted keys.
        """
        if not metadata:
            return {}

        sanitized: dict[str, str] = {}
        for key, value in metadata.items():
            # Only include allowlisted keys
            if key not in self._ALLOWED_METADATA_KEYS:
                logger.warning("Audit: Non-allowlisted metadata key '%s', skipping", key)
                continue

            # Sanitize value
            sanitized[key] = self._sanitize_identifier(value, f"metadata.{key}", max_length=100)

        return sanitized

    def append(self, event: AuditEvent) -> None:
        """
        Append an event to the log.

        F0-005: Rejects events with non-allowlisted content.

        Args:
            event: The audit event to append.

        Raises:
            ValueError: If event contains non-allowlisted content.
        """
        # F0-005: Validate and reject invalid events
        self._validate_event(event)

        self._events.append(event)
        self._event_count += 1

        # Safe logging - only event type and run_id prefix
        run_prefix = event.run_id[:8] if event.run_id else "none"
        logger.debug(
            "Audit event: type=%s run=%s...",
            event.event_type.value,
            run_prefix,
        )

    def _validate_event(self, event: AuditEvent) -> None:
        """
        Validate event doesn't contain sensitive data.

        F0-005: Reject events with non-allowlisted content.

        Raises:
            ValueError: If event contains non-allowlisted content.
        """
        # Check reason is allowlisted
        if event.reason and event.reason not in self._ALLOWED_REASON_CODES:
            raise ValueError(f"Audit event contains non-allowlisted reason: {event.reason}")

        # Check metadata keys are allowlisted
        for key in event.metadata:
            if key not in self._ALLOWED_METADATA_KEYS:
                raise ValueError(f"Audit event contains non-allowlisted metadata key: {key}")

    def get_events(self, run_id: str) -> list[AuditEvent]:
        """
        Get all events for a run.

        Args:
            run_id: The run identifier.

        Returns:
            List of events for the run.
        """
        return [e for e in self._events if e.run_id == run_id]

    def get_events_by_type(self, event_type: EventType) -> list[AuditEvent]:
        """
        Get all events of a specific type.

        Args:
            event_type: The event type to filter.

        Returns:
            List of events of the specified type.
        """
        return [e for e in self._events if e.event_type == event_type]

    def get_events_since(self, since: datetime) -> list[AuditEvent]:
        """
        Get events since a timestamp.

        Args:
            since: Start timestamp (UTC).

        Returns:
            List of events since the timestamp.
        """
        return [e for e in self._events if e.timestamp >= since]

    def get_all_events(self) -> list[AuditEvent]:
        """Get all events in the log."""
        return list(self._events)

    @property
    def event_count(self) -> int:
        """Return total events appended (may exceed retained)."""
        return self._event_count

    @property
    def retained_count(self) -> int:
        """Return number of events currently retained."""
        return len(self._events)

    def log_mission_created(self, mission_id: str, policy_version: str) -> None:
        """Log a mission created event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_CREATED,
                mission_id=self._sanitize_identifier(mission_id, "mission_id"),
                decision="created",
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_mission_started(self, mission_id: str, run_id: str, policy_version: str) -> None:
        """Log a mission started event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_STARTED,
                mission_id=self._sanitize_identifier(mission_id, "mission_id"),
                run_id=self._sanitize_identifier(run_id, "run_id"),
                decision="started",
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_mission_completed(
        self, mission_id: str, run_id: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a mission completed event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_COMPLETED,
                mission_id=self._sanitize_identifier(mission_id, "mission_id"),
                run_id=self._sanitize_identifier(run_id, "run_id"),
                decision="completed",
                duration_ms=duration_ms,
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_mission_failed(
        self, mission_id: str, run_id: str, reason: str, policy_version: str
    ) -> None:
        """Log a mission failed event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_FAILED,
                mission_id=self._sanitize_identifier(mission_id, "mission_id"),
                run_id=self._sanitize_identifier(run_id, "run_id"),
                decision="failed",
                reason=self._sanitize_reason(reason),
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_agent_denied(
        self, run_id: str, mission_id: str, agent_id: str, reason: str, policy_version: str
    ) -> None:
        """Log an agent denied event."""
        self.append(
            AuditEvent(
                event_type=EventType.AGENT_DENIED,
                run_id=self._sanitize_identifier(run_id, "run_id"),
                mission_id=self._sanitize_identifier(mission_id, "mission_id"),
                agent_id=self._sanitize_identifier(agent_id, "agent_id"),
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_tool_invoked(
        self, run_id: str, capability: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a tool invocation event."""
        self.append(
            AuditEvent(
                event_type=EventType.TOOL_COMPLETED,
                run_id=self._sanitize_identifier(run_id, "run_id"),
                capability=self._sanitize_identifier(capability, "capability"),
                decision="completed",
                duration_ms=duration_ms,
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_tool_denied(
        self, run_id: str, capability: str, reason: str, policy_version: str
    ) -> None:
        """Log a tool denied event."""
        self.append(
            AuditEvent(
                event_type=EventType.TOOL_DENIED,
                run_id=self._sanitize_identifier(run_id, "run_id"),
                capability=self._sanitize_identifier(capability, "capability"),
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )

    def log_model_request(
        self, run_id: str, model_alias: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a model request event."""
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_RESPONSE,
                run_id=self._sanitize_identifier(run_id, "run_id"),
                decision="completed",
                duration_ms=duration_ms,
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
                metadata={"model_alias": self._sanitize_identifier(model_alias, "model_alias")},
            )
        )

    def log_model_denied(self, run_id: str, reason: str, policy_version: str) -> None:
        """Log a model denied event."""
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_DENIED,
                run_id=self._sanitize_identifier(run_id, "run_id"),
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=self._sanitize_identifier(policy_version, "policy_version"),
            )
        )
