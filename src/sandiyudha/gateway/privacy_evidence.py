"""
Protection evidence validation for Model Gateway.

F1B1-003: Gateway must reject requests with invalid or missing evidence.
This module validates SDK protection evidence before model dispatch.

SandiYudha owns: mission governance, classification, authorization,
destination policy, and evidence verification for gateway decisions.
SandiRaksa owns: detection, redaction, residual verification, and
creating trustworthy protection evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256

from sandiyudha.gateway.privacy_adapter import PrivacyResult


class EvidenceValidationError(StrEnum):
    """
    Error codes for evidence validation failures.

    Each code represents a specific validation failure that
    causes the Model Gateway to reject the request.
    """

    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    MALFORMED_EVIDENCE = "MALFORMED_EVIDENCE"
    PAYLOAD_MISMATCH = "PAYLOAD_MISMATCH"
    FAILED_RESIDUAL = "FAILED_RESIDUAL"
    INCOMPLETE_DETECTION = "INCOMPLETE_DETECTION"
    POLICY_MISMATCH = "POLICY_MISMATCH"
    MOCK_STATUS_ON_PROTECTED = "MOCK_STATUS_ON_PROTECTED"
    UNEXPECTED_RESULT_TYPE = "UNEXPECTED_RESULT_TYPE"


@dataclass(frozen=True)
class EvidenceValidationResult:
    """
    Result of evidence validation.

    Contains either no errors (validation passed) or a list of
    error codes indicating why validation failed.
    """

    errors: tuple[EvidenceValidationError, ...]

    @property
    def is_valid(self) -> bool:
        """Return True if no validation errors."""
        return len(self.errors) == 0

    @classmethod
    def success(cls) -> EvidenceValidationResult:
        """Create a successful validation result."""
        return cls(errors=())

    @classmethod
    def failure(cls, *errors: EvidenceValidationError) -> EvidenceValidationResult:
        """Create a failed validation result with given errors."""
        return cls(errors=tuple(errors))


def validate_protection_evidence(
    result: PrivacyResult,
    expected_policy_id: str,
    is_protected_profile: bool = True,
    *,
    expected_policy_version: str = "1.0.0",
    expected_required_recognizers: frozenset[str] = frozenset(),
) -> EvidenceValidationResult:
    """Check both scan records and their binding to the exact UTF-8 text."""
    error = EvidenceValidationError
    if type(result) is not PrivacyResult or type(result.protected_text) is not str:
        return EvidenceValidationResult.failure(error.UNEXPECTED_RESULT_TYPE)
    if result.status == "mock":
        if is_protected_profile:
            return EvidenceValidationResult.failure(error.MOCK_STATUS_ON_PROTECTED)
        return EvidenceValidationResult.success()
    if result.status not in ("clean", "protected"):
        return EvidenceValidationResult.failure(error.UNEXPECTED_RESULT_TYPE)
    if not is_protected_profile:
        return EvidenceValidationResult.success()

    evidence = result.sdk_evidence
    if evidence is None:
        return EvidenceValidationResult.failure(error.MISSING_EVIDENCE)

    errors = []
    if (
        result.policy_id != expected_policy_id
        or result.policy_version != expected_policy_version
        or getattr(evidence, "policy_id", None) != expected_policy_id
        or getattr(evidence, "policy_version", None) != expected_policy_version
        or getattr(evidence, "required_recognizers", None) != expected_required_recognizers
    ):
        errors.append(error.POLICY_MISMATCH)
    if (
        result.residual_verified is not True
        or getattr(evidence, "residual_verified", None) is not True
    ):
        errors.append(error.FAILED_RESIDUAL)
    if (
        result.detector_completion is not True
        or getattr(evidence, "detector_completion", None) is not True
        or not _scan_complete(
            getattr(evidence, "recognizers_completed", None), expected_required_recognizers
        )
        or not _scan_complete(
            getattr(evidence, "residual_recognizers_completed", None), expected_required_recognizers
        )
    ):
        errors.append(error.INCOMPLETE_DETECTION)
    if (
        type(getattr(evidence, "required_recognizers", None)) is not frozenset
        or getattr(evidence, "payload_format", None) != "text"
    ):
        errors.append(error.MALFORMED_EVIDENCE)
    else:
        try:
            digest = sha256(result.protected_text.encode("utf-8")).hexdigest()
        except UnicodeError:
            errors.append(error.MALFORMED_EVIDENCE)
        else:
            supplied = getattr(evidence, "payload_sha256", None)
            if (
                type(supplied) is not str
                or len(supplied) != 64
                or any(char not in "0123456789abcdef" for char in supplied)
            ):
                errors.append(error.MALFORMED_EVIDENCE)
            elif supplied != digest:
                errors.append(error.PAYLOAD_MISMATCH)
    return EvidenceValidationResult(errors=tuple(errors))


def _scan_complete(completed: object, required: frozenset[str]) -> bool:
    return (
        type(completed) is frozenset
        and bool(completed)
        and all(type(name) is str and bool(name) for name in completed)
        and required.issubset(completed)
    )


def format_validation_errors(result: EvidenceValidationResult) -> str:
    """
    Format validation errors for logging/audit.

    Returns a safe error code string without sensitive data.
    """
    if result.is_valid:
        return ""
    return ",".join(error.value for error in result.errors)


__all__ = [
    "EvidenceValidationError",
    "EvidenceValidationResult",
    "format_validation_errors",
    "validate_protection_evidence",
]
