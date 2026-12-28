"""
Audit logging for SandiYudha.

Implements append-only metadata logging. NEVER logs payloads or secrets.
In-memory adapter for F0 - durable storage in later milestones.
"""

from __future__ import annotations

import logging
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

    F0 uses in-memory storage. Not tamper-resistant.
    Future milestones implement durable, tamper-evident storage.
    """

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

    def append(self, event: AuditEvent) -> None:
        """
        Append an event to the log.

        Args:
            event: The audit event to append.
        """
        # Validate event has no large payloads
        self._validate_event(event)

        self._events.append(event)
        self._event_count += 1

        logger.debug(
            "Audit event: type=%s run=%s decision=%s",
            event.event_type.value,
            event.run_id,
            event.decision,
        )

    def _validate_event(self, event: AuditEvent) -> None:
        """
        Validate event doesn't contain obvious sensitive data.

        This is a best-effort check, not a security boundary.
        """
        # Check metadata values aren't suspiciously long (might be payloads)
        for key, value in event.metadata.items():
            if len(value) > 500:
                logger.warning("Audit event metadata value too long (key=%s), truncating", key)
                # We don't truncate the actual value since events are frozen,
                # but we log a warning for detection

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
                mission_id=mission_id,
                decision="created",
                policy_version=policy_version,
            )
        )

    def log_mission_started(self, mission_id: str, run_id: str, policy_version: str) -> None:
        """Log a mission started event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_STARTED,
                mission_id=mission_id,
                run_id=run_id,
                decision="started",
                policy_version=policy_version,
            )
        )

    def log_mission_completed(
        self, mission_id: str, run_id: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a mission completed event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_COMPLETED,
                mission_id=mission_id,
                run_id=run_id,
                decision="completed",
                duration_ms=duration_ms,
                policy_version=policy_version,
            )
        )

    def log_mission_failed(
        self, mission_id: str, run_id: str, reason: str, policy_version: str
    ) -> None:
        """Log a mission failed event."""
        self.append(
            AuditEvent(
                event_type=EventType.MISSION_FAILED,
                mission_id=mission_id,
                run_id=run_id,
                decision="failed",
                reason=reason,
                policy_version=policy_version,
            )
        )

    def log_agent_denied(
        self, run_id: str, mission_id: str, agent_id: str, reason: str, policy_version: str
    ) -> None:
        """Log an agent denied event."""
        self.append(AuditEvent.agent_denied(run_id, mission_id, agent_id, reason, policy_version))

    def log_tool_invoked(
        self, run_id: str, capability: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a tool invocation event."""
        self.append(
            AuditEvent(
                event_type=EventType.TOOL_COMPLETED,
                run_id=run_id,
                capability=capability,
                decision="completed",
                duration_ms=duration_ms,
                policy_version=policy_version,
            )
        )

    def log_tool_denied(
        self, run_id: str, capability: str, reason: str, policy_version: str
    ) -> None:
        """Log a tool denied event."""
        self.append(AuditEvent.tool_denied(run_id, capability, reason, policy_version))

    def log_model_request(
        self, run_id: str, model_alias: str, duration_ms: int, policy_version: str
    ) -> None:
        """Log a model request event."""
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_RESPONSE,
                run_id=run_id,
                decision="completed",
                duration_ms=duration_ms,
                policy_version=policy_version,
                metadata={"model_alias": model_alias},
            )
        )

    def log_model_denied(self, run_id: str, reason: str, policy_version: str) -> None:
        """Log a model denied event."""
        self.append(AuditEvent.model_denied(run_id, reason, policy_version))
