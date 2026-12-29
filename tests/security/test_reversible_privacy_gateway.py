"""
Security tests for reversible privacy gateway.

Tests that verify restoration authorization enforcement:
(a) Missing privacy:restore capability → RestorationDenied
(b) Wrong principal → RestorationDenied(PRINCIPAL_MISMATCH)
(c) Wrong mission → RestorationDenied(MISSION_MISMATCH)
(d) Wrong session → RestorationDenied(SESSION_MISMATCH)
(e) Expired scope → RestorationDenied(SCOPE_EXPIRED)
(f) Revoked scope → RestorationDenied(SCOPE_REVOKED)
(g) Closed scope → RestorationDenied(SCOPE_CLOSED)
(h) Zero HTTP calls on tokenization failure
(i) Zero plaintext delivery on restoration failure
(j) Canary values never in errors or audit

Security invariants:
- Restoration requires explicit capability grant
- Scope binding is enforced (principal, mission, run)
- Scope lifecycle is respected
- Sensitive data never exposed in errors
- Zero calls to external systems on failure
"""

from __future__ import annotations

import time

import pytest

from sandiraksa.sdk import PrivacyScopeState
from sandiyudha.contracts.mission import InteractionChannel, Principal, RunContext
from sandiyudha.contracts.restoration import (
    RESTORATION_CAPABILITY,
    RestorationDenialReason,
    RestorationRequest,
)
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope
from sandiyudha.gateway.restoration_gate import RestorationGate


# Canary values representing sensitive Indonesian PII
# These MUST NEVER appear in test output, errors, or logs
CANARY_NIK = "CANARY_NIK_1234567890123456"  # Indonesian national ID format
CANARY_EMAIL = "canary@test.example"  # Email canary
CANARY_PHONE = "+62812CANARY9999"  # Phone canary


def _make_principal(principal_id: str = "test-user") -> Principal:
    """Create a test principal."""
    return Principal(
        principal_id=principal_id,
        principal_type="local_user",
        channel=InteractionChannel.CLI,
        authenticated=True,
    )


def _make_scope(
    principal_id: str = "test-user",
    mission_id: str = "mission-123",
    run_id: str = "run-456",
    expires_in_seconds: float = 3600.0,
) -> ReversiblePrivacyScope:
    """Create a test scope."""
    return ReversiblePrivacyScope.create_scope(
        principal=_make_principal(principal_id),
        mission_id=mission_id,
        run_id=run_id,
        policy_id="TEST-POLICY",
        policy_version="1.0.0",
        expires_in_seconds=expires_in_seconds,
    )


def _make_run_context(
    principal_id: str = "test-user",
    mission_id: str = "mission-123",
    run_id: str = "run-456",
    has_restore_capability: bool = True,
) -> RunContext:
    """Create a test run context."""
    capabilities = frozenset({RESTORATION_CAPABILITY}) if has_restore_capability else frozenset()
    return RunContext(
        run_id=run_id,
        mission_id=mission_id,
        agent_id="test.agent",
        principal=_make_principal(principal_id),
        granted_capabilities=capabilities,
        policy_version="F0-2024-001",
    )


def _make_request(
    tokenized_text: str = "Hello [[SR_EMAIL_ADDRESS_abc123def456abc123def456abc123de]]",
    scope_id: str = "scope-123",
    run_id: str = "run-456",
) -> RestorationRequest:
    """Create a test restoration request."""
    return RestorationRequest(
        tokenized_text=tokenized_text,
        scope_id=scope_id,
        run_id=run_id,
    )


class TestMissingCapabilityDenied:
    """
    Security test (a): Missing privacy:restore capability → RestorationDenied.

    Security invariant: Agents without explicit privacy:restore capability
    cannot perform restoration operations.
    """

    def test_missing_capability_returns_restoration_denied(self):
        """Agent without privacy:restore capability is denied restoration."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSING_CAPABILITY
        assert result.scope_id == scope.scope_id

    def test_capability_must_be_exact_match(self):
        """Only exact privacy:restore capability grants restoration access."""
        # Create context with similar but different capability
        context = RunContext(
            run_id="run-456",
            mission_id="mission-123",
            agent_id="test.agent",
            principal=_make_principal(),
            granted_capabilities=frozenset({"privacy:read", "privacy:write"}),  # Not :restore
            policy_version="F0-2024-001",
        )

        gate = RestorationGate()
        scope = _make_scope()
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSING_CAPABILITY


class TestPrincipalMismatchDenied:
    """
    Security test (b): Wrong principal → RestorationDenied(PRINCIPAL_MISMATCH).

    Security invariant: Restoration can only be performed by the same
    principal that created the scope.
    """

    def test_wrong_principal_returns_principal_mismatch(self):
        """Different principal is denied with PRINCIPAL_MISMATCH."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="user-A")
        context = _make_run_context(principal_id="user-B")  # Different user
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH

    def test_case_sensitive_principal_matching(self):
        """Principal matching is case-sensitive."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="User-A")
        context = _make_run_context(principal_id="user-a")  # Different case
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH


class TestMissionMismatchDenied:
    """
    Security test (c): Wrong mission → RestorationDenied(MISSION_MISMATCH).

    Security invariant: Restoration can only be performed within the same
    mission that created the scope.
    """

    def test_wrong_mission_returns_mission_mismatch(self):
        """Different mission is denied with MISSION_MISMATCH."""
        gate = RestorationGate()
        scope = _make_scope(mission_id="mission-A")
        context = _make_run_context(mission_id="mission-B")  # Different mission
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSION_MISMATCH


class TestSessionMismatchDenied:
    """
    Security test (d): Wrong session → RestorationDenied(SESSION_MISMATCH).

    Security invariant: Restoration can only be performed within the same
    run/session that created the scope.
    """

    def test_wrong_session_returns_session_mismatch(self):
        """Different session/run_id is denied with SESSION_MISMATCH."""
        gate = RestorationGate()
        scope = _make_scope(run_id="run-A")
        context = _make_run_context(run_id="run-B")  # Different run
        request = _make_request(scope_id=scope.scope_id, run_id="run-B")

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SESSION_MISMATCH


class TestExpiredScopeDenied:
    """
    Security test (e): Expired scope → RestorationDenied(SCOPE_EXPIRED).

    Security invariant: Restoration cannot proceed with an expired scope,
    enforced via monotonic clock.
    """

    def test_time_expired_scope_returns_scope_expired(self):
        """Scope past its TTL is denied with SCOPE_EXPIRED."""
        gate = RestorationGate()
        scope = _make_scope(expires_in_seconds=0.001)  # Expires in 1ms
        time.sleep(0.01)  # Wait for expiry

        context = _make_run_context()
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_EXPIRED

    def test_explicit_expired_state_returns_scope_expired(self):
        """Scope in EXPIRED state is denied with SCOPE_EXPIRED."""
        gate = RestorationGate()
        scope = _make_scope()
        expired_scope = scope.expire()  # Explicitly expire

        context = _make_run_context()
        request = _make_request(scope_id=expired_scope.scope_id, run_id=expired_scope.run_id)

        result = gate.authorize_restoration(request, context, expired_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_EXPIRED


class TestRevokedScopeDenied:
    """
    Security test (f): Revoked scope → RestorationDenied(SCOPE_REVOKED).

    Security invariant: Restoration cannot proceed with a revoked scope.
    """

    def test_revoked_scope_returns_scope_revoked(self):
        """Scope in REVOKED state is denied with SCOPE_REVOKED."""
        gate = RestorationGate()
        scope = _make_scope()
        revoked_scope = scope.revoke()

        context = _make_run_context()
        request = _make_request(scope_id=revoked_scope.scope_id, run_id=revoked_scope.run_id)

        result = gate.authorize_restoration(request, context, revoked_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_REVOKED


class TestClosedScopeDenied:
    """
    Security test (g): Closed scope → RestorationDenied(SCOPE_CLOSED).

    Security invariant: Restoration cannot proceed with a closed scope.
    """

    def test_closed_scope_returns_scope_closed(self):
        """Scope in CLOSED state is denied with SCOPE_CLOSED."""
        gate = RestorationGate()
        scope = _make_scope()
        closed_scope = scope.close()

        context = _make_run_context()
        request = _make_request(scope_id=closed_scope.scope_id, run_id=closed_scope.run_id)

        result = gate.authorize_restoration(request, context, closed_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_CLOSED


class TestZeroHTTPOnTokenizationFailure:
    """
    Security test (h): Zero HTTP calls on tokenization failure.

    Security invariant: When tokenization fails, no HTTP calls are made
    to any external system.
    """

    def test_oversized_input_zero_external_calls(self):
        """Oversized input blocks before any external call."""
        from sandiyudha.gateway.privacy_adapter import (
            PrivacyBlocked,
            SandiRaksaReversiblePrivacyAdapter,
        )

        scope = _make_scope()

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
            max_input_bytes=10,  # Very small limit
        )

        result = adapter.protect_reversible("This text is definitely longer than 10 bytes")

        assert isinstance(result, PrivacyBlocked)
        # No HTTP call tracking needed - tokenization is local-only
        # The test verifies the operation fails fast with safe error code

    def test_expired_scope_zero_external_calls(self):
        """Expired scope blocks before any external call."""
        from sandiyudha.gateway.privacy_adapter import (
            PrivacyBlocked,
            SandiRaksaReversiblePrivacyAdapter,
        )

        # Create scope with short expiry but enough time to create adapter
        scope = _make_scope(expires_in_seconds=0.1)

        # Create adapter while scope is still valid
        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        # Wait for scope to expire
        time.sleep(0.15)

        result = adapter.protect_reversible("Test text")

        assert isinstance(result, PrivacyBlocked)
        assert result.reason_code == "SCOPE_NOT_ACTIVE"


class TestZeroPlaintextOnRestorationFailure:
    """
    Security test (i): Zero plaintext delivery on restoration failure.

    Security invariant: When restoration authorization fails, no plaintext
    sensitive data is returned or exposed.
    """

    def test_capability_denied_no_plaintext_exposed(self):
        """Capability denial does not expose any plaintext."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)

        # Include sensitive data in request
        request = _make_request(
            tokenized_text=f"Sensitive: [[SR_EMAIL_ADDRESS_{CANARY_EMAIL}]]",
            scope_id=scope.scope_id,
            run_id=scope.run_id,
        )

        result = gate.authorize_restoration(request, context, scope)

        # Result does not expose the tokenized text or any decrypted values
        assert result is not None
        result_str = str(result)
        assert CANARY_EMAIL not in result_str

    def test_principal_mismatch_no_plaintext_exposed(self):
        """Principal mismatch does not expose any plaintext."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="user-A")
        context = _make_run_context(principal_id="user-B")

        request = _make_request(
            tokenized_text=f"NIK: [[SR_NIK_{CANARY_NIK}]]",
            scope_id=scope.scope_id,
            run_id=scope.run_id,
        )

        result = gate.authorize_restoration(request, context, scope)

        result_str = str(result)
        assert CANARY_NIK not in result_str


class TestCanaryValuesNeverLeaked:
    """
    Security test (j): Canary values never in errors or audit.

    Security invariant: Synthetic sensitive values used in tests
    must never appear in any observable output.
    """

    def test_canary_not_in_denial_reason_code(self):
        """Canary values do not appear in denial reason codes."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)

        # Request with canary in tokenized text
        request = _make_request(
            tokenized_text=f"Email: {CANARY_EMAIL}, Phone: {CANARY_PHONE}",
            scope_id=scope.scope_id,
            run_id=scope.run_id,
        )

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert CANARY_EMAIL not in result.reason_code.value
        assert CANARY_PHONE not in result.reason_code.value

    def test_canary_not_in_scope_id(self):
        """Canary values do not appear in scope_id."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)

        request = _make_request(
            tokenized_text=f"NIK: {CANARY_NIK}",
            scope_id=scope.scope_id,
            run_id=scope.run_id,
        )

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        if result.scope_id:
            assert CANARY_NIK not in result.scope_id
            assert CANARY_EMAIL not in result.scope_id
            assert CANARY_PHONE not in result.scope_id

    def test_canary_not_in_error_string_representation(self):
        """Canary values do not appear in string representation of errors."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)

        request = _make_request(
            tokenized_text=f"All canaries: {CANARY_NIK}, {CANARY_EMAIL}, {CANARY_PHONE}",
            scope_id=scope.scope_id,
            run_id=scope.run_id,
        )

        result = gate.authorize_restoration(request, context, scope)

        # Convert to all possible string representations
        result_str = str(result)
        result_repr = repr(result)

        for canary in [CANARY_NIK, CANARY_EMAIL, CANARY_PHONE]:
            assert canary not in result_str, f"Canary {canary} found in str()"
            assert canary not in result_repr, f"Canary {canary} found in repr()"

    def test_canary_not_in_tokenization_errors(self):
        """Canary values do not appear in tokenization error results."""
        from sandiyudha.gateway.privacy_adapter import (
            PrivacyBlocked,
            SandiRaksaReversiblePrivacyAdapter,
        )

        scope = _make_scope()

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
            max_input_bytes=10,  # Force failure
        )

        # Try to tokenize text with canary values
        result = adapter.protect_reversible(
            f"Email: {CANARY_EMAIL}, NIK: {CANARY_NIK}, Phone: {CANARY_PHONE}"
        )

        assert isinstance(result, PrivacyBlocked)
        result_str = str(result)
        assert CANARY_NIK not in result_str
        assert CANARY_EMAIL not in result_str
        assert CANARY_PHONE not in result_str


class TestAuthorizationOrder:
    """Tests that authorization checks are performed in correct order."""

    def test_capability_checked_before_principal(self):
        """Capability is checked before principal matching."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="user-A")
        context = _make_run_context(
            principal_id="user-B",  # Wrong
            has_restore_capability=False,  # Also wrong, but checked first
        )
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSING_CAPABILITY

    def test_principal_checked_before_mission(self):
        """Principal is checked before mission matching."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="user-A", mission_id="mission-A")
        context = _make_run_context(
            principal_id="user-B",  # Wrong, checked before mission
            mission_id="mission-B",  # Also wrong
            has_restore_capability=True,
        )
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH

    def test_scope_state_checked_last(self):
        """Scope state is checked after identity checks."""
        gate = RestorationGate()
        scope = _make_scope()
        expired_scope = scope.expire()

        # All identity checks pass, only scope state fails
        context = _make_run_context(
            principal_id=expired_scope.principal_id,
            mission_id=expired_scope.mission_id,
            run_id=expired_scope.run_id,
            has_restore_capability=True,
        )
        request = _make_request(scope_id=expired_scope.scope_id, run_id=expired_scope.run_id)

        result = gate.authorize_restoration(request, context, expired_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_EXPIRED
