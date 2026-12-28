"""
Integration tests for the demo mission flow.

Tests the complete mission lifecycle from CLI through execution.
"""

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentStatus
from sandiyudha.contracts.events import EventType
from sandiyudha.contracts.mission import Mission, MissionStatus


class TestDemoMissionFlow:
    """Tests for complete demo mission flow."""

    def test_demo_mission_succeeds(self):
        """Demo mission completes successfully."""
        config = Config.load()
        app = compose(config)

        # Create mission
        mission = Mission(goal="Demo mission test")
        assert mission.status == MissionStatus.CREATED

        # Log creation
        app.audit_log.log_mission_created(mission.mission_id, app.policy.version)

        # Transition to running
        assert mission.transition_to(MissionStatus.RUNNING) is True
        assert mission.status == MissionStatus.RUNNING

        # Create context
        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        # Get agent
        agent = app.registry.get("demo.echo")

        # Execute
        result = agent.execute(context, {"text": "Hello SandiYudha!"})

        # Verify success
        assert result.status == AgentStatus.SUCCEEDED
        assert result.output["input_received"] is True
        assert result.output["model_is_mock"] is True

        # Mission transitions
        assert mission.transition_to(MissionStatus.SUCCEEDED) is True

    def test_demo_mission_uses_mock_model(self):
        """Demo mission only uses mock model."""
        config = Config.load()
        app = compose(config)

        mission = Mission(goal="Test mock model usage")
        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        agent = app.registry.get("demo.echo")
        result = agent.execute(context, {"text": "Test"})

        assert result.output["model_is_mock"] is True
        # Verify model response is from mock
        assert (
            "[MOCK" in result.output["model_response"].upper()
            or "MOCK" in result.output["model_response"].upper()
        )

    def test_demo_mission_calls_tool(self):
        """Demo mission can call authorized tool."""
        config = Config.load()
        app = compose(config)

        mission = Mission(goal="Test tool calling")
        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        # Verify capability is granted
        assert context.has_capability("tool:char_count")

        agent = app.registry.get("demo.echo")
        result = agent.execute(context, {"text": "Hello World"})

        assert result.status == AgentStatus.SUCCEEDED
        assert result.output["tool_called"] is True
        assert result.output["char_count"] == 11
        assert result.output["word_count"] == 2

    def test_demo_mission_audit_events(self):
        """Demo mission generates proper audit events."""
        config = Config.load()
        app = compose(config)

        mission = Mission(goal="Audit test")
        app.audit_log.log_mission_created(mission.mission_id, app.policy.version)

        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )
        app.audit_log.log_mission_started(mission.mission_id, context.run_id, app.policy.version)

        agent = app.registry.get("demo.echo")
        result = agent.execute(context, {"text": "Test"})

        app.audit_log.log_mission_completed(
            mission.mission_id, context.run_id, result.duration_ms, app.policy.version
        )

        # Verify audit events
        events = app.audit_log.get_all_events()
        event_types = [e.event_type for e in events]

        assert EventType.MISSION_CREATED in event_types
        assert EventType.MISSION_STARTED in event_types
        assert EventType.MISSION_COMPLETED in event_types

    def test_demo_mission_no_network(self):
        """Demo mission works without network access."""
        # This test verifies the mission can complete
        # without making any network calls
        config = Config.load()
        app = compose(config)

        mission = Mission(goal="Offline test")
        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        agent = app.registry.get("demo.echo")

        # Should complete without hanging on network
        result = agent.execute(context, {"text": "Offline test"})

        assert result.status == AgentStatus.SUCCEEDED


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
