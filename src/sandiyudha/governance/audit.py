"""
Audit logging for SandiYudha.

Implements append-only metadata logging. NEVER logs payloads or secrets.
Bounded in-memory observations and optional durable host event projection.

F0-005 remediation: Allowlisted metadata keys and reason codes only.
Invalid values are replaced with safe placeholders, never echoed.
"""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING, ClassVar

from sandiyudha.contracts.events import AuditEvent, EventType

if TYPE_CHECKING:
    from datetime import datetime


class AuditLog:
    """
    Append-only audit log for security events.

    SECURITY INVARIANTS:
    - Metadata only - no payloads, arguments, or secrets
    - Append only - no deletion or modification
    - Bounded memory - oldest events evicted when full
    - F0-005: Only allowlisted metadata keys accepted
    - F0-005: Invalid values replaced, never echoed in exceptions

    Durable metadata is written synchronously for registered runs.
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
            "RUN_NOT_FOUND",
            "RUN_NOT_ACTIVE",
            "BUDGET_EXHAUSTED",
            "BUDGET_VIOLATED",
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
            "PRINCIPAL_NOT_AUTHENTICATED",
            "CHANNEL_NOT_SUPPORTED",
            "INVALID_TRANSITION",
            "FAILED",
            "MODEL_NOT_FOUND",
            "MODEL_DISABLED",
            "EXTERNAL_DESTINATION_DENIED",
            "CLASSIFICATION_DENIED",
            "CAPABILITY_DENIED",
            "DESTINATION_DENIED",
            "SYNTHETIC_WORKLOAD_REQUIRED",
            "REQUEST_TOO_LARGE",
            "OUTPUT_LIMIT_EXCEEDED",
            "PROXY_TIMEOUT",
            "PROXY_UNAVAILABLE",
            "PROXY_AUTH_FAILED",
            "PROXY_RESPONSE_ERROR",
            "ADAPTER_ERROR",
        }
    )

    # F0-005: Safe placeholder for non-allowlisted values
    _REDACTED = "[REDACTED]"
    _INVALID = "[INVALID]"

    def __init__(self, max_events: int = 1000):
        """
        Initialize the audit log.

        Args:
            max_events: Maximum events to retain in memory.
        """
        if max_events < 1:
            raise ValueError("max_events must be >= 1")

        self.repository = None
        self._max_events = max_events
        self._events: deque[AuditEvent] = deque(maxlen=max_events)
        self._event_count = 0
        self._mission_ids: set[str] = set()
        self._run_ids: set[str] = set()

    _BUILTIN_AGENTS = frozenset({"demo.echo", "demo.local_proxy"})
    _CAPABILITIES = frozenset({"tool:char_count"})
    _DECISIONS = frozenset(
        {"created", "started", "attempted", "completed", "failed", "denied", "uncertain"}
    )
    _METADATA_VALUES: ClassVar[dict[str, frozenset[str]]] = {
        "model_alias": frozenset({"mock", "local-fast"}),
        "channel": frozenset({"CLI"}),
        "agent_trust_level": frozenset({"BUILTIN"}),
    }

    def bind_host_identity(self, mission_id: str, run_id: str = "") -> None:
        """Record identifiers issued by the composition-owned mission runner."""
        self._mission_ids.add(mission_id)
        if run_id:
            self._run_ids.add(run_id)

    def release_host_identity(self, mission_id: str, run_id: str = "") -> None:
        self._mission_ids.discard(mission_id)
        self._run_ids.discard(run_id)

    def _sanitize_reason(self, reason: str) -> str:
        if not reason or reason in self._ALLOWED_REASON_CODES:
            return reason
        return self._REDACTED

    def append(self, event: AuditEvent) -> None:
        """Project audit events from host identities and closed vocabularies."""
        if event.reason and event.reason not in self._ALLOWED_REASON_CODES | {self._REDACTED}:
            raise ValueError("AUDIT_REASON_NOT_ALLOWLISTED")
        if not event.metadata.keys() <= self._ALLOWED_METADATA_KEYS:
            raise ValueError("AUDIT_METADATA_KEY_NOT_ALLOWLISTED")
        metadata = {
            key: value
            for key, value in event.metadata.items()
            if value in self._METADATA_VALUES.get(key, ())
        }
        if (
            self.repository is not None
            and event.run_id in self._run_ids
            and event.event_type
            in {
                EventType.MODEL_REQUEST,
                EventType.MODEL_RESPONSE,
                EventType.MODEL_DENIED,
                EventType.MODEL_FAILED,
                EventType.TOOL_COMPLETED,
                EventType.TOOL_DENIED,
                EventType.PRIVACY_CHECKED,
                EventType.PRIVACY_DENIED,
                EventType.RESTORATION_AUTHORIZED,
                EventType.RESTORATION_COMPLETED,
                EventType.LOCAL_DELIVERY_STARTED,
                EventType.LOCAL_DELIVERY_COMPLETED,
                EventType.LOCAL_DELIVERY_FAILED,
                EventType.DELIVERY_UNCERTAIN,
                EventType.PRIVACY_CLEANED,
                EventType.PRIVACY_CLEANUP_FAILED,
            }
        ):
            self.repository.record(event.run_id, event.event_type)
        self._events.append(
            AuditEvent(
                event_type=event.event_type,
                run_id=event.run_id if event.run_id in self._run_ids else "",
                mission_id=event.mission_id if event.mission_id in self._mission_ids else "",
                agent_id=event.agent_id if event.agent_id in self._BUILTIN_AGENTS else "",
                capability=event.capability if event.capability in self._CAPABILITIES else "",
                decision=event.decision if event.decision in self._DECISIONS else "",
                reason=event.reason,
                duration_ms=event.duration_ms,
                policy_version=event.policy_version
                if event.policy_version == "F0-2024-001"
                else "",
                metadata=metadata,
            )
        )
        self._event_count += 1

    def get_events(self, run_id: str) -> list[AuditEvent]:
        """
        Get all events for a run.

        Args:
            run_id: The run identifier.

        Returns:
            List of events for the run.
        """
        return [e.model_copy(deep=True) for e in self._events if e.run_id == run_id]

    def get_events_by_type(self, event_type: EventType) -> list[AuditEvent]:
        """
        Get all events of a specific type.

        Args:
            event_type: The event type to filter.

        Returns:
            List of events of the specified type.
        """
        return [e.model_copy(deep=True) for e in self._events if e.event_type == event_type]

    def get_events_since(self, since: datetime) -> list[AuditEvent]:
        """
        Get events since a timestamp.

        Args:
            since: Start timestamp (UTC).

        Returns:
            List of events since the timestamp.
        """
        return [e.model_copy(deep=True) for e in self._events if e.timestamp >= since]

    def get_all_events(self) -> list[AuditEvent]:
        """Get all events in the log."""
        return [event.model_copy(deep=True) for event in self._events]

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
                reason=self._sanitize_reason(reason),
                policy_version=policy_version,
            )
        )

    def log_agent_denied(
        self, run_id: str, mission_id: str, agent_id: str, reason: str, policy_version: str
    ) -> None:
        """Log an agent denied event."""
        self.append(
            AuditEvent(
                event_type=EventType.AGENT_DENIED,
                run_id=run_id,
                mission_id=mission_id,
                agent_id=agent_id,
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=policy_version,
            )
        )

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
        self.append(
            AuditEvent(
                event_type=EventType.TOOL_DENIED,
                run_id=run_id,
                capability=capability,
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=policy_version,
            )
        )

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
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_DENIED,
                run_id=run_id,
                decision="denied",
                reason=self._sanitize_reason(reason),
                policy_version=policy_version,
            )
        )

    def log_privacy_denied(self, run_id: str, policy_version: str) -> None:
        if self.repository is not None:
            self.append(
                AuditEvent(
                    event_type=EventType.PRIVACY_DENIED,
                    run_id=run_id,
                    policy_version=policy_version,
                    decision="denied",
                )
            )

    def log_model_attempt(self, run_id: str, policy_version: str) -> None:
        if self.repository is not None:
            if run_id not in self._run_ids:
                raise ValueError("AUDIT_IDENTITY_UNBOUND")
            self.append(
                AuditEvent(
                    event_type=EventType.PRIVACY_CHECKED,
                    run_id=run_id,
                    decision="completed",
                    policy_version=policy_version,
                )
            )
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_REQUEST,
                run_id=run_id,
                decision="attempted",
                policy_version=policy_version,
            )
        )

    def log_model_failed(self, run_id: str, reason: str, policy_version: str) -> None:
        self.append(
            AuditEvent(
                event_type=EventType.MODEL_FAILED,
                run_id=run_id,
                decision="failed",
                reason=self._sanitize_reason(reason),
                policy_version=policy_version,
            )
        )
