"""
Execution limits for SandiYudha.

Enforces step count, timeout, and deadline limits on agent execution.

F0-002 remediation: Host-owned cooperative budget with proper enforcement.
Check before operations and after agent execution.
"""

from __future__ import annotations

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
        if self.max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        if self.timeout_seconds < 1.0:
            raise ValueError("timeout_seconds must be at least 1.0")


class LimitEnforcer:
    """
    Cooperative limit enforcement for agent execution.

    F0-002: Host-owned budget tracking.
    - Tracks start time for timeout
    - Tracks step count
    - Tracks cancellation state
    - Methods to check before/after operations

    This is cooperative enforcement, NOT process isolation.
    Agents must call check methods; malicious agents could ignore them.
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
        self._cancelled = False
        self._timed_out = False
        self._deadline_exceeded = False

    @property
    def step_count(self) -> int:
        """Return the current step count."""
        return self._step_count

    @property
    def is_cancelled(self) -> bool:
        """Check if execution has been cancelled."""
        return self._cancelled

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
        return datetime.now() >= self._limits.deadline

    @property
    def elapsed_seconds(self) -> float:
        """Return elapsed time in seconds."""
        return time.monotonic() - self._start_time

    @property
    def remaining_seconds(self) -> float:
        """Return remaining time in seconds (may be negative if exceeded)."""
        return self._limits.timeout_seconds - self.elapsed_seconds

    def cancel(self) -> None:
        """Cancel execution."""
        self._cancelled = True

    def increment_step(self) -> None:
        """
        Increment step count and check limit.

        F0-002: Called by host/gateway before each operation.

        Raises:
            LimitExceeded: If max_steps exceeded.
        """
        self._step_count += 1
        if self._step_count > self._limits.max_steps:
            raise LimitExceeded(
                "MAX_STEPS",
                f"Maximum steps ({self._limits.max_steps}) exceeded",
            )

    def check_timeout(self) -> None:
        """
        Check timeout limit.

        F0-002: Called by host/gateway before each operation.

        Raises:
            LimitExceeded: If timeout exceeded.
        """
        elapsed = time.monotonic() - self._start_time
        if elapsed >= self._limits.timeout_seconds:
            self._timed_out = True
            raise LimitExceeded(
                "TIMEOUT",
                f"Timeout ({self._limits.timeout_seconds}s) exceeded after {elapsed:.2f}s",
            )

    def check_deadline(self) -> None:
        """
        Check deadline limit.

        F0-002: Called by host/gateway before each operation.

        Raises:
            LimitExceeded: If deadline exceeded.
        """
        if self._limits.deadline is not None and datetime.now() >= self._limits.deadline:
            self._deadline_exceeded = True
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
        if self._cancelled:
            raise LimitExceeded("CANCELLED", "Execution was cancelled")

    def check_all(self) -> None:
        """
        Check all limits.

        F0-002: Called before and after agent operations.

        Raises:
            LimitExceeded: If any limit is exceeded.
        """
        self.check_cancelled()
        self.check_timeout()
        self.check_deadline()
        # Note: step count is incremented separately per operation

    def check_step_limit(self) -> None:
        """
        Check if step limit would be exceeded by next step.

        F0-002: Called before incrementing to prevent one-off errors.

        Raises:
            LimitExceeded: If next step would exceed limit.
        """
        if self._step_count >= self._limits.max_steps:
            raise LimitExceeded(
                "MAX_STEPS",
                f"Maximum steps ({self._limits.max_steps}) reached",
            )

    def pre_operation_check(self) -> None:
        """
        Comprehensive pre-operation check.

        F0-002: Call this before each model/tool operation.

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
