"""
Restoration contracts for SandiYudha.

Defines restoration request types and the restoration capability.

SandiYudha owns: restoration authorization, capability checking,
principal validation, and mission binding.
SandiRaksa owns: token parsing, mapping lookup, decryption.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

# Restoration capability identifier
# Agents must have this capability granted to perform restoration
RESTORATION_CAPABILITY = "privacy:restore"


class RestorationDenialReason(StrEnum):
    """
    Reason codes for restoration denial.

    These codes are safe to expose in errors and audit logs.
    They do not reveal sensitive information.
    """

    MISSING_CAPABILITY = "MISSING_CAPABILITY"
    PRINCIPAL_MISMATCH = "PRINCIPAL_MISMATCH"
    MISSION_MISMATCH = "MISSION_MISMATCH"
    SESSION_MISMATCH = "SESSION_MISMATCH"
    SCOPE_NOT_ACTIVE = "SCOPE_NOT_ACTIVE"
    SCOPE_EXPIRED = "SCOPE_EXPIRED"
    SCOPE_REVOKED = "SCOPE_REVOKED"
    SCOPE_CLOSED = "SCOPE_CLOSED"
    SCOPE_INVALID = "SCOPE_INVALID"
    TOKEN_NOT_FOUND = "TOKEN_NOT_FOUND"  # noqa: S105
    TOKEN_MALFORMED = "TOKEN_MALFORMED"  # noqa: S105
    DECRYPTION_FAILED = "DECRYPTION_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


@dataclass(frozen=True)
class RestorationRequest:
    """
    Request to restore tokenized text.

    Attributes:
        tokenized_text: Text containing [[SR_TYPE_ID]] tokens.
        scope_id: Scope identifier (must match the scope used for tokenization).
        run_id: Run identifier (must match current run).
    """

    tokenized_text: str = field(repr=False)
    scope_id: str
    run_id: str
    purpose: str = ""
    recipient: object = field(default=None, repr=False)


@dataclass(frozen=True)
class RestorationDenied:
    """
    Result when restoration is denied by the gateway.

    Contains only safe error codes that do not expose sensitive information.

    Attributes:
        reason_code: Machine-readable denial reason.
        scope_id: Scope identifier (if available).
    """

    reason_code: RestorationDenialReason
    scope_id: str | None = None


__all__ = [
    "RESTORATION_CAPABILITY",
    "RestorationDenialReason",
    "RestorationDenied",
    "RestorationRequest",
]
