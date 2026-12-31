"""Closed synthetic extraction. Only host-approved vocabulary crosses the model boundary."""

from dataclasses import dataclass

from sandiyudha.agents.review.catalog import canonical, decode
from sandiyudha.config import SandiRaksaPrivacyConfig
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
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
    facts = ground(words)
    if (
        type(offsets) is not dict
        or any(type(i) is not int for i in offsets.values())
        or offsets != dict(facts.sources)
    ):
        raise Rejected()
    return facts


def ground(words):
    expected = {"category": 0}
    if len(words) > 1:
        expected["hours"] = 1
    if len(words) > 2:
        expected["expiry"] = 2
    return Facts(
        words[0],
        int(words[1]) if len(words) > 1 else None,
        int(words[2]) if len(words) > 2 else None,
        tuple(expected.items()),
    )


def gateway(policy, registry, audit, protected):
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
    return ModelGatewayFacade(
        policy, MockPrivacyGate(), MockExtractor(), audit, registry, models, **options
    )


def invoke(text, facade, context):
    from .host import authorized_model

    words = admit(text)
    authorized_model(context, facade, words)
    request = ModelRequest(
        model_alias="mock",
        purpose="synthetic_extraction",
        messages=[Message(role=MessageRole.USER, content=" ".join(words))],
        classification=Classification.PUBLIC,
        request_id=context.run_id,
        max_tokens=64,
    )
    response = facade.generate(request, context.run_id)
    if (
        response.is_mock is not True
        or response.request_id != context.run_id
        or response.model_alias != "mock"
    ):
        raise Rejected()
    return validate(response.content, words)


def extract(text, budget=None, *, protected=False):
    from .host import Host

    return Host(protected=protected, budget=budget).execute(AGENT, text)


def evaluate(
    facts,
    *,
    subject=None,
    purpose=None,
    scope=None,
    identity=None,
    justification=None,
    claimed=False,
):
    from .policy import Partial, decide

    request = Partial(
        category=facts.category,
        hours=facts.hours,
        expiry=facts.expiry,
        subject=subject,
        purpose=purpose,
        scope=scope,
        identity=identity,
        justification=justification,
        claimed=claimed,
    )
    return decide(request)
