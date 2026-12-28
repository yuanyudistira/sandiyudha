"""
Model gateway facade for SandiYudha.

Policy-aware facade that enforces authorization and privacy
for all model requests.

F0-003 remediation: Verify run context against active policy.
F0-004 remediation: Prove denied request cannot invoke adapter.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.policy import Policy, PolicyDenied

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext
    from sandiyudha.contracts.model import ModelRequest, ModelResponse
    from sandiyudha.gateway.mock import MockModelAdapter
    from sandiyudha.governance.audit import AuditLog


class ModelDenied(Exception):
    """Raised when model request is denied."""

    def __init__(self, message: str, reason_code: str = "MODEL_DENIED"):
        super().__init__(message)
        self.reason_code = reason_code
        self.message = message


class ModelGatewayFacade:
    """
    Policy-aware model gateway facade.

    All model requests must go through this facade.
    Enforces policy, privacy, and routing.

    Security invariants:
    - Policy check before any model access
    - Privacy check before any model access
    - Only mock model in F0
    - External model requests denied
    - Audit logging for all requests
    - F0-003: Verify active run context and policy
    - F0-004: Denied requests never invoke adapter
    """

    def __init__(
        self,
        policy: Policy,
        privacy_gate: MockPrivacyGate,
        mock_adapter: MockModelAdapter,
        audit_log: AuditLog | None = None,
    ):
        """
        Initialize the model gateway facade.

        Args:
            policy: Policy engine for authorization.
            privacy_gate: Privacy gate for data flow control.
            mock_adapter: Mock model adapter.
            audit_log: Audit log for recording events.
        """
        self._policy = policy
        self._privacy_gate = privacy_gate
        self._mock_adapter = mock_adapter
        self._audit_log = audit_log
        # F0-004: Track if adapter was invoked (for testing)
        self._last_adapter_invoked = False

    @property
    def adapter_was_invoked(self) -> bool:
        """Check if adapter was invoked on last request (for testing F0-004)."""
        return self._last_adapter_invoked

    def generate(
        self,
        request: ModelRequest,
        run_id: str,
        context: RunContext | None = None,
    ) -> ModelResponse:
        """
        Generate a model response with policy and privacy checks.

        F0-003: Verifies run context against active policy.
        F0-004: Denied requests never invoke the adapter.

        Args:
            request: The model request.
            run_id: The run identifier (for audit).
            context: Run context for verification (optional but recommended).

        Returns:
            Model response.

        Raises:
            ModelDenied: If request is denied by policy or privacy.
        """
        start_time = time.monotonic()
        self._last_adapter_invoked = False

        # F0-003: If context provided, verify it matches current policy
        if context is not None:
            if context.policy_version != self._policy.version:
                if self._audit_log:
                    self._audit_log.log_model_denied(
                        run_id, "POLICY_VERSION_MISMATCH", self._policy.version
                    )
                raise ModelDenied("Policy version mismatch", "POLICY_VERSION_MISMATCH")

            # Verify run_id matches
            if context.run_id != run_id:
                if self._audit_log:
                    self._audit_log.log_model_denied(
                        run_id, "RUN_ID_MISMATCH", self._policy.version
                    )
                raise ModelDenied("Run ID mismatch", "RUN_ID_MISMATCH")

        # 1. Check policy allows the model alias
        try:
            self._policy.check_model(request.model_alias)
        except PolicyDenied as e:
            if self._audit_log:
                self._audit_log.log_model_denied(run_id, "POLICY_DENIED", self._policy.version)
            # F0-004: Raise before any adapter access
            raise ModelDenied("POLICY_DENIED", e.reason_code) from e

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
            # F0-004: Raise before any adapter access
            raise ModelDenied("PRIVACY_DENIED", e.reason_code) from e

        # 4. F0: Only mock model is available
        if request.model_alias != "mock":
            if self._audit_log:
                self._audit_log.log_model_denied(
                    run_id, "MODEL_NOT_AVAILABLE", self._policy.version
                )
            # F0-004: Raise before any adapter access
            raise ModelDenied("MODEL_NOT_AVAILABLE", "MODEL_NOT_AVAILABLE")

        # 5. All checks passed - now invoke adapter
        # F0-004: This is the ONLY path to adapter invocation
        self._last_adapter_invoked = True
        response = self._mock_adapter.generate(request)

        # 6. Audit the request
        duration_ms = int((time.monotonic() - start_time) * 1000)
        if self._audit_log:
            self._audit_log.log_model_request(
                run_id, request.model_alias, duration_ms, self._policy.version
            )

        return response

    def is_model_available(self, model_alias: str) -> bool:
        """Check if a model alias is available."""
        # F0: Only mock is available
        return model_alias == "mock" and self._policy.is_model_allowed(model_alias)

    @property
    def available_models(self) -> list[str]:
        """List available model aliases."""
        # F0: Only mock
        return ["mock"]
