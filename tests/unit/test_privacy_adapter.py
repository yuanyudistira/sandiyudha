"""
Unit tests for privacy adapters.

Tests for MockPrivacyAdapter, SandiRaksaTextPrivacyAdapter,
and SandiRaksaReversiblePrivacyAdapter.
"""

from __future__ import annotations

from importlib.util import find_spec

import pytest

from sandiyudha.gateway.privacy_adapter import (
    MockPrivacyAdapter,
    PrivacyAdapterConfigError,
    PrivacyBlocked,
    PrivacyResult,
)


class TestMockPrivacyAdapter:
    """Tests for MockPrivacyAdapter."""

    def test_protect_returns_input_unchanged(self):
        """Mock adapter returns input text unchanged."""
        adapter = MockPrivacyAdapter()
        result = adapter.protect("Hello world")

        assert isinstance(result, PrivacyResult)
        assert result.protected_text == "Hello world"
        assert result.status == "mock"

    def test_protect_uses_configured_policy_id(self):
        """Mock adapter uses the configured policy ID."""
        adapter = MockPrivacyAdapter(policy_id="TEST-POLICY-123")
        result = adapter.protect("Test")

        assert result.policy_id == "TEST-POLICY-123"

    def test_protect_returns_empty_entity_counts(self):
        """Mock adapter returns empty entity counts."""
        adapter = MockPrivacyAdapter()
        result = adapter.protect("Test")

        assert result.entity_counts == {}

    def test_protect_does_not_verify_residual(self):
        """Mock adapter does not verify residual."""
        adapter = MockPrivacyAdapter()
        result = adapter.protect("Test")

        assert result.residual_verified is False


class TestSandiRaksaTextPrivacyAdapterUnit:
    """Unit tests for SandiRaksaTextPrivacyAdapter (mocked SDK)."""

    def test_adapter_requires_sandiraksa_sdk(self):
        """Adapter requires sandiraksa SDK to be available."""
        # This test verifies the adapter can be imported
        # (SDK is available in the test environment)
        from sandiyudha.gateway.privacy_adapter import SandiRaksaTextPrivacyAdapter

        # Should be importable
        assert SandiRaksaTextPrivacyAdapter is not None


@pytest.mark.skipif(find_spec("sandiraksa") is None, reason="SDK profile")
class TestSandiRaksaReversiblePrivacyAdapterUnit:
    """Unit tests for SandiRaksaReversiblePrivacyAdapter."""

    def test_adapter_requires_sandiraksa_sdk(self):
        """Adapter requires sandiraksa SDK to be available."""
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter

        # Should be importable
        assert SandiRaksaReversiblePrivacyAdapter is not None

    def test_adapter_requires_active_scope(self):
        """Adapter requires an active scope."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        # Create and close a scope
        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )
        closed_scope = scope.close()

        with pytest.raises(PrivacyAdapterConfigError) as exc_info:
            SandiRaksaReversiblePrivacyAdapter(
                policy_id="TEST-POLICY",
                scope=closed_scope,
            )

        assert exc_info.value.error_code == "SCOPE_NOT_ACTIVE"

    def test_adapter_protect_reversible_success(self):
        """protect_reversible() returns tokenized text on success."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Contact: test@example.com")

        assert isinstance(result, PrivacyResult)
        assert "[[SR_EMAIL_ADDRESS_" in result.protected_text
        assert result.status == "protected"

    def test_adapter_protect_clean_text(self):
        """protect_reversible() returns clean status for text without PII."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Hello world, no PII here")

        assert isinstance(result, PrivacyResult)
        assert result.protected_text == "Hello world, no PII here"
        assert result.status == "clean"

    def test_adapter_protect_includes_evidence(self):
        """protect_reversible() includes SDK evidence."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Email: user@test.com")

        assert isinstance(result, PrivacyResult)
        assert result.sdk_evidence is not None
        assert result.residual_verified is True
        assert result.detector_completion is True

    def test_adapter_protect_method_alias(self):
        """protect() is an alias for protect_reversible()."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect("Test text")

        assert isinstance(result, PrivacyResult)

    def test_adapter_scope_state_enforcement(self, monkeypatch):
        """protect_reversible() checks scope state on each call."""
        import time

        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=60.0,
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
        )

        monkeypatch.setattr(time, "monotonic", lambda: scope.expires_monotonic + 1)

        result = adapter.protect_reversible("Test text")

        assert isinstance(result, PrivacyBlocked)
        assert result.reason_code == "SCOPE_NOT_ACTIVE"

    def test_adapter_invalid_scope_type(self):
        """Adapter rejects invalid scope type."""
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter

        with pytest.raises(PrivacyAdapterConfigError) as exc_info:
            SandiRaksaReversiblePrivacyAdapter(
                policy_id="TEST-POLICY",
                scope="not-a-scope",  # type: ignore
            )

        assert exc_info.value.error_code == "INVALID_SCOPE_TYPE"


@pytest.mark.skipif(find_spec("sandiraksa") is None, reason="SDK profile")
class TestTokenizationBlockedPropagation:
    """Tests for TokenizationBlocked propagation."""

    def test_oversized_input_blocked(self):
        """Oversized input results in PrivacyBlocked."""
        from sandiyudha.contracts.mission import InteractionChannel, Principal
        from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
        from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

        principal = Principal(
            principal_id="test-user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-123",
            run_id="run-456",
            policy_id="TEST-POLICY",
            policy_version="1.0.0",
        )

        # Create adapter with very small max_input_bytes
        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="TEST-POLICY",
            scope=scope,
            max_input_bytes=10,  # Very small
        )

        result = adapter.protect_reversible("This text is definitely longer than 10 bytes")

        assert isinstance(result, PrivacyBlocked)
        assert "oversized" in result.reason_code.lower()
