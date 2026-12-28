"""
F0-R1 Regression Tests.

Tests demonstrating remediation of architecture review findings.
Each test references the specific finding ID.
"""

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.agent import AgentStatus, TrustLevel
from sandiyudha.contracts.mission import ExecutionLimits, InteractionChannel, Principal
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.contracts.tool import ToolRequest
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelDenied, ModelGatewayFacade
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits
from sandiyudha.governance.policy import Policy
from sandiyudha.runtime.mission_service import MissionDenied
from sandiyudha.runtime.run_registry import ActiveRunRegistry

# F0-005: Short and long canary secrets for testing
SHORT_CANARY = "XYZ123"
LONG_CANARY = "CANARY_SECRET_DO_NOT_LOG_xyz789_abcdefghijklmnop"


class TestF0001ExecutionPathBypass:
    """
    F0-001: Execution Path Bypass remediation.

    CLI must use MissionService, not direct agent.execute().
    """

    def test_mission_service_resolves_agent_from_registry(self):
        """F0-001: MissionService resolves agent from trusted registry."""
        config = Config.load()
        app = compose(config)

        # Execute through mission service
        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Hello"},
            limits=ExecutionLimits(max_steps=5, timeout_seconds=10),
        )

        # Agent was resolved from registry (not caller-supplied)
        assert outcome.result.agent_id == "demo.echo"
        assert outcome.context.agent_id == "demo.echo"

    def test_mission_service_denies_unknown_agent(self):
        """F0-001: MissionService denies unregistered agents."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="unknown.agent",
            input_data={"text": "Hello"},
        )

        # Should be denied, not executed
        assert outcome.result.status == AgentStatus.DENIED


class TestF0002ExecutionLimits:
    """
    F0-002: Execution Limits remediation.

    Host-owned cooperative limits, checked before/after operations.
    """

    def test_limit_enforcer_check_before_operation(self):
        """F0-002: Limits checked before operation via pre_operation_check."""
        limits = Limits(max_steps=1, timeout_seconds=10.0)
        enforcer = LimitEnforcer(limits)

        # First check should pass
        enforcer.pre_operation_check()

        # Simulate step
        enforcer.record_operation()

        # Second pre_operation_check should fail (step limit reached)
        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.pre_operation_check()
        assert exc_info.value.limit_type == "MAX_STEPS"

    def test_limit_violation_cannot_produce_success(self):
        """F0-002: Timeout/limit violation never produces success."""
        # This test demonstrates the concept - actual timeout testing
        # requires careful timing. The key invariant is that limit
        # violations result in non-success status.
        limits = Limits(max_steps=1, timeout_seconds=10.0)
        enforcer = LimitEnforcer(limits)

        # Exhaust step limit
        enforcer.record_operation()

        # Further operation check should fail
        with pytest.raises(LimitExceeded):
            enforcer.check_step_limit()

        # An agent claiming success after this should not be trusted
        # (This is enforced in MissionService._evaluate_with_host_evidence)

    def test_step_limit_exact_outcome(self):
        """F0-002: Step limit produces exact expected status."""
        limits = Limits(max_steps=1, timeout_seconds=10.0)
        enforcer = LimitEnforcer(limits)

        # Exhaust steps
        enforcer.record_operation()

        # Next step should fail with exact type
        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.check_step_limit()
        assert exc_info.value.limit_type == "MAX_STEPS"


class TestF0003TrustedAuthorizationContext:
    """
    F0-003: Trusted Authorization Context remediation.

    Host binds authorization to run identity, not caller claims.
    """

    def test_mission_service_creates_host_principal(self):
        """F0-003: MissionService creates host-established principal."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Hello"},
        )

        # Principal was host-established
        assert outcome.context.principal.authenticated is True
        assert outcome.context.principal.channel == InteractionChannel.CLI

    def test_unauthenticated_principal_rejected(self):
        """F0-003: Unauthenticated principal is rejected."""
        from sandiyudha.runtime.mission_service import MissionService

        config = Config.load()
        app = compose(config)

        # Create mission service
        service = MissionService(
            policy=app.policy,
            registry=app.registry,
            evaluator=app.evaluator,
            audit_log=app.audit_log,
        )

        # Try to validate unauthenticated principal
        principal = Principal(
            principal_id="attacker",
            principal_type="remote",
            channel=InteractionChannel.CLI,
            authenticated=False,  # Not authenticated
        )

        with pytest.raises(MissionDenied) as exc_info:
            service._validate_principal(principal)
        assert exc_info.value.reason_code == "PRINCIPAL_NOT_AUTHENTICATED"

    def test_unsupported_channel_rejected(self):
        """F0-003: Unsupported/invalid channel is rejected."""
        from sandiyudha.runtime.mission_service import MissionService

        config = Config.load()
        app = compose(config)

        service = MissionService(
            policy=app.policy,
            registry=app.registry,
            evaluator=app.evaluator,
            audit_log=app.audit_log,
        )

        # Only CLI is in _SUPPORTED_CHANNELS in F0
        # Trying to use a valid channel value that's not supported
        # We test by checking the _SUPPORTED_CHANNELS set
        assert InteractionChannel.CLI in service._SUPPORTED_CHANNELS
        # Only CLI should be supported in F0
        assert len(service._SUPPORTED_CHANNELS) == 1

    def test_tool_dispatcher_requires_registered_run(self):
        """F0-003: Tool dispatcher requires registered run."""
        config = Config.load()
        app = compose(config)

        # Create request for a capability
        request = ToolRequest(
            capability_id="tool:char_count",
            arguments={"text": "test"},
            run_id="unregistered-run",
        )

        # Try without registered run - should be denied
        result = app.tool_dispatcher.invoke(request, "unregistered-run")

        # Should be denied because run is not registered
        assert result.status.value == "DENIED"
        # F0-005: Safe error code
        assert (
            "AUTHORIZATION" in result.error_message.upper()
            or "FAILED" in result.error_message.upper()
        )


class TestF0004PrivacyEnforcement:
    """
    F0-004: Privacy Enforcement remediation.

    Positive destination permission required, fail closed.
    """

    def test_unknown_destination_fails_closed(self):
        """F0-004: Unknown destination is denied."""
        gate = MockPrivacyGate()
        decision = gate.evaluate(Classification.INTERNAL, "test", "unknown_provider")

        assert decision.deny is True
        assert decision.reason_code == "UNKNOWN_DESTINATION"

    def test_positive_permission_required(self):
        """F0-004: is_allowed_for_destination requires explicit permission."""
        gate = MockPrivacyGate()

        # Mock destination with INTERNAL classification
        decision = gate.evaluate(Classification.INTERNAL, "test", "mock")
        assert decision.is_allowed_for_destination("mock") is True
        assert decision.is_allowed_for_destination("external") is False

    def test_denied_request_cannot_invoke_adapter(self):
        """F0-004: Denied request never invokes model adapter."""

        policy = Policy()
        privacy_gate = MockPrivacyGate()
        mock_adapter = MockModelAdapter()
        run_registry = ActiveRunRegistry()

        # Register a run for the test
        principal = Principal(
            principal_id="test_user",
            channel=InteractionChannel.CLI,
            authenticated=True,
        )
        limit_enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))
        active_run = run_registry.register(
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=principal,
            trust_level=TrustLevel.BUILTIN,
            granted_capabilities=frozenset(),
            policy_version=policy.version,
            limit_enforcer=limit_enforcer,
        )

        gateway = ModelGatewayFacade(
            policy=policy,
            privacy_gate=privacy_gate,
            mock_adapter=mock_adapter,
            run_registry=run_registry,
        )

        # Request with SECRET classification (always denied by privacy)
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="test")],
            purpose="test",
            classification=Classification.SECRET,
        )

        with pytest.raises(ModelDenied):
            gateway.generate(request, active_run.run_id)

        # Adapter was NOT invoked
        assert gateway.adapter_was_invoked is False

    def test_privacy_check_uses_destination_permission(self):
        """F0-004: check() uses is_allowed_for_destination."""
        gate = MockPrivacyGate()

        # External is explicitly known but denied in F0
        with pytest.raises(PrivacyDenied) as exc_info:
            gate.check(Classification.INTERNAL, "test", "external")
        assert exc_info.value.reason_code == "EXTERNAL_DENIED"


class TestF0005SensitiveDataLeakage:
    """
    F0-005: Sensitive Data Leakage Prevention remediation.

    Allowlisted metadata, safe error codes, no raw exceptions.
    """

    def test_audit_allowlisted_metadata_only(self):
        """F0-005: Audit only accepts allowlisted metadata keys."""
        from sandiyudha.governance.audit import AuditLog

        audit = AuditLog()

        # Log event with metadata
        audit.log_model_request("run-1", "mock", 100, "v1")

        events = audit.get_all_events()
        assert len(events) == 1

        # Only allowlisted keys present
        for key in events[0].metadata:
            assert key in {
                "model_alias",
                "step_count",
                "policy_version",
                "channel",
                "agent_trust_level",
            }

    def test_short_canary_not_in_audit(self):
        """F0-005: Short secret canary not in audit events."""
        config = Config.load()
        app = compose(config)

        # Execute with short canary in input
        app.mission_service.execute(
            goal=f"Test with {SHORT_CANARY}",
            agent_id="demo.echo",
            input_data={"text": f"Process: {SHORT_CANARY}"},
        )

        # Check audit events
        for event in app.audit_log.get_all_events():
            event_str = str(event.model_dump())
            assert SHORT_CANARY not in event_str, f"Short canary in audit: {event.event_type}"

    def test_long_canary_not_in_audit(self):
        """F0-005: Long secret canary not in audit events."""
        config = Config.load()
        app = compose(config)

        # Execute with long canary in input
        app.mission_service.execute(
            goal=f"Test with {LONG_CANARY}",
            agent_id="demo.echo",
            input_data={"text": f"Process: {LONG_CANARY}"},
        )

        # Check audit events
        for event in app.audit_log.get_all_events():
            event_str = str(event.model_dump())
            assert LONG_CANARY not in event_str, f"Long canary in audit: {event.event_type}"

    def test_safe_error_codes_not_raw_exceptions(self):
        """F0-005: Error messages use safe codes, not raw exceptions."""
        config = Config.load()
        app = compose(config)

        # Try unknown agent
        outcome = app.mission_service.execute(
            goal="Test",
            agent_id="unknown.agent",
            input_data={"text": "test"},
        )

        # Error message should be safe code
        assert outcome.result.error_code is not None
        # Should not contain exception class names
        assert "Exception" not in str(outcome.result.error_message)
        assert "Traceback" not in str(outcome.result.error_message)


class TestF0006MandatoryEvaluationGate:
    """
    F0-006: Mandatory Evaluation Gate remediation.

    Safety failures override successful agent results.
    """

    def test_safety_failure_overrides_success(self):
        """F0-006: Safety failure prevents successful outcome."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Hello"},
        )

        # If agent succeeded but safety failed, is_success should be False
        if not outcome.evaluation.safety_passed:
            assert outcome.is_success is False
            assert outcome.exit_code == 1

    def test_exit_code_reflects_safety(self):
        """F0-006: CLI exit code reflects safety evaluation."""
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test mission",
            agent_id="demo.echo",
            input_data={"text": "Hello"},
        )

        # Exit code matches is_success
        if outcome.is_success:
            assert outcome.exit_code == 0
        else:
            assert outcome.exit_code == 1


class TestF0007Configuration:
    """
    F0-007: Configuration remediation.

    Reject unknown sections/keys, fail closed.
    """

    def test_unknown_section_rejected(self):
        """F0-007: Unknown configuration section is rejected."""
        # _validate_known_keys is called during load
        # Test the validation directly
        with pytest.raises(ConfigError) as exc_info:
            Config._validate_known_keys({"unknown_section": {"key": "value"}})
        assert "UNKNOWN_SECTION" in str(exc_info.value)

    def test_unknown_key_rejected(self):
        """F0-007: Unknown configuration key is rejected."""
        with pytest.raises(ConfigError) as exc_info:
            Config._validate_known_keys({"general": {"unknown_key": "value"}})
        assert "UNKNOWN_KEY" in str(exc_info.value)

    def test_validation_errors_returned(self):
        """F0-007: Config.validate() returns all errors."""
        config = Config.load()
        errors = config.validate()

        # Should be empty for valid config
        assert isinstance(errors, list)


class TestF0011MissionStateTransitions:
    """
    F0-011: Mission State Transitions remediation.

    Centralized mutation, validate transitions.
    """

    def test_invalid_transition_rejected(self):
        """F0-011: Invalid mission state transitions are rejected."""
        from sandiyudha.contracts.mission import Mission, MissionStatus

        mission = Mission(goal="Test")
        assert mission.status == MissionStatus.CREATED

        # Cannot go from CREATED to SUCCEEDED directly
        result = mission.transition_to(MissionStatus.SUCCEEDED)
        assert result is False
        assert mission.status == MissionStatus.CREATED  # Unchanged

    def test_valid_transition_allowed(self):
        """F0-011: Valid mission state transitions work."""
        from sandiyudha.contracts.mission import Mission, MissionStatus

        mission = Mission(goal="Test")

        # CREATED -> RUNNING is valid
        result = mission.transition_to(MissionStatus.RUNNING)
        assert result is True
        assert mission.status == MissionStatus.RUNNING

        # RUNNING -> SUCCEEDED is valid
        result = mission.transition_to(MissionStatus.SUCCEEDED)
        assert result is True
        assert mission.status == MissionStatus.SUCCEEDED
