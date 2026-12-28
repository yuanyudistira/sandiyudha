"""
State management for SandiYudha.

In-memory state adapter for F0. Durable storage in later milestones.
"""

from __future__ import annotations

from typing import Any, Protocol


class StateStore(Protocol):
    """
    Protocol for state storage implementations.

    State is scoped by run_id to isolate different executions.
    """

    def get(self, run_id: str, key: str) -> Any | None:
        """Get a value from state."""
        ...

    def set(self, run_id: str, key: str, value: Any) -> None:
        """Set a value in state."""
        ...

    def delete(self, run_id: str, key: str) -> bool:
        """Delete a value from state. Returns True if existed."""
        ...

    def clear_run(self, run_id: str) -> None:
        """Clear all state for a run."""
        ...


class InMemoryStateStore:
    """
    In-memory state store for F0.

    State is scoped by run_id. Not persistent across restarts.
    Not thread-safe (F0 is single-threaded).
    """

    def __init__(self):
        """Initialize the in-memory state store."""
        self._state: dict[str, dict[str, Any]] = {}

    def get(self, run_id: str, key: str) -> Any | None:
        """
        Get a value from state.

        Args:
            run_id: Run identifier for scope.
            key: State key.

        Returns:
            Value if exists, None otherwise.
        """
        run_state = self._state.get(run_id, {})
        return run_state.get(key)

    def set(self, run_id: str, key: str, value: Any) -> None:
        """
        Set a value in state.

        Args:
            run_id: Run identifier for scope.
            key: State key.
            value: Value to store.
        """
        if run_id not in self._state:
            self._state[run_id] = {}
        self._state[run_id][key] = value

    def delete(self, run_id: str, key: str) -> bool:
        """
        Delete a value from state.

        Args:
            run_id: Run identifier for scope.
            key: State key.

        Returns:
            True if key existed and was deleted.
        """
        if run_id in self._state and key in self._state[run_id]:
            del self._state[run_id][key]
            return True
        return False

    def clear_run(self, run_id: str) -> None:
        """
        Clear all state for a run.

        Args:
            run_id: Run identifier.
        """
        if run_id in self._state:
            del self._state[run_id]

    def clear_all(self) -> None:
        """Clear all state."""
        self._state.clear()

    def get_all(self, run_id: str) -> dict[str, Any]:
        """
        Get all state for a run.

        Args:
            run_id: Run identifier.

        Returns:
            Copy of all state for the run.
        """
        return dict(self._state.get(run_id, {}))

    @property
    def run_count(self) -> int:
        """Return number of runs with state."""
        return len(self._state)
