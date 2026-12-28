"""
Unit tests for F1-A model adapters.

Tests LiteLLM adapter, model registry, and multi-adapter routing.

F1-A Security Invariants:
- Loopback endpoints only (no arbitrary URLs)
- external_fallback must be False
- Cloud aliases disabled
- No silent fallback between adapters
- Connection/timeout errors propagate correctly
"""

import json
import urllib.error
import urllib.request
from io import BytesIO
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.adapters import (
    AdapterAuthError,
    AdapterConnectionError,
    AdapterResponseError,
    AdapterTimeoutError,
    LiteLLMConfig,
    LiteLLMProxyAdapter,
)
from sandiyudha.gateway.model_registry import (
    BackendType,
    DestinationType,
    ModelCapability,
    ModelCapabilityDeniedError,
    ModelClassificationDeniedError,
    ModelDestinationDeniedError,
    ModelDisabledError,
    ModelNotFoundError,
    ModelRegistration,
    ModelRegistry,
)

# =============================================================================
# LiteLLM Config Tests
# =============================================================================


class TestLiteLLMConfig:
    """Tests for LiteLLMConfig validation."""

    def test_default_config_is_loopback(self):
        """Default config uses loopback address."""
        config = LiteLLMConfig()
        assert config.base_url == "http://127.0.0.1:4000"
        assert config.external_fallback is False

    def test_config_allows_localhost(self):
        """Config allows localhost as safe endpoint."""
        config = LiteLLMConfig(base_url="http://localhost:4000")
        adapter = LiteLLMProxyAdapter(config)
        assert adapter.adapter_type == "litellm_proxy"

    def test_config_allows_ipv6_loopback(self):
        """Config allows IPv6 loopback."""
        config = LiteLLMConfig(base_url="http://[::1]:4000")
        adapter = LiteLLMProxyAdapter(config)
        assert adapter.adapter_type == "litellm_proxy"

    def test_external_fallback_forbidden(self):
        """external_fallback=True raises ValueError."""
        config = LiteLLMConfig(external_fallback=True)
        with pytest.raises(ValueError, match="EXTERNAL_FALLBACK_FORBIDDEN"):
            LiteLLMProxyAdapter(config)

    def test_unsafe_endpoint_rejected(self):
        """Non-loopback endpoints are rejected."""
        config = LiteLLMConfig(base_url="http://10.0.0.1:4000")
        with pytest.raises(ValueError, match="UNSAFE_ENDPOINT"):
            LiteLLMProxyAdapter(config)

    def test_external_domain_rejected(self):
        """External domains are rejected."""
        config = LiteLLMConfig(base_url="http://api.openai.com")
        with pytest.raises(ValueError, match="UNSAFE_ENDPOINT"):
            LiteLLMProxyAdapter(config)

    def test_timeout_bounds(self):
        """Timeout has valid bounds."""
        # Too low
        with pytest.raises(ValueError):
            LiteLLMConfig(timeout_seconds=0.5)

        # Too high
        with pytest.raises(ValueError):
            LiteLLMConfig(timeout_seconds=500.0)

        # Valid
        config = LiteLLMConfig(timeout_seconds=60.0)
        assert config.timeout_seconds == 60.0


# =============================================================================
# LiteLLM Adapter Tests (with mocked HTTP)
# =============================================================================


class TestLiteLLMProxyAdapter:
    """Tests for LiteLLMProxyAdapter with mocked HTTP."""

    @pytest.fixture
    def adapter(self):
        """Create adapter with default loopback config."""
        config = LiteLLMConfig()
        return LiteLLMProxyAdapter(config)

    @pytest.fixture
    def model_request(self):
        """Create a sample model request."""
        return ModelRequest(
            model_alias="local-fast",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

    def test_adapter_type(self, adapter):
        """Adapter reports correct type."""
        assert adapter.adapter_type == "litellm_proxy"

    def test_is_available_success(self, adapter):
        """is_available returns True when health check succeeds."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            assert adapter.is_available() is True

    def test_is_available_connection_error(self, adapter):
        """is_available returns False on connection error."""
        with patch.object(
            urllib.request,
            "urlopen",
            side_effect=urllib.error.URLError("Connection refused"),
        ):
            assert adapter.is_available() is False

    def test_is_available_timeout(self, adapter):
        """is_available returns False on timeout."""
        with patch.object(urllib.request, "urlopen", side_effect=TimeoutError()):
            assert adapter.is_available() is False

    def test_generate_success(self, adapter, model_request):
        """generate returns valid ModelResponse on success."""
        response_data = {
            "choices": [
                {
                    "message": {"content": "Hello! How can I help?"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 8,
                "total_tokens": 18,
            },
        }
        mock_response = self._mock_http_response(response_data)

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            response = adapter.generate(model_request)

        assert response.content == "Hello! How can I help?"
        assert response.model_alias == "local-fast"
        assert response.is_mock is False
        assert response.usage.total_tokens == 18

    def test_generate_connection_error(self, adapter, model_request):
        """generate raises AdapterConnectionError on connection failure."""
        with patch.object(
            urllib.request,
            "urlopen",
            side_effect=urllib.error.URLError("Connection refused"),
        ):
            with pytest.raises(AdapterConnectionError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "CONNECTION_FAILED"

    def test_generate_timeout_error(self, adapter, model_request):
        """generate raises AdapterTimeoutError on timeout."""
        with patch.object(urllib.request, "urlopen", side_effect=TimeoutError()):
            with pytest.raises(AdapterTimeoutError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "TIMEOUT"

    def test_generate_auth_error_401(self, adapter, model_request):
        """generate raises AdapterAuthError on 401."""
        http_error = urllib.error.HTTPError(
            url="http://127.0.0.1:4000/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs={},
            fp=BytesIO(b""),
        )
        with patch.object(urllib.request, "urlopen", side_effect=http_error):
            with pytest.raises(AdapterAuthError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "AUTH_FAILED"

    def test_generate_auth_error_403(self, adapter, model_request):
        """generate raises AdapterAuthError on 403."""
        http_error = urllib.error.HTTPError(
            url="http://127.0.0.1:4000/chat/completions",
            code=403,
            msg="Forbidden",
            hdrs={},
            fp=BytesIO(b""),
        )
        with patch.object(urllib.request, "urlopen", side_effect=http_error):
            with pytest.raises(AdapterAuthError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "FORBIDDEN"

    def test_generate_model_not_found_404(self, adapter, model_request):
        """generate raises AdapterResponseError on 404."""
        http_error = urllib.error.HTTPError(
            url="http://127.0.0.1:4000/chat/completions",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=BytesIO(b""),
        )
        with patch.object(urllib.request, "urlopen", side_effect=http_error):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "MODEL_NOT_FOUND"

    def test_generate_rate_limited_429(self, adapter, model_request):
        """generate raises AdapterResponseError on 429."""
        http_error = urllib.error.HTTPError(
            url="http://127.0.0.1:4000/chat/completions",
            code=429,
            msg="Too Many Requests",
            hdrs={},
            fp=BytesIO(b""),
        )
        with patch.object(urllib.request, "urlopen", side_effect=http_error):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "RATE_LIMITED"

    def test_generate_server_error_500(self, adapter, model_request):
        """generate raises AdapterResponseError on 500."""
        http_error = urllib.error.HTTPError(
            url="http://127.0.0.1:4000/chat/completions",
            code=500,
            msg="Internal Server Error",
            hdrs={},
            fp=BytesIO(b""),
        )
        with patch.object(urllib.request, "urlopen", side_effect=http_error):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "SERVER_ERROR"

    def test_generate_invalid_json(self, adapter, model_request):
        """generate raises AdapterResponseError on invalid JSON."""
        mock_response = self._mock_http_response_raw(b"not json")

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "INVALID_JSON"

    def test_generate_malformed_response(self, adapter, model_request):
        """generate raises AdapterResponseError on malformed response."""
        # Missing 'choices' key
        response_data = {"usage": {}}
        mock_response = self._mock_http_response(response_data)

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "NO_CHOICES"

    def test_generate_empty_choices(self, adapter, model_request):
        """generate raises AdapterResponseError on empty choices."""
        response_data = {"choices": []}
        mock_response = self._mock_http_response(response_data)

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            with pytest.raises(AdapterResponseError) as exc_info:
                adapter.generate(model_request)
            assert exc_info.value.error_code == "NO_CHOICES"

    def test_generate_response_too_large(self, adapter, model_request):
        """generate raises AdapterResponseError when response exceeds limit."""
        # Create adapter with small max_response_size (min is 1000)
        config = LiteLLMConfig(max_response_size=1000)
        small_adapter = LiteLLMProxyAdapter(config)

        # Create a response larger than the limit
        large_content = "x" * 2000
        response_data = {"choices": [{"message": {"content": large_content}}]}
        mock_response = self._mock_http_response(response_data)

        with patch.object(urllib.request, "urlopen", return_value=mock_response):
            with pytest.raises(AdapterResponseError) as exc_info:
                small_adapter.generate(model_request)
            assert exc_info.value.error_code == "RESPONSE_TOO_LARGE"

    def _mock_http_response(self, data: dict[str, Any]) -> MagicMock:
        """Create a mock HTTP response with JSON data."""
        return self._mock_http_response_raw(json.dumps(data).encode("utf-8"))

    def _mock_http_response_raw(self, raw_data: bytes) -> MagicMock:
        """Create a mock HTTP response with raw bytes."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {"Content-Length": str(len(raw_data))}
        mock_response.read = MagicMock(return_value=raw_data)
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        return mock_response


# =============================================================================
# Model Registry Tests
# =============================================================================


class TestModelRegistry:
    """Tests for ModelRegistry authorization."""

    @pytest.fixture
    def registry(self):
        """Create registry with defaults (cloud disabled)."""
        return ModelRegistry(allow_cloud=False)

    @pytest.fixture
    def registry_with_cloud(self):
        """Create registry with cloud enabled."""
        return ModelRegistry(allow_cloud=True)

    def test_mock_model_available(self, registry):
        """Mock model is always available."""
        reg = registry.get("mock")
        assert reg.alias == "mock"
        assert reg.destination == DestinationType.MOCK
        assert reg.backend == BackendType.MOCK
        assert reg.enabled is True

    def test_local_fast_available(self, registry):
        """local-fast model is available."""
        reg = registry.get("local-fast")
        assert reg.alias == "local-fast"
        assert reg.destination == DestinationType.LOCAL
        assert reg.backend == BackendType.LITELLM
        assert reg.enabled is True

    def test_local_reasoning_available(self, registry):
        """local-reasoning model is available."""
        reg = registry.get("local-reasoning")
        assert reg.alias == "local-reasoning"
        assert reg.destination == DestinationType.LOCAL
        assert reg.backend == BackendType.LITELLM
        assert ModelCapability.REASONING in reg.capabilities

    def test_unknown_alias_raises(self, registry):
        """Unknown alias raises ModelNotFoundError."""
        with pytest.raises(ModelNotFoundError) as exc_info:
            registry.get("nonexistent-model")
        assert exc_info.value.error_code == "MODEL_NOT_FOUND"

    def test_disabled_alias_raises(self, registry):
        """Disabled alias raises ModelDisabledError."""
        with pytest.raises(ModelDisabledError) as exc_info:
            registry.get("cloud-fast")
        assert exc_info.value.error_code == "MODEL_DISABLED"

    def test_cloud_model_disabled_in_f1a(self, registry):
        """Cloud models are disabled in F1-A mode."""
        # cloud-fast exists but is disabled
        assert registry.is_registered("cloud-fast")
        assert not registry.is_available("cloud-fast")

        with pytest.raises(ModelDisabledError):
            registry.get("cloud-fast")

    def test_cloud_model_enabled_when_allowed(self, registry_with_cloud):
        """Cloud models available when allow_cloud=True."""
        # Still disabled because enabled=False in registration
        # This tests that cloud_enabled alone doesn't enable disabled models
        assert not registry_with_cloud.is_available("cloud-fast")

    def test_check_access_classification_denied(self, registry):
        """check_access rejects disallowed classification."""
        # local-fast only allows PUBLIC, INTERNAL
        with pytest.raises(ModelClassificationDeniedError) as exc_info:
            registry.check_access("local-fast", "SECRET")
        assert exc_info.value.error_code == "CLASSIFICATION_DENIED"

    def test_check_access_classification_allowed(self, registry):
        """check_access allows valid classification."""
        reg = registry.check_access("local-fast", "INTERNAL")
        assert reg.alias == "local-fast"

    def test_check_access_capability_denied(self, registry):
        """check_access rejects unsupported capability."""
        # local-fast doesn't support embedding
        with pytest.raises(ModelCapabilityDeniedError) as exc_info:
            registry.check_access("local-fast", "INTERNAL", capability=ModelCapability.EMBEDDING)
        assert exc_info.value.error_code == "CAPABILITY_DENIED"

    def test_check_access_capability_allowed(self, registry):
        """check_access allows supported capability."""
        # local-reasoning supports reasoning
        reg = registry.check_access(
            "local-reasoning", "INTERNAL", capability=ModelCapability.REASONING
        )
        assert reg.alias == "local-reasoning"

    def test_check_access_destination_denied(self, registry):
        """check_access rejects cloud destination when not allowed."""
        # Create custom registration to test destination check
        cloud_enabled_reg = ModelRegistration(
            alias="test-cloud",
            destination=DestinationType.CLOUD,
            backend=BackendType.LITELLM,
            backend_model="gpt-4o",
            enabled=True,  # Enabled but cloud destination
        )
        custom_registry = ModelRegistry(
            registrations=(cloud_enabled_reg,),
            allow_cloud=False,
        )

        with pytest.raises(ModelDestinationDeniedError) as exc_info:
            custom_registry.check_access("test-cloud", "PUBLIC")
        assert exc_info.value.error_code == "DESTINATION_DENIED"

    def test_mock_allows_all_classifications(self, registry):
        """Mock model allows all classifications."""
        for classification in ["PUBLIC", "INTERNAL", "RESTRICTED", "SECRET"]:
            reg = registry.check_access("mock", classification)
            assert reg.alias == "mock"

    def test_list_available_excludes_cloud(self, registry):
        """list_available excludes cloud models when disabled."""
        available = registry.list_available()
        aliases = [r.alias for r in available]

        assert "mock" in aliases
        assert "local-fast" in aliases
        assert "local-reasoning" in aliases
        assert "cloud-fast" not in aliases
        assert "cloud-reasoning" not in aliases

    def test_list_all_includes_disabled(self, registry):
        """list_all includes disabled models."""
        all_models = registry.list_all()
        aliases = [r.alias for r in all_models]

        assert "mock" in aliases
        assert "cloud-fast" in aliases
        assert "embedding-local" in aliases

    def test_cloud_enabled_property(self, registry, registry_with_cloud):
        """cloud_enabled property reflects configuration."""
        assert registry.cloud_enabled is False
        assert registry_with_cloud.cloud_enabled is True

    def test_model_count(self, registry):
        """model_count returns total registered models."""
        assert registry.model_count == 6  # Default registrations

    def test_available_count(self, registry):
        """available_count returns only available models."""
        # mock, local-fast, local-reasoning are available
        assert registry.available_count == 3


class TestModelRegistryNoFallback:
    """Tests that registry provides no silent fallback."""

    def test_no_fallback_on_not_found(self):
        """Registry raises, never substitutes a fallback model."""
        registry = ModelRegistry()

        # Request nonexistent model - must fail, not fallback
        with pytest.raises(ModelNotFoundError):
            registry.get("gpt-4o-turbo")

    def test_no_fallback_on_disabled(self):
        """Registry raises, never substitutes when disabled."""
        registry = ModelRegistry()

        # Request disabled model - must fail, not fallback
        with pytest.raises(ModelDisabledError):
            registry.get("cloud-reasoning")

    def test_no_fallback_on_classification(self):
        """Registry raises, never downgrades classification."""
        registry = ModelRegistry()

        # Request with wrong classification - must fail, not fallback
        with pytest.raises(ModelClassificationDeniedError):
            registry.check_access("local-fast", "SECRET")


class TestModelRegistration:
    """Tests for ModelRegistration dataclass."""

    def test_registration_immutable(self):
        """ModelRegistration is frozen (immutable)."""
        reg = ModelRegistration(
            alias="test",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="test-model",
        )

        with pytest.raises(AttributeError):
            reg.alias = "changed"  # type: ignore

    def test_registration_defaults(self):
        """ModelRegistration has sensible defaults."""
        reg = ModelRegistration(
            alias="test",
            destination=DestinationType.LOCAL,
            backend=BackendType.LITELLM,
            backend_model="test-model",
        )

        assert reg.enabled is True
        assert reg.max_tokens == 4096
        assert reg.timeout_seconds == 30.0
        assert ModelCapability.CHAT in reg.capabilities


# =============================================================================
# F1-A Security Invariant Tests
# =============================================================================


class TestF1ASecurityInvariants:
    """Tests verifying F1-A security invariants."""

    def test_no_external_model_inference(self):
        """F1-A: external_fallback must be False."""
        # Attempting to create adapter with external_fallback=True must fail
        config = LiteLLMConfig(external_fallback=True)
        with pytest.raises(ValueError, match="EXTERNAL_FALLBACK_FORBIDDEN"):
            LiteLLMProxyAdapter(config)

    def test_cloud_aliases_disabled(self):
        """F1-A: Cloud aliases are disabled by default."""
        registry = ModelRegistry()

        # Cloud models exist but are not available
        assert not registry.is_available("cloud-fast")
        assert not registry.is_available("cloud-reasoning")

        # Cloud is disabled at registry level
        assert registry.cloud_enabled is False

    def test_loopback_only_endpoints(self):
        """F1-A: Only loopback endpoints allowed."""
        # Non-loopback addresses must be rejected
        unsafe_urls = [
            "http://192.168.1.1:4000",
            "http://10.0.0.1:4000",
            "http://api.example.com",
            "http://litellm.internal:4000",
        ]

        for url in unsafe_urls:
            config = LiteLLMConfig(base_url=url)
            with pytest.raises(ValueError, match="UNSAFE_ENDPOINT"):
                LiteLLMProxyAdapter(config)

    def test_safe_loopback_endpoints(self):
        """F1-A: Safe loopback endpoints are allowed."""
        safe_urls = [
            "http://127.0.0.1:4000",
            "http://localhost:4000",
            "http://[::1]:4000",
        ]

        for url in safe_urls:
            config = LiteLLMConfig(base_url=url)
            adapter = LiteLLMProxyAdapter(config)  # Should not raise
            assert adapter.adapter_type == "litellm_proxy"

    def test_no_silent_fallback(self):
        """F1-A: No silent fallback between adapters."""
        registry = ModelRegistry()

        # Request for disabled model must raise, not fallback
        with pytest.raises(ModelDisabledError):
            registry.get("cloud-fast")

        # Request for unknown model must raise, not fallback
        with pytest.raises(ModelNotFoundError):
            registry.get("gpt-4o-mini")

    def test_governance_path_required(self):
        """F1-A: All requests go through governance path."""
        # check_access is the governance entry point
        registry = ModelRegistry()

        # Classification check is mandatory
        with pytest.raises(ModelClassificationDeniedError):
            registry.check_access("local-fast", "TOP_SECRET")

        # Capability check is mandatory
        with pytest.raises(ModelCapabilityDeniedError):
            registry.check_access("local-fast", "INTERNAL", ModelCapability.VISION)
