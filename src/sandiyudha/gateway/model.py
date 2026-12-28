"""
Model gateway facade for SandiYudha.

Policy-aware facade that enforces authorization and privacy
for all model requests.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.policy import Policy, PolicyDenied

if TYPE_CHECKING:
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

    def generate(self, request: ModelRequest, run_id: str) -> ModelResponse:
        """
        Generate a model response with policy and privacy checks.

        Args:
            request: The model request.
            run_id: The run identifier (for audit).

        Returns:
            Model response.

        Raises:
            ModelDenied: If request is denied by policy or privacy.
        """
        start_time = time.monotonic()

        # 1. Check policy allows the model alias
        try:
            self._policy.check_model(request.model_alias)
        except PolicyDenied as e:
            if self._audit_log:
                self._audit_log.log_model_denied(
                    run_id, f"Policy denied: {e.message}", self._policy.version
                )
            raise ModelDenied(e.message, e.reason_code) from e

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
                self._audit_log.log_model_denied(
                    run_id, f"Privacy denied: {e.message}", self._policy.version
                )
            raise ModelDenied(e.message, e.reason_code) from e

        # 4. F0: Only mock model is available
        if request.model_alias != "mock":
            reason = f"Model '{request.model_alias}' not available in F0"
            if self._audit_log:
                self._audit_log.log_model_denied(run_id, reason, self._policy.version)
            raise ModelDenied(reason, "MODEL_NOT_AVAILABLE")

        # 5. Generate response via mock adapter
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
