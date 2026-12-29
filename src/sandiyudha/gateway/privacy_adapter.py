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

from dataclasses import dataclass, field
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
        self._policy_id = policy_id
        self._policy_version = policy_version
        self._required_recognizers = required_recognizers or frozenset()
        self._max_input_bytes = max_input_bytes
        self._timeout_seconds = timeout_seconds
        self._strict_mode = strict_mode

        # Import ONLY from sandiraksa.sdk public contract
        try:
            from sandiraksa.sdk import (
                BlockedResult,
                PolicyValidationError,
                ProtectionResult,
                ProtectionStatus,
                TextPrivacyEngine,
                TextPrivacyPolicy,
            )

            self._BlockedResult = BlockedResult
            self._ProtectionResult = ProtectionResult
            self._ProtectionStatus = ProtectionStatus

            # Create policy using SDK's validated policy object
            try:
                if strict_mode:
                    policy = TextPrivacyPolicy.strict(
                        policy_id=policy_id,
                        policy_version=policy_version,
                        required_recognizers=required_recognizers,
                    )
                else:
                    policy = TextPrivacyPolicy.default()
                    # Override with custom values
                    policy = TextPrivacyPolicy(
                        policy_id=policy_id,
                        policy_version=policy_version,
                        enabled_entity_types=policy.enabled_entity_types,
                        locale=policy.locale,
                        min_confidence=policy.min_confidence,
                        max_input_bytes=max_input_bytes,
                        max_output_bytes=max_input_bytes * 2,
                        deadline_seconds=timeout_seconds,
                        required_recognizers=required_recognizers or frozenset(),
                        strict_mode=False,
                        cancellation_token=None,
                    )

                # Create engine with validated policy
                self._engine = TextPrivacyEngine(policy)

            except PolicyValidationError as e:
                raise PrivacyAdapterConfigError(f"INVALID_POLICY: {e}") from e
            except ValueError as e:
                # TextPrivacyEngine raises ValueError for missing recognizers
                raise PrivacyAdapterConfigError(f"RECOGNIZER_NOT_AVAILABLE: {e}") from e

        except ImportError as e:
            raise PrivacyAdapterConfigError("SANDIRAKSA_NOT_AVAILABLE") from e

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
        # Empty or whitespace-only text is clean
        if not text or not text.strip():
            return PrivacyResult(
                protected_text=text,
                status="clean",
                policy_id=self._policy_id,
                entity_counts={},
                residual_verified=True,
                detector_completion=True,
                policy_version=self._policy_version,
                sdk_evidence=None,
            )

        # Delegate to SDK engine - SDK owns detection, redaction, residual verification
        result = self._engine.protect(text)

        # Handle BlockedResult from SDK
        if isinstance(result, self._BlockedResult):
            return PrivacyBlocked(reason_code=result.reason_code)

        # Handle ProtectionResult from SDK
        if isinstance(result, self._ProtectionResult):
            # Map SDK status to adapter status
            status = "protected"
            if result.status == self._ProtectionStatus.PROTECTED:
                status = "protected"
            # Note: SDK doesn't have a "clean" status - no detections means protected_text == input

            # Check if any entities were found
            if not result.entity_counts:
                status = "clean"

            return PrivacyResult(
                protected_text=result.protected_text,
                status=status,
                policy_id=result.policy_id,
                entity_counts=dict(result.entity_counts),
                residual_verified=result.residual_verified,
                detector_completion=result.detector_completion,
                policy_version=result.evidence.policy_version if result.evidence else "",
                sdk_evidence=result.evidence,
            )

        # Unexpected result type - fail closed
        return PrivacyBlocked(reason_code="UNEXPECTED_SDK_RESULT")


__all__ = [
    "MockPrivacyAdapter",
    "PrivacyAdapter",
    "PrivacyAdapterConfigError",
    "PrivacyBlocked",
    "PrivacyResult",
    "SandiRaksaTextPrivacyAdapter",
]
