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
    create_protected_messages,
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
from sandiyudha.gateway.privacy_evidence import validate_protection_evidence
from sandiyudha.governance.limits import LimitExceeded
from sandiyudha.governance.policy import Policy, PolicyDenied
from sandiyudha.runtime.run_registry import RunAuthorizationError

if TYPE_CHECKING:
    from sandiyudha.config import SandiRaksaPrivacyConfig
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
        privacy_mode: str = "mock",
        expected_privacy_policy: SandiRaksaPrivacyConfig | None = None,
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
            privacy_mode: Execution profile chosen by the host.
            expected_privacy_policy: Host policy for protected-result verification.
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
        if privacy_mode not in ("mock", "sandiraksa", "reversible"):
            raise ValueError("INVALID_PRIVACY_MODE")
        self._reversible = privacy_mode == "reversible"
        self._is_protected_profile = privacy_mode != "mock"
        if self._is_protected_profile and (
            privacy_adapter is None
            or isinstance(privacy_adapter, MockPrivacyAdapter)
            or expected_privacy_policy is None
        ):
            raise ValueError("PROTECTED_PRIVACY_CONFIGURATION_REQUIRED")
        self._expected_privacy_policy = expected_privacy_policy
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
        """Return the explicit host-configured privacy profile."""
        return self._is_protected_profile

    def generate(self, request: ModelRequest, run_id: str) -> ModelResponse:
        """Authorize, reserve budget and record a single governed invocation."""
        self._last_adapter_invoked = False
        registry = self._run_registry
        if registry is None:
            raise ModelDenied("CONFIGURATION_ERROR")
        started = time.monotonic()
        run = None
        protecting = False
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
            personal = candidate.destination == DestinationType.CLOUD
            if personal:
                from sandiyudha.operational.gateway import POLICY, PersonalAdapter

                if (
                    type(self._litellm_adapter) is not PersonalAdapter
                    or not self._is_protected_profile
                    or self._reversible
                    or self._expected_privacy_policy != POLICY
                ):
                    raise ModelDenied("EXTERNAL_DESTINATION_DENIED")
                self._litellm_adapter.authorize(
                    request, run, candidate, self._privacy_adapter, self._privacy_gate
                )
            if candidate.destination == DestinationType.LOCAL:
                self._validate_synthetic_workload(request, run)
                if (
                    request.model_alias == PROTECTED_PROXY_MODEL_ALIAS
                    and not self._is_protected_profile
                ):
                    raise ModelDenied("PROTECTED_PRIVACY_CONFIGURATION_REQUIRED")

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
                and (
                    personal
                    or (
                        registration.destination == DestinationType.LOCAL
                        and registration.backend_model == "sandiyudha-synthetic"
                    )
                )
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
            protecting = True
            adapter = self._privacy_adapter
            if self._reversible:
                from sandiraksa.sdk import (
                    REVERSIBLE_TOKEN_PATTERN,
                    TokenizationEvidence,
                    validate_issued_tokens,
                )

                from sandiyudha.gateway.privacy_adapter import SandiRaksaReversiblePrivacyAdapter
                from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

                if (
                    timeout is None
                    or request.model_alias != PROTECTED_PROXY_MODEL_ALIAS
                    or run.privacy_scope is not None
                ):
                    raise ModelDenied("SYNTHETIC_WORKLOAD_REQUIRED")
                expected = self._expected_privacy_policy
                scope = ReversiblePrivacyScope.create_scope(
                    principal=run.principal,
                    mission_id=run.mission_id,
                    run_id=run_id,
                    policy_id=expected.policy_id,
                    policy_version=expected.policy_version,
                    expires_in_seconds=min(timeout, 86400),
                )
                run.privacy_scope = scope
                adapter = SandiRaksaReversiblePrivacyAdapter(
                    policy_id=scope.policy_id,
                    policy_version=scope.policy_version,
                    scope=scope,
                    required_recognizers=expected.required_detectors,
                    max_input_bytes=expected.max_input_bytes,
                    timeout_seconds=min(timeout, expected.timeout_seconds),
                    cancellation_token=lambda: (
                        run.limit_enforcer.is_cancelled or run.limit_enforcer.remaining_seconds <= 0
                    ),
                )
            protected_messages = []
            original_classification = request.classification  # Retain original classification

            for message in backend_request.messages:
                # F1B1-R1 Fix #5: Check cancellation and deadline between messages
                run.limit_enforcer.check_all()

                result = adapter.protect(message.content)
                if isinstance(result, PrivacyBlocked):
                    raise ModelDenied(result.reason_code)

                if type(result) is not PrivacyResult:
                    raise ModelDenied("UNEXPECTED_RESULT_TYPE")
                if self._is_protected_profile:
                    expected = self._expected_privacy_policy
                    if expected is None:
                        raise ModelDenied("PROTECTED_PRIVACY_CONFIGURATION_REQUIRED")
                    evidence_validation = validate_protection_evidence(
                        result,
                        expected_policy_id=expected.policy_id,
                        expected_policy_version=expected.policy_version,
                        expected_required_recognizers=expected.required_detectors,
                    )
                    if not evidence_validation.is_valid:
                        raise ModelDenied(evidence_validation.errors[0].value)

                if self._reversible:
                    ev = result.sdk_evidence
                    tokens = list(REVERSIBLE_TOKEN_PATTERN.finditer(result.protected_text))
                    if (
                        type(ev) is not TokenizationEvidence
                        or ev.scope_id != scope.scope_id
                        or ev.protection_mode != "reversible"
                        or not tokens
                        or not scope.is_usable()
                        or run.privacy_scope is not scope
                        or not validate_issued_tokens(result.protected_text, scope.mapping_store)
                    ):
                        raise ModelDenied("INVALID_TOKEN_EVIDENCE")
                if personal and (
                    result.status != "clean"
                    or result.entity_counts
                    or result.protected_text != message.content
                ):
                    raise ModelDenied("PRIVACY_BLOCKED")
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
            if self._reversible:
                if (
                    registry.get_active(run_id) is not run
                    or not scope.is_usable()
                    or sum(len(m.content.encode()) for m in protected_messages) > max_bytes
                ):
                    raise ModelDenied("INVALID_SCOPE")
                approved = {
                    m[0]
                    for m in REVERSIBLE_TOKEN_PATTERN.finditer(protected_messages[0].content)
                    if "EMAIL" in m["type"]
                }
                if len(approved) != 1:
                    raise ModelDenied("INVALID_TOKEN_EVIDENCE")
            protecting = False
            if self._audit_log:
                self._audit_log.log_model_attempt(run.run_id, self._policy.version)
            run.limit_enforcer.check_all()
            if timeout is not None:
                timeout = min(
                    timeout,
                    run.limit_enforcer.remaining_seconds,
                    registration.timeout_seconds - (time.monotonic() - started),
                )
                if timeout <= 0:
                    raise ModelDenied("TIMEOUT")
            if self._reversible and not scope.is_usable():
                raise ModelDenied("INVALID_SCOPE")
            attempted = True
            run.model_attempts += 1
            self._last_adapter_invoked = True
            self._adapter_invocation_count += 1
            if timeout is None:
                response = self._mock_adapter.generate(backend_request)
            else:
                response = self._litellm_adapter.generate(backend_request, timeout_seconds=timeout)
            run.limit_enforcer.check_all()
            output_limit = backend_request.max_tokens or registration.max_tokens
            if response.usage.completion_tokens > output_limit:
                raise ModelDenied("OUTPUT_LIMIT_EXCEEDED")
            if self._reversible:
                if response.content not in approved or not scope.is_usable():
                    raise ModelDenied("INVALID_MODEL_OUTPUT")
                run.pending_output = response.content
                response = response.model_copy(update={"content": "Synthetic response validated."})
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
                    if protecting:
                        self._audit_log.log_privacy_denied(run_id, self._policy.version)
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
            and request.messages == create_protected_messages()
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
