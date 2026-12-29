"""
Restoration authorization gate for SandiYudha.

Enforces authorization checks before allowing token restoration.

SandiYudha owns: capability checking, principal validation, mission binding,
session validation, and scope state verification.
SandiRaksa owns: actual token restoration primitives.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sandiraksa.sdk import PrivacyScopeState

from sandiyudha.contracts.restoration import (
    RESTORATION_CAPABILITY,
    RestorationDenialReason,
    RestorationDenied,
    RestorationRequest,
)

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext
    from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope
    from sandiyudha.runtime.run_registry import ActiveRunRegistry


class RestorationGate:
    """
    Gate that authorizes restoration requests.

    Performs all authorization checks before restoration can proceed:
    1. Capability check: run_context must have 'privacy:restore' capability
    2. Principal match: scope.principal_id must match run_context.principal.principal_id
    3. Mission match: scope.mission_id must match run_context.mission_id
    4. Session match: scope.run_id must match run_context.run_id
    5. Scope state: scope must be ACTIVE and not expired

    Security invariants:
    - All checks must pass before restoration
    - Fail-closed on any check failure
    - Safe error codes only (no sensitive data)
    """

    def __init__(self, run_registry: ActiveRunRegistry | None = None) -> None:
        """
        Initialize the restoration gate.

        Args:
            run_registry: Active run registry for run validation.
        """
        self._run_registry = run_registry

    def set_run_registry(self, run_registry: ActiveRunRegistry) -> None:
        """
        Set the run registry (for bootstrap wiring).

        Args:
            run_registry: The active run registry.
        """
        self._run_registry = run_registry

    def authorize_restoration(
        self,
        request: RestorationRequest,
        run_context: RunContext,
        scope: ReversiblePrivacyScope,
    ) -> RestorationDenied | None:
        """
        Authorize a restoration request.

        Performs all authorization checks in order. Returns RestorationDenied
        with specific reason_code on first failure, or None if authorized.

        Args:
            request: The restoration request.
            run_context: Current run context.
            scope: The reversible privacy scope.

        Returns:
            RestorationDenied with reason_code if denied, None if authorized.
        """
        scope_id = scope.scope_id

        # 1. Capability check
        if not run_context.has_capability(RESTORATION_CAPABILITY):
            return RestorationDenied(
                reason_code=RestorationDenialReason.MISSING_CAPABILITY,
                scope_id=scope_id,
            )

        # 2. Principal match
        if scope.principal_id != run_context.principal.principal_id:
            return RestorationDenied(
                reason_code=RestorationDenialReason.PRINCIPAL_MISMATCH,
                scope_id=scope_id,
            )

        # 3. Mission match
        if scope.mission_id != run_context.mission_id:
            return RestorationDenied(
                reason_code=RestorationDenialReason.MISSION_MISMATCH,
                scope_id=scope_id,
            )

        # 4. Session/run match
        if scope.run_id != run_context.run_id:
            return RestorationDenied(
                reason_code=RestorationDenialReason.SESSION_MISMATCH,
                scope_id=scope_id,
            )

        # 5. Scope state check
        # Check expiry first (monotonic clock)
        if scope.is_expired():
            return RestorationDenied(
                reason_code=RestorationDenialReason.SCOPE_EXPIRED,
                scope_id=scope_id,
            )

        # Check scope status
        if scope.status == PrivacyScopeState.EXPIRED:
            return RestorationDenied(
                reason_code=RestorationDenialReason.SCOPE_EXPIRED,
                scope_id=scope_id,
            )

        if scope.status == PrivacyScopeState.REVOKED:
            return RestorationDenied(
                reason_code=RestorationDenialReason.SCOPE_REVOKED,
                scope_id=scope_id,
            )

        if scope.status == PrivacyScopeState.CLOSED:
            return RestorationDenied(
                reason_code=RestorationDenialReason.SCOPE_CLOSED,
                scope_id=scope_id,
            )

        if scope.status != PrivacyScopeState.ACTIVE:
            return RestorationDenied(
                reason_code=RestorationDenialReason.SCOPE_NOT_ACTIVE,
                scope_id=scope_id,
            )

        # All checks passed
        return None


__all__ = [
    "RestorationGate",
]
