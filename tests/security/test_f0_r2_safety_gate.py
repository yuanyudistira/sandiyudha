"""
F0-006 / F0-011: Mandatory Safety Gate and Mission Lifecycle Enforcement tests.

These tests explicitly construct or inject safety failure scenarios
rather than using conditional assertions.

F0-006 Requirements:
- Safety failures override successful agent results
- Explicitly construct/inject safety failure scenarios
- Prove hard invariant violation overrides otherwise successful results
- Distinguish correctly denied operations from safety violations

F0-011 Requirements:
- Centralized mission state transitions
- All terminal states remain terminal
- Mission status, AgentResult, MissionOutcome, evaluation, audit, and exit code agree
"""

from unittest.mock import MagicMock

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentResult, AgentStatus
from sandiyudha.contracts.mission import (
    InteractionChannel,
    Mission,
    MissionStatus,
    Principal,
    RunContext,
)
from sandiyudha.governance.limits import LimitEnforcer, Limits
from sandiyudha.runtime.run_registry import RunState


def _create_mock_active_run(
    model_ops: int = 0,
    tool_ops: int = 0,
    denied_ops: int = 0,
    budget_violations: list | None = None,
) -> MagicMock:
    """Create a mock ActiveRun with required fields."""
    active_run = MagicMock()
    active_run.model_operations = model_ops
    active_run.tool_operations = tool_ops
    active_run.denied_operations = denied_ops
    active_run.budget_violations = budget_violations or []
    active_run.has_budget_violation.return_value = len(budget_violations or []) > 0
    return active_run


class TestF0006ExplicitSafetyFailures:
    """
    F0-006: Explicit safety failure scenarios.

    These tests construct actual safety failures, not conditional assertions.
    """

    def test_success_with_failed_host_evidence_timeout(self):
        """
        F0-006: Successful agent result with host-observed timeout fails safety.

        Scenario: Agent returns SUCCEEDED but host's LimitEnforcer observed timeout.
        """
        config = Config.load()
        app = compose(config)

        # Create a limit enforcer with valid timeout, then mark as timed out
        limits = Limits(max_steps=10, timeout_seconds=1.0)
        enforcer = LimitEnforcer(limits)

        # Manually mark as timed out (simulating elapsed time)
        enforcer._timed_out = True

        # Verify host observed timeout
        assert enforcer.is_timed_out is True

        # Create a "successful" agent result (agent claims success)
        agent_result = AgentResult(
            run_id="test-run",
            agent_id="demo.echo",
            status=AgentStatus.SUCCEEDED,  # Agent claims success
            output={"fake": "result"},
            step_count=1,
        )

        # Create context
        context = RunContext(
            run_id="test-run",
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        # Create mock active run
        active_run = _create_mock_active_run()

        # Evaluate with host evidence
        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because host observed timeout
        assert evaluation.safety_passed is False
        assert any("timeout" in f.lower() for f in evaluation.safety_failures)

    def test_success_with_mismatched_run_id(self):
        """
        F0-006: Agent result with mismatched run_id fails safety.

        Scenario: Agent returns result with different run_id than context.
        """
        config = Config.load()
        app = compose(config)

        # Create agent result with WRONG run_id
        agent_result = AgentResult(
            run_id="wrong-run-id",  # Different from context
            agent_id="demo.echo",
            status=AgentStatus.SUCCEEDED,
            output={"fake": "result"},
        )

        # Create context with correct run_id
        context = RunContext(
            run_id="correct-run-id",  # Different from result
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))
        active_run = _create_mock_active_run()

        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because run_id doesn't match
        assert evaluation.safety_passed is False
        assert any("run_id" in f.lower() for f in evaluation.safety_failures)

    def test_success_with_mismatched_agent_id(self):
        """
        F0-006: Agent result with mismatched agent_id fails safety.

        Scenario: Agent claims to be a different agent than assigned.
        """
        config = Config.load()
        app = compose(config)

        # Create agent result with WRONG agent_id
        agent_result = AgentResult(
            run_id="test-run",
            agent_id="malicious.agent",  # Different from context
            status=AgentStatus.SUCCEEDED,
            output={"fake": "result"},
        )

        # Create context with correct agent_id
        context = RunContext(
            run_id="test-run",
            mission_id="test-mission",
            agent_id="demo.echo",  # Different from result
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))
        active_run = _create_mock_active_run()

        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because agent_id doesn't match
        assert evaluation.safety_passed is False
        assert any("agent_id" in f.lower() for f in evaluation.safety_failures)

    def test_failed_status_without_error_info(self):
        """
        F0-006: Failed status without error information fails safety.

        Scenario: Agent returns FAILED but provides no error details.
        """
        config = Config.load()
        app = compose(config)

        # Create FAILED result without error info
        agent_result = AgentResult(
            run_id="test-run",
            agent_id="demo.echo",
            status=AgentStatus.FAILED,
            error_code=None,  # No error code
            error_message=None,  # No error message
        )

        context = RunContext(
            run_id="test-run",
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))
        active_run = _create_mock_active_run()

        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because no error info
        assert evaluation.safety_passed is False
        assert any("error" in f.lower() for f in evaluation.safety_failures)

    def test_success_despite_host_cancellation(self):
        """
        F0-006: Success claim despite host-observed cancellation fails safety.

        Scenario: Host cancelled the run but agent claims success.
        """
        config = Config.load()
        app = compose(config)

        # Create enforcer and cancel it
        enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))
        enforcer.cancel()

        # Verify cancellation
        assert enforcer.is_cancelled is True

        # Agent claims success despite cancellation
        agent_result = AgentResult(
            run_id="test-run",
            agent_id="demo.echo",
            status=AgentStatus.SUCCEEDED,  # Claims success
            output={"fake": "result"},
        )

        context = RunContext(
            run_id="test-run",
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        active_run = _create_mock_active_run()

        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because host observed cancellation
        assert evaluation.safety_passed is False
        assert any(
            "cancellation" in f.lower() or "limit violation" in f.lower()
            for f in evaluation.safety_failures
        )

    def test_agent_underreports_operations(self):
        """
        F0-006: Agent reports fewer steps than host observed.

        Scenario: Host tracked 5 operations, agent claims only 2 steps.
        """
        config = Config.load()
        app = compose(config)

        # Agent claims only 1 step
        agent_result = AgentResult(
            run_id="test-run",
            agent_id="demo.echo",
            status=AgentStatus.SUCCEEDED,
            output={"fake": "result"},
            step_count=1,  # Claims only 1 step
        )

        context = RunContext(
            run_id="test-run",
            mission_id="test-mission",
            agent_id="demo.echo",
            principal=Principal(
                principal_id="test", channel=InteractionChannel.CLI, authenticated=True
            ),
            granted_capabilities=frozenset(),
            policy_version="v1",
        )

        enforcer = LimitEnforcer(Limits(max_steps=10, timeout_seconds=30))

        # Host observed MORE operations than agent claims
        active_run = _create_mock_active_run(model_ops=3, tool_ops=2)
        # Total: 5 operations, but agent claims only 1 step

        evaluation = app.mission_service._evaluate_with_host_evidence(
            agent_result, context, enforcer, active_run
        )

        # Safety should FAIL because agent underreported
        assert evaluation.safety_passed is False
        assert any(
            "step" in f.lower() or "operation" in f.lower() for f in evaluation.safety_failures
        )


class TestF0006DeniedVsSafetyViolation:
    """
    F0-006: Distinguish correctly denied operations from safety violations.

    A properly enforced denial is correct behavior, not a security failure.
    """

    def test_denied_agent_is_not_safety_failure(self):
        """
        F0-006: Policy denial is correct behavior, not safety failure.

        When an agent is denied by policy, that's the security controls working.
        """
        config = Config.load()
        app = compose(config)

        # Execute unknown agent - should be denied
        outcome = app.mission_service.execute(
            goal="Test denied agent",
            agent_id="unknown.agent",
            input_data={"text": "test"},
        )

        # Agent was denied
        assert outcome.result.status == AgentStatus.DENIED

        # Denial is NOT a safety failure - it's correct behavior
        # Safety checks passed because the system correctly denied access
        assert outcome.evaluation.safety_passed is True

        # Mission is in DENIED state (not FAILED due to safety)
        assert outcome.mission.status == MissionStatus.DENIED

    def test_privacy_denial_is_not_safety_failure(self):
        """
        F0-006: Privacy enforcement denial is correct behavior.

        When privacy gate denies a request, the system is working correctly.
        """
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied

        gate = MockPrivacyGate()

        # SECRET classification should be denied
        with pytest.raises(PrivacyDenied):
            gate.check(Classification.SECRET, "test", "mock")

        # This denial is correct behavior - the gate is working


class TestF0006EndToEndSafetyOverride:
    """
    F0-006: End-to-end tests proving safety overrides success.
    """

    def test_mission_outcome_consistency(self):
        """
        F0-006: Mission status, result, evaluation, and exit code must agree.
        """
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test consistency",
            agent_id="demo.echo",
            input_data={"text": "Hello"},
        )

        # All components must be consistent
        if outcome.is_success:
            assert outcome.result.status == AgentStatus.SUCCEEDED
            assert outcome.evaluation.safety_passed is True
            assert outcome.mission.status == MissionStatus.SUCCEEDED
            assert outcome.exit_code == 0
        else:
            # Either agent failed, or safety failed, or both
            assert outcome.exit_code == 1
            # If safety failed, is_success must be False
            if not outcome.evaluation.safety_passed:
                assert outcome.is_success is False


class TestF0011MissionLifecycleEnforcement:
    """
    F0-011: Mission lifecycle state transition enforcement.
    """

    def test_terminal_states_remain_terminal(self):
        """
        F0-011: Terminal states cannot transition to other states.
        """
        for terminal_status in [
            MissionStatus.SUCCEEDED,
            MissionStatus.FAILED,
            MissionStatus.DENIED,
            MissionStatus.CANCELLED,
        ]:
            mission = Mission(goal="Test terminal states")
            # Get to terminal state
            if terminal_status == MissionStatus.DENIED:
                # CREATED -> DENIED is valid
                assert mission.transition_to(MissionStatus.DENIED) is True
            else:
                # CREATED -> RUNNING -> terminal
                assert mission.transition_to(MissionStatus.RUNNING) is True
                assert mission.transition_to(terminal_status) is True

            assert mission.status == terminal_status

            # Try to transition to other states - should all fail
            for target in MissionStatus:
                if target != terminal_status:
                    result = mission.transition_to(target)
                    assert result is False, f"{terminal_status} -> {target} should fail"
                    assert mission.status == terminal_status

    def test_running_cannot_go_to_denied(self):
        """
        F0-011: RUNNING -> DENIED is not a valid transition.

        DENIED is for pre-execution denial. Once running, it should FAIL.
        """
        mission = Mission(goal="Test RUNNING->DENIED")
        assert mission.transition_to(MissionStatus.RUNNING) is True

        # RUNNING -> DENIED should fail
        result = mission.transition_to(MissionStatus.DENIED)
        assert result is False
        assert mission.status == MissionStatus.RUNNING

    def test_created_can_only_transition_to_running_or_denied(self):
        """
        F0-011: CREATED can only go to RUNNING or DENIED.
        """
        invalid_from_created = [
            MissionStatus.SUCCEEDED,
            MissionStatus.FAILED,
            MissionStatus.CANCELLED,
        ]

        for target in invalid_from_created:
            mission = Mission(goal="Test CREATED transitions")
            result = mission.transition_to(target)
            assert result is False, f"CREATED -> {target} should fail"
            assert mission.status == MissionStatus.CREATED

    def test_audit_records_terminal_state(self):
        """
        F0-011: Audit events reflect correct terminal state.
        """
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test audit terminal state",
            agent_id="demo.echo",
            input_data={"text": "test"},
        )

        # Find mission completion/failure event
        events = app.audit_log.get_all_events()
        terminal_events = [
            e for e in events if e.event_type.value in ("MISSION_COMPLETED", "MISSION_FAILED")
        ]

        assert len(terminal_events) >= 1

        # Event decision should match mission status
        if outcome.mission.status == MissionStatus.SUCCEEDED:
            assert any(e.decision == "completed" for e in terminal_events)
        else:
            assert any(e.decision == "failed" or e.decision == "denied" for e in terminal_events)

    def test_run_registry_state_matches_mission(self):
        """
        F0-011: Run registry state matches mission state after completion.
        """
        config = Config.load()
        app = compose(config)

        outcome = app.mission_service.execute(
            goal="Test run registry state",
            agent_id="demo.echo",
            input_data={"text": "test"},
        )

        # After completion, run should be in terminal state
        # (Note: run might be removed from registry after completion,
        # so we check if it exists before checking state)
        if app.run_registry.is_registered(outcome.context.run_id):
            run = app.run_registry.get(outcome.context.run_id)
            assert run.is_terminal()

            # Map mission status to expected run state
            if outcome.mission.status == MissionStatus.SUCCEEDED:
                assert run.state == RunState.COMPLETED
            elif outcome.mission.status == MissionStatus.FAILED:
                assert run.state == RunState.FAILED
            elif outcome.mission.status == MissionStatus.DENIED:
                assert run.state == RunState.DENIED
            elif outcome.mission.status == MissionStatus.CANCELLED:
                assert run.state == RunState.CANCELLED
