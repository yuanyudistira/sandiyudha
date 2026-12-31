"""One host-owned, approved synthetic request. No public model or destination selector."""

import re
from dataclasses import dataclass, field
from importlib.metadata import version

from sandiyudha.config import SandiRaksaPrivacyConfig
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.adapters import AdapterResponseError, LiteLLMConfig, LiteLLMProxyAdapter
from sandiyudha.gateway.model_registry import (
    BackendType,
    DestinationType,
    ModelRegistration,
    ModelRegistry,
)
from sandiyudha.gateway.privacy_adapter import PrivacyResult, SandiRaksaTextPrivacyAdapter
from sandiyudha.gateway.privacy_evidence import validate_protection_evidence

from .profiles import PERSONAL

AGENT_ID = "personal.gateway"
PURPOSE = "oa.synthetic_review"
POLICY = SandiRaksaPrivacyConfig(
    required_detectors=frozenset({"regex"}), max_input_bytes=4096, timeout_seconds=2
)
REGISTRATION = ModelRegistration(
    PERSONAL.alias,
    DestinationType.CLOUD,
    BackendType.LITELLM,
    PERSONAL.alias,
    allowed_classifications=frozenset({"PUBLIC"}),
    max_input_bytes=2000,
    max_tokens=PERSONAL.max_output,
    timeout_seconds=PERSONAL.timeout,
)


@dataclass(frozen=True, slots=True)
class Approved:
    system: str = field(repr=False)
    source: str = field(repr=False)

    def request(self, run_id):
        return ModelRequest(
            model_alias=PERSONAL.alias,
            purpose=PURPOSE,
            classification=Classification.PUBLIC,
            messages=[
                Message(role=MessageRole.SYSTEM, content=self.system),
                Message(role=MessageRole.USER, content=self.source),
            ],
            max_tokens=PERSONAL.max_output,
            request_id=run_id,
        )


class PublicOnly:
    def check(self, classification, purpose, destination):
        if (
            classification is not Classification.PUBLIC
            or purpose != PURPOSE
            or destination != DestinationType.CLOUD
            or PERSONAL.destination != "api.openai.com"
            or not PERSONAL.tls
        ):
            raise ValueError("EXTERNAL_DENIED")


def privacy():
    if version("sandiraksa") != "1.1.0.dev6":
        raise ValueError("SDK_VERSION")
    return SandiRaksaTextPrivacyAdapter(
        POLICY.policy_id,
        POLICY.policy_version,
        required_recognizers=POLICY.required_detectors,
        max_input_bytes=POLICY.max_input_bytes,
        timeout_seconds=POLICY.timeout_seconds,
    )


def inspect_text(engine, text):
    result = engine.protect(text)
    if (
        type(result) is not PrivacyResult
        or result.status != "clean"
        or result.entity_counts
        or result.protected_text != text
        or not validate_protection_evidence(
            result,
            expected_policy_id=POLICY.policy_id,
            expected_policy_version=POLICY.policy_version,
            expected_required_recognizers=POLICY.required_detectors,
        ).is_valid
    ):
        raise AdapterResponseError("PRIVACY_BLOCKED")


class PersonalAdapter(LiteLLMProxyAdapter):
    def __init__(self, token, approved, engine, check):
        if type(approved) is not Approved or not re.fullmatch("[a-f0-9]{64}", token):
            raise ValueError("SESSION")
        super().__init__(
            LiteLLMConfig(
                base_url=PERSONAL.endpoint,
                api_key=token,
                timeout_seconds=float(PERSONAL.timeout),
                max_response_size=16384,
            )
        )
        self.approved = approved
        self.engine = engine
        self.check = check
        self.admitted = False

    def authorize(self, request, run, registration, engine, gate):
        self.check()
        if (
            self.admitted
            or run.agent_id != AGENT_ID
            or run.granted_capabilities
            or registration != REGISTRATION
            or engine is not self.engine
            or type(engine) is not SandiRaksaTextPrivacyAdapter
            or type(gate) is not PublicOnly
            or request != self.approved.request(run.run_id)
        ):
            raise AdapterResponseError("UNAUTHORIZED")
        self.admitted = True

    def generate(self, request, timeout_seconds=None):
        self.check()
        if not self.admitted or request != self.approved.request(""):
            raise AdapterResponseError("PAYLOAD_CHANGED")
        self.admitted = False
        response = super().generate(request, timeout_seconds=timeout_seconds)
        self.check()
        inspect_text(self.engine, response.content)
        return response

    def _parse_response(self, data, request):
        if type(data) is not dict or data.get("model") != PERSONAL.upstream_model:
            raise AdapterResponseError("MODEL_MISMATCH")
        usage = data.get("usage")
        if type(usage) is not dict or not 1 <= usage.get("prompt_tokens", 0) <= 4096:
            raise AdapterResponseError("TOKEN_LIMIT")
        return super()._parse_response(data, request)


def gateway(policy, runs, audit, token, approved, check):
    from sandiyudha.gateway.model import ModelGatewayFacade

    engine = privacy()
    adapter = PersonalAdapter(token, approved, engine, check)
    return ModelGatewayFacade(
        policy,
        PublicOnly(),
        None,
        audit,
        runs,
        ModelRegistry((REGISTRATION,), allow_cloud=True),
        litellm_adapter=adapter,
        default_mode="litellm",
        privacy_adapter=engine,
        privacy_mode="sandiraksa",
        expected_privacy_policy=POLICY,
    )
