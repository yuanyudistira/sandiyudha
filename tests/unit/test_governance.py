"""
Unit tests for governance layer.

Tests policy, limits, and audit components.
"""

import pytest

from sandiyudha.contracts.events import EventType
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.limits import LimitEnforcer, LimitExceeded, Limits
from sandiyudha.governance.policy import Policy, PolicyDenied


class TestPolicy:
    """Tests for Policy engine."""

    def test_policy_deny_by_default(self):
        """Policy denies unknown agents by default."""
        policy = Policy()
        assert policy.is_agent_allowed("unknown.agent") is False
        assert policy.is_agent_allowed("demo.echo") is True

    def test_policy_cannot_disable_deny_by_default(self):
        """Policy cannot have deny_by_default=False."""
        with pytest.raises(ValueError) as exc_info:
            Policy(deny_by_default=False)
        assert "deny_by_default must be True" in str(exc_info.value)

    def test_policy_check_agent_raises(self):
        """check_agent raises PolicyDenied for unknown agents."""
        policy = Policy()
        with pytest.raises(PolicyDenied) as exc_info:
            policy.check_agent("unknown.agent")
        assert exc_info.value.reason_code == "AGENT_DENIED"

    def test_policy_check_capability_denied_for_unknown_agent(self):
        """Capability is denied for unknown agents."""
        policy = Policy()
        assert policy.is_capability_allowed("unknown.agent", "tool:char_count") is False

    def test_policy_check_capability_denied_for_unauthorized(self):
        """Capability is denied if not in agent's allowed set."""
        policy = Policy()
        # demo.echo exists but file_read is not allowed
        assert policy.is_capability_allowed("demo.echo", "tool:file_read") is False
        # demo.echo has char_count allowed
        assert policy.is_capability_allowed("demo.echo", "tool:char_count") is True

    def test_policy_check_model_denied(self):
        """External model aliases are denied."""
        policy = Policy()
        assert policy.is_model_allowed("mock") is True
        assert policy.is_model_allowed("gpt-4") is False
        assert policy.is_model_allowed("external-model") is False

    def test_policy_check_model_raises(self):
        """check_model raises PolicyDenied for denied models."""
        policy = Policy()
        with pytest.raises(PolicyDenied) as exc_info:
            policy.check_model("gpt-4")
        assert exc_info.value.reason_code == "MODEL_DENIED"

    def test_policy_get_granted_capabilities(self):
        """get_granted_capabilities returns frozenset."""
        policy = Policy()
        caps = policy.get_granted_capabilities("demo.echo")
        assert isinstance(caps, frozenset)
        assert "tool:char_count" in caps

        # Unknown agent gets empty set
        unknown_caps = policy.get_granted_capabilities("unknown.agent")
        assert unknown_caps == frozenset()


class TestLimits:
    """Tests for Limits and LimitEnforcer."""

    def test_limits_validation(self):
        """Limits validates constraints."""
        with pytest.raises(ValueError):
            Limits(max_steps=0)  # Must be >= 1

        with pytest.raises(ValueError):
            Limits(timeout_seconds=0.5)  # Must be >= 1.0

    def test_limit_enforcer_step_limit(self):
        """LimitEnforcer enforces step limit."""
        limits = Limits(max_steps=3)
        enforcer = LimitEnforcer(limits)

        # Steps 1, 2, 3 should work
        enforcer.increment_step()
        enforcer.increment_step()
        enforcer.increment_step()

        # Step 4 should raise
        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.increment_step()
        assert exc_info.value.limit_type == "MAX_STEPS"

    def test_limit_enforcer_timeout(self):
        """LimitEnforcer enforces timeout."""
        limits = Limits(max_steps=100, timeout_seconds=1.0)  # Minimum allowed timeout
        enforcer = LimitEnforcer(limits)

        # Manually set start time in the past to simulate timeout
        enforcer._start_time = enforcer._start_time - 2.0

        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.check_timeout()
        assert exc_info.value.limit_type == "TIMEOUT"

    def test_limit_enforcer_cancellation(self):
        """LimitEnforcer handles cancellation."""
        limits = Limits(max_steps=10)
        enforcer = LimitEnforcer(limits)

        assert enforcer.is_cancelled is False
        enforcer.cancel()
        assert enforcer.is_cancelled is True

        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.check_cancelled()
        assert exc_info.value.limit_type == "CANCELLED"

    def test_limit_enforcer_check_all(self):
        """check_all checks timeout/deadline/cancellation, not steps."""
        limits = Limits(max_steps=1, timeout_seconds=1.0)
        enforcer = LimitEnforcer(limits)

        # check_all should not raise initially
        enforcer.check_all()

        # Cancel and check_all should fail
        enforcer.cancel()
        with pytest.raises(LimitExceeded) as exc_info:
            enforcer.check_all()
        assert exc_info.value.limit_type == "CANCELLED"


class TestAuditLog:
    """Tests for AuditLog."""

    def test_audit_log_append_and_get(self):
        """AuditLog appends and retrieves events."""
        audit = AuditLog()

        # Log some events
        audit.bind_host_identity("mission-1", "run-1")
        audit.log_mission_created("mission-1", "v1")
        audit.log_mission_started("mission-1", "run-1", "v1")

        # Retrieve events
        events = audit.get_events("run-1")
        assert len(events) == 1
        assert events[0].event_type == EventType.MISSION_STARTED

    def test_audit_log_bounded_memory(self):
        """AuditLog enforces max_events limit."""
        audit = AuditLog(max_events=5)

        # Add more than max
        for i in range(10):
            audit.log_mission_created(f"mission-{i}", "v1")

        # Should only retain 5
        assert audit.retained_count == 5
        assert audit.event_count == 10  # Total appended

    def test_audit_log_metadata_only(self):
        """AuditLog events have no payload fields."""
        audit = AuditLog()
        audit.log_mission_created("mission-1", "v1")

        events = audit.get_all_events()
        event = events[0]

        # Verify no payload-like fields
        field_names = set(type(event).model_fields.keys())
        forbidden = {"payload", "data", "content", "body", "arguments"}
        assert field_names.intersection(forbidden) == set()

    def test_audit_log_get_events_by_type(self):
        """get_events_by_type filters correctly."""
        audit = AuditLog()
        audit.log_mission_created("m1", "v1")
        audit.log_mission_started("m1", "r1", "v1")
        audit.log_mission_completed("m1", "r1", 100, "v1")

        created = audit.get_events_by_type(EventType.MISSION_CREATED)
        assert len(created) == 1

        completed = audit.get_events_by_type(EventType.MISSION_COMPLETED)
        assert len(completed) == 1
