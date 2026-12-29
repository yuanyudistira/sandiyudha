"""
Model gateway facade for SandiYudha.

Policy-aware facade that enforces authorization and privacy
for all model requests.

F0-002 remediation: Reserve budget BEFORE adapter invocation.
F0-003 remediation: Mandatory run authorization via ActiveRunRegistry.
F0-004 remediation: Prove denied request cannot invoke adapter.
F1-A: Support for mock and LiteLLM adapters with model registry.
F1B1-003: Mandatory protection evidence verification before model dispatch.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sandiyudha.agents.demo.protected_proxy import (
    PROTECTED_PROXY_AGENT_ID,
    PROTECTED_PROXY_MODEL_ALIAS,
    PROTECTED_PROXY_PURPOSE,
)
from sandiyudha.agents.demo.proxy import (
    PROXY_AGENT_ID,
    PROXY_MODEL_ALIAS,
    PROXY_PROMPT,
    PROXY_PURPOSE,
)
from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.contracts.model import MessageRole, ModelCapability
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.adapters import (
    AdapterAuthError,
    AdapterConnectionError,
    AdapterResponseError,
    AdapterTimeoutError,
)
from sandiyudha.gateway.model_registry import (
    BackendType,
    DestinationType,
    ModelRegistry,
    ModelRegistryError,
)
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.gateway.privacy_adapter import (
    MockPrivacyAdapter,
    PrivacyAdapter,
    PrivacyBlocked,
    PrivacyResult,
)
from sandiyudha.gateway.privacy_evidence import (
    format_validation_errors,
    validate_protection_evidence,
)
from sandiyudha.governance.limits import LimitExceeded
from sandiyudha.governance.policy import Policy, PolicyDenied
from sandiyudha.runtime.run_registry import RunAuthorizationError

if TYPE_CHECKING:
    from sandiyudha.contracts.model import ModelRequest, ModelResponse
    from sandiyudha.gateway.adapters import LiteLLMProxyAdapter
    from sandiyudha.gateway.mock import MockModelAdapter
    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.runtime.run_registry import ActiveRun, ActiveRunRegistry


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
        privacy_adapter: PrivacyAdapter | None = None,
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
            privacy_adapter: Privacy adapter for text protection (F1-B).
        """
        self._policy = policy
        self._privacy_gate = privacy_gate
        self._mock_adapter = mock_adapter
        self._audit_log = audit_log
        self._run_registry = run_registry
        self._model_registry = model_registry if model_registry is not None else ModelRegistry()
        self._litellm_adapter = litellm_adapter
        self._default_mode = default_mode
        # F1-B: Privacy adapter for text protection
        self._privacy_adapter: PrivacyAdapter = (
            privacy_adapter if privacy_adapter is not None else MockPrivacyAdapter()
        )
        # F1B1-R1: Host execution profile for privacy enforcement
        # Protected profile is determined by configuration passed to the gateway,
        # NOT by inspecting class names at runtime.
        # - Protected profile: privacy_adapter is provided and is not MockPrivacyAdapter
        # - Mock profile: privacy_adapter is None OR is MockPrivacyAdapter
        # We use isinstance() to detect MockPrivacyAdapter since it's our own type,
        # but this check is at construction time only, not on each request.
        self._is_protected_profile = (
            privacy_adapter is not None
            and not isinstance(privacy_adapter, MockPrivacyAdapter)
        )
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

    @property
    def is_protected_profile(self) -> bool:
        """
        Return whether the gateway is configured for protected execution profile.

        F1B1-R1: The execution profile is set at construction time based on
        whether a protected privacy adapter was provided. It is NOT determined
        by inspecting adapter class names at runtime.
        """
        return self._is_protected_profile

    def generate(self, request: ModelRequest, run_id: str) -> ModelResponse:
        """Authorize, reserve budget and record a single governed invocation."""
        self._last_adapter_invoked = False
        registry = self._run_registry
        if registry is None:
            raise ModelDenied("CONFIGURATION_ERROR")
        started = time.monotonic()
        run = None
        attempted = False
        try:
            try:
                run = registry.authorize_model_operation(run_id, request.model_alias)
            except RunAuthorizationError as error:
                raise ModelDenied(error.reason_code) from None
            except Exception:
                raise ModelDenied("RUN_AUTHORIZATION_FAILED") from None

            if run.policy_version != self._policy.version:
                raise ModelDenied("POLICY_VERSION_MISMATCH")
            if run.trust_level != TrustLevel.BUILTIN:
                raise ModelDenied("POLICY_DENIED")
            self._policy.check_agent(run.agent_id)
            self._policy.check_model(request.model_alias)

            candidate = self._model_registry.get(request.model_alias)
            classification = request.classification
            if candidate.destination == DestinationType.CLOUD:
                raise ModelDenied("EXTERNAL_DESTINATION_DENIED")
            if candidate.destination == DestinationType.LOCAL:
                self._validate_synthetic_workload(request, run)
                classification = Classification.PUBLIC

            self._privacy_gate.check(classification, request.purpose, candidate.destination.value)
            registration = self._model_registry.check_access(
                request.model_alias, classification, request.capability
            )
            if request.capability != ModelCapability.CHAT:
                raise ModelDenied("CAPABILITY_DENIED")
            max_bytes = registration.max_input_bytes
            if (
                sum(len(message.content) for message in request.messages) > max_bytes
                or sum(len(message.content.encode("utf-8")) for message in request.messages)
                > max_bytes
            ):
                raise ModelDenied("REQUEST_TOO_LARGE")
            if request.max_tokens is not None and request.max_tokens > registration.max_tokens:
                raise ModelDenied("OUTPUT_LIMIT_EXCEEDED")
            if (
                registration.backend == BackendType.MOCK
                and registration.destination == DestinationType.MOCK
            ):
                backend_request = request
                timeout = None
            elif (
                registration.backend == BackendType.LITELLM
                and registration.destination == DestinationType.LOCAL
                and registration.backend_model == "sandiyudha-synthetic"
                and self._litellm_adapter is not None
            ):
                backend_request = request.model_copy(
                    update={
                        "model_alias": registration.backend_model,
                        "request_id": "",
                        "max_tokens": request.max_tokens or min(registration.max_tokens, 32),
                    }
                )
                timeout = min(registration.timeout_seconds, run.limit_enforcer.remaining_seconds)
                if timeout <= 0:
                    raise ModelDenied("TIMEOUT")
            else:
                raise ModelDenied("MODEL_NOT_AVAILABLE")

            # F1-B: Apply privacy protection to all message content before adapter invocation
            # F1B1-003: Validate protection evidence before model dispatch
            # F1B1-R1 Fix #5: Check limits between messages for multi-message requests
            protected_messages = []
            original_classification = request.classification  # Retain original classification

            for message in backend_request.messages:
                # F1B1-R1 Fix #5: Check cancellation and deadline between messages
                run.limit_enforcer.check_all()

                result = self._privacy_adapter.protect(message.content)
                if isinstance(result, PrivacyBlocked):
                    raise ModelDenied(result.reason_code)

                # F1B1-003 / F1B1-R1: Validate protection evidence based on host execution profile
                # The profile is set at gateway construction, NOT by inspecting adapter class names.
                if isinstance(result, PrivacyResult):
                    # Determine expected policy ID from adapter config
                    expected_policy_id = getattr(self._privacy_adapter, "_policy_id", "MOCK-001")
                    evidence_validation = validate_protection_evidence(
                        result,
                        expected_policy_id=expected_policy_id,
                        is_protected_profile=self._is_protected_profile,
                    )
                    if not evidence_validation.is_valid:
                        # Log validation failure for audit (safe error codes only)
                        error_summary = format_validation_errors(evidence_validation)
                        if self._audit_log:
                            self._audit_log.log_model_denied(
                                run_id, f"EVIDENCE_INVALID:{error_summary}", self._policy.version
                            )
                        raise ModelDenied(evidence_validation.errors[0].value)

                protected_messages.append(
                    message.model_copy(update={"content": result.protected_text})
                )

            backend_request = backend_request.model_copy(update={"messages": protected_messages})

            # F1B1-003: Re-evaluate destination authorization after privacy processing
            # Note: classification is NOT downgraded merely because redaction succeeded
            # The original_classification is retained for audit purposes
            self._privacy_gate.check(
                original_classification, request.purpose, candidate.destination.value
            )

            # F1B1-003: Recalculate remaining mission time after privacy processing
            if timeout is not None:
                privacy_elapsed = time.monotonic() - started
                timeout = max(
                    0.0,
                    min(
                        registration.timeout_seconds - privacy_elapsed,
                        run.limit_enforcer.remaining_seconds,
                    ),
                )
                if timeout <= 0:
                    raise ModelDenied("TIMEOUT")

            run.limit_enforcer.check_all()
            attempted = True
            run.model_attempts += 1
            self._last_adapter_invoked = True
            self._adapter_invocation_count += 1
            if self._audit_log:
                self._audit_log.log_model_attempt(run.run_id, self._policy.version)
            if timeout is None:
                response = self._mock_adapter.generate(backend_request)
            else:
                response = self._litellm_adapter.generate(backend_request, timeout_seconds=timeout)
            run.limit_enforcer.check_all()
            output_limit = backend_request.max_tokens or registration.max_tokens
            if response.usage.completion_tokens > output_limit:
                raise ModelDenied("OUTPUT_LIMIT_EXCEEDED")
            response = response.model_copy(
                update={
                    "model_alias": registration.alias,
                    "request_id": request.request_id,
                }
            )
            if self._audit_log:
                self._audit_log.log_model_request(
                    run.run_id,
                    registration.alias,
                    int((time.monotonic() - started) * 1000),
                    self._policy.version,
                )
            run.model_completed += 1
            return response

        except Exception as error:
            reason = self._failure_code(error)
            if attempted and run is not None:
                run.model_failed += 1
                if self._audit_log:
                    self._audit_log.log_model_failed(run.run_id, reason, self._policy.version)
            else:
                if run is not None:
                    registry.record_denied_operation(run.run_id, reason)
                if self._audit_log:
                    self._audit_log.log_model_denied(run_id, reason, self._policy.version)
            raise ModelDenied(reason) from None
        finally:
            if run is not None:
                registry.record_model_operation(run.run_id, attempted=attempted)

    @staticmethod
    def _failure_code(error: Exception) -> str:
        if isinstance(error, (ModelDenied, PrivacyDenied)):
            return error.reason_code
        if isinstance(error, ModelRegistryError):
            return error.error_code
        if isinstance(error, LimitExceeded):
            return error.limit_type
        if isinstance(error, PolicyDenied):
            return "POLICY_DENIED"
        if isinstance(error, AdapterTimeoutError):
            return "PROXY_TIMEOUT"
        if isinstance(error, AdapterConnectionError):
            return "PROXY_UNAVAILABLE"
        if isinstance(error, AdapterAuthError):
            return "PROXY_AUTH_FAILED"
        if isinstance(error, AdapterResponseError):
            return "PROXY_RESPONSE_ERROR"
        return "ADAPTER_ERROR"

    @staticmethod
    def _validate_synthetic_workload(request: ModelRequest, run: ActiveRun) -> None:
        if request.classification in (Classification.RESTRICTED, Classification.SECRET):
            raise ModelDenied("CLASSIFICATION_DENIED")
        # F1B1-004: Allow protected proxy agent with multi-role messages
        if (
            run.agent_id == PROTECTED_PROXY_AGENT_ID
            and request.model_alias == PROTECTED_PROXY_MODEL_ALIAS
            and request.purpose == PROTECTED_PROXY_PURPOSE
            and request.classification == Classification.INTERNAL
            and len(request.messages) >= 1
        ):
            # Protected proxy is allowed with multi-role messages
            # Privacy adapter will process all messages
            return
        # Existing local proxy validation
        if (
            run.agent_id != PROXY_AGENT_ID
            or request.model_alias != PROXY_MODEL_ALIAS
            or request.purpose != PROXY_PURPOSE
            or request.classification != Classification.PUBLIC
            or len(request.messages) != 1
            or request.messages[0].role != MessageRole.USER
            or request.messages[0].content != PROXY_PROMPT
        ):
            raise ModelDenied("SYNTHETIC_WORKLOAD_REQUIRED")

    def is_model_available(self, model_alias: str) -> bool:
        """Whether host policy and configuration enable this alias, without network I/O."""
        return (
            self._policy.is_model_allowed(model_alias)
            and self._model_registry.is_available(model_alias)
            and (
                model_alias == "mock"
                or (model_alias == PROXY_MODEL_ALIAS and self._litellm_adapter is not None)
                # F1B1-004: Include protected proxy model alias
                or (
                    model_alias == PROTECTED_PROXY_MODEL_ALIAS and self._litellm_adapter is not None
                )
            )
        )

    @property
    def available_models(self) -> list[str]:
        return [
            reg.alias
            for reg in self._model_registry.list_all()
            if self.is_model_available(reg.alias)
        ]
