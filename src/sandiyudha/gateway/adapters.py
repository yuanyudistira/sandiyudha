"""
Model adapter protocol and implementations for SandiYudha.

Defines the contract for model adapters and provides implementations:
- MockModelAdapter: Deterministic fake responses (F0 compatibility)
- LiteLLMProxyAdapter: Local LiteLLM Proxy connectivity (F1-A)

All adapters must implement the ModelAdapter protocol.
"""

from __future__ import annotations

import http.client
import json
import socket
import time
from abc import abstractmethod
from contextlib import suppress
from enum import StrEnum
from threading import Timer
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from pydantic import BaseModel, Field, ValidationError

from sandiyudha.gateway.endpoint import validate_loopback_endpoint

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


class LiteLLMConfig(BaseModel, frozen=True, strict=True, hide_input_in_errors=True):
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
        repr=False,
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


def validate_proxy_config(config: LiteLLMConfig) -> tuple[str, int]:
    """Validate even instances constructed or copied without Pydantic checks."""
    try:
        config = LiteLLMConfig.model_validate(config.model_dump())
    except ValidationError:
        raise ValueError("INVALID_PROXY_CONFIG") from None
    if config.external_fallback:
        raise ValueError("EXTERNAL_FALLBACK_FORBIDDEN")
    if config.api_key and any(not 33 <= ord(char) <= 126 for char in config.api_key):
        raise ValueError("INVALID_PROXY_CREDENTIAL")
    if len(config.api_key) > 256:
        raise ValueError("INVALID_PROXY_CREDENTIAL")
    return validate_loopback_endpoint(config.base_url)


class LiteLLMProxyAdapter:
    """Bounded, direct HTTP to the configured literal loopback origin."""

    MAX_REQUEST_BYTES = 16_384

    def __init__(self, config: LiteLLMConfig):
        self._host, self._port = validate_proxy_config(config)
        self._timeout = config.timeout_seconds
        self._max_response_size = config.max_response_size
        self._api_key = config.api_key

    @property
    def adapter_type(self) -> str:
        return "litellm_proxy"

    def is_available(self) -> bool:
        """Probe the liveness route, which does not request model inference."""
        try:
            self._exchange("GET", "/health/liveliness", min(5.0, self._timeout))
        except AdapterError:
            return False
        return True

    def generate(
        self, request: ModelRequest, *, timeout_seconds: float | None = None
    ) -> ModelResponse:
        if sum(len(message.content) for message in request.messages) > self.MAX_REQUEST_BYTES:
            raise AdapterResponseError("REQUEST_TOO_LARGE")
        payload = {
            "model": request.model_alias,
            "messages": [
                {"role": msg.role.value, "content": msg.content} for msg in request.messages
            ],
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        try:
            body = json.dumps(payload, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError):
            raise AdapterResponseError("INVALID_REQUEST") from None
        if len(body) > self.MAX_REQUEST_BYTES:
            raise AdapterResponseError("REQUEST_TOO_LARGE")

        timeout = self._timeout if timeout_seconds is None else min(self._timeout, timeout_seconds)
        raw = self._exchange("POST", "/chat/completions", timeout, body)
        try:
            data = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=self._unique_fields,
                parse_constant=self._invalid_constant,
            )
        except (UnicodeError, ValueError, RecursionError):
            raise AdapterResponseError("INVALID_JSON") from None
        return self._parse_response(data, request)

    def _exchange(self, method: str, path: str, timeout: float, body: bytes | None = None) -> bytes:
        # http.client performs one exchange and has no proxy or redirect discovery.
        if timeout <= 0:
            raise AdapterTimeoutError()
        deadline = time.monotonic() + timeout
        headers = {"Connection": "close", "Accept-Encoding": "identity"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        connection = http.client.HTTPConnection(self._host, self._port, timeout=timeout)
        connection.auto_open = (
            0  # The already connected, address-family-pinned socket is mandatory.
        )
        family = socket.AF_INET6 if self._host == "::1" else socket.AF_INET
        with socket.socket(family, socket.SOCK_STREAM) as transport:
            transport.settimeout(timeout)
            timer = Timer(timeout, self._interrupt, args=(transport,))
            timer.daemon = True
            timer.start()
            try:
                transport.connect((self._host, self._port))
                connection.sock = transport
                connection.request(method, path, body=body, headers=headers)
                with connection.getresponse() as response:
                    result = self._read_response(response)
                if time.monotonic() >= deadline:
                    raise AdapterTimeoutError()
                return result
            except TimeoutError:
                raise AdapterTimeoutError() from None
            except (http.client.HTTPException, OSError) as error:
                if time.monotonic() >= deadline:
                    raise AdapterTimeoutError() from None
                if isinstance(error, http.client.RemoteDisconnected):
                    raise AdapterConnectionError() from None
                if isinstance(error, http.client.HTTPException):
                    raise AdapterResponseError("MALFORMED_HTTP") from None
                raise AdapterConnectionError() from None
            finally:
                timer.cancel()
                connection.close()

    @staticmethod
    def _interrupt(transport: socket.socket) -> None:
        with suppress(OSError):
            transport.shutdown(socket.SHUT_RDWR)

    def _read_response(self, response: http.client.HTTPResponse) -> bytes:
        if response.status in (401, 403):
            raise AdapterAuthError()
        if 300 <= response.status < 400:
            raise AdapterResponseError("REDIRECT_DENIED")
        if response.status != 200:
            raise AdapterResponseError("HTTP_ERROR")
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise AdapterResponseError("UNSUPPORTED_CONTENT_ENCODING")
        lengths = response.headers.get_all("Content-Length", [])
        transfer = response.headers.get_all("Transfer-Encoding", [])
        if len(lengths) > 1 or (transfer and (lengths or transfer != ["chunked"])):
            raise AdapterResponseError("INVALID_LENGTH")
        if lengths:
            length = lengths[0]
            if not length.isascii() or not length.isdecimal() or len(length) > 12:
                raise AdapterResponseError("INVALID_LENGTH")
            if int(length) > self._max_response_size:
                raise AdapterResponseError("RESPONSE_TOO_LARGE")
        raw = response.read(self._max_response_size + 1)
        if len(raw) > self._max_response_size:
            raise AdapterResponseError("RESPONSE_TOO_LARGE")
        if lengths and len(raw) != int(lengths[0]):
            raise AdapterResponseError("INCOMPLETE_RESPONSE")
        return raw

    @staticmethod
    def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("DUPLICATE_JSON_FIELD")
        return fields

    @staticmethod
    def _invalid_constant(value: str) -> None:
        raise ValueError("NONFINITE_JSON_VALUE")

    def _parse_response(self, data: object, request: ModelRequest) -> ModelResponse:
        from sandiyudha.contracts.model import ModelResponse, ModelUsage

        if not isinstance(data, dict) or not isinstance(data.get("choices"), list):
            raise AdapterResponseError("MALFORMED_RESPONSE")
        choices = data["choices"]
        if len(choices) != 1 or not isinstance(choices[0], dict):
            raise AdapterResponseError("MALFORMED_RESPONSE")
        choice = choices[0]
        if choice.get("finish_reason") != FinishReason.STOP:
            raise AdapterResponseError("UNSUPPORTED_FINISH_REASON")
        message = choice.get("message")
        if (
            not isinstance(message, dict)
            or message.get("role") != "assistant"
            or not isinstance(message.get("content"), str)
            or not message["content"].strip()
            or any(
                message.get(key) is not None for key in ("tool_calls", "function_call", "refusal")
            )
        ):
            raise AdapterResponseError("MALFORMED_RESPONSE")
        try:
            raw_usage = data["usage"]
            usage = ModelUsage.model_validate(raw_usage, strict=True)
            if (
                not {"prompt_tokens", "completion_tokens", "total_tokens"} <= raw_usage.keys()
                or usage.total_tokens != usage.prompt_tokens + usage.completion_tokens
                or (request.max_tokens is not None and usage.completion_tokens > request.max_tokens)
            ):
                raise AdapterResponseError("INVALID_USAGE")
        except (KeyError, ValidationError):
            raise AdapterResponseError("INVALID_USAGE") from None
        return ModelResponse(
            content=message["content"],
            model_alias=request.model_alias,
            usage=usage,
            request_id=request.request_id,
            is_mock=False,
        )
