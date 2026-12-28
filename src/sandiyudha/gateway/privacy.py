"""
Privacy gateway for SandiYudha.

F0 implements a mock privacy gate that allows mock/local-only
but denies external model access.

F0-004 remediation: Require explicit positive permission for destination.
Unknown destinations and classifications fail closed.
"""

from __future__ import annotations

from sandiyudha.contracts.privacy import Classification, PrivacyDecision


class PrivacyDenied(Exception):
    """Raised when privacy gate denies a data flow."""

    def __init__(self, message: str, reason_code: str = "PRIVACY_DENIED"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


class MockPrivacyGate:
    """
    Mock privacy gate for F0.

    Allows mock and local-only destinations for appropriate classifications.
    Denies all external destinations.

    This is NOT a production privacy implementation. F1+ will
    integrate SandiRaksa for real detection and transformation.

    Security invariants (F0-004):
    - No external model access in F0
    - UNKNOWN classification denied
    - RESTRICTED/SECRET always denied
    - Unknown destinations fail closed
    - Positive permission required, not just !deny
    """

    # F0-004: Explicitly enumerate known destinations
    _KNOWN_DESTINATIONS: frozenset[str] = frozenset({"mock", "local", "external"})

    def __init__(self, policy_version: str = "F0-MOCK-001"):
        """
        Initialize the mock privacy gate.

        Args:
            policy_version: Version identifier for this gate.
        """
        self._policy_version = policy_version

    @property
    def policy_version(self) -> str:
        """Return the policy version."""
        return self._policy_version

    def evaluate(
        self,
        classification: Classification,
        purpose: str,
        destination: str,
    ) -> PrivacyDecision:
        """
        Evaluate a data flow request.

        F0-004: Fail closed on unknown destinations and classifications.

        Args:
            classification: Data classification level.
            purpose: Purpose of the data flow.
            destination: Intended destination.

        Returns:
            PrivacyDecision indicating permitted flow.
        """
        # F0-004: Unknown destination fails closed
        if destination not in self._KNOWN_DESTINATIONS:
            return PrivacyDecision.deny_all(
                reason_code="UNKNOWN_DESTINATION",
                reason_message="Unknown destination not permitted",
                policy_version=self._policy_version,
            )

        # UNKNOWN classification is denied
        if classification == Classification.UNKNOWN:
            return PrivacyDecision.deny_all(
                reason_code="UNKNOWN_CLASSIFICATION",
                reason_message="Unknown classification not permitted",
                policy_version=self._policy_version,
            )

        # SECRET is always denied
        if classification == Classification.SECRET:
            return PrivacyDecision.deny_all(
                reason_code="SECRET_DENIED",
                reason_message="Secret data cannot flow to any destination",
                policy_version=self._policy_version,
            )

        # RESTRICTED is always denied
        if classification == Classification.RESTRICTED:
            return PrivacyDecision.deny_all(
                reason_code="RESTRICTED_DENIED",
                reason_message="Restricted data cannot flow to any destination",
                policy_version=self._policy_version,
            )

        # Mock destination allowed for PUBLIC/INTERNAL/CONFIDENTIAL
        if destination == "mock":
            if classification in {
                Classification.PUBLIC,
                Classification.INTERNAL,
                Classification.CONFIDENTIAL,
            }:
                return PrivacyDecision.allow_mock_only(self._policy_version)
            else:
                return PrivacyDecision.deny_all(
                    reason_code="CLASSIFICATION_NOT_ALLOWED",
                    reason_message="Classification not allowed for mock destination",
                    policy_version=self._policy_version,
                )

        # Local-only destinations allowed for PUBLIC/INTERNAL/CONFIDENTIAL
        if destination == "local":
            if classification in {
                Classification.PUBLIC,
                Classification.INTERNAL,
                Classification.CONFIDENTIAL,
            }:
                return PrivacyDecision(
                    allow_mock=True,
                    allow_local_only=True,
                    allow_external_eligible=False,
                    deny=False,
                    reason_code="LOCAL_ALLOWED",
                    reason_message="Local destination allowed",
                    policy_version=self._policy_version,
                )
            else:
                return PrivacyDecision.deny_all(
                    reason_code="CLASSIFICATION_NOT_ALLOWED",
                    reason_message="Classification not allowed for local destination",
                    policy_version=self._policy_version,
                )

        # All external destinations denied in F0
        # F0-004: Use deny_all, not deny_external with deny=False
        return PrivacyDecision.deny_all(
            reason_code="EXTERNAL_DENIED",
            reason_message=f"External destination '{destination}' not permitted in F0",
            policy_version=self._policy_version,
        )

    def check(
        self,
        classification: Classification,
        purpose: str,
        destination: str,
    ) -> None:
        """
        Check data flow, raise if denied.

        F0-004: Verifies positive permission for the specific destination.

        Args:
            classification: Data classification level.
            purpose: Purpose of the data flow.
            destination: Intended destination.

        Raises:
            PrivacyDenied: If flow is denied for the destination.
        """
        decision = self.evaluate(classification, purpose, destination)

        # F0-004: Check explicit positive permission for destination
        if not decision.is_allowed_for_destination(destination):
            raise PrivacyDenied(
                decision.reason_message,
                reason_code=decision.reason_code,
            )
