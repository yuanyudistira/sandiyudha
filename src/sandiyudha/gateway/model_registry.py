"""
Model registry for SandiYudha.

Host-controlled registry of approved model aliases.
Agents request aliases; the host determines actual destinations.

Security invariants:
- Only registered aliases are accessible
- Cloud aliases disabled during F1-A
- Destination classification is host-determined
- Unknown aliases fail closed
- No silent fallback between models
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from sandiyudha.contracts.model import ModelCapability as ModelCapability


class DestinationType(StrEnum):
    """
    Model destination type for privacy decisions.

    Determines where model data may flow.
    """

    MOCK = "mock"  # In-process mock (no network)
    LOCAL = "local"  # Local network only (loopback)
    CLOUD = "cloud"  # External cloud provider


class BackendType(StrEnum):
    """
    Model backend type for adapter selection.
    """

    MOCK = "mock"  # MockModelAdapter
    LITELLM = "litellm"  # LiteLLMProxyAdapter


@dataclass(frozen=True)
class ModelRegistration:
    """
    Registration entry for a model alias.

    Attributes:
        alias: User-facing alias (e.g., "local-fast").
        destination: Destination classification.
        backend: Backend adapter type.
        backend_model: Served model alias accepted by the backend.
        capabilities: Supported capabilities.
        allowed_classifications: Data classifications allowed.
        max_tokens: Maximum tokens per request.
        timeout_seconds: Request timeout.
        enabled: Whether this alias is currently enabled.
    """

    alias: str
    destination: DestinationType
    backend: BackendType
    backend_model: str
    capabilities: frozenset[ModelCapability] = field(
        default_factory=lambda: frozenset({ModelCapability.CHAT})
    )
    allowed_classifications: frozenset[str] = field(
        default_factory=lambda: frozenset({"PUBLIC", "INTERNAL"})
    )
    max_tokens: int = 4096
    timeout_seconds: float = 30.0
    enabled: bool = True
    max_input_bytes: int = 8192


class ModelRegistryError(Exception):
    """Base exception for model registry errors."""

    def __init__(self, error_code: str):
        super().__init__(error_code)
        self.error_code = error_code


class ModelNotFoundError(ModelRegistryError):
    """Raised when model alias is not found."""

    def __init__(self):
        super().__init__("MODEL_NOT_FOUND")


class ModelDisabledError(ModelRegistryError):
    """Raised when model alias is disabled."""

    def __init__(self):
        super().__init__("MODEL_DISABLED")


class ModelDestinationDeniedError(ModelRegistryError):
    """Raised when model destination is not allowed."""

    def __init__(self):
        super().__init__("DESTINATION_DENIED")


class ModelClassificationDeniedError(ModelRegistryError):
    """Raised when data classification is not allowed for model."""

    def __init__(self):
        super().__init__("CLASSIFICATION_DENIED")


class ModelCapabilityDeniedError(ModelRegistryError):
    """Raised when model doesn't support requested capability."""

    def __init__(self):
        super().__init__("CAPABILITY_DENIED")


class ModelRegistry:
    """
    Host-controlled registry of approved model aliases.

    Security invariants:
    - Only registered aliases are accessible
    - Cloud destinations disabled during F1-A
    - Unknown aliases produce errors, not fallbacks
    - Destination and classification checks are mandatory
    """

    # Default registrations for F1-A
    _DEFAULT_REGISTRATIONS: tuple[ModelRegistration, ...] = (
        # Mock model (always available)
        ModelRegistration(
            alias="mock",
            destination=DestinationType.MOCK,
            backend=BackendType.MOCK,
            backend_model="mock",
            capabilities=frozenset({ModelCapability.CHAT}),
            allowed_classifications=frozenset({"PUBLIC", "INTERNAL", "RESTRICTED", "SECRET"}),
            enabled=True,
        ),
        # Local fast model (via LiteLLM)
        ModelRegistration(
            alias="local-fast",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="sandiyudha-synthetic",  # LiteLLM served alias, not a provider model
            capabilities=frozenset({ModelCapability.CHAT}),
            allowed_classifications=frozenset({"PUBLIC", "INTERNAL"}),
            timeout_seconds=30.0,
            enabled=True,
        ),
        # F1B1-004: Local fast model with privacy protection (via LiteLLM)
        # Used by ProtectedSyntheticDemoAgent for protected HTTP mission testing
        ModelRegistration(
            alias="local-fast-protected",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="sandiyudha-synthetic",  # Same backend as local-fast
            capabilities=frozenset({ModelCapability.CHAT}),
            allowed_classifications=frozenset({"PUBLIC", "INTERNAL"}),
            timeout_seconds=30.0,
            enabled=True,
        ),
        # Local reasoning model (via LiteLLM)
        ModelRegistration(
            alias="local-reasoning",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="ollama/deepseek-r1",  # Example - configurable
            capabilities=frozenset({ModelCapability.CHAT, ModelCapability.REASONING}),
            allowed_classifications=frozenset({"PUBLIC", "INTERNAL"}),
            timeout_seconds=120.0,
            enabled=True,
        ),
        # Cloud fast model (DISABLED in F1-A)
        ModelRegistration(
            alias="cloud-fast",
            destination=DestinationType.CLOUD,
            backend=BackendType.LITELLM,
            backend_model="gpt-4o-mini",
            capabilities=frozenset({ModelCapability.CHAT, ModelCapability.FUNCTION_CALL}),
            allowed_classifications=frozenset({"PUBLIC"}),
            enabled=False,  # Disabled in F1-A
        ),
        # Cloud reasoning model (DISABLED in F1-A)
        ModelRegistration(
            alias="cloud-reasoning",
            destination=DestinationType.CLOUD,
            backend=BackendType.LITELLM,
            backend_model="gpt-4o",
            capabilities=frozenset(
                {ModelCapability.CHAT, ModelCapability.REASONING, ModelCapability.FUNCTION_CALL}
            ),
            allowed_classifications=frozenset({"PUBLIC"}),
            enabled=False,  # Disabled in F1-A
        ),
        # Local embedding model (DISABLED - future)
        ModelRegistration(
            alias="embedding-local",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="ollama/nomic-embed-text",
            capabilities=frozenset({ModelCapability.EMBEDDING}),
            allowed_classifications=frozenset({"PUBLIC", "INTERNAL"}),
            enabled=False,  # Not implemented yet
        ),
    )

    def __init__(
        self,
        registrations: tuple[ModelRegistration, ...] | None = None,
        allow_cloud: bool = False,
    ):
        """
        Initialize the model registry.

        Args:
            registrations: Custom registrations. Uses defaults if None.
            allow_cloud: Whether to allow cloud destinations (False in F1-A).
        """
        self._allow_cloud = allow_cloud
        self._models: dict[str, ModelRegistration] = {}

        # Load registrations
        regs = registrations if registrations is not None else self._DEFAULT_REGISTRATIONS
        for reg in regs:
            self._models[reg.alias] = reg

    def get(self, alias: str) -> ModelRegistration:
        """
        Get model registration by alias.

        Args:
            alias: The model alias.

        Returns:
            ModelRegistration for the alias.

        Raises:
            ModelNotFoundError: If alias is not registered.
            ModelDisabledError: If alias is disabled.
        """
        reg = self._models.get(alias)
        if reg is None:
            raise ModelNotFoundError()

        if not reg.enabled:
            raise ModelDisabledError()

        return reg

    def check_access(
        self,
        alias: str,
        classification: str,
        capability: ModelCapability = ModelCapability.CHAT,
    ) -> ModelRegistration:
        """
        Check if model access is allowed and return registration.

        Performs all authorization checks:
        1. Alias exists
        2. Alias is enabled
        3. Destination is allowed
        4. Classification is allowed
        5. Capability is supported

        Args:
            alias: The model alias.
            classification: Data classification of the request.
            capability: Required capability.

        Returns:
            ModelRegistration if all checks pass.

        Raises:
            ModelNotFoundError: If alias is not registered.
            ModelDisabledError: If alias is disabled.
            ModelDestinationDeniedError: If destination is not allowed.
            ModelClassificationDeniedError: If classification is not allowed.
            ModelCapabilityDeniedError: If capability is not supported.
        """
        # Get registration (checks existence and enabled)
        reg = self.get(alias)

        # Check destination
        if reg.destination == DestinationType.CLOUD and not self._allow_cloud:
            raise ModelDestinationDeniedError()

        # Check classification
        if classification not in reg.allowed_classifications:
            raise ModelClassificationDeniedError()

        # Check capability
        if capability not in reg.capabilities:
            raise ModelCapabilityDeniedError()

        return reg

    def list_available(self) -> list[ModelRegistration]:
        """
        List all available (enabled) model aliases.

        Returns:
            List of enabled registrations.
        """
        available = []
        for reg in self._models.values():
            if reg.enabled:
                # Skip cloud if not allowed
                if reg.destination == DestinationType.CLOUD and not self._allow_cloud:
                    continue
                available.append(reg)
        return available

    def list_all(self) -> list[ModelRegistration]:
        """
        List all registered model aliases (including disabled).

        Returns:
            List of all registrations.
        """
        return list(self._models.values())

    def is_registered(self, alias: str) -> bool:
        """Check if an alias is registered."""
        return alias in self._models

    def is_available(self, alias: str) -> bool:
        """Check if an alias is available (registered and enabled)."""
        reg = self._models.get(alias)
        if reg is None:
            return False
        if not reg.enabled:
            return False
        return not (reg.destination == DestinationType.CLOUD and not self._allow_cloud)

    @property
    def cloud_enabled(self) -> bool:
        """Return whether cloud destinations are enabled."""
        return self._allow_cloud

    @property
    def model_count(self) -> int:
        """Return total number of registered models."""
        return len(self._models)

    @property
    def available_count(self) -> int:
        """Return number of available models."""
        return len(self.list_available())
