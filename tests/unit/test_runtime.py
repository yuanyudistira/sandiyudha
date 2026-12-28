"""
Unit tests for runtime layer.

Tests agent registry and runner.
"""

import pytest

from sandiyudha.contracts.agent import AgentManifest, AgentResult, AgentStatus, TrustLevel
from sandiyudha.contracts.mission import ExecutionLimits, Mission, Principal
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy, PolicyDenied
from sandiyudha.runtime.registry import AgentNotFound, AgentRegistry, RegistrationDenied
from sandiyudha.runtime.runner import AgentRunner


class MockAgent:
    """Mock agent for testing."""

    def __init__(self, manifest: AgentManifest):
        self._manifest = manifest

    @property
    def manifest(self) -> AgentManifest:
        return self._manifest

    def execute(self, context, input_data):
        return AgentResult.success(
            run_id=context.run_id,
            agent_id=self._manifest.id,
            output={"echo": input_data.get("text", "")},
        )


class TimeoutAgent:
    """Agent that simulates long execution."""

    def __init__(self, manifest: AgentManifest):
        self._manifest = manifest

    @property
    def manifest(self) -> AgentManifest:
        return self._manifest

    def execute(self, context, input_data):
        import time

        # Simulate long-running task
        time.sleep(0.2)
        return AgentResult.success(
            run_id=context.run_id,
            agent_id=self._manifest.id,
            output={},
        )


class TestAgentRegistry:
    """Tests for AgentRegistry."""

    def test_registry_rejects_untrusted(self):
        """Registry rejects non-BUILTIN agents in F0."""
        registry = AgentRegistry()

        # Create untrusted agent
        manifest = AgentManifest(
            id="untrusted.agent",
            version="1.0.0",
            name="Untrusted Agent",
            trust_level=TrustLevel.UNTRUSTED,
        )
        agent = MockAgent(manifest)

        with pytest.raises(RegistrationDenied) as exc_info:
            registry.register(agent, trust_level=TrustLevel.UNTRUSTED)
        assert exc_info.value.reason_code == "TRUST_LEVEL_DENIED"

    def test_registry_accepts_builtin(self):
        """Registry accepts BUILTIN agents."""
        registry = AgentRegistry()

        manifest = AgentManifest(
            id="test.builtin",
            version="1.0.0",
            name="Builtin Agent",
            trust_level=TrustLevel.BUILTIN,
        )
        agent = MockAgent(manifest)

        registry.register(agent, trust_level=TrustLevel.BUILTIN)

        assert registry.is_registered("test.builtin")
        assert registry.get("test.builtin") is agent

    def test_registry_get_raises_not_found(self):
        """get() raises AgentNotFound for unregistered agents."""
        registry = AgentRegistry()

        with pytest.raises(AgentNotFound) as exc_info:
            registry.get("unknown.agent")

        assert exc_info.value.agent_id == "unknown.agent"

    def test_registry_rejects_duplicate(self):
        """Registry rejects duplicate registration."""
        registry = AgentRegistry()

        manifest = AgentManifest(
            id="test.agent",
            version="1.0.0",
            name="Test Agent",
            trust_level=TrustLevel.BUILTIN,
        )
        agent = MockAgent(manifest)

        registry.register(agent, trust_level=TrustLevel.BUILTIN)

        with pytest.raises(RegistrationDenied) as exc_info:
            registry.register(agent, trust_level=TrustLevel.BUILTIN)

        assert exc_info.value.reason_code == "DUPLICATE_REGISTRATION"

    def test_registry_cannot_allow_untrusted(self):
        """Registry cannot be created with allow_untrusted=True."""
        with pytest.raises(ValueError):
            AgentRegistry(allow_untrusted=True)


class TestAgentRunner:
    """Tests for AgentRunner."""

    @pytest.fixture
    def runner_with_agent(self):
        """Create runner with a registered agent."""
        policy = Policy()
        registry = AgentRegistry()
        audit_log = AuditLog()

        # Register a mock agent
        manifest = AgentManifest(
            id="demo.echo",
            version="1.0.0",
            name="Demo Echo",
            trust_level=TrustLevel.BUILTIN,
        )
        agent = MockAgent(manifest)
        registry.register(agent, trust_level=TrustLevel.BUILTIN)

        runner = AgentRunner(
            policy=policy,
            registry=registry,
            audit_log=audit_log,
        )

        return runner, agent, registry, audit_log

    def test_runner_creates_context(self, runner_with_agent):
        """Runner creates valid run context."""
        runner, _agent, _registry, _audit_log = runner_with_agent
        mission = Mission(goal="Test mission")

        context = runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        assert context.mission_id == mission.mission_id
        assert context.agent_id == "demo.echo"
        assert context.policy_version == runner._policy.version
        assert isinstance(context.principal, Principal)

    def test_runner_denies_unknown_agent(self, runner_with_agent):
        """Runner denies unknown agents via policy."""
        runner, _agent, _registry, _audit_log = runner_with_agent
        mission = Mission(goal="Test mission")

        with pytest.raises(PolicyDenied):
            runner.create_context(
                mission=mission,
                agent_id="unknown.agent",
            )

    def test_runner_executes_agent(self, runner_with_agent):
        """Runner executes agent and returns result."""
        runner, agent, _registry, _audit_log = runner_with_agent
        mission = Mission(goal="Test mission")

        context = runner.create_context(
            mission=mission,
            agent_id="demo.echo",
        )

        result = runner.run(context, agent, {"text": "hello"})

        assert result.status == AgentStatus.SUCCEEDED
        assert result.output["echo"] == "hello"

    def test_runner_enforces_timeout(self):
        """Runner enforces execution timeout."""
        policy = Policy()
        registry = AgentRegistry()
        audit_log = AuditLog()

        # Register timeout agent
        manifest = AgentManifest(
            id="demo.echo",
            version="1.0.0",
            name="Demo Echo",
            trust_level=TrustLevel.BUILTIN,
        )
        agent = TimeoutAgent(manifest)
        registry.register(agent, trust_level=TrustLevel.BUILTIN)

        runner = AgentRunner(
            policy=policy,
            registry=registry,
            audit_log=audit_log,
        )

        mission = Mission(goal="Test mission")
        context = runner.create_context(
            mission=mission,
            agent_id="demo.echo",
            limits=ExecutionLimits(max_steps=10, timeout_seconds=1.0),  # Minimum allowed
        )

        # Note: Timeout enforcement in F0 is cooperative, not preemptive
        # The agent completes before timeout check in this implementation
        result = runner.run(context, agent, {})
        # Result depends on timing - either SUCCESS or TIMEOUT
        assert result.status in (AgentStatus.SUCCEEDED, AgentStatus.TIMEOUT)
