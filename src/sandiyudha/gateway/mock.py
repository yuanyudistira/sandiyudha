"""
Mock model adapter for SandiYudha.

Provides deterministic fake model responses for F0 testing.
No network calls, no real model inference.
"""

from __future__ import annotations

from sandiyudha.contracts.model import ModelRequest, ModelResponse, ModelUsage


class MockModelAdapter:
    """
    Mock model adapter for F0.

    Returns deterministic fake responses without network access.
    For testing and development only.

    SECURITY INVARIANTS:
    - No network calls
    - No external API access
    - Deterministic responses
    """

    def __init__(self):
        """Initialize the mock model adapter."""
        pass

    def generate(self, request: ModelRequest) -> ModelResponse:
        """
        Generate a deterministic mock response.

        Args:
            request: The model request.

        Returns:
            Mock model response.
        """
        # Extract the last user message for context
        last_message = ""
        for msg in reversed(request.messages):
            if msg.role.value == "user":
                last_message = msg.content
                break

        # Generate deterministic mock response
        response_content = self._generate_mock_content(last_message, request.purpose)

        return ModelResponse(
            content=response_content,
            model_alias="mock",
            usage=ModelUsage(
                prompt_tokens=len(last_message.split()) * 2,
                completion_tokens=len(response_content.split()) * 2,
                total_tokens=(len(last_message.split()) + len(response_content.split())) * 2,
            ),
            request_id=request.request_id,
            is_mock=True,
        )

    def _generate_mock_content(self, user_message: str, purpose: str) -> str:
        """
        Generate mock response content.

        Returns predictable responses based on input patterns.
        """
        user_lower = user_message.lower()

        # Pattern-based responses for testing
        if "hello" in user_lower or "hi" in user_lower:
            return (
                "Hello! I am the SandiYudha mock model. "
                "I provide deterministic responses for testing."
            )

        if "count" in user_lower or "length" in user_lower:
            # Count words in the message
            word_count = len(user_message.split())
            return f"The message contains {word_count} words."

        if "echo" in user_lower:
            # Echo back the input
            return f"[MOCK ECHO] {user_message}"

        if "error" in user_lower:
            # Simulate an error response for testing
            return "[MOCK ERROR] Simulated error response for testing purposes."

        # Default response
        truncated = user_message[:50] + ("..." if len(user_message) > 50 else "")
        return (
            f"[MOCK RESPONSE] Received: '{truncated}' for purpose: {purpose}. "
            "This is a mock response from SandiYudha F0 development mode."
        )

    def is_available(self) -> bool:
        """Check if the mock model is available."""
        return True
