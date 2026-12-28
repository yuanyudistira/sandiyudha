"""
Model gateway contracts for SandiYudha.

Defines model request/response structures and the ModelGateway protocol.
All model access must go through the policy-aware gateway.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, Field

from sandiyudha.contracts.privacy import Classification  # noqa: TC001 - Pydantic needs at runtime


class ModelCapability(StrEnum):
    """
    Model capabilities for feature detection.
    """

    CHAT = "chat"  # Basic chat completion
    REASONING = "reasoning"  # Advanced reasoning
    EMBEDDING = "embedding"  # Text embeddings
    VISION = "vision"  # Image understanding
    FUNCTION_CALL = "function_call"  # Function/tool calling


class MessageRole(StrEnum):
    """
    Message role in a conversation.

    Standard roles for model interactions.
    """

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class Message(BaseModel, frozen=True):
    """
    A message in a model conversation.

    Attributes:
        role: Message role (system, user, assistant).
        content: Message content (must not contain raw secrets).
    """

    role: MessageRole = Field(..., description="Message role")
    content: str = Field(..., description="Message content")


class ModelRequest(BaseModel, frozen=True):
    """
    Request to the model gateway.

    Contains the model alias, messages, purpose, and classification.
    Classification is provided by trusted context, not user input.

    Attributes:
        model_alias: Alias for the model to use (e.g., "mock", "default").
        messages: List of messages for the model.
        purpose: Purpose of the request (for audit and policy).
        classification: Data classification (from trusted context).
        request_id: Unique request identifier.
        max_tokens: Maximum tokens in response (optional).
        temperature: Sampling temperature (optional).
    """

    model_alias: str = Field(..., min_length=1, description="Model alias")
    capability: ModelCapability = ModelCapability.CHAT
    messages: list[Message] = Field(..., min_length=1, description="Conversation messages")
    purpose: str = Field(..., min_length=1, description="Request purpose")
    classification: Classification = Field(..., description="Data classification")
    request_id: str = Field(default="", description="Request identifier")
    max_tokens: int | None = Field(default=None, ge=1, description="Max response tokens")
    temperature: float | None = Field(default=None, ge=0.0, le=2.0, description="Temperature")


class ModelUsage(BaseModel, frozen=True):
    """
    Token usage metadata from model response.

    Attributes:
        prompt_tokens: Tokens in the prompt.
        completion_tokens: Tokens in the completion.
        total_tokens: Total tokens used.
    """

    prompt_tokens: int = Field(default=0, ge=0, description="Prompt tokens")
    completion_tokens: int = Field(default=0, ge=0, description="Completion tokens")
    total_tokens: int = Field(default=0, ge=0, description="Total tokens")


class ModelResponse(BaseModel, frozen=True):
    """
    Response from the model gateway.

    Contains the model's response content and usage metadata.

    Attributes:
        content: Response content from the model.
        model_alias: Alias of model that generated response.
        usage: Token usage metadata.
        request_id: Original request identifier.
        is_mock: Whether this is a mock response.
    """

    content: str = Field(..., description="Response content")
    model_alias: str = Field(..., description="Model alias used")
    usage: ModelUsage = Field(default_factory=ModelUsage, description="Token usage")
    request_id: str = Field(default="", description="Request identifier")
    is_mock: bool = Field(default=False, description="Is mock response")

    @classmethod
    def mock_response(cls, content: str, request_id: str = "") -> ModelResponse:
        """Create a mock response."""
        return cls(
            content=content,
            model_alias="mock",
            usage=ModelUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30),
            request_id=request_id,
            is_mock=True,
        )


class ModelGateway(Protocol):
    """
    Protocol for model gateway implementations.

    The gateway enforces policy, privacy, and routing for all model requests.
    No direct model SDK calls should bypass the gateway.
    """

    def generate(self, request: ModelRequest, run_id: str) -> ModelResponse:
        """
        Generate a model response.

        Args:
            request: The model request.
            run_id: The run identifier (for audit and limits).

        Returns:
            ModelResponse with generated content.

        Raises:
            Various exceptions for policy denial, privacy failure, etc.
        """
        ...

    def is_model_available(self, model_alias: str) -> bool:
        """Check if a model alias is available."""
        ...

    @property
    def available_models(self) -> list[str]:
        """List available model aliases."""
        ...
