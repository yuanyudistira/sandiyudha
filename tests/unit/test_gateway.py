"""
Unit tests for gateway layer.

Tests mock model, model gateway facade, and privacy gate.
"""

import pytest

from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelDenied, ModelGatewayFacade
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy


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
        # If this doesn't hang or fail on network, it passes
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        # Should complete immediately without network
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

        # Same input should give same output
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
        # F0-004: "external" is a known destination that is denied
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
    """Tests for ModelGatewayFacade."""

    @pytest.fixture
    def gateway(self):
        """Create a configured model gateway."""
        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()
        audit_log = AuditLog()

        return ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            audit_log=audit_log,
        )

    def test_gateway_allows_mock_model(self, gateway):
        """Gateway allows mock model requests."""
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        response = gateway.generate(request, "run-1")

        assert response.is_mock is True
        assert response.content

    def test_gateway_denies_external_model(self, gateway):
        """Gateway denies external model requests."""
        request = ModelRequest(
            model_alias="gpt-4",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with pytest.raises(ModelDenied) as exc_info:
            gateway.generate(request, "run-1")

        assert exc_info.value.reason_code == "MODEL_DENIED"

    def test_gateway_denies_unknown_classification(self, gateway):
        """Gateway denies requests with UNKNOWN classification."""
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.UNKNOWN,
        )

        with pytest.raises(ModelDenied):
            gateway.generate(request, "run-1")

    def test_gateway_is_model_available(self, gateway):
        """is_model_available checks policy."""
        assert gateway.is_model_available("mock") is True
        assert gateway.is_model_available("gpt-4") is False

    def test_gateway_available_models(self, gateway):
        """available_models lists only mock in F0."""
        models = gateway.available_models
        assert models == ["mock"]
