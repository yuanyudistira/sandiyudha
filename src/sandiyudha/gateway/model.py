"""
Model gateway facade for SandiYudha.

Policy-aware facade that enforces authorization and privacy
for all model requests.

F0-002 remediation: Reserve budget BEFORE adapter invocation.
F0-003 remediation: Mandatory run authorization via ActiveRunRegistry.
F0-004 remediation: Prove denied request cannot invoke adapter.
F1-A: Support for mock and LiteLLM adapters with model registry.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.governance.policy import Policy, PolicyDenied
from sandiyudha.runtime.run_registry import RunAuthorizationError

if TYPE_CHECKING:
    from sandiyudha.contracts.model import ModelRequest, ModelResponse
    from sandiyudha.gateway.adapters import LiteLLMProxyAdapter
    from sandiyudha.gateway.mock import MockModelAdapter
    from sandiyudha.gateway.model_registry import ModelRegistry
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
    F1-A: Routes requests to mock or LiteLLM adapter based on model registry.

    Security invariants:
    - Run authorization required (not optional)
    - Budget reserved BEFORE any adapter call
    - Policy check before any model access
    - Privacy check before any model access
    - Model registry controls routing
    - External model requests denied (F1-A)
    - Operation recorded even on adapter failure
    - Audit logging for all requests
    - No silent fallback between adapters
    """

    def __init__(
        self,
        policy: Policy,
        privacy_gate: MockPrivacyGate,
        mock_adapter: MockModelAdapter,
        audit_log: AuditLog | None = None,
        run_registry: ActiveRunRegistry | None = None,
        model_registry: ModelRegistry | None = None,
        litellm_adapter: LiteLLMProxyAdapter | None = None,
        default_mode: str = "mock",
    ):
        """
        Initialize the model gateway facade.

        Args:
            policy: Policy engine for authorization.
            privacy_gate: Privacy gate for data flow control.
            mock_adapter: Mock model adapter.
            audit_log: Audit log for recording events.
            run_registry: Active run registry for authorization.
            model_registry: Model registry for alias resolution (F1-A).
            litellm_adapter: LiteLLM Proxy adapter (F1-A).
            default_mode: Default adapter mode ("mock" or "litellm").
        """
        self._policy = policy
        self._privacy_gate = privacy_gate
        self._mock_adapter = mock_adapter
        self._audit_log = audit_log
        self._run_registry = run_registry
        self._model_registry = model_registry
        self._litellm_adapter = litellm_adapter
        self._default_mode = default_mode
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

    @property
    def gateway_mode(self) -> str:
        """Return the current gateway mode."""
        return self._default_mode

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
        F1-A: Routes to appropriate adapter based on model registry.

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

            # 2. F1-A: Resolve model through registry if available
            destination = self._resolve_destination(request.model_alias)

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

            # 4. Select and invoke the appropriate adapter
            # F0-004: This is the ONLY path to adapter invocation
            response = self._invoke_adapter(request, destination)
            self._last_adapter_invoked = True
            self._adapter_invocation_count += 1

            # 5. Audit the request
            duration_ms = int((time.monotonic() - start_time) * 1000)
            if self._audit_log:
                self._audit_log.log_model_request(
                    run_id, request.model_alias, duration_ms, self._policy.version
                )

            return response

        except ModelDenied:
            # Re-raise ModelDenied without wrapping
            raise

        except Exception as e:
            # F1-A: Handle adapter errors with safe error codes
            if self._audit_log:
                self._audit_log.log_model_denied(run_id, "ADAPTER_ERROR", self._policy.version)
            raise ModelDenied("ADAPTER_ERROR") from e

        finally:
            # F0-002: Always record operation if budget was reserved
            if budget_reserved:
                self._run_registry.record_model_operation(run_id)

    def _resolve_destination(self, model_alias: str) -> str:
        """
        Resolve the destination for a model alias.

        F1-A: Uses model registry if available.

        Args:
            model_alias: The requested model alias.

        Returns:
            Destination string ("mock", "local", or "external").

        Raises:
            ModelDenied: If model is not available.
        """
        # If model registry is configured, use it
        if self._model_registry is not None:
            from sandiyudha.gateway.model_registry import (
                DestinationType,
                ModelDisabledError,
                ModelNotFoundError,
            )

            try:
                reg = self._model_registry.get(model_alias)
                if reg.destination == DestinationType.MOCK:
                    return "mock"
                elif reg.destination == DestinationType.LOCAL:
                    return "local"
                else:
                    return "external"
            except ModelNotFoundError as e:
                raise ModelDenied("MODEL_NOT_FOUND") from e
            except ModelDisabledError as e:
                raise ModelDenied("MODEL_DISABLED") from e

        # Fallback for F0 compatibility: only mock is available
        if model_alias == "mock":
            return "mock"
        else:
            raise ModelDenied("MODEL_NOT_AVAILABLE")

    def _invoke_adapter(self, request: ModelRequest, destination: str) -> ModelResponse:
        """
        Invoke the appropriate adapter for the destination.

        F1-A: Routes to mock or LiteLLM adapter.

        Args:
            request: The model request.
            destination: The resolved destination.

        Returns:
            Model response from the adapter.

        Raises:
            ModelDenied: If adapter invocation fails.
        """

        # Mock destination always uses mock adapter
        if destination == "mock" or request.model_alias == "mock":
            return self._mock_adapter.generate(request)

        # Local destination uses LiteLLM if available
        if destination == "local":
            if self._litellm_adapter is None:
                raise ModelDenied("LITELLM_NOT_CONFIGURED")

            # F1-A: Transform request to use backend model from registry
            backend_request = self._transform_request_for_backend(request)

            try:
                return self._litellm_adapter.generate(backend_request)
            except Exception as e:
                # F1-A: Map adapter errors to safe codes
                from sandiyudha.gateway.adapters import (
                    AdapterAuthError,
                    AdapterConnectionError,
                    AdapterResponseError,
                    AdapterTimeoutError,
                )

                if isinstance(e, AdapterConnectionError):
                    raise ModelDenied("PROXY_UNAVAILABLE") from e
                elif isinstance(e, AdapterTimeoutError):
                    raise ModelDenied("PROXY_TIMEOUT") from e
                elif isinstance(e, AdapterAuthError):
                    raise ModelDenied("PROXY_AUTH_FAILED") from e
                elif isinstance(e, AdapterResponseError):
                    raise ModelDenied("PROXY_RESPONSE_ERROR") from e
                else:
                    raise ModelDenied("ADAPTER_ERROR") from e

        # External destination is denied in F1-A
        raise ModelDenied("EXTERNAL_DESTINATION_DENIED")

    def _transform_request_for_backend(self, request: ModelRequest) -> ModelRequest:
        """
        Transform request to use the backend model name.

        F1-A: Looks up the backend model name from the registry.

        Args:
            request: The original request with user-facing alias.

        Returns:
            Request with backend model name.
        """
        from sandiyudha.contracts.model import ModelRequest as MR

        if self._model_registry is None:
            return request

        try:
            reg = self._model_registry.get(request.model_alias)
            # Create new request with backend model name
            return MR(
                model_alias=reg.backend_model,
                messages=request.messages,
                purpose=request.purpose,
                classification=request.classification,
                request_id=request.request_id,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )
        except Exception:
            # If lookup fails, use original alias
            return request

    def is_model_available(self, model_alias: str) -> bool:
        """Check if a model alias is available."""
        # F1-A: Check registry if available
        if self._model_registry is not None:
            return self._model_registry.is_available(model_alias)

        # F0 compatibility: only mock is available
        return model_alias == "mock" and self._policy.is_model_allowed(model_alias)

    @property
    def available_models(self) -> list[str]:
        """List available model aliases."""
        # F1-A: List from registry if available
        if self._model_registry is not None:
            return [reg.alias for reg in self._model_registry.list_available()]

        # F0 compatibility: only mock
        return ["mock"]
