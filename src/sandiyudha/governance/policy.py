"""
Policy enforcement for SandiYudha.

Implements deny-by-default policy with explicit allow rules.
Only pre-approved agents, capabilities, and models are permitted.
"""

from __future__ import annotations

from typing import Any, ClassVar


class PolicyDenied(Exception):
    """Raised when policy denies an action."""

    def __init__(self, message: str, reason_code: str = "POLICY_DENIED"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


class Policy:
    """
    Policy engine implementing deny-by-default security.

    All authorization checks go through policy. Unknown agents,
    capabilities, and models are denied.

    Security invariants:
    - Deny by default (unknown = denied)
    - Explicit allow rules only
    - No wildcard permissions
    - Policy version tracking
    """

    # F0: Pre-approved agents (BUILTIN only)
    _ALLOWED_AGENTS: ClassVar[set[str]] = {"demo.echo"}

    # F0: Pre-approved capabilities
    _ALLOWED_CAPABILITIES: ClassVar[dict[str, set[str]]] = {
        "demo.echo": {"tool:char_count"},
    }

    # F0: Pre-approved model aliases (mock only)
    _ALLOWED_MODELS: ClassVar[set[str]] = {"mock"}

    def __init__(
        self,
        version: str = "F0-2024-001",
        deny_by_default: bool = True,
        config: dict[str, Any] | None = None,
    ):
        """
        Initialize policy engine.

        Args:
            version: Policy version identifier.
            deny_by_default: Enforce deny-by-default (must be True).
            config: Optional configuration overrides.
        """
        if not deny_by_default:
            raise ValueError("deny_by_default must be True for security")

        self._version = version
        self._deny_by_default = deny_by_default
        self._config = config or {}

        # Build allowed sets from config or defaults
        self._allowed_agents = set(self._config.get("allowed_agents", self._ALLOWED_AGENTS))
        self._allowed_models = set(self._config.get("allowed_models", self._ALLOWED_MODELS))
        self._allowed_capabilities: dict[str, set[str]] = {}

        # Initialize capability mappings
        caps_config = self._config.get("allowed_capabilities", self._ALLOWED_CAPABILITIES)
        for agent_id, caps in caps_config.items():
            self._allowed_capabilities[agent_id] = set(caps)

    @property
    def version(self) -> str:
        """Return the policy version."""
        return self._version

    def is_agent_allowed(self, agent_id: str) -> bool:
        """
        Check if an agent is allowed.

        Args:
            agent_id: Agent identifier to check.

        Returns:
            True if agent is allowed, False otherwise.
        """
        return agent_id in self._allowed_agents

    def is_capability_allowed(self, agent_id: str, capability_id: str) -> bool:
        """
        Check if a capability is allowed for an agent.

        Args:
            agent_id: Agent requesting the capability.
            capability_id: Capability identifier.

        Returns:
            True if capability is allowed for agent, False otherwise.
        """
        if agent_id not in self._allowed_agents:
            return False

        agent_caps = self._allowed_capabilities.get(agent_id, set())
        return capability_id in agent_caps

    def is_model_allowed(self, model_alias: str) -> bool:
        """
        Check if a model alias is allowed.

        Args:
            model_alias: Model alias to check.

        Returns:
            True if model is allowed, False otherwise.
        """
        return model_alias in self._allowed_models

    def check_agent(self, agent_id: str) -> None:
        """
        Check agent authorization, raise if denied.

        Args:
            agent_id: Agent to check.

        Raises:
            PolicyDenied: If agent is not allowed.
        """
        if not self.is_agent_allowed(agent_id):
            raise PolicyDenied(
                f"Agent not allowed: {agent_id}",
                reason_code="AGENT_DENIED",
            )

    def check_capability(self, agent_id: str, capability_id: str) -> None:
        """
        Check capability authorization, raise if denied.

        Args:
            agent_id: Agent requesting capability.
            capability_id: Capability to check.

        Raises:
            PolicyDenied: If capability is not allowed.
        """
        if not self.is_capability_allowed(agent_id, capability_id):
            raise PolicyDenied(
                f"Capability not allowed: {capability_id} for agent {agent_id}",
                reason_code="CAPABILITY_DENIED",
            )

    def check_model(self, model_alias: str) -> None:
        """
        Check model authorization, raise if denied.

        Args:
            model_alias: Model alias to check.

        Raises:
            PolicyDenied: If model is not allowed.
        """
        if not self.is_model_allowed(model_alias):
            raise PolicyDenied(
                f"Model not allowed: {model_alias}",
                reason_code="MODEL_DENIED",
            )

    def get_granted_capabilities(self, agent_id: str) -> frozenset[str]:
        """
        Get capabilities granted to an agent.

        Args:
            agent_id: Agent identifier.

        Returns:
            Frozenset of granted capability IDs.
        """
        if not self.is_agent_allowed(agent_id):
            return frozenset()

        return frozenset(self._allowed_capabilities.get(agent_id, set()))
