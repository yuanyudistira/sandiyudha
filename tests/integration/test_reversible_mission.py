"""
Integration test for reversible privacy mission.

End-to-end test demonstrating:
1. Create mission
2. Create scope
3. Tokenize input
4. Verify tokenized output has no PII
5. Restore output
6. Verify restored matches original
7. Close scope
8. Verify mappings cleared

Security invariants:
- Full lifecycle demonstration
- PII never exposed in tokenized output
- Restoration requires authorization
- Scope closure clears all mappings
"""

from __future__ import annotations

import re

import pytest

from sandiraksa.sdk import PrivacyScopeState, restore
from sandiyudha.contracts.mission import InteractionChannel, Principal, RunContext
from sandiyudha.contracts.restoration import RESTORATION_CAPABILITY, RestorationRequest
from sandiyudha.gateway.privacy_adapter import (
    PrivacyResult,
    SandiRaksaReversiblePrivacyAdapter,
)
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope
from sandiyudha.gateway.restoration_gate import RestorationGate


# Token pattern for verification
TOKEN_PATTERN = re.compile(r"\[\[SR_[A-Z][A-Z0-9_]{1,31}_[a-f0-9]{32}\]\]")


def _make_principal(principal_id: str = "test-user") -> Principal:
    """Create a test principal."""
    return Principal(
        principal_id=principal_id,
        principal_type="local_user",
        channel=InteractionChannel.CLI,
        authenticated=True,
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


class TestReversibleMissionEndToEnd:
    """End-to-end integration test for reversible privacy mission."""

    def test_full_lifecycle_tokenize_restore_close(self):
        """
        Complete lifecycle test:
        1. Create mission context
        2. Create scope
        3. Tokenize input with PII
        4. Verify tokenized output has no PII
        5. Authorize restoration
        6. Restore output
        7. Verify restored matches original
        8. Close scope
        9. Verify mappings cleared
        """
        # Test data with various PII types
        original_text = (
            "Contact: john.doe@example.com, "
            "Phone: +62812345678901, "
            "ID: 3171231505950001"
        )
        email_pii = "john.doe@example.com"
        phone_pii = "+62812345678901"

        # 1. Create mission context
        principal = _make_principal("user-integration-test")
        mission_id = "mission-integration-123"
        run_id = "run-integration-456"

        context = _make_run_context(
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
            has_restore_capability=True,
        )

        # 2. Create scope
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="INT-TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        assert scope.status == PrivacyScopeState.ACTIVE
        assert scope.is_usable() is True

        # 3. Tokenize input
        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="INT-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible(original_text)

        assert isinstance(result, PrivacyResult)
        tokenized_text = result.protected_text

        # 4. Verify tokenized output has no PII
        # Email should be replaced with token
        assert email_pii not in tokenized_text, "Email PII leaked in tokenized output"
        assert phone_pii not in tokenized_text, "Phone PII leaked in tokenized output"

        # Should contain tokens
        tokens_found = TOKEN_PATTERN.findall(tokenized_text)
        assert len(tokens_found) > 0, "No tokens found in tokenized output"

        # 5. Authorize restoration
        gate = RestorationGate()
        request = RestorationRequest(
            tokenized_text=tokenized_text,
            scope_id=scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, context, scope)
        assert authorization is None, f"Authorization failed: {authorization}"

        # 6. Restore output
        restoration_result = restore(
            tokenized_text=tokenized_text,
            scope=scope.sdk_scope,
            store=scope.mapping_store,
        )

        from sandiraksa.sdk import RestorationResult

        assert isinstance(restoration_result, RestorationResult)
        restored_text = restoration_result.restored_text

        # 7. Verify restored matches original
        assert restored_text == original_text, (
            f"Restored text does not match original.\n"
            f"Original:  {original_text}\n"
            f"Restored:  {restored_text}"
        )

        # 8. Close scope
        mapping_count_before_close = scope.mapping_store.count
        assert mapping_count_before_close > 0, "No mappings stored"

        closed_scope = scope.close()

        assert closed_scope.status == PrivacyScopeState.CLOSED
        assert closed_scope.is_usable() is False

        # 9. Verify mappings cleared
        assert closed_scope.mapping_store.count == 0, "Mappings not cleared on close"

    def test_multiple_tokenizations_same_scope(self):
        """Multiple tokenization operations reuse the same scope."""
        principal = _make_principal("user-multi")
        mission_id = "mission-multi-123"
        run_id = "run-multi-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="MULTI-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="MULTI-TEST-POLICY",
            scope=scope,
        )

        # First tokenization
        text1 = "Email: alice@example.com"
        result1 = adapter.protect_reversible(text1)
        assert isinstance(result1, PrivacyResult)

        # Second tokenization with same email
        text2 = "Contact alice@example.com again"
        result2 = adapter.protect_reversible(text2)
        assert isinstance(result2, PrivacyResult)

        # Same email should produce same token within scope
        # Extract tokens
        tokens1 = TOKEN_PATTERN.findall(result1.protected_text)
        tokens2 = TOKEN_PATTERN.findall(result2.protected_text)

        assert len(tokens1) == 1
        assert len(tokens2) == 1
        assert tokens1[0] == tokens2[0], "Same value should produce same token within scope"

    def test_restoration_denied_after_scope_close(self):
        """Restoration is denied after scope is closed."""
        principal = _make_principal("user-close")
        mission_id = "mission-close-123"
        run_id = "run-close-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="CLOSE-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CLOSE-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Email: bob@example.com")
        assert isinstance(result, PrivacyResult)
        tokenized_text = result.protected_text

        # Close scope
        closed_scope = scope.close()

        # Attempt restoration
        gate = RestorationGate()
        context = _make_run_context(
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
        )
        request = RestorationRequest(
            tokenized_text=tokenized_text,
            scope_id=closed_scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, context, closed_scope)

        assert authorization is not None
        from sandiyudha.contracts.restoration import RestorationDenialReason

        assert authorization.reason_code == RestorationDenialReason.SCOPE_CLOSED

    def test_clean_text_passthrough(self):
        """Text without PII passes through unchanged."""
        principal = _make_principal("user-clean")
        mission_id = "mission-clean-123"
        run_id = "run-clean-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="CLEAN-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CLEAN-TEST-POLICY",
            scope=scope,
        )

        clean_text = "Hello world, this is just plain text without any PII."
        result = adapter.protect_reversible(clean_text)

        assert isinstance(result, PrivacyResult)
        assert result.protected_text == clean_text
        assert result.status == "clean"
        assert result.entity_counts == {} or len(result.entity_counts) == 0


class TestMissionFailureScenarios:
    """Test scenarios where mission operations fail."""

    def test_tokenization_on_expired_scope_fails(self):
        """Tokenization fails when scope expires."""
        import time

        principal = _make_principal("user-expire")
        mission_id = "mission-expire-123"
        run_id = "run-expire-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="EXPIRE-TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=0.01,  # Expires in 10ms
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="EXPIRE-TEST-POLICY",
            scope=scope,
        )

        # Wait for expiry
        time.sleep(0.02)

        from sandiyudha.gateway.privacy_adapter import PrivacyBlocked

        result = adapter.protect_reversible("Email: expire@example.com")

        assert isinstance(result, PrivacyBlocked)
        assert result.reason_code == "SCOPE_NOT_ACTIVE"

    def test_restoration_by_wrong_principal_fails(self):
        """Restoration fails when attempted by wrong principal."""
        principal = _make_principal("user-owner")
        mission_id = "mission-auth-123"
        run_id = "run-auth-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="AUTH-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="AUTH-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Email: owner@example.com")
        assert isinstance(result, PrivacyResult)

        # Try restoration with different principal
        gate = RestorationGate()
        wrong_context = _make_run_context(
            principal_id="user-attacker",  # Wrong principal
            mission_id=mission_id,
            run_id=run_id,
        )
        request = RestorationRequest(
            tokenized_text=result.protected_text,
            scope_id=scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, wrong_context, scope)

        assert authorization is not None
        from sandiyudha.contracts.restoration import RestorationDenialReason

        assert authorization.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH


class TestScopeIsolation:
    """Test that different scopes are properly isolated."""

    def test_different_scopes_different_tokens(self):
        """Same value produces different tokens in different scopes."""
        principal = _make_principal("user-isolation")
        email = "same@example.com"

        # Scope 1
        scope1 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-1",
            run_id="run-1",
            policy_id="ISO-TEST-POLICY",
            policy_version="1.0.0",
        )

        # Scope 2
        scope2 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-2",
            run_id="run-2",
            policy_id="ISO-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter1 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="ISO-TEST-POLICY",
            scope=scope1,
        )
        adapter2 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="ISO-TEST-POLICY",
            scope=scope2,
        )

        result1 = adapter1.protect_reversible(f"Email: {email}")
        result2 = adapter2.protect_reversible(f"Email: {email}")

        assert isinstance(result1, PrivacyResult)
        assert isinstance(result2, PrivacyResult)

        # Extract tokens
        tokens1 = TOKEN_PATTERN.findall(result1.protected_text)
        tokens2 = TOKEN_PATTERN.findall(result2.protected_text)

        assert len(tokens1) == 1
        assert len(tokens2) == 1
        # Different scopes produce different tokens
        assert tokens1[0] != tokens2[0], "Different scopes should produce different tokens"

    def test_scope_cannot_restore_other_scope_tokens(self):
        """Tokens from one scope cannot be restored with another scope."""
        principal = _make_principal("user-cross-scope")

        # Scope 1 - tokenize
        scope1 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-1",
            run_id="run-1",
            policy_id="CROSS-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter1 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CROSS-TEST-POLICY",
            scope=scope1,
        )

        result1 = adapter1.protect_reversible("Email: cross@example.com")
        assert isinstance(result1, PrivacyResult)

        # Scope 2 - try to restore scope 1's tokens
        scope2 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-2",
            run_id="run-2",
            policy_id="CROSS-TEST-POLICY",
            policy_version="1.0.0",
        )

        # Attempt restoration with scope 2
        from sandiraksa.sdk import RestorationDenied

        restore_result = restore(
            tokenized_text=result1.protected_text,
            scope=scope2.sdk_scope,
            store=scope2.mapping_store,  # Different store
        )

        # Should fail - token not found in scope 2's store
        assert isinstance(restore_result, RestorationDenied)
