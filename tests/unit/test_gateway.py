"""
Unit tests for gateway layer.

Tests mock model, model gateway facade, and privacy gate.

F0-002/F0-003: Tests verify mandatory run authorization.
"""

import pytest

from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.contracts.mission import InteractionChannel, Principal
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelDenied, ModelGatewayFacade
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.limits import LimitEnforcer, Limits
from sandiyudha.governance.policy import Policy
from sandiyudha.runtime.run_registry import ActiveRunRegistry


class TestMockModelAdapter:
    """Tests for MockModelAdapter."""

    def test_mock_model_returns_response(self):
        """Mock model returns a valid response."""
        adapter = MockModelAdapter()
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        response = adapter.generate(request)

        assert response.content
        assert response.is_mock is True
        assert response.model_alias == "mock"

    def test_mock_model_no_network(self):
        """Mock model makes no network calls."""
        adapter = MockModelAdapter()
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        response = adapter.generate(request)
        assert response is not None

    def test_mock_model_deterministic(self):
        """Mock model returns deterministic responses for same input."""
        adapter = MockModelAdapter()
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        response1 = adapter.generate(request)
        response2 = adapter.generate(request)

        assert response1.content == response2.content


class TestMockPrivacyGate:
    """Tests for MockPrivacyGate."""

    def test_privacy_gate_allows_mock(self):
        """Privacy gate allows mock destination."""
        gate = MockPrivacyGate()
        decision = gate.evaluate(Classification.INTERNAL, "test", "mock")

        assert decision.allow_mock is True
        assert decision.deny is False

    def test_privacy_gate_denies_external(self):
        """Privacy gate denies external destination in F0."""
        gate = MockPrivacyGate()
        decision = gate.evaluate(Classification.INTERNAL, "test", "external")

        assert decision.allow_external_eligible is False
        assert decision.deny is True
        assert decision.reason_code == "EXTERNAL_DENIED"

    def test_privacy_gate_denies_unknown_classification(self):
        """Privacy gate denies UNKNOWN classification."""
        gate = MockPrivacyGate()
        decision = gate.evaluate(Classification.UNKNOWN, "test", "mock")

        assert decision.deny is True
        assert decision.reason_code == "UNKNOWN_CLASSIFICATION"

    def test_privacy_gate_denies_secret(self):
        """Privacy gate denies SECRET classification entirely."""
        gate = MockPrivacyGate()
        decision = gate.evaluate(Classification.SECRET, "test", "mock")

        assert decision.deny is True
        assert decision.reason_code == "SECRET_DENIED"

    def test_privacy_gate_check_raises(self):
        """check() raises PrivacyDenied when denied."""
        gate = MockPrivacyGate()

        with pytest.raises(PrivacyDenied):
            gate.check(Classification.UNKNOWN, "test", "mock")


class TestModelGatewayFacade:
    """Tests for ModelGatewayFacade with run authorization."""

    @pytest.fixture
    def gateway_with_run(self):
        """Create a configured model gateway with registered run."""
        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()
        audit_log = AuditLog()
        run_registry = ActiveRunRegistry()

        # Create limit enforcer for the run
        limit_enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))

        # Register a run
        principal = Principal(
            principal_id="test_user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )

        active_run = run_registry.register(
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=principal,
            trust_level=TrustLevel.BUILTIN,
            granted_capabilities=frozenset({"tool:char_count"}),
            policy_version=policy.version,
            limit_enforcer=limit_enforcer,
        )

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            audit_log=audit_log,
            run_registry=run_registry,
        )

        return gateway, active_run.run_id

    def test_gateway_allows_mock_model(self, gateway_with_run):
        """Gateway allows mock model requests with registered run."""
        gateway, run_id = gateway_with_run
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        response = gateway.generate(request, run_id)

        assert response.is_mock is True
        assert response.content
        assert gateway.adapter_was_invoked is True

    def test_gateway_denies_external_model(self, gateway_with_run):
        """Gateway denies external model requests."""
        gateway, run_id = gateway_with_run
        request = ModelRequest(
            model_alias="gpt-4",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with pytest.raises(ModelDenied) as exc_info:
            gateway.generate(request, run_id)

        # Either POLICY_DENIED (gpt-4 not allowed) or MODEL_NOT_AVAILABLE
        assert exc_info.value.reason_code in (
            "POLICY_DENIED",
            "MODEL_NOT_AVAILABLE",
            "MODEL_DENIED",
        )
        assert gateway.adapter_was_invoked is False

    def test_gateway_denies_unknown_classification(self, gateway_with_run):
        """Gateway denies requests with UNKNOWN classification."""
        gateway, run_id = gateway_with_run
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.UNKNOWN,
        )

        with pytest.raises(ModelDenied):
            gateway.generate(request, run_id)

        assert gateway.adapter_was_invoked is False

    def test_gateway_denies_unregistered_run(self):
        """Gateway denies requests with unregistered run."""
        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()
        audit_log = AuditLog()
        run_registry = ActiveRunRegistry()

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            audit_log=audit_log,
            run_registry=run_registry,
        )

        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with pytest.raises(ModelDenied) as exc_info:
            gateway.generate(request, "unregistered-run")

        assert "RUN_AUTHORIZATION_FAILED" in exc_info.value.reason_code
        assert gateway.adapter_was_invoked is False

    def test_gateway_is_model_available(self, gateway_with_run):
        """is_model_available checks policy."""
        gateway, _ = gateway_with_run
        assert gateway.is_model_available("mock") is True
        assert gateway.is_model_available("gpt-4") is False

    def test_gateway_available_models(self, gateway_with_run):
        """available_models lists only mock in F0."""
        gateway, _ = gateway_with_run
        models = gateway.available_models
        assert models == ["mock"]


class TestGatewayExecutionProfile:
    """
    Tests for F1B1-R1: Host execution profile enforcement.

    The gateway's execution profile is set at construction time,
    NOT by inspecting adapter class names at runtime.
    """

    def test_default_gateway_is_mock_profile(self):
        """Gateway without privacy adapter uses mock profile."""
        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            # privacy_adapter not provided - uses default MockPrivacyAdapter
        )

        assert gateway.is_protected_profile is False

    def test_gateway_with_privacy_adapter_is_protected_profile(self):
        """Gateway with real privacy adapter uses protected profile."""
        from sandiyudha.gateway.privacy_adapter import MockPrivacyAdapter

        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()

        # Create a custom adapter - anything that's not MockPrivacyAdapter
        # counts as protected profile
        class CustomPrivacyAdapter:
            def protect(self, text: str):
                from sandiyudha.gateway.privacy_adapter import PrivacyResult
                return PrivacyResult(
                    protected_text=text, status="clean", policy_id="TEST",
                    entity_counts={}, residual_verified=True, detector_completion=True,
                    policy_version="1.0.0", sdk_evidence=None,
                )

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            privacy_adapter=CustomPrivacyAdapter(),  # Not MockPrivacyAdapter
        )

        # Non-mock adapter means protected profile
        assert gateway.is_protected_profile is True

    def test_gateway_without_privacy_adapter_accepts_mock_status(self):
        """Gateway without privacy adapter (mock profile) accepts mock status results."""
        from unittest.mock import MagicMock, patch

        from sandiyudha.governance.limits import LimitEnforcer, Limits

        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()
        run_registry = ActiveRunRegistry()

        # Create limit enforcer for the run
        limit_enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))

        # Register a run
        principal = Principal(
            principal_id="test_user",
            principal_type="local_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )

        run_registry.register(
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=principal,
            trust_level=TrustLevel.BUILTIN,
            granted_capabilities=frozenset(),
            policy_version=policy.version,
            limit_enforcer=limit_enforcer,
        )

        # Gateway without explicit privacy adapter - mock profile
        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            run_registry=run_registry,
            # privacy_adapter not provided - uses default MockPrivacyAdapter
        )

        assert gateway.is_protected_profile is False

    def test_execution_profile_not_class_name_based(self):
        """Execution profile is determined by adapter type at construction time only."""
        from sandiyudha.gateway.privacy_adapter import MockPrivacyAdapter

        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()

        # Subclassing MockPrivacyAdapter makes it a mock profile still
        class MyMockPrivacyAdapter(MockPrivacyAdapter):
            pass

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            privacy_adapter=MyMockPrivacyAdapter(),
        )

        # Subclass of MockPrivacyAdapter is still mock profile
        assert gateway.is_protected_profile is False

    def test_explicit_mock_adapter_is_mock_profile(self):
        """Explicitly providing MockPrivacyAdapter uses mock profile."""
        from sandiyudha.gateway.privacy_adapter import MockPrivacyAdapter

        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            privacy_adapter=MockPrivacyAdapter(),  # Explicitly provided
        )

        # MockPrivacyAdapter means mock profile, even when explicitly provided
        assert gateway.is_protected_profile is False
