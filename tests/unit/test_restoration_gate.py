"""
Unit tests for RestorationGate.

Tests authorization checks for restoration requests:
- Capability check
- Principal match
- Mission match
- Session/run match
- Scope state check
"""

from __future__ import annotations

import time

from sandiyudha.contracts.mission import InteractionChannel, Principal, RunContext
from sandiyudha.contracts.restoration import (
    RESTORATION_CAPABILITY,
    RestorationDenialReason,
    RestorationRequest,
)
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope
from sandiyudha.gateway.restoration_gate import RestorationGate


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


class TestCapabilityCheck:
    """Tests for restoration capability requirement."""

    def test_missing_capability_denied(self):
        """Missing privacy:restore capability results in denial."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSING_CAPABILITY

    def test_with_capability_without_registry_denied(self):
        """Having privacy:restore capability passes this check."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=True)
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        # Should pass (None means authorized)
        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID


class TestPrincipalMatch:
    """Tests for principal identity matching."""

    def test_principal_mismatch_denied(self):
        """Wrong principal results in denial."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="user-A")
        context = _make_run_context(principal_id="user-B")
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH

    def test_principal_match_without_registry_denied(self):
        """Matching principal passes this check."""
        gate = RestorationGate()
        scope = _make_scope(principal_id="same-user")
        context = _make_run_context(principal_id="same-user")
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID


class TestMissionMatch:
    """Tests for mission identity matching."""

    def test_mission_mismatch_denied(self):
        """Wrong mission results in denial."""
        gate = RestorationGate()
        scope = _make_scope(mission_id="mission-A")
        context = _make_run_context(mission_id="mission-B")
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSION_MISMATCH

    def test_mission_match_without_registry_denied(self):
        """Matching mission passes this check."""
        gate = RestorationGate()
        scope = _make_scope(mission_id="same-mission")
        context = _make_run_context(mission_id="same-mission")
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID


class TestSessionMatch:
    """Tests for session/run identity matching."""

    def test_session_mismatch_denied(self):
        """Wrong session/run_id results in denial."""
        gate = RestorationGate()
        scope = _make_scope(run_id="run-A")
        context = _make_run_context(run_id="run-B")
        request = _make_request(scope_id=scope.scope_id, run_id="run-B")

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SESSION_MISMATCH

    def test_session_match_without_registry_denied(self):
        """Matching session passes this check."""
        gate = RestorationGate()
        scope = _make_scope(run_id="same-run")
        context = _make_run_context(run_id="same-run")
        request = _make_request(scope_id=scope.scope_id, run_id="same-run")

        result = gate.authorize_restoration(request, context, scope)

        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID


class TestScopeStateCheck:
    """Tests for scope state validation."""

    def test_expired_scope_denied(self, monkeypatch):
        """Expired scope results in denial."""
        gate = RestorationGate()

        scope = _make_scope(expires_in_seconds=60.0)
        monkeypatch.setattr(time, "monotonic", lambda: scope.expires_monotonic + 1)

        context = _make_run_context()
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_EXPIRED

    def test_revoked_scope_denied(self):
        """Revoked scope results in denial."""
        gate = RestorationGate()
        scope = _make_scope()
        revoked_scope = scope.revoke()

        context = _make_run_context()
        request = _make_request(scope_id=revoked_scope.scope_id, run_id=revoked_scope.run_id)

        result = gate.authorize_restoration(request, context, revoked_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_REVOKED

    def test_closed_scope_denied(self):
        """Closed scope results in denial."""
        gate = RestorationGate()
        scope = _make_scope()
        closed_scope = scope.close()

        context = _make_run_context()
        request = _make_request(scope_id=closed_scope.scope_id, run_id=closed_scope.run_id)

        result = gate.authorize_restoration(request, context, closed_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_CLOSED

    def test_explicit_expired_state_denied(self):
        """Explicitly EXPIRED state scope results in denial."""
        gate = RestorationGate()
        scope = _make_scope()
        expired_scope = scope.expire()

        context = _make_run_context()
        request = _make_request(scope_id=expired_scope.scope_id, run_id=expired_scope.run_id)

        result = gate.authorize_restoration(request, context, expired_scope)

        assert result is not None
        assert result.reason_code == RestorationDenialReason.SCOPE_EXPIRED

    def test_active_scope_without_registry_denied(self):
        """Active, non-expired scope passes this check."""
        gate = RestorationGate()
        scope = _make_scope(expires_in_seconds=3600.0)

        context = _make_run_context()
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID


class TestCombinedAuthorization:
    """Tests for complete authorization flow."""

    def test_context_without_registry_denied(self):
        """When all checks pass, returns None (authorized)."""
        gate = RestorationGate()
        scope = _make_scope(
            principal_id="test-user",
            mission_id="mission-123",
            run_id="run-456",
        )
        context = _make_run_context(
            principal_id="test-user",
            mission_id="mission-123",
            run_id="run-456",
            has_restore_capability=True,
        )
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result.reason_code == RestorationDenialReason.SCOPE_INVALID

    def test_first_failure_stops_checks(self):
        """Authorization stops at first failure."""
        gate = RestorationGate()
        scope = _make_scope(
            principal_id="user-A",
            mission_id="mission-A",
            run_id="run-A",
        )
        # Missing capability should fail first
        context = _make_run_context(
            principal_id="user-B",  # Also wrong
            mission_id="mission-B",  # Also wrong
            run_id="run-B",  # Also wrong
            has_restore_capability=False,  # First check fails
        )
        request = _make_request(scope_id=scope.scope_id, run_id="run-B")

        result = gate.authorize_restoration(request, context, scope)

        # Should fail on capability check (first check)
        assert result is not None
        assert result.reason_code == RestorationDenialReason.MISSING_CAPABILITY

    def test_denial_includes_scope_id(self):
        """Denial result includes scope_id for audit."""
        gate = RestorationGate()
        scope = _make_scope()
        context = _make_run_context(has_restore_capability=False)
        request = _make_request(scope_id=scope.scope_id, run_id=scope.run_id)

        result = gate.authorize_restoration(request, context, scope)

        assert result is not None
        assert result.scope_id == scope.scope_id


class TestGateInitialization:
    """Tests for RestorationGate initialization."""

    def test_gate_without_registry(self):
        """Gate can be created without run registry."""
        gate = RestorationGate()
        assert gate._run_registry is None

    def test_gate_with_registry(self):
        """Gate can be created with run registry."""
        from sandiyudha.runtime.run_registry import ActiveRunRegistry

        registry = ActiveRunRegistry()
        gate = RestorationGate(run_registry=registry)

        assert gate._run_registry is registry

    def test_set_run_registry(self):
        """Run registry can be set after construction."""
        from sandiyudha.runtime.run_registry import ActiveRunRegistry

        gate = RestorationGate()
        registry = ActiveRunRegistry()

        gate.set_run_registry(registry)

        assert gate._run_registry is registry
