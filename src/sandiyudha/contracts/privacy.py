"""
Privacy contracts for SandiYudha.

Defines classification vocabulary, privacy decisions, and the PrivacyGate protocol
that governs data flow to external systems.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, Field


class Classification(StrEnum):
    """
    Data classification vocabulary.

    Classification determines what destinations data may flow to.
    - PUBLIC: May be shared externally without restriction.
    - INTERNAL: Organization use only, not for public disclosure.
    - CONFIDENTIAL: Restricted access within organization.
    - RESTRICTED: Highly sensitive, strict access controls.
    - SECRET: Maximum protection, minimal access.
    - UNKNOWN: Classification not determined; treated as RESTRICTED.
    """

    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"
    SECRET = "SECRET"  # noqa: S105 - Enum value, not a password
    UNKNOWN = "UNKNOWN"


class PrivacyDecision(BaseModel, frozen=True):
    """
    Privacy gateway decision for a data flow request.

    The decision indicates what destinations are permitted for the data.
    External eligibility is NOT authorization — policy must still approve.

    Attributes:
        allow_mock: Data may flow to mock/test destinations.
        allow_local_only: Data may flow to local-only destinations.
        allow_external_eligible: Data is eligible for external flow (not authorized).
        deny: Data flow is denied entirely.
        reason_code: Machine-readable reason for the decision.
        reason_message: Human-readable explanation (no sensitive data).
        policy_version: Version of privacy policy that made this decision.
        requires_transformation: Whether data requires transformation before flow.
    """

    allow_mock: bool = Field(default=False, description="Allow flow to mock destinations")
    allow_local_only: bool = Field(default=False, description="Allow flow to local-only")
    allow_external_eligible: bool = Field(
        default=False, description="Eligible for external (not authorized)"
    )
    deny: bool = Field(default=True, description="Deny all data flow")
    reason_code: str = Field(default="UNSPECIFIED", description="Machine-readable reason")
    reason_message: str = Field(default="", description="Human-readable explanation")
    policy_version: str = Field(default="", description="Policy version identifier")
    requires_transformation: bool = Field(
        default=False, description="Requires transformation before flow"
    )

    @classmethod
    def allow_mock_only(cls, policy_version: str) -> PrivacyDecision:
        """Create decision allowing mock flow only."""
        return cls(
            allow_mock=True,
            allow_local_only=True,
            allow_external_eligible=False,
            deny=False,
            reason_code="MOCK_ALLOWED",
            reason_message="Mock mode: external flow not permitted",
            policy_version=policy_version,
        )

    @classmethod
    def deny_external(cls, reason: str, policy_version: str) -> PrivacyDecision:
        """Create decision denying external flow."""
        return cls(
            allow_mock=True,
            allow_local_only=True,
            allow_external_eligible=False,
            deny=False,
            reason_code="EXTERNAL_DENIED",
            reason_message=reason,
            policy_version=policy_version,
        )

    @classmethod
    def deny_all(
        cls, reason_code: str, reason_message: str, policy_version: str
    ) -> PrivacyDecision:
        """Create decision denying all flow."""
        return cls(
            allow_mock=False,
            allow_local_only=False,
            allow_external_eligible=False,
            deny=True,
            reason_code=reason_code,
            reason_message=reason_message,
            policy_version=policy_version,
        )


class PrivacyGate(Protocol):
    """
    Protocol for privacy gateway implementations.

    The privacy gate evaluates data flow requests and returns decisions
    based on classification, context, and policy.
    """

    def evaluate(
        self,
        classification: Classification,
        purpose: str,
        destination: str,
    ) -> PrivacyDecision:
        """
        Evaluate a data flow request.

        Args:
            classification: Data classification level.
            purpose: Purpose of the data flow (e.g., "model_inference").
            destination: Intended destination (e.g., "mock", "openai").

        Returns:
            PrivacyDecision indicating permitted flow.
        """
        ...

    @property
    def policy_version(self) -> str:
        """Return the current policy version."""
        ...
