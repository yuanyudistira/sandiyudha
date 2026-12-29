"""
Unit tests for privacy evidence validation.

F1B1-003: Gateway must reject requests with invalid or missing evidence.

Covers:
- Missing evidence rejection
- Failed residual verification rejection
- Incomplete detection rejection
- Policy mismatch rejection
- Mock status on protected profile rejection
"""

from hashlib import sha256

import pytest

from sandiyudha.gateway.privacy_adapter import PrivacyResult
from sandiyudha.gateway.privacy_evidence import (
    EvidenceValidationError,
    EvidenceValidationResult,
    format_validation_errors,
    validate_protection_evidence,
)


class MockProtectionEvidence:
    """Mock SDK protection evidence for testing."""

    def __init__(
        self,
        policy_id: str = "test_policy",
        policy_version: str = "1.0.0",
        detector_completion: bool = True,
        recognizers_completed: frozenset[str] | None = None,
        residual_verified: bool = True,
        payload_format: str = "text",
        protected_at: str = "2024-01-01T00:00:00Z",
        protected_text: str = "Hello world",
    ):
        self.policy_id = policy_id
        self.policy_version = policy_version
        self.detector_completion = detector_completion
        self.recognizers_completed = recognizers_completed or frozenset({"regex"})
        self.residual_recognizers_completed = self.recognizers_completed
        self.required_recognizers = frozenset()
        self.payload_sha256 = sha256(protected_text.encode("utf-8")).hexdigest()
        self.residual_verified = residual_verified
        self.payload_format = payload_format
        self.protected_at = protected_at


class TestEvidenceValidationResult:
    """Tests for EvidenceValidationResult dataclass."""

    def test_success_is_valid(self):
        """Success result has no errors and is valid."""
        result = EvidenceValidationResult.success()
        assert result.is_valid is True
        assert result.errors == ()

    def test_failure_has_errors(self):
        """Failure result contains the specified errors."""
        result = EvidenceValidationResult.failure(
            EvidenceValidationError.MISSING_EVIDENCE,
            EvidenceValidationError.FAILED_RESIDUAL,
        )
        assert result.is_valid is False
        assert len(result.errors) == 2
        assert EvidenceValidationError.MISSING_EVIDENCE in result.errors
        assert EvidenceValidationError.FAILED_RESIDUAL in result.errors


class TestValidateProtectionEvidence:
    """Tests for validate_protection_evidence function."""

    def test_clean_status_with_valid_evidence_accepted(self):
        """Clean status with valid evidence is accepted in protected profile."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            policy_version="1.0.0",
            detector_completion=True,
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is True

    def test_clean_status_missing_evidence_rejected(self):
        """
        F1B1-R1: Clean status with missing evidence is rejected in protected profile.

        A clean result must still provide valid evidence in the protected
        execution profile to prove detection ran successfully.
        """
        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=None,  # Missing evidence
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.MISSING_EVIDENCE in validation.errors

    def test_clean_status_incomplete_detection_rejected(self):
        """F1B1-R1: Clean status with incomplete detection is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            detector_completion=False,  # Incomplete
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",
            entity_counts={},
            residual_verified=True,
            detector_completion=False,  # Incomplete
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.INCOMPLETE_DETECTION in validation.errors

    def test_clean_status_failed_residual_rejected(self):
        """F1B1-R1: Clean status with failed residual verification is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            detector_completion=True,
            residual_verified=False,  # Failed
        )

        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",
            entity_counts={},
            residual_verified=False,  # Failed
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.FAILED_RESIDUAL in validation.errors

    def test_clean_status_policy_mismatch_rejected(self):
        """F1B1-R1: Clean status with policy mismatch is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="wrong_policy",  # Mismatched
            detector_completion=True,
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="wrong_policy",  # Mismatched
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",  # Expected different
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.POLICY_MISMATCH in validation.errors

    def test_clean_status_evidence_mismatch_rejected(self):
        """F1B1-R1: Clean status with evidence/result mismatch is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="evidence_policy",  # Different from result
            detector_completion=True,
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",  # Different from evidence
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.POLICY_MISMATCH in validation.errors

    def test_clean_status_without_evidence_accepted_in_mock_profile(self):
        """Clean status without evidence is accepted in mock profile."""
        result = PrivacyResult(
            protected_text="Hello world",
            status="clean",
            policy_id="test_policy",
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=None,  # No evidence in mock profile
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=False,  # Mock profile
        )

        assert validation.is_valid is True

    def test_mock_status_on_protected_profile_rejected(self):
        """Mock status on protected execution profile is rejected."""
        result = PrivacyResult(
            protected_text="Hello world",
            status="mock",
            policy_id="MOCK-001",
            entity_counts={},
            residual_verified=False,
            detector_completion=False,
            policy_version="",
            sdk_evidence=None,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.MOCK_STATUS_ON_PROTECTED in validation.errors

    def test_mock_status_on_mock_profile_accepted(self):
        """Mock status on mock profile (is_protected_profile=False) is accepted."""
        result = PrivacyResult(
            protected_text="Hello world",
            status="mock",
            policy_id="MOCK-001",
            entity_counts={},
            residual_verified=False,
            detector_completion=False,
            policy_version="",
            sdk_evidence=None,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="MOCK-001",
            is_protected_profile=False,
        )

        assert validation.is_valid is True

    def test_missing_evidence_rejected(self):
        """Protected status without SDK evidence is rejected."""
        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="test_policy",
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=None,  # Missing evidence
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.MISSING_EVIDENCE in validation.errors

    def test_failed_residual_verification_rejected(self):
        """Failed residual verification is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            residual_verified=False,  # Failed
            detector_completion=True,
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="test_policy",
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=False,  # Failed
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.FAILED_RESIDUAL in validation.errors

    def test_incomplete_detection_rejected(self):
        """Incomplete detector execution is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            detector_completion=False,  # Incomplete
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="test_policy",
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=True,
            detector_completion=False,  # Incomplete
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.INCOMPLETE_DETECTION in validation.errors

    def test_policy_mismatch_rejected(self):
        """Policy ID mismatch between result and expected is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="wrong_policy",  # Mismatched
            detector_completion=True,
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="wrong_policy",  # Mismatched
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",  # Expected different
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.POLICY_MISMATCH in validation.errors

    def test_evidence_policy_mismatch_rejected(self):
        """Policy ID mismatch between evidence and result is rejected."""
        evidence = MockProtectionEvidence(
            policy_id="evidence_policy",  # Different from result
            detector_completion=True,
            residual_verified=True,
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="result_policy",  # Different from evidence
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="result_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.POLICY_MISMATCH in validation.errors

    def test_unexpected_status_rejected(self):
        """Unexpected status value is rejected."""
        result = PrivacyResult(
            protected_text="Hello world",
            status="unknown_status",  # Invalid
            policy_id="test_policy",
            entity_counts={},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=None,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert EvidenceValidationError.UNEXPECTED_RESULT_TYPE in validation.errors

    def test_valid_protected_result_accepted(self):
        """Valid protected result with complete evidence is accepted."""
        evidence = MockProtectionEvidence(
            policy_id="test_policy",
            policy_version="1.0.0",
            detector_completion=True,
            residual_verified=True,
            protected_text="[EMAIL_REDACTED]",
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="test_policy",
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is True

    @pytest.mark.parametrize("status", ["clean", "protected"])
    @pytest.mark.parametrize(
        ("field", "value", "error"),
        [
            ("policy_version", "wrong-version", EvidenceValidationError.POLICY_MISMATCH),
            ("required_recognizers", frozenset(), EvidenceValidationError.POLICY_MISMATCH),
            ("recognizers_completed", frozenset(), EvidenceValidationError.INCOMPLETE_DETECTION),
            (
                "residual_recognizers_completed",
                frozenset(),
                EvidenceValidationError.INCOMPLETE_DETECTION,
            ),
            ("payload_format", "json", EvidenceValidationError.MALFORMED_EVIDENCE),
            ("payload_sha256", None, EvidenceValidationError.MALFORMED_EVIDENCE),
            ("payload_sha256", "0" * 64, EvidenceValidationError.PAYLOAD_MISMATCH),
        ],
    )
    def test_complete_evidence_contract(self, status, field, value, error):
        evidence = MockProtectionEvidence()
        evidence.required_recognizers = frozenset({"regex"})
        setattr(evidence, field, value)
        result = PrivacyResult(
            protected_text="Hello world",
            status=status,
            policy_id="test_policy",
            residual_verified=True,
            detector_completion=True,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )
        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            expected_required_recognizers=frozenset({"regex"}),
        )
        assert not validation.is_valid
        assert error in validation.errors

    def test_multiple_errors_collected(self):
        """Multiple validation errors are collected in single result."""
        evidence = MockProtectionEvidence(
            policy_id="wrong_policy",  # Mismatch
            detector_completion=False,  # Incomplete
            residual_verified=False,  # Failed
        )

        result = PrivacyResult(
            protected_text="[EMAIL_REDACTED]",
            status="protected",
            policy_id="wrong_policy",
            entity_counts={"EMAIL_ADDRESS": 1},
            residual_verified=False,
            detector_completion=False,
            policy_version="1.0.0",
            sdk_evidence=evidence,
        )

        validation = validate_protection_evidence(
            result,
            expected_policy_id="test_policy",
            is_protected_profile=True,
        )

        assert validation.is_valid is False
        assert len(validation.errors) >= 3
        assert EvidenceValidationError.POLICY_MISMATCH in validation.errors
        assert EvidenceValidationError.INCOMPLETE_DETECTION in validation.errors
        assert EvidenceValidationError.FAILED_RESIDUAL in validation.errors


class TestFormatValidationErrors:
    """Tests for format_validation_errors function."""

    def test_format_empty_on_success(self):
        """Format returns empty string for valid result."""
        result = EvidenceValidationResult.success()
        assert format_validation_errors(result) == ""

    def test_format_single_error(self):
        """Format returns error code for single error."""
        result = EvidenceValidationResult.failure(
            EvidenceValidationError.MISSING_EVIDENCE,
        )
        formatted = format_validation_errors(result)
        assert formatted == "MISSING_EVIDENCE"

    def test_format_multiple_errors(self):
        """Format returns comma-separated error codes for multiple errors."""
        result = EvidenceValidationResult.failure(
            EvidenceValidationError.POLICY_MISMATCH,
            EvidenceValidationError.FAILED_RESIDUAL,
        )
        formatted = format_validation_errors(result)
        assert "POLICY_MISMATCH" in formatted
        assert "FAILED_RESIDUAL" in formatted
        assert "," in formatted
