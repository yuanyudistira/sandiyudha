"""
Privacy adapter protocol and implementations for SandiYudha.

Provides a pluggable privacy interface for the model gateway.
F1-B: Initial implementation with mock and SandiRaksa adapters.

The PrivacyAdapter protocol defines how text is protected before
being sent to model backends. Implementations can provide detection
and redaction using different engines.

F1B1-001: SandiRaksaTextPrivacyAdapter imports ONLY from sandiraksa.sdk
public contract. SandiRaksa owns detection, redaction, residual verification,
and protection evidence. SandiYudha owns mission governance, classification,
authorization, and destination policy.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from sandiraksa.sdk import ProtectionEvidence


class PrivacyAdapterConfigError(Exception):
    """Raised when privacy adapter configuration is invalid."""

    def __init__(self, error_code: str):
        super().__init__(error_code)
        self.error_code = error_code


@dataclass(frozen=True)
class PrivacyResult:
    """
    Result of privacy protection on text.

    Frozen dataclass returned by PrivacyAdapter.protect() on success.
    Contains the protected text with sensitive data redacted.

    F1B1-003: Includes SDK evidence fields for gateway verification.
    """

    protected_text: str
    status: str  # "mock", "protected", "clean"
    policy_id: str
    entity_counts: dict[str, int] = field(default_factory=dict)
    residual_verified: bool = False
    # F1B1-003: Evidence from SDK for gateway verification
    detector_completion: bool = False
    policy_version: str = ""
    # SDK evidence object for binding to exact protected payload
    sdk_evidence: ProtectionEvidence | None = None


@dataclass(frozen=True)
class PrivacyBlocked:
    """
    Indicates privacy protection blocked the request.

    Returned when text cannot be safely processed, e.g., when
    residual detection finds unredacted sensitive data.
    """

    reason_code: str


@runtime_checkable
class PrivacyAdapter(Protocol):
    """
    Protocol for privacy adapters.

    Adapters implement text protection by detecting and redacting
    sensitive data before it reaches model backends.
    """

    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked:
        """
        Protect text by detecting and redacting sensitive data.

        Args:
            text: Input text to protect.

        Returns:
            PrivacyResult on success with protected text,
            or PrivacyBlocked if the text cannot be safely processed.
        """
        ...


class MockPrivacyAdapter:
    """
    Mock privacy adapter for testing.

    Returns input text unchanged with status='mock'.
    Used when privacy.mode='mock' (default F0/F1 behavior).
    """

    def __init__(self, policy_id: str = "MOCK-001") -> None:
        """
        Initialize mock privacy adapter.

        Args:
            policy_id: Policy identifier for audit.
        """
        self._policy_id = policy_id

    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked:
        """
        Return input unchanged with mock status.

        Args:
            text: Input text (returned as-is).

        Returns:
            PrivacyResult with unchanged text and status='mock'.
        """
        return PrivacyResult(
            protected_text=text,
            status="mock",
            policy_id=self._policy_id,
            entity_counts={},
            residual_verified=False,
            detector_completion=False,
            policy_version="",
            sdk_evidence=None,
        )


class SandiRaksaTextPrivacyAdapter:
    """
    Privacy adapter using SandiRaksa SDK.

    F1B1-001: Uses ONLY the public SDK contract from sandiraksa.sdk.
    SandiRaksa owns: detection, redaction, residual verification, protection evidence.
    SandiYudha owns: mission governance, classification, authorization, destination policy.

    Requires sandiraksa package to be installed. If not available,
    raises ConfigError on initialization.
    """

    def __init__(
        self,
        policy_id: str,
        policy_version: str = "1.0.0",
        required_recognizers: frozenset[str] | None = None,
        max_input_bytes: int = 1_000_000,
        timeout_seconds: float = 30.0,
        strict_mode: bool = True,
    ) -> None:
        """
        Initialize SandiRaksa privacy adapter.

        Args:
            policy_id: Policy identifier for audit.
            policy_version: Policy version string (semver-like).
            required_recognizers: Set of required recognizer names.
            max_input_bytes: Maximum input size in bytes.
            timeout_seconds: Timeout for detection operations.
            strict_mode: If True, block on any detector failure.

        Raises:
            PrivacyAdapterConfigError: If SandiRaksa SDK is not available
                or policy configuration is invalid.
        """
        try:
            from sandiraksa.sdk import (
                BlockedResult,
                PolicyValidationError,
                ProtectionEvidence,
                ProtectionResult,
                ProtectionStatus,
                TextPrivacyEngine,
                TextPrivacyPolicy,
            )
        except ImportError:
            raise PrivacyAdapterConfigError("SANDIRAKSA_NOT_AVAILABLE") from None

        self._BlockedResult = BlockedResult
        self._ProtectionResult = ProtectionResult
        self._ProtectionEvidence = ProtectionEvidence
        self._ProtectionStatus = ProtectionStatus
        try:
            policy = replace(
                TextPrivacyPolicy.default(),
                policy_id=policy_id,
                policy_version=policy_version,
                required_recognizers=required_recognizers or frozenset(),
                max_input_bytes=max_input_bytes,
                max_output_bytes=max_input_bytes * 2,
                deadline_seconds=timeout_seconds,
                strict_mode=strict_mode,
            )
            self._engine = TextPrivacyEngine(policy)
        except PolicyValidationError:
            raise PrivacyAdapterConfigError("INVALID_POLICY") from None
        except ValueError:
            raise PrivacyAdapterConfigError("RECOGNIZER_NOT_AVAILABLE") from None

    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked:
        """
        Protect text using SandiRaksa SDK's TextPrivacyEngine.

        F1B1-001: Delegates all detection, redaction, and residual verification
        to the SDK. Does NOT maintain a second privacy-processing pipeline.

        Args:
            text: Input text to protect.

        Returns:
            PrivacyResult with protected text and SDK evidence if successful,
            or PrivacyBlocked if protection fails.
        """
        result = self._engine.protect(text)
        if type(result) is self._BlockedResult:
            return PrivacyBlocked(reason_code=result.reason_code)
        if type(result) is not self._ProtectionResult or (
            result.status is not self._ProtectionStatus.PROTECTED
        ):
            return PrivacyBlocked(reason_code="UNEXPECTED_SDK_RESULT")
        evidence = result.evidence
        if evidence is not None and type(evidence) is not self._ProtectionEvidence:
            return PrivacyBlocked(reason_code="MALFORMED_EVIDENCE")
        return PrivacyResult(
            protected_text=result.protected_text,
            status="protected" if result.entity_counts else "clean",
            policy_id=result.policy_id,
            entity_counts=dict(result.entity_counts),
            residual_verified=result.residual_verified,
            detector_completion=result.detector_completion,
            policy_version=evidence.policy_version if evidence is not None else "",
            sdk_evidence=evidence,
        )


__all__ = [
    "MockPrivacyAdapter",
    "PrivacyAdapter",
    "PrivacyAdapterConfigError",
    "PrivacyBlocked",
    "PrivacyResult",
    "SandiRaksaTextPrivacyAdapter",
]
