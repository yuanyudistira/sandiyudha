"""
Reversible privacy scope lifecycle management for SandiYudha.

Host-controlled scope that bounds reversible tokenization sessions.
Wraps SandiRaksa's PrivacyScope with SandiYudha-specific lifecycle controls.

F1B2: SandiYudha owns scope lifecycle, authorization, and policy binding.
SandiRaksa owns the underlying scope data structure and state transitions.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sandiraksa.sdk import (
    EphemeralMappingStore,
    InvalidScopeTransitionError,
    PrivacyScope,
    PrivacyScopeState,
)

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import Principal


class ScopeLifecycleError(Exception):
    """Raised when a scope lifecycle operation fails."""

    def __init__(self, reason_code: str):
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class ReversiblePrivacyScope:
    """
    Host-controlled reversible privacy scope.

    Wraps SandiRaksa's PrivacyScope with:
    - Host-assigned principal binding
    - Mission and run binding
    - Monotonic expiry enforcement
    - Mapping store management
    - Controlled state transitions

    Security invariants:
    - Only the host can create scopes (via factory method)
    - Agents cannot modify trusted scope attributes
    - Scope is bound to a single principal/mission/run
    - Expiry is enforced via monotonic clock
    - Mappings are cleared on scope closure

    Attributes:
        sdk_scope: Underlying SandiRaksa PrivacyScope.
        mapping_store: Ephemeral mapping store for this scope.
        principal_id: Host-assigned principal identity.
        mission_id: Parent mission identifier.
        run_id: Unique run identifier.
        policy_id: Privacy policy identity.
        policy_version: Privacy policy version.
        created_monotonic: Monotonic timestamp at creation.
        expires_monotonic: Monotonic timestamp when scope expires.
    """

    sdk_scope: PrivacyScope
    mapping_store: EphemeralMappingStore
    principal_id: str
    mission_id: str
    run_id: str
    policy_id: str
    policy_version: str
    created_monotonic: float
    expires_monotonic: float

    @classmethod
    def create_scope(
        cls,
        principal: Principal,
        mission_id: str,
        run_id: str,
        policy_id: str,
        policy_version: str,
        expires_in_seconds: float = 3600.0,
        max_mappings: int = 10_000,
    ) -> ReversiblePrivacyScope:
        """
        Create a new reversible privacy scope (host-controlled factory).

        Args:
            principal: Host-assigned principal identity.
            mission_id: Parent mission identifier.
            run_id: Unique run identifier.
            policy_id: Privacy policy identity.
            policy_version: Privacy policy version.
            expires_in_seconds: Time-to-live in seconds (default 1 hour).
            max_mappings: Maximum token mappings allowed.

        Returns:
            New ReversiblePrivacyScope in ACTIVE state.

        Raises:
            ScopeLifecycleError: If creation fails.
        """
        if not principal.principal_id:
            raise ScopeLifecycleError("INVALID_PRINCIPAL")
        if not mission_id:
            raise ScopeLifecycleError("INVALID_MISSION_ID")
        if not run_id:
            raise ScopeLifecycleError("INVALID_RUN_ID")
        if not policy_id:
            raise ScopeLifecycleError("INVALID_POLICY_ID")
        if not policy_version:
            raise ScopeLifecycleError("INVALID_POLICY_VERSION")
        if expires_in_seconds <= 0:
            raise ScopeLifecycleError("INVALID_EXPIRY")

        # Create underlying SDK scope
        sdk_scope = PrivacyScope.create(
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
            policy_id=policy_id,
            policy_version=policy_version,
            ttl_seconds=expires_in_seconds,
        )

        # Create mapping store bound to this scope
        mapping_store = EphemeralMappingStore.create(
            scope_id=sdk_scope.scope_id,
            max_mappings=max_mappings,
        )

        # Use monotonic clock for expiry enforcement
        now = time.monotonic()

        return cls(
            sdk_scope=sdk_scope,
            mapping_store=mapping_store,
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
            policy_id=policy_id,
            policy_version=policy_version,
            created_monotonic=now,
            expires_monotonic=now + expires_in_seconds,
        )

    @property
    def scope_id(self) -> str:
        """Return the scope's unique identifier."""
        return str(self.sdk_scope.scope_id)

    @property
    def status(self) -> PrivacyScopeState:
        """Return the current scope status."""
        return self.sdk_scope.status

    def is_expired(self) -> bool:
        """
        Check if the scope has expired using monotonic clock.

        Uses time.monotonic() for reliable in-process expiry enforcement.
        """
        return time.monotonic() > self.expires_monotonic

    def is_usable(self) -> bool:
        """
        Check if the scope can be used for tokenization/restoration.

        A scope is usable if it is ACTIVE and not expired.
        """
        return self.sdk_scope.is_active() and not self.is_expired()

    def close(self) -> ReversiblePrivacyScope:
        """
        Close the scope and clear mappings.

        Called on mission completion, failure, cancellation, or timeout.

        Returns:
            New ReversiblePrivacyScope with CLOSED status.

        Raises:
            ScopeLifecycleError: If transition is invalid.
        """
        try:
            new_sdk_scope = self.sdk_scope.close()
        except InvalidScopeTransitionError as e:
            raise ScopeLifecycleError(f"INVALID_TRANSITION_{e.from_state.value}") from None

        # Clear mappings on close
        self.mapping_store.clear()

        return ReversiblePrivacyScope(
            sdk_scope=new_sdk_scope,
            mapping_store=self.mapping_store,
            principal_id=self.principal_id,
            mission_id=self.mission_id,
            run_id=self.run_id,
            policy_id=self.policy_id,
            policy_version=self.policy_version,
            created_monotonic=self.created_monotonic,
            expires_monotonic=self.expires_monotonic,
        )

    def revoke(self) -> ReversiblePrivacyScope:
        """
        Revoke the scope (administrative action).

        Returns:
            New ReversiblePrivacyScope with REVOKED status.

        Raises:
            ScopeLifecycleError: If transition is invalid.
        """
        try:
            new_sdk_scope = self.sdk_scope.revoke()
        except InvalidScopeTransitionError as e:
            raise ScopeLifecycleError(f"INVALID_TRANSITION_{e.from_state.value}") from None

        # Clear mappings on revoke
        self.mapping_store.clear()

        return ReversiblePrivacyScope(
            sdk_scope=new_sdk_scope,
            mapping_store=self.mapping_store,
            principal_id=self.principal_id,
            mission_id=self.mission_id,
            run_id=self.run_id,
            policy_id=self.policy_id,
            policy_version=self.policy_version,
            created_monotonic=self.created_monotonic,
            expires_monotonic=self.expires_monotonic,
        )

    def expire(self) -> ReversiblePrivacyScope:
        """
        Mark the scope as expired.

        Returns:
            New ReversiblePrivacyScope with EXPIRED status.

        Raises:
            ScopeLifecycleError: If transition is invalid.
        """
        try:
            new_sdk_scope = self.sdk_scope.expire()
        except InvalidScopeTransitionError as e:
            raise ScopeLifecycleError(f"INVALID_TRANSITION_{e.from_state.value}") from None

        # Clear mappings on expire
        self.mapping_store.clear()

        return ReversiblePrivacyScope(
            sdk_scope=new_sdk_scope,
            mapping_store=self.mapping_store,
            principal_id=self.principal_id,
            mission_id=self.mission_id,
            run_id=self.run_id,
            policy_id=self.policy_id,
            policy_version=self.policy_version,
            created_monotonic=self.created_monotonic,
            expires_monotonic=self.expires_monotonic,
        )


__all__ = [
    "ReversiblePrivacyScope",
    "ScopeLifecycleError",
]
