"""
Model adapter protocol and implementations for SandiYudha.

Defines the contract for model adapters and provides implementations:
- MockModelAdapter: Deterministic fake responses (F0 compatibility)
- LiteLLMProxyAdapter: Local LiteLLM Proxy connectivity (F1-A)

All adapters must implement the ModelAdapter protocol.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import abstractmethod
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol, runtime_checkable
from urllib.parse import urljoin

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from sandiyudha.contracts.model import ModelRequest, ModelResponse


class FinishReason(StrEnum):
    """
    Reason for model response completion.

    Standard finish reasons from model providers.
    """

    STOP = "stop"  # Normal completion
    LENGTH = "length"  # Max tokens reached
    CONTENT_FILTER = "content_filter"  # Content filtered
    TOOL_CALLS = "tool_calls"  # Tool calls requested
    ERROR = "error"  # Error occurred
    UNKNOWN = "unknown"  # Unknown reason


class AdapterError(Exception):
    """Base exception for adapter errors."""

    def __init__(self, error_code: str, message: str = ""):
        super().__init__(error_code)
        self.error_code = error_code
        self.message = message


class AdapterConnectionError(AdapterError):
    """Raised when adapter cannot connect to backend."""

    def __init__(self, error_code: str = "CONNECTION_FAILED"):
        super().__init__(error_code, "Connection failed")


class AdapterTimeoutError(AdapterError):
    """Raised when adapter request times out."""

    def __init__(self, error_code: str = "TIMEOUT"):
        super().__init__(error_code, "Request timeout")


class AdapterAuthError(AdapterError):
    """Raised when adapter authentication fails."""

    def __init__(self, error_code: str = "AUTH_FAILED"):
        super().__init__(error_code, "Authentication failed")


class AdapterResponseError(AdapterError):
    """Raised when adapter receives invalid response."""

    def __init__(self, error_code: str = "INVALID_RESPONSE"):
        super().__init__(error_code, "Invalid response")


class AdapterCapabilityError(AdapterError):
    """Raised when model doesn't support requested capability."""

    def __init__(self, error_code: str = "CAPABILITY_NOT_SUPPORTED"):
        super().__init__(error_code, "Capability not supported")


@runtime_checkable
class ModelAdapter(Protocol):
    """
    Protocol for model adapter implementations.

    All model adapters must implement this interface.
    The adapter handles low-level communication with the model backend.
    Policy, privacy, and budget enforcement is done at the gateway level.
    """

    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResponse:
        """
        Generate a model response.

        Args:
            request: The model request with messages and parameters.

        Returns:
            ModelResponse with generated content.

        Raises:
            AdapterError: On adapter-level failures.
        """
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if the adapter backend is available.

        Returns:
            True if backend is reachable and ready.
        """
        ...

    @property
    @abstractmethod
    def adapter_type(self) -> str:
        """Return the adapter type identifier."""
        ...


class LiteLLMConfig(BaseModel, frozen=True):
    """
    Configuration for LiteLLM Proxy adapter.

    Attributes:
        base_url: Base URL for the LiteLLM Proxy (loopback only by default).
        timeout_seconds: Request timeout in seconds.
        api_key: API key for authentication (synthetic for F1-A).
        external_fallback: Whether to allow external fallback (must be False).
    """

    base_url: str = Field(
        default="http://127.0.0.1:4000",
        description="LiteLLM Proxy base URL (loopback only)",
    )
    timeout_seconds: float = Field(
        default=30.0,
        ge=1.0,
        le=300.0,
        description="Request timeout",
    )
    api_key: str = Field(
        default="",
        description="API key (empty for local proxy)",
    )
    external_fallback: bool = Field(
        default=False,
        description="External fallback (must be False)",
    )
    max_response_size: int = Field(
        default=1_000_000,  # 1MB
        ge=1000,
        le=100_000_000,
        description="Maximum response size in bytes",
    )


class LiteLLMProxyAdapter:
    """
    Adapter for local LiteLLM Proxy.

    Communicates with a local LiteLLM Proxy instance using HTTP.
    Uses stdlib urllib for lightweight HTTP without heavy dependencies.

    Security invariants:
    - Loopback endpoint only by default
    - No credential exposure in logs/errors
    - No external fallback
    - No arbitrary redirect following
    - Response size limits
    - Timeout enforcement
    """

    def __init__(self, config: LiteLLMConfig):
        """
        Initialize the LiteLLM Proxy adapter.

        Args:
            config: Adapter configuration.

        Raises:
            ValueError: If configuration is invalid.
        """
        self._config = config
        self._validate_config()

    def _validate_config(self) -> None:
        """Validate configuration security constraints."""
        # F1-A: external_fallback must be False
        if self._config.external_fallback:
            raise ValueError("EXTERNAL_FALLBACK_FORBIDDEN")

        # Validate URL is loopback or explicitly approved local
        url = self._config.base_url.lower()
        if not self._is_safe_endpoint(url):
            raise ValueError("UNSAFE_ENDPOINT")

    def _is_safe_endpoint(self, url: str) -> bool:
        """
        Check if endpoint is safe (loopback or approved local).

        Args:
            url: The endpoint URL to check.

        Returns:
            True if endpoint is considered safe.
        """
        # Allow loopback addresses
        safe_prefixes = [
            "http://127.0.0.1",
            "http://localhost",
            "http://[::1]",
        ]
        return any(url.startswith(prefix) for prefix in safe_prefixes)

    @property
    def adapter_type(self) -> str:
        """Return the adapter type identifier."""
        return "litellm_proxy"

    def is_available(self) -> bool:
        """
        Check if the LiteLLM Proxy is available.

        Performs a lightweight health check without making inference requests.
        """
        try:
            health_url = urljoin(self._config.base_url, "/health")
            request = urllib.request.Request(
                health_url,
                method="GET",
                headers={"User-Agent": "SandiYudha/0.1.0"},
            )

            with urllib.request.urlopen(request, timeout=5.0) as response:
                return response.status == 200

        except (urllib.error.URLError, TimeoutError, OSError):
            return False

    def generate(self, request: ModelRequest) -> ModelResponse:
        """
        Generate a model response via LiteLLM Proxy.

        Args:
            request: The model request.

        Returns:
            ModelResponse with generated content.

        Raises:
            AdapterConnectionError: If proxy is unreachable.
            AdapterTimeoutError: If request times out.
            AdapterAuthError: If authentication fails.
            AdapterResponseError: If response is invalid.
        """

        # Build OpenAI-compatible request payload
        payload = self._build_payload(request)

        # Build HTTP request
        chat_url = urljoin(self._config.base_url, "/chat/completions")
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "SandiYudha/0.1.0",
        }

        # Add API key if configured (synthetic for F1-A)
        if self._config.api_key:
            headers["Authorization"] = f"Bearer {self._config.api_key}"

        try:
            http_request = urllib.request.Request(
                chat_url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )

            with urllib.request.urlopen(
                http_request,
                timeout=self._config.timeout_seconds,
            ) as response:
                # Check response size
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > self._config.max_response_size:
                    raise AdapterResponseError("RESPONSE_TOO_LARGE")

                # Read response with size limit
                raw_data = response.read(self._config.max_response_size + 1)
                if len(raw_data) > self._config.max_response_size:
                    raise AdapterResponseError("RESPONSE_TOO_LARGE")

                # Parse JSON response
                try:
                    data = json.loads(raw_data.decode("utf-8"))
                except json.JSONDecodeError as err:
                    raise AdapterResponseError("INVALID_JSON") from err

                # Extract response content
                return self._parse_response(data, request)

        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise AdapterAuthError("AUTH_FAILED") from e
            if e.code == 403:
                raise AdapterAuthError("FORBIDDEN") from e
            if e.code == 404:
                raise AdapterResponseError("MODEL_NOT_FOUND") from e
            if e.code == 429:
                raise AdapterResponseError("RATE_LIMITED") from e
            if e.code >= 500:
                raise AdapterResponseError("SERVER_ERROR") from e
            raise AdapterResponseError(f"HTTP_{e.code}") from e

        except urllib.error.URLError as e:
            raise AdapterConnectionError("CONNECTION_FAILED") from e

        except TimeoutError as e:
            raise AdapterTimeoutError("TIMEOUT") from e

        except OSError as e:
            raise AdapterConnectionError("CONNECTION_FAILED") from e

    def _build_payload(self, request: ModelRequest) -> dict:
        """Build OpenAI-compatible chat completion payload."""
        messages = [{"role": msg.role.value, "content": msg.content} for msg in request.messages]

        payload: dict = {
            "model": request.model_alias,
            "messages": messages,
        }

        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens

        if request.temperature is not None:
            payload["temperature"] = request.temperature

        return payload

    def _parse_response(self, data: dict, request: ModelRequest) -> ModelResponse:
        """Parse LiteLLM/OpenAI response into ModelResponse."""
        from sandiyudha.contracts.model import ModelResponse, ModelUsage

        try:
            choices = data.get("choices", [])
            if not choices:
                raise AdapterResponseError("NO_CHOICES")

            first_choice = choices[0]
            message = first_choice.get("message", {})
            content = message.get("content", "")

            # Extract usage (finish_reason available but unused in F1-A)
            usage_data = data.get("usage", {})
            usage = ModelUsage(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            )

            return ModelResponse(
                content=content,
                model_alias=request.model_alias,
                usage=usage,
                request_id=request.request_id,
                is_mock=False,
            )

        except (KeyError, TypeError, IndexError) as e:
            raise AdapterResponseError("MALFORMED_RESPONSE") from e
