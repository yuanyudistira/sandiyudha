"""
Synthetic PII test fixtures for protected HTTP mission testing.

Contains synthetic sensitive data for testing privacy protection.
All values are fake/synthetic and safe for testing purposes.

FEAT-003: These fixtures support the end-to-end protected HTTP mission test.
"""

from __future__ import annotations

from sandiyudha.contracts.model import Message, MessageRole

# =============================================================================
# Synthetic PII Values (safe for testing)
# =============================================================================

# Synthetic Indonesian NIK (Nomor Induk Kependudukan) - 16 digits
# Format: PPRRKKDDMMYYNNNS where PP=province, RR=regency, KK=subdistrict
SYNTHETIC_NIK = "3171231505950001"

# Synthetic email addresses
SYNTHETIC_EMAIL = "synthetic.person@test.local"
SYNTHETIC_EMAIL_2 = "another.synthetic@test.local"

# Synthetic phone number (Indonesian format)
SYNTHETIC_PHONE = "+628123456789"

# =============================================================================
# Canary Values (MUST NOT leak to HTTP payload, logs, or any output)
# =============================================================================

# These canary values are used to verify that sensitive data never reaches
# the HTTP receiver, logs, audit events, or any other output surface.
# Tests MUST assert that these values are NEVER present in any output.

CANARY_EMAIL = "canary.secret@leak.test"
CANARY_NIK = "3171239999990001"
CANARY_PHONE = "+628999999999"

# Combined list for verification
ALL_CANARIES = frozenset({CANARY_EMAIL, CANARY_NIK, CANARY_PHONE})

# =============================================================================
# Expected Redaction Markers
# =============================================================================

# These markers should appear in protected output where PII was redacted
REDACTION_MARKER_EMAIL = "[EMAIL_REDACTED]"
REDACTION_MARKER_NIK = "[NIK_REDACTED]"
REDACTION_MARKER_PHONE = "[PHONE_REDACTED]"

ALL_EXPECTED_MARKERS = frozenset(
    {
        REDACTION_MARKER_EMAIL,
        REDACTION_MARKER_NIK,
        REDACTION_MARKER_PHONE,
    }
)

# =============================================================================
# Multi-Role Message Fixtures
# =============================================================================


def create_multi_role_messages_with_pii() -> list[Message]:
    """
    Create a list of messages with synthetic PII across multiple roles.

    Returns messages with system, user, and assistant roles, each containing
    synthetic sensitive data that should be redacted by the privacy adapter.

    Returns:
        List of Message objects with synthetic PII across all supported roles.
    """
    return [
        Message(
            role=MessageRole.SYSTEM,
            content=(
                f"You are a helpful assistant. The user's email is {SYNTHETIC_EMAIL}. "
                f"Their ID number is {SYNTHETIC_NIK}. Keep this confidential."
            ),
        ),
        Message(
            role=MessageRole.USER,
            content=(
                f"My phone number is {SYNTHETIC_PHONE}. "
                f"Please contact me at {SYNTHETIC_EMAIL_2} if needed. "
                "Can you help me with my account?"
            ),
        ),
        Message(
            role=MessageRole.ASSISTANT,
            content=(
                f"I see your records show NIK {SYNTHETIC_NIK}. "
                "I'll help you with your account inquiry."
            ),
        ),
    ]


def create_messages_with_canaries() -> list[Message]:
    """
    Create messages containing canary values that MUST NOT leak.

    These messages are used in tests to verify that the canary values
    never appear in HTTP payloads, logs, or any other output surface.

    Returns:
        List of Message objects containing canary values.
    """
    return [
        Message(
            role=MessageRole.SYSTEM,
            content=f"User email: {CANARY_EMAIL}. User ID: {CANARY_NIK}.",
        ),
        Message(
            role=MessageRole.USER,
            content=f"My phone is {CANARY_PHONE}. Please help me.",
        ),
    ]


def create_mixed_pii_and_canary_messages() -> list[Message]:
    """
    Create messages with both synthetic PII and canary values.

    This fixture combines regular synthetic PII with canary values
    to test that:
    1. PII is properly redacted
    2. Canary values never appear in output
    3. All message roles are preserved

    Returns:
        List of Message objects with mixed PII and canaries.
    """
    return [
        Message(
            role=MessageRole.SYSTEM,
            content=(
                f"User profile: email={CANARY_EMAIL}, NIK={CANARY_NIK}, "
                f"secondary_email={SYNTHETIC_EMAIL}."
            ),
        ),
        Message(
            role=MessageRole.USER,
            content=(
                f"Contact me at {SYNTHETIC_PHONE} or {CANARY_PHONE}. "
                "I need help updating my information."
            ),
        ),
        Message(
            role=MessageRole.ASSISTANT,
            content=f"I found your record with NIK {SYNTHETIC_NIK}. How can I help?",
        ),
    ]


# =============================================================================
# Input Data Fixtures
# =============================================================================

PROTECTED_PROXY_INPUT = {
    "text": "Process protected mission with synthetic PII data.",
    "include_canaries": True,
    "metadata": {
        "source": "test_fixture",
        "synthetic": True,
        "purpose": "protected_http_mission_test",
    },
}

# Simple fixture without canaries for basic testing
BASIC_PII_INPUT = {
    "text": f"User email: {SYNTHETIC_EMAIL}, NIK: {SYNTHETIC_NIK}, phone: {SYNTHETIC_PHONE}",
    "metadata": {
        "source": "test_fixture",
        "synthetic": True,
    },
}

# =============================================================================
# Verification Helpers
# =============================================================================


def assert_no_canary_in_text(text: str, canaries: frozenset[str] | None = None) -> None:
    """
    Assert that no canary values appear in the given text.

    Args:
        text: Text to check for canary values.
        canaries: Set of canary values to check. Defaults to ALL_CANARIES.

    Raises:
        AssertionError: If any canary value is found in the text.
    """
    canaries = canaries or ALL_CANARIES
    for canary in canaries:
        assert canary not in text, f"Canary value '{canary[:8]}...' leaked to output"


def assert_redaction_markers_present(
    text: str, expected_markers: frozenset[str] | None = None
) -> None:
    """
    Assert that expected redaction markers are present in the text.

    Args:
        text: Text to check for redaction markers.
        expected_markers: Markers that should be present. Defaults to ALL_EXPECTED_MARKERS.

    Raises:
        AssertionError: If any expected marker is missing.
    """
    expected_markers = expected_markers or ALL_EXPECTED_MARKERS
    for marker in expected_markers:
        assert marker in text, f"Expected redaction marker '{marker}' not found"


def assert_message_roles_preserved(
    original_messages: list[Message],
    protected_payload: dict,
) -> None:
    """
    Assert that message roles and order are preserved in protected payload.

    Args:
        original_messages: Original messages sent to the gateway.
        protected_payload: Payload received by HTTP endpoint.

    Raises:
        AssertionError: If roles or order don't match.
    """
    payload_messages = protected_payload.get("messages", [])
    assert len(payload_messages) == len(original_messages), (
        f"Message count mismatch: {len(payload_messages)} != {len(original_messages)}"
    )
    for i, (orig, prot) in enumerate(zip(original_messages, payload_messages, strict=True)):
        assert prot.get("role") == orig.role.value, (
            f"Role mismatch at index {i}: {prot.get('role')} != {orig.role.value}"
        )


def fixture_contains_all_message_roles(messages: list[Message]) -> bool:
    """
    Check if messages contain all supported roles (system, user, assistant).

    Args:
        messages: List of messages to check.

    Returns:
        True if all three roles are present.
    """
    roles = {msg.role for msg in messages}
    required_roles = {MessageRole.SYSTEM, MessageRole.USER, MessageRole.ASSISTANT}
    return required_roles.issubset(roles)


__all__ = [
    "ALL_CANARIES",
    "ALL_EXPECTED_MARKERS",
    "BASIC_PII_INPUT",
    "CANARY_EMAIL",
    "CANARY_NIK",
    "CANARY_PHONE",
    "PROTECTED_PROXY_INPUT",
    "REDACTION_MARKER_EMAIL",
    "REDACTION_MARKER_NIK",
    "REDACTION_MARKER_PHONE",
    "SYNTHETIC_EMAIL",
    "SYNTHETIC_EMAIL_2",
    "SYNTHETIC_NIK",
    "SYNTHETIC_PHONE",
    "assert_message_roles_preserved",
    "assert_no_canary_in_text",
    "assert_redaction_markers_present",
    "create_messages_with_canaries",
    "create_mixed_pii_and_canary_messages",
    "create_multi_role_messages_with_pii",
    "fixture_contains_all_message_roles",
]
