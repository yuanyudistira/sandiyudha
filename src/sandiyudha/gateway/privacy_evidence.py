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
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sandiyudha.gateway.privacy_adapter import PrivacyResult


class EvidenceValidationError(StrEnum):
    """
    Error codes for evidence validation failures.

    Each code represents a specific validation failure that
    causes the Model Gateway to reject the request.
    """

    MISSING_EVIDENCE = "MISSING_EVIDENCE"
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
) -> EvidenceValidationResult:
    """
    Validate protection evidence from privacy adapter.

    F1B1-003: Model Gateway must reject requests with:
    - Missing or malformed evidence
    - Failed residual verification
    - Incomplete detector execution
    - Policy mismatch
    - Unexpected result type
    - Mock protection status on the protected execution profile

    F1B1-R1: Both clean and protected results must validate evidence
    when running in protected execution profile. A clean result with
    missing evidence must be denied.

    Args:
        result: PrivacyResult from privacy adapter.
        expected_policy_id: Policy ID that should have been used.
        is_protected_profile: If True, mock status is an error and
            all results require valid evidence.

    Returns:
        EvidenceValidationResult with any validation errors.
    """
    errors: list[EvidenceValidationError] = []

    # Check for mock status on protected profile
    if result.status == "mock":
        if is_protected_profile:
            errors.append(EvidenceValidationError.MOCK_STATUS_ON_PROTECTED)
        # Mock status doesn't require evidence validation in mock profile
        return EvidenceValidationResult(errors=tuple(errors))

    # For clean and protected status, validate evidence
    # F1B1-R1: Clean results must also validate evidence in protected profile
    if result.status in ("clean", "protected"):
        # Check policy ID match
        if result.policy_id != expected_policy_id:
            errors.append(EvidenceValidationError.POLICY_MISMATCH)

        # Check detector completion - required for both clean and protected
        if not result.detector_completion:
            errors.append(EvidenceValidationError.INCOMPLETE_DETECTION)

        # Check residual verification - required for both clean and protected
        if not result.residual_verified:
            errors.append(EvidenceValidationError.FAILED_RESIDUAL)

        # Check SDK evidence object is present (required in protected profile)
        if is_protected_profile and result.sdk_evidence is None:
            errors.append(EvidenceValidationError.MISSING_EVIDENCE)
        elif result.sdk_evidence is not None:
            # Validate evidence fields match result fields
            if result.sdk_evidence.policy_id != result.policy_id:
                errors.append(EvidenceValidationError.POLICY_MISMATCH)
            if not result.sdk_evidence.detector_completion:
                errors.append(EvidenceValidationError.INCOMPLETE_DETECTION)
            if not result.sdk_evidence.residual_verified:
                errors.append(EvidenceValidationError.FAILED_RESIDUAL)

    else:
        # Unexpected status value
        errors.append(EvidenceValidationError.UNEXPECTED_RESULT_TYPE)

    # De-duplicate errors while preserving order
    seen: set[EvidenceValidationError] = set()
    unique_errors: list[EvidenceValidationError] = []
    for error in errors:
        if error not in seen:
            seen.add(error)
            unique_errors.append(error)

    return EvidenceValidationResult(errors=tuple(unique_errors))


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
