"""Closed synthetic extraction. Only host-approved vocabulary crosses the model boundary."""

from dataclasses import dataclass
from uuid import uuid4

from sandiyudha.agents.review.catalog import canonical, decode, resource
from sandiyudha.agents.review.rules import assess
from sandiyudha.config import SandiRaksaPrivacyConfig
from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.contracts.mission import Principal
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.contracts.review import PolicyBundle, Request
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelGatewayFacade
from sandiyudha.gateway.model_registry import (
    BackendType,
    DestinationType,
    ModelRegistration,
    ModelRegistry,
)
from sandiyudha.gateway.privacy import MockPrivacyGate
from sandiyudha.gateway.privacy_adapter import SandiRaksaTextPrivacyAdapter
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.limits import LimitEnforcer, Limits
from sandiyudha.governance.policy import Policy
from sandiyudha.runtime.run_registry import ActiveRunRegistry, RunState

AGENT = "personal.extract"
CATEGORIES = ("VPN", "USER", "PRIV", "CHANGE", "EXTEND")


class Rejected(ValueError):
    def __init__(self):
        super().__init__("REJECTED")


@dataclass(frozen=True)
class Facts:
    category: str
    hours: int | None
    expiry: int | None
    sources: tuple[tuple[str, int], ...]


def admit(text):
    if type(text) is not str or not 1 <= len(text) <= 128 or not text.isascii():
        raise Rejected()
    tokens = text.upper().split(" ")
    if not 1 <= len(tokens) <= 3 or tokens[0] not in CATEGORIES:
        raise Rejected()
    for token in tokens[1:]:
        if token not in {str(n) for n in range(1, 169)}:
            raise Rejected()
    return tokens


class MockExtractor(MockModelAdapter):
    def _generate_mock_content(self, user_message, purpose):
        words = admit(user_message)
        return canonical(
            dict(zip(("category", "hours", "expiry"), range(len(words)), strict=False))
        ).decode("ascii")


def validate(raw, words):
    if type(raw) is not str or len(raw) > 1024:
        raise Rejected()
    offsets = decode(raw.encode("ascii"), 1024)
    expected = {"category": 0}
    if len(words) > 1:
        expected["hours"] = 1
    if len(words) > 2:
        expected["expiry"] = 2
    if (
        type(offsets) is not dict
        or any(type(i) is not int for i in offsets.values())
        or offsets != expected
    ):
        raise Rejected()
    return Facts(
        words[0],
        int(words[1]) if len(words) > 1 else None,
        int(words[2]) if len(words) > 2 else None,
        tuple(expected.items()),
    )


def gateway(registry, audit, protected):
    policy = Policy(
        config={"allowed_agents": [AGENT], "allowed_models": ["mock"], "allowed_capabilities": {}}
    )
    models = ModelRegistry(
        (
            ModelRegistration(
                "mock",
                DestinationType.MOCK,
                BackendType.MOCK,
                "mock",
                allowed_classifications=frozenset({"PUBLIC"}),
                max_input_bytes=128,
                max_tokens=64,
            ),
        )
    )
    options = {}
    if protected:
        config = SandiRaksaPrivacyConfig(
            required_detectors=frozenset({"regex"}), max_input_bytes=128, timeout_seconds=1
        )
        options = {
            "privacy_mode": "sandiraksa",
            "expected_privacy_policy": config,
            "privacy_adapter": SandiRaksaTextPrivacyAdapter(
                config.policy_id,
                config.policy_version,
                required_recognizers=config.required_detectors,
                max_input_bytes=128,
                timeout_seconds=1,
            ),
        }
    return policy, ModelGatewayFacade(
        policy, MockPrivacyGate(), MockExtractor(), audit, registry, models, **options
    )


def extract(text, budget=None, *, protected=False):
    registry = ActiveRunRegistry()
    audit = AuditLog(max_events=16)
    try:
        words = admit(text)
        policy, facade = gateway(registry, audit, protected)
        budget = budget or LimitEnforcer(Limits(max_steps=1, timeout_seconds=2))
        run = registry.register(
            uuid4().hex,
            AGENT,
            Principal(principal_id="synthetic"),
            TrustLevel.BUILTIN,
            policy.get_granted_capabilities(AGENT),
            policy.version,
            budget,
        )
        state = RunState.FAILED
        try:
            request = ModelRequest(
                model_alias="mock",
                purpose="synthetic_extraction",
                messages=[Message(role=MessageRole.USER, content=" ".join(words))],
                classification=Classification.PUBLIC,
                request_id=run.run_id,
                max_tokens=64,
            )
            response = facade.generate(request, run.run_id)
            result = validate(response.content, words)
            budget.check_all()
            if (
                response.is_mock is not True
                or run.model_attempts != 1
                or run.model_completed != 1
                or run.denied_operations
                or run.tool_operations
                or run.has_budget_violation()
            ):
                raise Rejected()
            state = RunState.COMPLETED
        finally:
            registry.complete(run.run_id, state)
        return result
    except Exception:
        raise Rejected() from None


def evaluate(facts, *, subject, purpose, scope, identity, justification):
    """Use the inherited rule engine with an internal correlation placeholder only."""
    policy = PolicyBundle.model_validate_json(canonical(resource("policy", 16384)))
    request = Request.model_validate(
        {
            "case_id": "C01",
            "category": facts.category,
            "hours": facts.hours,
            "expiry": facts.expiry,
            "note": "",
            "authorizations": [],
            "evidence": [],
            "subject": subject,
            "purpose": purpose,
            "scope": scope,
            "identity": identity,
            "justification": justification,
        }
    )
    result = assess(request, policy)
    del result["case_id"]
    return result
