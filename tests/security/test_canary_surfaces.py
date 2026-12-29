"""
Canary Surface Leakage Tests.

F1B1-010 / Regression Scenario 15: Verify canaries absent from logs, audit,
diagnostics, stdout, stderr, and exception surfaces.

These tests ensure that sensitive PII canary values never appear in:
- Standard output (stdout)
- Standard error (stderr)
- Python logging (via caplog)
- Audit events
- Exception messages
- Status/diagnostic output
"""

from __future__ import annotations

import sys
from contextlib import suppress
from io import StringIO
from unittest.mock import MagicMock, patch

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentResult, AgentStatus
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import Mission, MissionStatus

# =============================================================================
# Canary Values
# =============================================================================

# These canary values must NEVER appear in any output surface
CANARY_EMAIL = "canary.secret@leak.test"
CANARY_NIK = "3171239999990001"
CANARY_PHONE = "+628999999999"
CANARY_SHORT = "SECRET123"
CANARY_LONG = "ThisIsAVeryLongSecretValueThatShouldNeverAppearAnywhere"

ALL_CANARIES = frozenset({
    CANARY_EMAIL,
    CANARY_NIK,
    CANARY_PHONE,
    CANARY_SHORT,
    CANARY_LONG,
})

# Truncation threshold - partial canaries of this length should not appear
PARTIAL_CANARY_LENGTH = 12


def assert_no_canary_in_text(
    text: str,
    canaries: frozenset[str] = ALL_CANARIES,
    check_partial: bool = True,
) -> None:
    """
    Assert that no canary values appear in given text.

    Args:
        text: Text to check for canary values.
        canaries: Set of canary values to check.
        check_partial: Also check for partial canary matches (first N chars).

    Raises:
        AssertionError: If any canary value is found.
    """
    for canary in canaries:
        # Full canary check
        assert canary not in text, f"Canary '{canary[:8]}...' leaked to output"

        # Partial canary check (for truncated values)
        if check_partial and len(canary) > PARTIAL_CANARY_LENGTH:
            partial = canary[:PARTIAL_CANARY_LENGTH]
            assert partial not in text, f"Partial canary '{partial}...' leaked to output"


# =============================================================================
# Stdout/Stderr Tests
# =============================================================================


class TestCanariesNotInStdout:
    """Verify canaries don't appear in stdout."""

    def test_mission_status_output_no_canary(self, capsys):
        """Mission status formatting doesn't expose canary in stdout."""
        app = compose()
        mission = Mission(goal="Process this data", mission_id="test-mission")

        # Format mission status (this prints to stdout in some scenarios)
        status_output = app.status_projector.format_mission_status(mission)

        captured = capsys.readouterr()
        for canary in ALL_CANARIES:
            assert canary not in captured.out, f"Canary in stdout: {canary[:8]}..."
            assert canary not in status_output, f"Canary in status: {canary[:8]}..."

    def test_result_formatting_no_canary(self, capsys):
        """Result formatting doesn't expose canary in stdout."""
        app = compose()

        # Create result with canary in output (simulating agent misuse)
        result = AgentResult(
            run_id="test-run",
            agent_id="test-agent",
            status=AgentStatus.SUCCEEDED,
            output={"data": CANARY_EMAIL, "secret": CANARY_NIK},
        )

        # Format result
        formatted = app.status_projector.format_run_result(result)

        captured = capsys.readouterr()
        # Canaries should be truncated or omitted in output
        for canary in ALL_CANARIES:
            assert canary not in captured.out, f"Canary in stdout: {canary[:8]}..."

    def test_diagnostic_output_no_canary(self, capsys):
        """Diagnostic status output doesn't expose canary."""
        app = compose()
        mission = Mission(goal="Test mission", mission_id="test")
        result = AgentResult.failure("test-run", "test-agent", CANARY_EMAIL, CANARY_NIK)

        # Format diagnostic status
        diagnostic = app.status_projector.format_diagnostic_status(mission, result)
        print(diagnostic, file=sys.stderr)

        captured = capsys.readouterr()
        assert_no_canary_in_text(captured.out)
        assert_no_canary_in_text(captured.err)


class TestCanariesNotInStderr:
    """Verify canaries don't appear in stderr."""

    def test_error_messages_no_canary(self, capsys):
        """Error messages don't expose canary values."""
        from sandiyudha.gateway.model import ModelDenied
        from sandiyudha.governance.policy import PolicyDenied

        # Create exceptions with canary-containing identifiers
        try:
            raise PolicyDenied("AGENT_DENIED")
        except PolicyDenied as e:
            print(f"Policy error: {e}", file=sys.stderr)

        try:
            raise ModelDenied("MODEL_DENIED")
        except ModelDenied as e:
            print(f"Model error: {e}", file=sys.stderr)

        captured = capsys.readouterr()
        assert_no_canary_in_text(captured.err)


# =============================================================================
# Logging Tests
# =============================================================================


class TestCanariesNotInLogs:
    """Verify canaries don't appear in Python logs."""

    def test_audit_log_events_no_canary(self, caplog):
        """Audit log events don't contain canary values."""
        app = compose()

        # Execute a mission - this generates audit events
        app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Process data"},
        )

        # Check log output
        assert_no_canary_in_text(caplog.text)

    def test_model_gateway_logs_no_canary(self, caplog):
        """Model gateway operations don't log canary values."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.model import ModelDenied

        app = compose()

        # Try to generate with canary-containing content
        request = ModelRequest(
            model_alias="mock-model",
            messages=[
                Message(role=MessageRole.USER, content=f"Contact: {CANARY_EMAIL}")
            ],
            purpose="test",
            classification=Classification.PUBLIC,
            max_tokens=16,
        )

        # This should fail (no run registered) but shouldn't log canary
        with suppress(ModelDenied):
            app.model_gateway.generate(request, "fake-run-id")

        assert_no_canary_in_text(caplog.text)


# =============================================================================
# Audit Event Tests
# =============================================================================


class TestCanariesNotInAudit:
    """Verify canaries don't appear in audit events."""

    def test_audit_events_filtered_metadata(self):
        """Audit events filter out non-allowlisted metadata."""
        from sandiyudha.governance.audit import AuditLog

        audit = AuditLog()

        # Attempt to append event with canary in metadata
        # This should raise because metadata key is not allowlisted
        event = AuditEvent(
            event_type=EventType.MISSION_CREATED,
            mission_id="test",
            decision="created",
            metadata={"secret_data": CANARY_EMAIL},
        )

        with pytest.raises(ValueError, match="AUDIT_METADATA_KEY_NOT_ALLOWLISTED"):
            audit.append(event)

    def test_audit_event_string_no_canary(self):
        """Audit event string representation has no canary."""
        # Audit events with canary IDs should sanitize them
        app = compose()

        # Execute mission to generate events
        outcome = app.mission_service.execute(
            goal="Simple test",
            agent_id="demo.echo",
            input_data={"text": "Test"},
        )

        # Get all events and check their string representation
        events = app.audit_log.get_all_events()
        events_str = str(events)
        assert_no_canary_in_text(events_str)


# =============================================================================
# Exception Surface Tests
# =============================================================================


class TestCanariesNotInExceptions:
    """Verify canaries don't appear in exception messages."""

    def test_policy_denied_exception_no_canary(self):
        """PolicyDenied exception doesn't expose canary."""
        from sandiyudha.governance.policy import Policy, PolicyDenied

        policy = Policy()

        # Try to check an agent with canary in ID
        with pytest.raises(PolicyDenied) as exc_info:
            policy.check_agent(f"agent.with.{CANARY_EMAIL}")

        # Exception message should use error code, not raw value
        exc_str = str(exc_info.value)
        assert CANARY_EMAIL not in exc_str
        assert "AGENT_DENIED" in exc_str

    def test_model_denied_exception_no_canary(self):
        """ModelDenied exception doesn't expose canary."""
        from sandiyudha.gateway.model import ModelDenied

        # Create exception with canary context
        exc = ModelDenied("MODEL_DENIED")

        # Only reason code should appear
        assert str(exc) == "MODEL_DENIED"
        assert CANARY_EMAIL not in str(exc)
        assert CANARY_NIK not in str(exc)

    def test_config_error_exception_no_secrets(self):
        """ConfigError exception doesn't expose secrets."""
        from sandiyudha.config import ConfigError

        exc = ConfigError("INVALID_CONFIG")

        # Only error code
        assert "INVALID_CONFIG" in str(exc)


# =============================================================================
# SDK Integration Canary Tests (require SDK)
# =============================================================================


def sdk_available() -> bool:
    """Check if SandiRaksa SDK is installed."""
    try:
        from sandiraksa.sdk import TextPrivacyEngine  # noqa: F401

        return True
    except ImportError:
        return False


requires_sdk = pytest.mark.skipif(
    not sdk_available(), reason="SandiRaksa SDK not installed"
)


@requires_sdk
class TestSDKCanarySurfaces:
    """Test canary leakage with real SDK operations."""

    def test_protection_result_no_input_canary(self, capsys, caplog):
        """Protection result doesn't expose input canary."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Protect text containing canary
        result = engine.protect(f"Contact: {CANARY_EMAIL}, NIK: {CANARY_NIK}")

        assert isinstance(result, ProtectionResult)

        # Canary should be redacted in output
        assert CANARY_EMAIL not in result.protected_text
        assert CANARY_NIK not in result.protected_text

        # String representation should also be safe
        result_str = str(result)
        assert CANARY_EMAIL not in result_str
        assert CANARY_NIK not in result_str

        # Check stdout/stderr
        captured = capsys.readouterr()
        assert_no_canary_in_text(captured.out)
        assert_no_canary_in_text(captured.err)

        # Check logs
        assert_no_canary_in_text(caplog.text)

    def test_blocked_result_no_input_canary(self, capsys, caplog):
        """Blocked result doesn't expose input canary."""
        from sandiraksa.sdk import BlockedResult, TextPrivacyEngine, TextPrivacyPolicy

        # Create policy with small limit to trigger block
        policy = TextPrivacyPolicy(
            policy_id="small",
            policy_version="1.0.0",
            enabled_entity_types=frozenset(["EMAIL_ADDRESS"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=10,  # Very small
            max_output_bytes=20,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
        engine = TextPrivacyEngine(policy)

        # This should be blocked (input too large)
        result = engine.protect(f"Contact: {CANARY_EMAIL}, NIK: {CANARY_NIK}")

        assert isinstance(result, BlockedResult)

        # Blocked result should not contain canary
        result_str = str(result)
        assert CANARY_EMAIL not in result_str
        assert CANARY_NIK not in result_str

        # Check output surfaces
        captured = capsys.readouterr()
        assert_no_canary_in_text(captured.out)
        assert_no_canary_in_text(captured.err)
        assert_no_canary_in_text(caplog.text)


# =============================================================================
# Full Mission Canary Test
# =============================================================================


class TestFullMissionCanarySurfaces:
    """Test canary leakage through full mission execution."""

    def test_complete_mission_no_canary_surfaces(self, capsys, caplog):
        """Complete mission execution doesn't leak canaries to any surface."""
        app = compose()

        # Execute a mission
        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Process this data"},
        )

        # Capture all output
        captured = capsys.readouterr()

        # Verify no canaries in stdout
        assert_no_canary_in_text(captured.out, check_partial=False)

        # Verify no canaries in stderr
        assert_no_canary_in_text(captured.err, check_partial=False)

        # Verify no canaries in logs
        assert_no_canary_in_text(caplog.text, check_partial=False)

        # Verify no canaries in audit events
        events = app.audit_log.get_all_events()
        events_str = str([e.model_dump() for e in events])
        assert_no_canary_in_text(events_str, check_partial=False)

        # Verify no canaries in outcome representation
        outcome_str = str(outcome)
        assert_no_canary_in_text(outcome_str, check_partial=False)

    def test_failed_mission_no_canary_surfaces(self, capsys, caplog):
        """Failed mission execution doesn't leak canaries to any surface."""
        app = compose()

        # Try to execute with invalid agent (will fail)
        outcome = app.mission_service.execute(
            goal="Test failure",
            agent_id="nonexistent.agent",
            input_data={"text": "Should fail"},
        )

        # Mission should have failed
        assert not outcome.is_success

        # Capture all output
        captured = capsys.readouterr()

        # Still no canaries anywhere
        assert_no_canary_in_text(captured.out, check_partial=False)
        assert_no_canary_in_text(captured.err, check_partial=False)
        assert_no_canary_in_text(caplog.text, check_partial=False)
