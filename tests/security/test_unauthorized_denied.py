"""
Security tests for unauthorized access denial.

Verifies that unauthorized agents, tools, and models are denied
and that denial actually prevents invocation.
"""

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.mission import Mission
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
        """Unknown agent cannot get a run context."""
        from sandiyudha.governance.policy import PolicyDenied

        config = Config.load()
        app = compose(config)

        mission = Mission(goal="Test mission")

        with pytest.raises(PolicyDenied):
            app.runner.create_context(
                mission=mission,
                agent_id="unknown.agent",
            )


class TestUnauthorizedToolDenied:
    """Tests that unauthorized tool invocations are denied."""

    def test_tool_denied_without_capability(self):
        """Tool invocation is denied if capability not granted."""
        config = Config.load()
        app = compose(config)

        # Create request for a tool
        request = ToolRequest(
            capability_id="tool:file_read",  # Not granted to anyone
            arguments={"path": "/etc/passwd"},
            run_id="test-run",
        )

        # Empty granted capabilities
        result = app.tool_dispatcher.invoke(request, frozenset())

        assert result.status.value == "DENIED"
        assert "not granted" in result.error_message.lower()

    def test_tool_spy_proves_no_invocation(self):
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

        # Try to invoke without capability
        request = ToolRequest(
            capability_id="tool:char_count",
            arguments={"text": "test"},
            run_id="test-run",
        )

        result = app.tool_dispatcher.invoke(request, frozenset())  # No capabilities

        assert result.status.value == "DENIED"
        assert invocation_count["count"] == 0, "Tool was invoked despite denial"


class TestUnauthorizedModelDenied:
    """Tests that unauthorized model requests are denied."""

    def test_external_model_denied(self):
        """External model request is denied."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.model import ModelDenied

        config = Config.load()
        app = compose(config)

        request = ModelRequest(
            model_alias="gpt-4",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with pytest.raises(ModelDenied):
            app.model_gateway.generate(request, "test-run")

    def test_model_spy_proves_no_external_call(self):
        """Denied model request never reaches external provider."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.model import ModelDenied

        external_call_count = {"count": 0}

        config = Config.load()
        app = compose(config)

        # Monkey-patch mock adapter to spy
        original_generate = app.mock_model.generate

        def spy_generate(request):
            external_call_count["count"] += 1
            return original_generate(request)

        app.mock_model.generate = spy_generate

        # Try external model (should fail before reaching mock)
        request = ModelRequest(
            model_alias="gpt-4",  # External, not allowed
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        try:  # noqa: SIM105
            app.model_gateway.generate(request, "test-run")
        except ModelDenied:
            pass  # Expected

        # Mock should not have been called at all
        assert external_call_count["count"] == 0, "Model adapter called for denied request"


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
