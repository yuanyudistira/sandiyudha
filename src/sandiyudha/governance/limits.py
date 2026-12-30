"""
Execution limits for SandiYudha.

Enforces step count, timeout, deadline limits on agent execution.

F0-002 remediation: Host-owned cooperative budget with proper enforcement.
- Reserve budget BEFORE adapter invocation
- Count attempted operations even on failure
- Store budget violations in host state
- Ensure budget violation cannot produce successful final mission
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from datetime import datetime


class LimitExceeded(Exception):
    """Raised when an execution limit is exceeded."""

    def __init__(self, limit_type: str, message: str):
        super().__init__(message)
        self.limit_type = limit_type
        self.message = message


@dataclass
class Limits:
    """
    Execution limits configuration.

    Attributes:
        max_steps: Maximum number of steps allowed.
        timeout_seconds: Maximum execution time in seconds.
        deadline: Optional absolute deadline timestamp.
    """

    max_steps: int = field(default=100)
    timeout_seconds: float = field(default=300.0)
    deadline: datetime | None = field(default=None)

    def __post_init__(self) -> None:
        """Validate limits on creation."""
        if not isinstance(self.max_steps, int) or self.max_steps < 1:
            raise ValueError("max_steps must be an integer >= 1")
        if (
            not isinstance(self.timeout_seconds, (int, float))
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds < 1.0
        ):
            raise ValueError("timeout_seconds must be a finite number >= 1.0")


class LimitEnforcer:
    """
    Cooperative limit enforcement for agent execution.

    F0-002: Host-owned budget tracking.
    - Reserves budget BEFORE adapter invocation
    - Tracks attempted operations (not just successful ones)
    - Stores budget violations for safety evaluation
    - Budget violation prevents successful final mission

    This is cooperative enforcement, NOT process isolation.
    Agents must call check methods; malicious agents could ignore them.
    F0 only supports trusted built-in agents and does not protect
    against malicious Python code executing in the same process.
    """

    def __init__(self, limits: Limits):
        """
        Initialize the limit enforcer.

        Args:
            limits: Limits to enforce.
        """
        self._limits = limits
        self._start_time = time.monotonic()
        self._step_count = 0
        self._attempted_operations = 0  # F0-002: Track attempted, not just completed
        self._cancelled = False
        self._stop_notice = None
        self._timed_out = False
        self._deadline_exceeded = False
        self._budget_violation: str | None = None  # F0-002: Store violation reason

    @property
    def step_count(self) -> int:
        """Return the current step count."""
        return self._step_count

    @property
    def attempted_operations(self) -> int:
        """Return total attempted operations (F0-002)."""
        return self._attempted_operations

    @property
    def is_cancelled(self) -> bool:
        """Check if execution has been cancelled."""
        return self._cancelled or (self._stop_notice is not None and self._stop_notice.is_set())

    def bind_stop(self, notice):
        """Observe the host stop notification only during the bound execution."""
        if self.is_cancelled:
            self.cancel()
        self._stop_notice = notice

    @property
    def is_timed_out(self) -> bool:
        """Check if execution has timed out (without raising)."""
        if self._timed_out:
            return True
        elapsed = time.monotonic() - self._start_time
        return elapsed >= self._limits.timeout_seconds

    @property
    def is_deadline_exceeded(self) -> bool:
        """Check if deadline has been exceeded (without raising)."""
        if self._deadline_exceeded:
            return True
        if self._limits.deadline is None:
            return False
        return datetime.now(self._limits.deadline.tzinfo) >= self._limits.deadline

    @property
    def has_budget_violation(self) -> bool:
        """Check if any budget violation occurred (F0-002)."""
        return self._budget_violation is not None

    @property
    def budget_violation_reason(self) -> str | None:
        """Return budget violation reason if any (F0-002)."""
        return self._budget_violation

    @property
    def elapsed_seconds(self) -> float:
        """Return elapsed time in seconds."""
        return time.monotonic() - self._start_time

    @property
    def remaining_seconds(self) -> float:
        """Return remaining time in seconds (may be negative if exceeded)."""
        remaining = self._limits.timeout_seconds - self.elapsed_seconds
        deadline = self._limits.deadline
        if deadline is not None:
            remaining = min(remaining, (deadline - datetime.now(deadline.tzinfo)).total_seconds())
        return remaining

    def cancel(self) -> None:
        """Cancel execution."""
        self._cancelled = True
        if self._budget_violation is None:
            self._budget_violation = "CANCELLED"

    def _record_violation(self, violation_type: str) -> None:
        """Record a budget violation (F0-002)."""
        if self._budget_violation is None:
            self._budget_violation = violation_type

    def reserve_operation(self) -> None:
        """
        Reserve budget for an operation BEFORE invocation.

        F0-002: Called BEFORE each model/tool operation.
        This reserves the budget slot and increments attempted count.
        If budget is exhausted, raises LimitExceeded and records violation.

        Raises:
            LimitExceeded: If budget would be exceeded.
        """
        # Check all limits first
        self.check_all()

        # Check if step limit would be exceeded
        self.check_step_limit()

        # Reserve the slot by incrementing attempted count
        self._attempted_operations += 1

    def confirm_operation(self) -> None:
        """
        Confirm an operation completed (successfully or not).

        F0-002: Called AFTER each model/tool operation completes.
        The operation was attempted (reserved), now we count it as a step.

        Raises:
            LimitExceeded: If step limit now exceeded.
        """
        self._step_count += 1
        if self._step_count > self._limits.max_steps:
            self._record_violation("MAX_STEPS")
            raise LimitExceeded(
                "MAX_STEPS",
                f"Maximum steps ({self._limits.max_steps}) exceeded",
            )

    def increment_step(self) -> None:
        """
        Increment step count and check limit.

        Legacy method - prefer reserve_operation/confirm_operation.

        Raises:
            LimitExceeded: If max_steps exceeded.
        """
        self._step_count += 1
        if self._step_count > self._limits.max_steps:
            self._record_violation("MAX_STEPS")
            raise LimitExceeded(
                "MAX_STEPS",
                f"Maximum steps ({self._limits.max_steps}) exceeded",
            )

    def check_timeout(self) -> None:
        """
        Check timeout limit.

        Raises:
            LimitExceeded: If timeout exceeded.
        """
        elapsed = time.monotonic() - self._start_time
        if elapsed >= self._limits.timeout_seconds:
            self._timed_out = True
            self._record_violation("TIMEOUT")
            raise LimitExceeded(
                "TIMEOUT",
                f"Timeout ({self._limits.timeout_seconds}s) exceeded after {elapsed:.2f}s",
            )

    def check_deadline(self) -> None:
        """
        Check deadline limit.

        Raises:
            LimitExceeded: If deadline exceeded.
        """
        if (
            self._limits.deadline is not None
            and datetime.now(self._limits.deadline.tzinfo) >= self._limits.deadline
        ):
            self._deadline_exceeded = True
            self._record_violation("DEADLINE")
            raise LimitExceeded(
                "DEADLINE",
                f"Deadline {self._limits.deadline.isoformat()} exceeded",
            )

    def check_cancelled(self) -> None:
        """
        Check cancellation state.

        Raises:
            LimitExceeded: If execution has been cancelled.
        """
        if self.is_cancelled:
            self._record_violation("CANCELLED")
            raise LimitExceeded("CANCELLED", "Execution was cancelled")

    def check_all(self) -> None:
        """
        Check all limits (cancellation, timeout, deadline).

        F0-002: Called before and after agent operations.

        Raises:
            LimitExceeded: If any limit is exceeded.
        """
        self.check_cancelled()
        self.check_timeout()
        self.check_deadline()

    def check_step_limit(self) -> None:
        """
        Check if step limit would be exceeded by next step.

        F0-002: Called before incrementing to prevent one-off errors.

        Raises:
            LimitExceeded: If next step would exceed limit.
        """
        if max(self._step_count, self._attempted_operations) >= self._limits.max_steps:
            self._record_violation("MAX_STEPS")
            raise LimitExceeded(
                "MAX_STEPS",
                f"Maximum steps ({self._limits.max_steps}) reached",
            )

    def pre_operation_check(self) -> None:
        """
        Comprehensive pre-operation check.

        F0-002: Call this before each model/tool operation.
        Checks all limits and step budget.

        Raises:
            LimitExceeded: If any limit is exceeded or would be exceeded.
        """
        self.check_all()
        self.check_step_limit()

    def record_operation(self) -> None:
        """
        Record that an operation was performed.

        F0-002: Call this after each successful model/tool operation.

        Raises:
            LimitExceeded: If step limit now exceeded.
        """
        self.increment_step()

    def post_operation_check(self) -> None:
        """
        Post-operation check for cancellation and deadline.

        F0-002: Call this after each operation to catch violations
        that occurred during execution.

        Raises:
            LimitExceeded: If cancellation or deadline exceeded.
        """
        self.check_cancelled()
        self.check_deadline()
        self.check_timeout()
