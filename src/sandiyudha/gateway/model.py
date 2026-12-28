"""
Model gateway facade for SandiYudha.

Policy-aware facade that enforces authorization and privacy
for all model requests.

F0-002 remediation: Reserve budget BEFORE adapter invocation.
F0-003 remediation: Mandatory run authorization via ActiveRunRegistry.
F0-004 remediation: Prove denied request cannot invoke adapter.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.policy import Policy, PolicyDenied
from sandiyudha.runtime.run_registry import RunAuthorizationError

if TYPE_CHECKING:
    from sandiyudha.contracts.model import ModelRequest, ModelResponse
    from sandiyudha.gateway.mock import MockModelAdapter
    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.runtime.run_registry import ActiveRunRegistry


class ModelDenied(Exception):
    """Raised when model request is denied."""

    def __init__(self, reason_code: str):
        # F0-005: Use safe reason code only, not arbitrary message
        super().__init__(reason_code)
        self.reason_code = reason_code


class ModelGatewayFacade:
    """
    Policy-aware model gateway facade.

    All model requests must go through this facade.
    Enforces policy, privacy, and routing.

    F0-002: Reserves budget BEFORE adapter invocation.
    F0-003: Requires mandatory run authorization.
    F0-004: Denied requests never invoke adapter.

    Security invariants:
    - Run authorization required (not optional)
    - Budget reserved BEFORE any adapter call
    - Policy check before any model access
    - Privacy check before any model access
    - Only mock model in F0
    - External model requests denied
    - Operation recorded even on adapter failure
    - Audit logging for all requests
    """

    def __init__(
        self,
        policy: Policy,
        privacy_gate: MockPrivacyGate,
        mock_adapter: MockModelAdapter,
        audit_log: AuditLog | None = None,
        run_registry: ActiveRunRegistry | None = None,
    ):
        """
        Initialize the model gateway facade.

        Args:
            policy: Policy engine for authorization.
            privacy_gate: Privacy gate for data flow control.
            mock_adapter: Mock model adapter.
            audit_log: Audit log for recording events.
            run_registry: Active run registry for authorization.
        """
        self._policy = policy
        self._privacy_gate = privacy_gate
        self._mock_adapter = mock_adapter
        self._audit_log = audit_log
        self._run_registry = run_registry
        # F0-004: Track if adapter was invoked (for testing)
        self._last_adapter_invoked = False
        # F0-002: Track invocation count (for testing)
        self._adapter_invocation_count = 0

    def set_run_registry(self, run_registry: ActiveRunRegistry) -> None:
        """
        Set the run registry (for bootstrap wiring).

        Args:
            run_registry: The active run registry.
        """
        self._run_registry = run_registry

    @property
    def adapter_was_invoked(self) -> bool:
        """Check if adapter was invoked on last request (for testing F0-004)."""
        return self._last_adapter_invoked

    @property
    def adapter_invocation_count(self) -> int:
        """Return total adapter invocations (for testing F0-002)."""
        return self._adapter_invocation_count

    def generate(
        self,
        request: ModelRequest,
        run_id: str,
    ) -> ModelResponse:
        """
        Generate a model response with policy and privacy checks.

        F0-002: Reserves budget BEFORE adapter invocation.
        F0-003: Requires mandatory run authorization.
        F0-004: Denied requests never invoke the adapter.

        Args:
            request: The model request.
            run_id: The run identifier (must be registered in run_registry).

        Returns:
            Model response.

        Raises:
            ModelDenied: If request is denied by policy, privacy, or authorization.
        """
        start_time = time.monotonic()
        self._last_adapter_invoked = False
        budget_reserved = False

        # F0-003: Mandatory run authorization
        if self._run_registry is None:
            if self._audit_log:
                self._audit_log.log_model_denied(
                    run_id, "CONFIGURATION_ERROR", self._policy.version
                )
            raise ModelDenied("CONFIGURATION_ERROR")

        # F0-002/F0-003: Authorize and RESERVE budget through run registry
        try:
            active_run = self._run_registry.authorize_model_operation(run_id, request.model_alias)
            budget_reserved = True
        except RunAuthorizationError as e:
            if self._audit_log:
                self._audit_log.log_model_denied(run_id, e.reason_code, self._policy.version)
            raise ModelDenied(e.reason_code) from e
        except Exception as err:
            if self._audit_log:
                self._audit_log.log_model_denied(
                    run_id, "RUN_AUTHORIZATION_FAILED", self._policy.version
                )
            raise ModelDenied("RUN_AUTHORIZATION_FAILED") from err

        # F0-003: Verify policy version matches
        if active_run.policy_version != self._policy.version:
            # Budget was reserved, record operation even though it failed
            self._run_registry.record_model_operation(run_id)
            if self._audit_log:
                self._audit_log.log_model_denied(
                    run_id, "POLICY_VERSION_MISMATCH", self._policy.version
                )
            raise ModelDenied("POLICY_VERSION_MISMATCH")

        try:
            # 1. Check policy allows the model alias
            try:
                self._policy.check_model(request.model_alias)
            except PolicyDenied as err:
                if self._audit_log:
                    self._audit_log.log_model_denied(run_id, "POLICY_DENIED", self._policy.version)
                raise ModelDenied("POLICY_DENIED") from err

            # 2. Determine destination based on model alias
            destination = "mock" if request.model_alias == "mock" else "external"

            # 3. Check privacy allows the data flow
            try:
                self._privacy_gate.check(
                    classification=request.classification,
                    purpose=request.purpose,
                    destination=destination,
                )
            except PrivacyDenied as e:
                if self._audit_log:
                    self._audit_log.log_model_denied(run_id, "PRIVACY_DENIED", self._policy.version)
                raise ModelDenied(e.reason_code) from e

            # 4. F0: Only mock model is available
            if request.model_alias != "mock":
                if self._audit_log:
                    self._audit_log.log_model_denied(
                        run_id, "MODEL_NOT_AVAILABLE", self._policy.version
                    )
                raise ModelDenied("MODEL_NOT_AVAILABLE")

            # 5. All checks passed - now invoke adapter
            # F0-004: This is the ONLY path to adapter invocation
            self._last_adapter_invoked = True
            self._adapter_invocation_count += 1
            response = self._mock_adapter.generate(request)

            # 6. Audit the request
            duration_ms = int((time.monotonic() - start_time) * 1000)
            if self._audit_log:
                self._audit_log.log_model_request(
                    run_id, request.model_alias, duration_ms, self._policy.version
                )

            return response

        finally:
            # F0-002: Always record operation if budget was reserved
            if budget_reserved:
                self._run_registry.record_model_operation(run_id)

    def is_model_available(self, model_alias: str) -> bool:
        """Check if a model alias is available."""
        # F0: Only mock is available
        return model_alias == "mock" and self._policy.is_model_allowed(model_alias)

    @property
    def available_models(self) -> list[str]:
        """List available model aliases."""
        # F0: Only mock
        return ["mock"]
