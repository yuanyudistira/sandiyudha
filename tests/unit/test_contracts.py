"""
Unit tests for contract models.

Tests Pydantic contracts, enums, and Protocol definitions.
"""

import pytest
from pydantic import ValidationError

from sandiyudha.contracts.agent import (
    AgentManifest,
    TrustLevel,
)
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import (
    VALID_TRANSITIONS,
    Mission,
    MissionStatus,
    Principal,
    RunContext,
)
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification, PrivacyDecision
from sandiyudha.contracts.tool import ToolResult, ToolStatus


class TestClassification:
    """Tests for Classification enum."""

    def test_classification_values(self):
        """Classification enum has exactly the specified values."""
        expected = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED", "SECRET", "UNKNOWN"}
        actual = {c.value for c in Classification}
        assert actual == expected

    def test_classification_from_string(self):
        """Classification can be created from string values."""
        assert Classification("PUBLIC") == Classification.PUBLIC
        assert Classification("SECRET") == Classification.SECRET

    def test_classification_invalid_value(self):
        """Invalid classification value raises ValueError."""
        with pytest.raises(ValueError):
            Classification("INVALID")


class TestPrivacyDecision:
    """Tests for PrivacyDecision model."""

    def test_privacy_decision_frozen(self):
        """PrivacyDecision is immutable."""
        decision = PrivacyDecision.allow_mock_only("test-v1")
        with pytest.raises(ValidationError):
            decision.deny = True

    def test_privacy_decision_allow_mock_only(self):
        """allow_mock_only factory creates correct decision."""
        decision = PrivacyDecision.allow_mock_only("v1")
        assert decision.allow_mock is True
        assert decision.allow_local_only is True
        assert decision.allow_external_eligible is False
        assert decision.deny is False
        assert decision.policy_version == "v1"

    def test_privacy_decision_deny_all(self):
        """deny_all factory creates correct decision."""
        decision = PrivacyDecision.deny_all("DENIED", "Test denial", "v1")
        assert decision.deny is True
        assert decision.allow_mock is False
        assert decision.reason_code == "DENIED"
        assert decision.reason_message == "Test denial"


class TestAgentManifest:
    """Tests for AgentManifest model."""

    def test_agent_manifest_valid(self):
        """Valid AgentManifest is accepted."""
        manifest = AgentManifest(
            id="test.agent",
            version="1.0.0",
            name="Test Agent",
            trust_level=TrustLevel.BUILTIN,
        )
        assert manifest.id == "test.agent"
        assert manifest.trust_level == TrustLevel.BUILTIN

    def test_agent_manifest_invalid_id_format(self):
        """Invalid agent ID format is rejected."""
        with pytest.raises(ValidationError):
            AgentManifest(
                id="INVALID-ID!",  # Uppercase and invalid chars
                version="1.0.0",
                name="Test Agent",
            )

    def test_agent_manifest_frozen(self):
        """AgentManifest is immutable."""
        manifest = AgentManifest(
            id="test.agent",
            version="1.0.0",
            name="Test Agent",
        )
        with pytest.raises(ValidationError):
            manifest.id = "changed"


class TestMissionStatus:
    """Tests for Mission status transitions."""

    def test_valid_transitions(self):
        """Valid status transitions are allowed."""
        assert MissionStatus.RUNNING in VALID_TRANSITIONS[MissionStatus.CREATED]
        assert MissionStatus.SUCCEEDED in VALID_TRANSITIONS[MissionStatus.RUNNING]
        assert MissionStatus.FAILED in VALID_TRANSITIONS[MissionStatus.RUNNING]

    def test_invalid_transitions(self):
        """Invalid status transitions are rejected."""
        # Can't go from SUCCEEDED back to RUNNING
        assert MissionStatus.RUNNING not in VALID_TRANSITIONS[MissionStatus.SUCCEEDED]
        # Can't go from FAILED to SUCCEEDED
        assert MissionStatus.SUCCEEDED not in VALID_TRANSITIONS[MissionStatus.FAILED]

    def test_mission_transition(self):
        """Mission transitions work correctly."""
        mission = Mission(goal="Test goal")
        assert mission.status == MissionStatus.CREATED

        # Valid transition
        assert mission.transition_to(MissionStatus.RUNNING) is True
        assert mission.status == MissionStatus.RUNNING

        # Valid transition
        assert mission.transition_to(MissionStatus.SUCCEEDED) is True
        assert mission.status == MissionStatus.SUCCEEDED

        # Invalid transition (can't go back)
        assert mission.transition_to(MissionStatus.RUNNING) is False
        assert mission.status == MissionStatus.SUCCEEDED

    def test_mission_can_transition_to(self):
        """can_transition_to checks without changing state."""
        mission = Mission(goal="Test goal")
        assert mission.can_transition_to(MissionStatus.RUNNING) is True
        assert mission.can_transition_to(MissionStatus.SUCCEEDED) is False
        assert mission.status == MissionStatus.CREATED  # Unchanged


class TestRunContext:
    """Tests for RunContext model."""

    def test_run_context_frozen(self):
        """RunContext is immutable."""
        context = RunContext(
            mission_id="test-mission",
            agent_id="test.agent",
            principal=Principal(principal_id="user1"),
            policy_version="v1",
        )
        with pytest.raises(ValidationError):
            context.agent_id = "changed"

    def test_run_context_has_capability(self):
        """has_capability checks granted capabilities."""
        context = RunContext(
            mission_id="test-mission",
            agent_id="test.agent",
            principal=Principal(principal_id="user1"),
            granted_capabilities=frozenset(["tool:a", "tool:b"]),
            policy_version="v1",
        )
        assert context.has_capability("tool:a") is True
        assert context.has_capability("tool:c") is False


class TestAuditEvent:
    """Tests for AuditEvent model."""

    def test_audit_event_no_payload_fields(self):
        """AuditEvent has no raw payload fields."""
        event = AuditEvent(
            event_type=EventType.MISSION_CREATED,
            mission_id="test-mission",
        )
        # Check that there's no field named 'payload', 'data', 'content', 'body'
        field_names = set(type(event).model_fields.keys())
        forbidden_names = {
            "payload",
            "data",
            "content",
            "body",
            "arguments",
            "request_body",
            "response_body",
        }
        assert field_names.intersection(forbidden_names) == set()

    def test_audit_event_frozen(self):
        """AuditEvent is immutable."""
        event = AuditEvent(
            event_type=EventType.MISSION_CREATED,
            mission_id="test-mission",
        )
        with pytest.raises(ValidationError):
            event.mission_id = "changed"

    def test_audit_event_factory_methods(self):
        """Factory methods create correct events."""
        event = AuditEvent.agent_denied(
            run_id="run-1",
            mission_id="mission-1",
            agent_id="agent-1",
            reason="test",
            policy_version="v1",
        )
        assert event.event_type == EventType.AGENT_DENIED
        assert event.decision == "deny"


class TestTrustLevel:
    """Tests for TrustLevel enum."""

    def test_trust_levels(self):
        """TrustLevel enum has expected values."""
        assert TrustLevel.BUILTIN.value == "BUILTIN"
        assert TrustLevel.TRUSTED.value == "TRUSTED"
        assert TrustLevel.UNTRUSTED.value == "UNTRUSTED"


class TestModelContracts:
    """Tests for model gateway contracts."""

    def test_model_request_validation(self):
        """ModelRequest validates required fields."""
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )
        assert request.model_alias == "mock"

    def test_model_request_requires_messages(self):
        """ModelRequest requires at least one message."""
        with pytest.raises(ValidationError):
            ModelRequest(
                model_alias="mock",
                messages=[],  # Empty list not allowed
                purpose="test",
                classification=Classification.INTERNAL,
            )


class TestToolContracts:
    """Tests for tool gateway contracts."""

    def test_tool_result_factories(self):
        """ToolResult factory methods work correctly."""
        success = ToolResult.success("req-1", "tool:test", {"result": "ok"})
        assert success.status == ToolStatus.SUCCESS

        denied = ToolResult.denied("req-2", "tool:test", "Not allowed")
        assert denied.status == ToolStatus.DENIED

        not_found = ToolResult.not_found("req-3", "tool:test")
        assert not_found.status == ToolStatus.NOT_FOUND
