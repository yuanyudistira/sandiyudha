"""
Unit tests for ReversiblePrivacyScope.

Tests host-controlled scope lifecycle, expiry enforcement,
state transitions, and monotonic clock usage.
"""

from __future__ import annotations

import time
from unittest.mock import patch

import pytest

from sandiraksa.sdk import PrivacyScopeState
from sandiyudha.contracts.mission import InteractionChannel, Principal
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope, ScopeLifecycleError


def _make_principal(principal_id: str = "test-user") -> Principal:
    """Create a test principal."""
    return Principal(
        principal_id=principal_id,
        principal_type="local_user",
        channel=InteractionChannel.CLI,
        authenticated=True,
    )


class TestScopeCreation:
    """Tests for scope creation via factory method."""

    def test_create_scope_success(self):
        """Create a scope with valid parameters."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        assert scope.principal_id == "test-user"
        assert scope.mission_id == "mission-123"
        assert scope.run_id == "run-456"
        assert scope.policy_id == "TEST-POLICY"
        assert scope.policy_version == "1.0.0"
        assert scope.status == PrivacyScopeState.ACTIVE
        assert scope.is_usable() is True

    def test_create_scope_generates_unique_id(self):
        """Each scope gets a unique identifier."""
        principal = _make_principal()

        scope1 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-1",
            run_id="run-1",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        scope2 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-2",
            run_id="run-2",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        assert scope1.scope_id != scope2.scope_id

    def test_create_scope_creates_mapping_store(self):
        """Scope creation includes an ephemeral mapping store."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        assert scope.mapping_store is not None
        assert scope.mapping_store.scope_id == scope.scope_id
        assert scope.mapping_store.count == 0

    def test_create_scope_invalid_principal(self):
        """Creating scope with empty principal fails."""
        principal = Principal(
            principal_id="",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="run-456",
                policy_id="TEST-POLICY",
                policy_version="1.0.0",
            )

        assert "INVALID_PRINCIPAL" in exc_info.value.reason_code

    def test_create_scope_invalid_mission_id(self):
        """Creating scope with empty mission_id fails."""
        principal = _make_principal()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="",
                run_id="run-456",
                policy_id="TEST-POLICY",
                policy_version="1.0.0",
            )

        assert "INVALID_MISSION_ID" in exc_info.value.reason_code

    def test_create_scope_invalid_run_id(self):
        """Creating scope with empty run_id fails."""
        principal = _make_principal()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="",
                policy_id="TEST-POLICY",
                policy_version="1.0.0",
            )

        assert "INVALID_RUN_ID" in exc_info.value.reason_code

    def test_create_scope_invalid_policy_id(self):
        """Creating scope with empty policy_id fails."""
        principal = _make_principal()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="run-456",
                policy_id="",
                policy_version="1.0.0",
            )

        assert "INVALID_POLICY_ID" in exc_info.value.reason_code

    def test_create_scope_invalid_policy_version(self):
        """Creating scope with empty policy_version fails."""
        principal = _make_principal()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="run-456",
                policy_id="TEST-POLICY",
                policy_version="",
            )

        assert "INVALID_POLICY_VERSION" in exc_info.value.reason_code

    def test_create_scope_invalid_expiry(self):
        """Creating scope with zero or negative expiry fails."""
        principal = _make_principal()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="run-456",
                policy_id="TEST-POLICY",
                policy_version="1.0.0",
                expires_in_seconds=0,
            )

        assert "INVALID_EXPIRY" in exc_info.value.reason_code

        with pytest.raises(ScopeLifecycleError) as exc_info:
            ReversiblePrivacyScope.create_scope(
                principal=principal,
                mission_id="mission-123",
                run_id="run-456",
                policy_id="TEST-POLICY",
                policy_version="1.0.0",
                expires_in_seconds=-1,
            )

        assert "INVALID_EXPIRY" in exc_info.value.reason_code


class TestScopeExpiry:
    """Tests for expiry enforcement using monotonic clock."""

    def test_is_expired_false_when_active(self):
        """Scope is not expired immediately after creation."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        assert scope.is_expired() is False

    def test_is_expired_true_after_expiry(self):
        """Scope is expired after TTL passes."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=0.01,  # 10ms
        )

        # Wait for expiry
        time.sleep(0.02)

        assert scope.is_expired() is True
        assert scope.is_usable() is False

    def test_is_usable_checks_both_status_and_expiry(self):
        """is_usable() checks both ACTIVE status and expiry."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        # Active and not expired
        assert scope.is_usable() is True

        # Close the scope
        closed_scope = scope.close()
        assert closed_scope.is_usable() is False

    def test_monotonic_clock_used_for_expiry(self):
        """Expiry enforcement uses monotonic clock."""
        principal = _make_principal()

        # Create scope and capture the monotonic times
        before_creation = time.monotonic()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=100.0,
        )

        after_creation = time.monotonic()

        # Verify monotonic timestamps are within expected range
        assert scope.created_monotonic >= before_creation
        assert scope.created_monotonic <= after_creation
        assert scope.expires_monotonic == scope.created_monotonic + 100.0

    def test_expired_scope_not_usable(self):
        """Expired scope cannot be used for operations."""
        principal = _make_principal()

        # Create a scope that expires immediately
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=0.001,  # 1ms
        )

        time.sleep(0.01)

        assert scope.is_expired() is True
        assert scope.is_usable() is False
        # Status remains ACTIVE until explicitly transitioned
        assert scope.status == PrivacyScopeState.ACTIVE


class TestScopeStateTransitions:
    """Tests for scope state transitions."""

    def test_close_transitions_to_closed(self):
        """close() transitions scope to CLOSED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        closed_scope = scope.close()

        assert closed_scope.status == PrivacyScopeState.CLOSED
        assert closed_scope.is_usable() is False

    def test_revoke_transitions_to_revoked(self):
        """revoke() transitions scope to REVOKED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        revoked_scope = scope.revoke()

        assert revoked_scope.status == PrivacyScopeState.REVOKED
        assert revoked_scope.is_usable() is False

    def test_expire_transitions_to_expired(self):
        """expire() transitions scope to EXPIRED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        expired_scope = scope.expire()

        assert expired_scope.status == PrivacyScopeState.EXPIRED
        assert expired_scope.is_usable() is False

    def test_close_clears_mappings(self):
        """close() clears the mapping store."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        # Add a mapping
        scope.mapping_store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        assert scope.mapping_store.count == 1

        # Close clears mappings
        closed_scope = scope.close()
        assert closed_scope.mapping_store.count == 0

    def test_revoke_clears_mappings(self):
        """revoke() clears the mapping store."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        # Add a mapping
        scope.mapping_store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        assert scope.mapping_store.count == 1

        # Revoke clears mappings
        revoked_scope = scope.revoke()
        assert revoked_scope.mapping_store.count == 0

    def test_expire_clears_mappings(self):
        """expire() clears the mapping store."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        # Add a mapping
        scope.mapping_store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        assert scope.mapping_store.count == 1

        # Expire clears mappings
        expired_scope = scope.expire()
        assert expired_scope.mapping_store.count == 0

    def test_invalid_transition_from_closed(self):
        """Cannot transition from CLOSED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        closed_scope = scope.close()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            closed_scope.close()

        assert "INVALID_TRANSITION" in exc_info.value.reason_code

    def test_invalid_transition_from_revoked(self):
        """Cannot transition from REVOKED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        revoked_scope = scope.revoke()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            revoked_scope.close()

        assert "INVALID_TRANSITION" in exc_info.value.reason_code

    def test_invalid_transition_from_expired(self):
        """Cannot transition from EXPIRED state."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        expired_scope = scope.expire()

        with pytest.raises(ScopeLifecycleError) as exc_info:
            expired_scope.revoke()

        assert "INVALID_TRANSITION" in exc_info.value.reason_code


class TestScopeImmutability:
    """Tests that scope attributes cannot be modified."""

    def test_scope_is_frozen_dataclass(self):
        """ReversiblePrivacyScope is immutable."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        # Cannot modify attributes
        with pytest.raises(AttributeError):
            scope.principal_id = "hacked"  # type: ignore

        with pytest.raises(AttributeError):
            scope.mission_id = "hacked"  # type: ignore

    def test_state_transition_returns_new_scope(self):
        """State transitions return new scope instances."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        closed_scope = scope.close()

        # Original scope is unchanged
        assert scope.status == PrivacyScopeState.ACTIVE
        assert closed_scope.status == PrivacyScopeState.CLOSED

        # Different objects
        assert scope is not closed_scope

    def test_scope_preserves_attributes_on_transition(self):
        """State transitions preserve all scope attributes."""
        principal = _make_principal()

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        closed_scope = scope.close()

        assert closed_scope.principal_id == scope.principal_id
        assert closed_scope.mission_id == scope.mission_id
        assert closed_scope.run_id == scope.run_id
        assert closed_scope.policy_id == scope.policy_id
        assert closed_scope.policy_version == scope.policy_version
        assert closed_scope.created_monotonic == scope.created_monotonic
        assert closed_scope.expires_monotonic == scope.expires_monotonic
