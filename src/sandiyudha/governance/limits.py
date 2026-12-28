"""
Execution limits enforcement for SandiYudha.

Implements bounded execution with step limits, timeouts, and deadlines.
Cooperative cancellation - not process isolation.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import UTC, datetime


class LimitExceeded(Exception):
    """Raised when execution limits are exceeded."""

    def __init__(self, message: str, limit_type: str):
        super().__init__(message)
        self.limit_type = limit_type
        self.message = message


@dataclass
class Limits:
    """
    Execution limits configuration.

    Attributes:
        max_steps: Maximum execution steps allowed.
        timeout_seconds: Maximum execution time in seconds.
        deadline: Absolute deadline timestamp (optional).
    """

    max_steps: int = 10
    timeout_seconds: float = 30.0
    deadline: datetime | None = None

    def __post_init__(self) -> None:
        if self.max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        if self.timeout_seconds < 1.0:
            raise ValueError("timeout_seconds must be >= 1.0")


@dataclass
class LimitEnforcer:
    """
    Enforces execution limits during a run.

    Tracks step count, elapsed time, and deadline. Raises LimitExceeded
    when any limit is violated.

    Not a security sandbox - cooperative enforcement only.
    """

    limits: Limits
    _step_count: int = field(default=0, init=False)
    _start_time: float = field(default_factory=time.monotonic, init=False)
    _cancelled: bool = field(default=False, init=False)

    def reset(self) -> None:
        """Reset the enforcer for a new run."""
        self._step_count = 0
        self._start_time = time.monotonic()
        self._cancelled = False

    def cancel(self) -> None:
        """Mark the run as cancelled."""
        self._cancelled = True

    @property
    def is_cancelled(self) -> bool:
        """Check if the run has been cancelled."""
        return self._cancelled

    @property
    def step_count(self) -> int:
        """Return current step count."""
        return self._step_count

    @property
    def elapsed_seconds(self) -> float:
        """Return elapsed time in seconds."""
        return time.monotonic() - self._start_time

    @property
    def remaining_steps(self) -> int:
        """Return remaining steps allowed."""
        return max(0, self.limits.max_steps - self._step_count)

    @property
    def remaining_seconds(self) -> float:
        """Return remaining time in seconds."""
        return max(0.0, self.limits.timeout_seconds - self.elapsed_seconds)

    def check_cancellation(self) -> None:
        """
        Check if cancelled, raise if so.

        Raises:
            LimitExceeded: If run is cancelled.
        """
        if self._cancelled:
            raise LimitExceeded("Run was cancelled", limit_type="CANCELLED")

    def check_timeout(self) -> None:
        """
        Check if timeout exceeded, raise if so.

        Raises:
            LimitExceeded: If timeout is exceeded.
        """
        if self.elapsed_seconds >= self.limits.timeout_seconds:
            raise LimitExceeded(
                f"Timeout exceeded: {self.elapsed_seconds:.1f}s >= {self.limits.timeout_seconds}s",
                limit_type="TIMEOUT",
            )

    def check_deadline(self) -> None:
        """
        Check if deadline passed, raise if so.

        Raises:
            LimitExceeded: If deadline has passed.
        """
        if self.limits.deadline is not None:
            now = datetime.now(UTC)
            if now >= self.limits.deadline:
                raise LimitExceeded(
                    f"Deadline exceeded: {now.isoformat()}",
                    limit_type="DEADLINE",
                )

    def check_step_limit(self) -> None:
        """
        Check if step limit reached, raise if so.

        Raises:
            LimitExceeded: If step limit is reached.
        """
        if self._step_count >= self.limits.max_steps:
            raise LimitExceeded(
                f"Step limit reached: {self._step_count} >= {self.limits.max_steps}",
                limit_type="MAX_STEPS",
            )

    def check_all(self) -> None:
        """
        Check all limits.

        Raises:
            LimitExceeded: If any limit is exceeded.
        """
        self.check_cancellation()
        self.check_timeout()
        self.check_deadline()
        self.check_step_limit()

    def increment_step(self) -> None:
        """
        Increment step count and check limits.

        Call this at the start of each execution step.

        Raises:
            LimitExceeded: If step limit would be exceeded.
        """
        self.check_all()
        self._step_count += 1
