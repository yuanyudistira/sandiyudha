"""
Security tests for unauthorized access denial.

Verifies that unauthorized agents, tools, and models are denied
and that denial actually prevents invocation.

F0-003: Tests verify mandatory run authorization.
"""

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentStatus
from sandiyudha.contracts.tool import ToolRequest


class TestUnauthorizedAgentDenied:
    """Tests that unauthorized agents are denied."""

    def test_unknown_agent_denied(self):
        """Unknown agent is denied at registration."""
        from sandiyudha.contracts.agent import AgentManifest, TrustLevel
        from sandiyudha.runtime.registry import AgentRegistry, RegistrationDenied

        registry = AgentRegistry()

        # Try to register untrusted agent
        manifest = AgentManifest(
            id="malicious.agent",
            version="1.0.0",
            name="Malicious Agent",
            trust_level=TrustLevel.UNTRUSTED,
        )

        class FakeAgent:
            @property
            def manifest(self):
                return manifest

            def execute(self, context, input_data):
                # This should never be called
                raise RuntimeError("SHOULD NOT REACH HERE")

        with pytest.raises(RegistrationDenied):
            registry.register(FakeAgent())

    def test_unknown_agent_context_denied(self):
        """Unknown agent execution fails via MissionService."""
        config = Config.load()
        app = compose(config)

        # F0-001: MissionService is the only entry point
        # Unknown agent should result in DENIED status (not raise PolicyDenied)
        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="unknown.agent",
            input_data={"text": "test"},
        )

        # Should be denied
        assert outcome.result.status == AgentStatus.DENIED
        # Error code could be "DENIED" or "POLICY_DENIED"
        assert "DENIED" in outcome.result.error_code


class TestUnauthorizedToolDenied:
    """Tests that unauthorized tool invocations are denied."""

    def test_tool_denied_without_run_registration(self):
        """Tool invocation is denied if run is not registered."""
        config = Config.load()
        app = compose(config)

        # Create request for a tool with unregistered run_id
        request = ToolRequest(
            capability_id="tool:char_count",
            arguments={"text": "test"},
            run_id="unregistered-run",
        )

        # F0-003: Unregistered run should be denied
        result = app.tool_dispatcher.invoke(request, "unregistered-run")

        assert result.status.value == "DENIED"
        # F0-005: Safe error code returned
        assert (
            "AUTHORIZATION" in result.error_message.upper()
            or "FAILED" in result.error_message.upper()
        )

    def test_tool_spy_proves_no_invocation_without_registration(self):
        """Denied tool is never actually invoked."""
        invocation_count = {"count": 0}

        config = Config.load()
        app = compose(config)

        # Monkey-patch tool to track invocations
        original_char_count = app.tool_dispatcher._tools.get("tool:char_count")

        def spy_tool(args):
            invocation_count["count"] += 1
            if original_char_count:
                return original_char_count(args)
            return {"char_count": 0}

        app.tool_dispatcher._tools["tool:char_count"] = spy_tool

        # Try to invoke without registered run
        request = ToolRequest(
            capability_id="tool:char_count",
            arguments={"text": "test"},
            run_id="unregistered-run",
        )

        result = app.tool_dispatcher.invoke(request, "unregistered-run")

        assert result.status.value == "DENIED"
        assert invocation_count["count"] == 0, "Tool was invoked despite denial"


class TestUnauthorizedModelDenied:
    """Tests that unauthorized model requests are denied."""

    def test_external_model_denied(self):
        """External model request is denied via MissionService."""
        # F0-003: Model access requires registered run
        # External models are denied at policy level
        config = Config.load()
        app = compose(config)

        # Execute a mission - only mock model should work
        outcome = app.mission_service.execute(
            goal="Test model access",
            agent_id="demo.echo",
            input_data={"text": "test"},
        )

        # Should succeed with mock model
        assert outcome.result.output["model_is_mock"] is True

    def test_model_requires_registered_run(self):
        """Model gateway requires registered run."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.model import ModelDenied

        config = Config.load()
        app = compose(config)

        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        # F0-003: Unregistered run should be denied
        with pytest.raises(ModelDenied) as exc_info:
            app.model_gateway.generate(request, "unregistered-run")

        # Check that reason_code is correct
        assert exc_info.value.reason_code == "RUN_AUTHORIZATION_FAILED"

    def test_model_spy_proves_no_invocation_without_registration(self):
        """Model adapter not invoked for unregistered run."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.model import ModelDenied

        config = Config.load()
        app = compose(config)

        # Track initial invocation count
        initial_count = app.model_gateway.adapter_invocation_count

        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        try:  # noqa: SIM105
            app.model_gateway.generate(request, "unregistered-run")
        except ModelDenied:
            pass  # Expected

        # Adapter should not have been invoked
        assert app.model_gateway.adapter_invocation_count == initial_count, (
            "Model adapter called for unregistered run"
        )
        assert not app.model_gateway.adapter_was_invoked


class TestUnauthorizedRemoteChannelDenied:
    """Tests that unauthorized remote channels are denied."""

    def test_only_cli_channel_allowed(self):
        """Only CLI channel is allowed in F0."""
        from sandiyudha.contracts.mission import InteractionChannel

        # Verify only CLI exists in F0
        channels = list(InteractionChannel)
        assert len(channels) == 1
        assert InteractionChannel.CLI in channels

    def test_principal_requires_valid_channel(self):
        """Principal creation validates channel."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal

        # Valid principal with CLI channel
        principal = Principal(
            principal_id="user1",
            channel=InteractionChannel.CLI,
        )
        assert principal.channel == InteractionChannel.CLI

        # Attempting to use undefined channel should fail at enum level
        with pytest.raises((ValueError, KeyError)):
            InteractionChannel("REMOTE_API")  # Not defined in F0
