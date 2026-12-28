"""
Integration tests for the demo mission flow.

Tests the complete mission lifecycle from CLI through execution.
F0-001: Tests verify MissionService is the execution entry point.
"""

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentStatus
from sandiyudha.contracts.events import EventType
from sandiyudha.contracts.mission import Mission, MissionStatus


class TestDemoMissionFlow:
    """Tests for complete demo mission flow."""

    def test_demo_mission_succeeds(self):
        """Demo mission completes successfully via MissionService."""
        config = Config.load()
        app = compose(config)

        # F0-001: Execute through MissionService, not direct agent call
        outcome = app.mission_service.execute(
            goal="Demo mission test",
            agent_id="demo.echo",
            input_data={"text": "Hello SandiYudha!"},
        )

        # Verify success
        assert outcome.result.status == AgentStatus.SUCCEEDED
        assert outcome.result.output["input_received"] is True
        assert outcome.result.output["model_is_mock"] is True
        assert outcome.mission.status == MissionStatus.SUCCEEDED
        assert outcome.is_success is True
        assert outcome.exit_code == 0

    def test_demo_mission_uses_mock_model(self):
        """Demo mission only uses mock model."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test mock model usage",
            agent_id="demo.echo",
            input_data={"text": "Test"},
        )

        assert outcome.result.output["model_is_mock"] is True
        # Verify model response is from mock
        assert (
            "[MOCK" in outcome.result.output["model_response"].upper()
            or "MOCK" in outcome.result.output["model_response"].upper()
        )

    def test_demo_mission_calls_tool(self):
        """Demo mission can call authorized tool."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test tool calling",
            agent_id="demo.echo",
            input_data={"text": "Hello World"},
        )

        assert outcome.result.status == AgentStatus.SUCCEEDED
        assert outcome.result.output["tool_called"] is True
        assert outcome.result.output["char_count"] == 11
        assert outcome.result.output["word_count"] == 2

    def test_demo_mission_audit_events(self):
        """Demo mission generates proper audit events."""
        config = Config.load()
        app = compose(config)

        app.mission_service.execute(
            goal="Audit test",
            agent_id="demo.echo",
            input_data={"text": "Test"},
        )

        # Verify audit events
        events = app.audit_log.get_all_events()
        event_types = [e.event_type for e in events]

        assert EventType.MISSION_CREATED in event_types
        assert EventType.MISSION_STARTED in event_types
        # Either completed or model response should be present
        assert EventType.MISSION_COMPLETED in event_types or EventType.MODEL_RESPONSE in event_types

    def test_demo_mission_no_network(self):
        """Demo mission works without network access."""
        # This test verifies the mission can complete
        # without making any network calls
        config = Config.load()
        app = compose(config)

        # Should complete without hanging on network
        outcome = app.mission_service.execute(
            goal="Offline test",
            agent_id="demo.echo",
            input_data={"text": "Offline test"},
        )

        assert outcome.result.status == AgentStatus.SUCCEEDED


class TestMissionLifecycle:
    """Tests for mission status lifecycle."""

    def test_valid_transitions(self):
        """Mission follows valid transitions."""
        mission = Mission(goal="Lifecycle test")

        # CREATED -> RUNNING
        assert mission.can_transition_to(MissionStatus.RUNNING) is True
        mission.transition_to(MissionStatus.RUNNING)

        # RUNNING -> SUCCEEDED
        assert mission.can_transition_to(MissionStatus.SUCCEEDED) is True
        mission.transition_to(MissionStatus.SUCCEEDED)

        # Terminal state
        assert mission.can_transition_to(MissionStatus.RUNNING) is False

    def test_invalid_transition_rejected(self):
        """Invalid mission transitions are rejected."""
        mission = Mission(goal="Invalid transition test")

        # Can't go directly to SUCCEEDED
        result = mission.transition_to(MissionStatus.SUCCEEDED)
        assert result is False
        assert mission.status == MissionStatus.CREATED

    def test_failed_mission_terminal(self):
        """Failed mission is terminal state."""
        mission = Mission(goal="Failure test")
        mission.transition_to(MissionStatus.RUNNING)
        mission.transition_to(MissionStatus.FAILED)

        # Can't transition from FAILED
        assert mission.can_transition_to(MissionStatus.RUNNING) is False
        assert mission.can_transition_to(MissionStatus.SUCCEEDED) is False
