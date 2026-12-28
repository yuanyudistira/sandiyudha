"""
Agent registry for SandiYudha.

Explicit registration of trusted built-in agents only in F0.
Untrusted agents are rejected.
"""

from __future__ import annotations

from sandiyudha.contracts.agent import AgentManifest, AgentProtocol, TrustLevel


class RegistrationDenied(Exception):
    """Raised when agent registration is denied."""

    def __init__(self, message: str, reason_code: str = "REGISTRATION_DENIED"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


class AgentNotFound(Exception):
    """Raised when an agent is not found."""

    def __init__(self, agent_id: str):
        super().__init__(f"Agent not found: {agent_id}")
        self.agent_id = agent_id


class AgentRegistry:
    """
    Registry for trusted built-in agents.

    F0 only accepts BUILTIN trust level agents.
    Untrusted agents are rejected at registration.

    Security invariants:
    - Only BUILTIN agents in F0
    - Explicit registration required
    - No automatic plugin loading
    """

    def __init__(self, allow_untrusted: bool = False):
        """
        Initialize the agent registry.

        Args:
            allow_untrusted: Whether to allow untrusted agents (must be False in F0).
        """
        if allow_untrusted:
            raise ValueError("allow_untrusted must be False in F0")

        self._allow_untrusted = allow_untrusted
        self._agents: dict[str, AgentProtocol] = {}
        self._manifests: dict[str, AgentManifest] = {}

    def register(self, agent: AgentProtocol) -> None:
        """
        Register an agent.

        Args:
            agent: Agent to register.

        Raises:
            RegistrationDenied: If agent is not BUILTIN trust level.
        """
        manifest = agent.manifest

        # F0: Only BUILTIN agents allowed
        if manifest.trust_level != TrustLevel.BUILTIN:
            raise RegistrationDenied(
                f"Only BUILTIN agents allowed in F0, got {manifest.trust_level.value}",
                reason_code="TRUST_LEVEL_DENIED",
            )

        # Check for duplicate registration
        if manifest.id in self._agents:
            raise RegistrationDenied(
                f"Agent already registered: {manifest.id}",
                reason_code="DUPLICATE_REGISTRATION",
            )

        self._agents[manifest.id] = agent
        self._manifests[manifest.id] = manifest

    def get(self, agent_id: str) -> AgentProtocol:
        """
        Get an agent by ID.

        Args:
            agent_id: Agent identifier.

        Returns:
            The agent.

        Raises:
            AgentNotFound: If agent is not registered.
        """
        agent = self._agents.get(agent_id)
        if agent is None:
            raise AgentNotFound(agent_id)
        return agent

    def get_manifest(self, agent_id: str) -> AgentManifest:
        """
        Get an agent's manifest by ID.

        Args:
            agent_id: Agent identifier.

        Returns:
            The agent manifest.

        Raises:
            AgentNotFound: If agent is not registered.
        """
        manifest = self._manifests.get(agent_id)
        if manifest is None:
            raise AgentNotFound(agent_id)
        return manifest

    def list_agents(self) -> list[AgentManifest]:
        """List all registered agents."""
        return list(self._manifests.values())

    def is_registered(self, agent_id: str) -> bool:
        """Check if an agent is registered."""
        return agent_id in self._agents

    @property
    def agent_count(self) -> int:
        """Return number of registered agents."""
        return len(self._agents)
