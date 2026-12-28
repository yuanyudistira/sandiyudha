"""
Security tests for fail-closed behavior.

Tests that security-critical failures result in denial, not bypass.
"""

import pytest

from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelDenied, ModelGatewayFacade
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.policy import Policy, PolicyDenied


class TestFailClosedPolicy:
    """Tests for fail-closed policy behavior."""

    def test_unknown_agent_denied(self):
        """Unknown agent is denied, not allowed by default."""
        policy = Policy()

        with pytest.raises(PolicyDenied):
            policy.check_agent("completely.unknown.agent")

    def test_unknown_capability_denied(self):
        """Unknown capability is denied for known agent."""
        policy = Policy()

        # demo.echo is known, but shell_execute is not allowed
        assert policy.is_capability_allowed("demo.echo", "tool:shell_execute") is False

        with pytest.raises(PolicyDenied):
            policy.check_capability("demo.echo", "tool:shell_execute")

    def test_external_model_denied(self):
        """External model is denied even if requested."""
        policy = Policy()

        with pytest.raises(PolicyDenied):
            policy.check_model("gpt-4-turbo")


class TestFailClosedPrivacy:
    """Tests for fail-closed privacy behavior."""

    def test_unknown_classification_denied(self):
        """Unknown classification is denied entirely."""
        gate = MockPrivacyGate()

        decision = gate.evaluate(Classification.UNKNOWN, "test", "mock")
        assert decision.deny is True

        with pytest.raises(PrivacyDenied):
            gate.check(Classification.UNKNOWN, "test", "mock")

    def test_secret_classification_denied(self):
        """SECRET classification is denied for all destinations."""
        gate = MockPrivacyGate()

        for destination in ["mock", "local", "openai", "external"]:
            decision = gate.evaluate(Classification.SECRET, "test", destination)
            assert decision.deny is True, f"SECRET should be denied for {destination}"

    def test_external_destination_denied(self):
        """External destination denied in F0."""
        gate = MockPrivacyGate()

        for external in ["openai", "anthropic", "azure", "external"]:
            decision = gate.evaluate(Classification.PUBLIC, "test", external)
            assert decision.allow_external_eligible is False


class TestFailClosedConfig:
    """Tests for fail-closed configuration."""

    def test_invalid_mode_rejected(self):
        """Non-mock mode is rejected in F0."""
        with pytest.raises(ConfigError) as exc_info:
            Config._from_dict({"general": {"mode": "live"}})
        # F0-007: Error code, not descriptive message
        assert "INVALID_MODE" in str(exc_info.value)

    def test_deny_by_default_required(self):
        """deny_by_default=False is rejected."""
        with pytest.raises(ConfigError):
            Config._from_dict({"policy": {"deny_by_default": False}})

    def test_log_payloads_rejected(self):
        """log_payloads=True is rejected."""
        with pytest.raises(ConfigError):
            Config._from_dict({"audit": {"log_payloads": True}})


class TestFailClosedGateway:
    """Tests for fail-closed model gateway."""

    @pytest.fixture
    def gateway(self):
        """Create model gateway."""
        return ModelGatewayFacade(
            policy=Policy(),
            privacy_gate=MockPrivacyGate(),
            mock_adapter=MockModelAdapter(),
        )

    def test_external_model_route_denied(self, gateway):
        """External model route is denied, no outbound call."""
        request = ModelRequest(
            model_alias="gpt-4",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with pytest.raises(ModelDenied):
            gateway.generate(request, "run-1")

    def test_no_fallback_on_privacy_failure(self, gateway):
        """Privacy failure does not fallback to raw data."""
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.UNKNOWN,
        )

        # Should raise, not proceed with raw data
        with pytest.raises(ModelDenied):
            gateway.generate(request, "run-1")


class TestFailClosedLimits:
    """Tests for fail-closed limit enforcement."""

    def test_step_limit_terminates(self):
        """Step limit terminates execution."""
        from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits

        limits = Limits(max_steps=1)
        enforcer = LimitEnforcer(limits)

        enforcer.increment_step()  # First step OK

        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.increment_step()  # Second step fails

        assert exc_info.value.limit_type == "MAX_STEPS"

    def test_timeout_terminates(self):
        """Timeout terminates execution."""
        from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits

        limits = Limits(max_steps=100, timeout_seconds=1.0)  # Minimum allowed
        enforcer = LimitEnforcer(limits)

        # Manually set start time in the past to simulate timeout
        enforcer._start_time = enforcer._start_time - 2.0

        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.check_timeout()

        assert exc_info.value.limit_type == "TIMEOUT"
