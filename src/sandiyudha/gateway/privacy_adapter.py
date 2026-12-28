"""
Privacy adapter protocol and implementations for SandiYudha.

Provides a pluggable privacy interface for the model gateway.
F1-B: Initial implementation with mock and SandiRaksa adapters.

The PrivacyAdapter protocol defines how text is protected before
being sent to model backends. Implementations can provide detection
and redaction using different engines.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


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
    """

    protected_text: str
    status: str  # "mock", "protected", "clean"
    policy_id: str
    entity_counts: dict[str, int] = field(default_factory=dict)
    residual_verified: bool = False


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
        )


class SandiRaksaTextPrivacyAdapter:
    """
    Privacy adapter using SandiRaksa SDK.

    Uses TextPrivacyEngine from SandiRaksa for detection and
    redaction of sensitive data in text.

    Requires sandiraksa package to be installed. If not available,
    raises ConfigError on initialization.
    """

    def __init__(
        self,
        policy_id: str,
        required_detectors: frozenset[str] | None = None,
        max_input_bytes: int = 1_000_000,
        timeout_seconds: float = 30.0,
    ) -> None:
        """
        Initialize SandiRaksa privacy adapter.

        Args:
            policy_id: Policy identifier for audit.
            required_detectors: Set of required detector types.
            max_input_bytes: Maximum input size in bytes.
            timeout_seconds: Timeout for detection operations.

        Raises:
            ConfigError: If SandiRaksa SDK is not available.
        """
        self._policy_id = policy_id
        self._required_detectors = required_detectors or frozenset()
        self._max_input_bytes = max_input_bytes
        self._timeout_seconds = timeout_seconds

        # Try to import SandiRaksa SDK components
        try:
            from sandiraksa.detection.shared_scan import (
                build_context,
                build_engine,
                detect,
            )
            from sandiraksa.clipboard.treatment import protect_text
            from sandiraksa.clipboard.models import Finding
            from sandiraksa.protection.rescan import create_rescan_engine

            self._build_engine = build_engine
            self._build_context = build_context
            self._detect = detect
            self._protect_text = protect_text
            self._Finding = Finding
            self._create_rescan_engine = create_rescan_engine

            # Initialize detection engine
            self._engine = self._build_engine()
            self._context = self._build_context()
            self._rescan_engine = self._create_rescan_engine(strict_mode=True)

        except ImportError as e:
            raise PrivacyAdapterConfigError("SANDIRAKSA_NOT_AVAILABLE") from e

    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked:
        """
        Protect text using SandiRaksa detection and treatment.

        Args:
            text: Input text to protect.

        Returns:
            PrivacyResult with protected text if successful,
            or PrivacyBlocked if protection fails.
        """
        # Check input size
        if len(text.encode("utf-8")) > self._max_input_bytes:
            return PrivacyBlocked(reason_code="INPUT_TOO_LARGE")

        # Empty or whitespace-only text is clean
        if not text or not text.strip():
            return PrivacyResult(
                protected_text=text,
                status="clean",
                policy_id=self._policy_id,
                entity_counts={},
                residual_verified=True,
            )

        # Detect sensitive data
        matches = self._detect(self._engine, self._context, text)

        # No detections - text is clean
        if not matches:
            return PrivacyResult(
                protected_text=text,
                status="clean",
                policy_id=self._policy_id,
                entity_counts={},
                residual_verified=True,
            )

        # Convert DetectionMatch to Finding for treatment
        findings = [
            self._Finding(
                entity_type=match.entity_type,
                start=match.start,
                end=match.end,
                score=match.score,
                severity=self._score_to_severity(match.score),
                text=match.text,
            )
            for match in matches
        ]

        # Count entities by type
        entity_counts: dict[str, int] = {}
        for finding in findings:
            entity_counts[finding.entity_type] = (
                entity_counts.get(finding.entity_type, 0) + 1
            )

        # Apply treatment (redaction)
        protected_text = self._protect_text(text, findings)

        # Rescan to verify no residual leakage
        self._rescan_engine.set_protected_values({match.text for match in matches})
        residual_findings = self._rescan_engine.rescan_text(protected_text)

        # Check for critical residual leakage
        critical_residuals = [
            f for f in residual_findings
            if f.severity.value == "critical"
        ]

        if critical_residuals:
            return PrivacyBlocked(reason_code="RESIDUAL_LEAKAGE_DETECTED")

        return PrivacyResult(
            protected_text=protected_text,
            status="protected",
            policy_id=self._policy_id,
            entity_counts=entity_counts,
            residual_verified=True,
        )

    @staticmethod
    def _score_to_severity(score: float) -> str:
        """Convert detection score to severity string."""
        if score >= 0.9:
            return "critical"
        elif score >= 0.7:
            return "high"
        elif score >= 0.5:
            return "medium"
        return "low"


__all__ = [
    "PrivacyAdapter",
    "PrivacyResult",
    "PrivacyBlocked",
    "MockPrivacyAdapter",
    "SandiRaksaTextPrivacyAdapter",
    "PrivacyAdapterConfigError",
]
