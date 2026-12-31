import hashlib
import json
from types import SimpleNamespace

import pytest
from ops.oa.ingress import ALIAS, Budget, check_resolution, config

from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.adapters import AdapterResponseError
from sandiyudha.operational.gateway import (
    AGENT_ID,
    PURPOSE,
    REGISTRATION,
    Approved,
    PersonalAdapter,
    PublicOnly,
)
from sandiyudha.operational.profiles import CLAUDE, ENTERPRISE, MOCK, PERSONAL, authorize


@pytest.mark.parametrize("host", ["api.openai.com", b"api.openai.com"])
def test_provider_dns_accepts_only_the_approved_https_destination(host):
    check_resolution(host, 443, True)
    with pytest.raises(PermissionError):
        check_resolution(host, 443, False)
    with pytest.raises(PermissionError):
        check_resolution(host, 80, True)


@pytest.mark.parametrize(
    "host", [b"api.openai.com.example", b"api.openai.com\x00", b"other.invalid"]
)
def test_provider_dns_rejects_lookalikes(host):
    with pytest.raises(PermissionError):
        check_resolution(host, 443, True)


def body(text="synthetic"):
    messages = [{"role": "system", "content": "Extract facts."}, {"role": "user", "content": text}]
    key = hashlib.sha256(
        json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return key, json.dumps({"model": ALIAS, "messages": messages, "max_tokens": 512}).encode()


def test_fixed_route():
    assert config().name == "openai.yaml"
    assert authorize(PERSONAL) is PERSONAL
    for other in (CLAUDE, ENTERPRISE, MOCK):
        with pytest.raises(ValueError):
            authorize(other)
    for classification in (
        Classification.INTERNAL,
        Classification.SECRET,
        Classification.RESTRICTED,
    ):
        with pytest.raises(ValueError):
            PublicOnly().check(classification, PURPOSE, "cloud")


def test_budget_reserves_attempts_and_denies_concurrency():
    items = [body(str(i)) for i in range(106)]
    budget = Budget([k for k, _ in items])
    for _, raw in items[:105]:
        budget.reserve(raw)
        with pytest.raises(ValueError):
            budget.reserve(items[-1][1])
        budget.busy = False
        with pytest.raises(ValueError):
            budget.reserve(raw)
    with pytest.raises(ValueError):
        budget.reserve(items[-1][1])
    assert len(budget.used) == 105


@pytest.mark.parametrize(
    "patch",
    [
        {"model": "other"},
        {"tools": []},
        {"api_base": "other"},
        {"stream": True},
        {"max_tokens": True},
        {"max_tokens": 513},
        {"messages": []},
        {"temperature": 0},
    ],
)
def test_unapproved_request(patch):
    key, raw = body()
    budget = Budget([key])
    with pytest.raises(ValueError):
        budget.reserve(json.dumps(json.loads(raw) | patch).encode())
    assert not budget.used


def test_approved_messages_must_be_exact():
    key, raw = body()
    budget = Budget([key])
    for invalid in (body("changed")[1], raw[:-1] + b',"max_tokens":512}', b" " * 8193):
        with pytest.raises(ValueError):
            budget.reserve(invalid)
    assert not budget.used


def test_unauthorized_transport(monkeypatch):
    approved = Approved("Extract facts.", "synthetic")
    adapter = PersonalAdapter("0" * 64, approved, object(), lambda: None)
    monkeypatch.setattr(adapter, "_exchange", lambda *args: pytest.fail("transport reached"))
    with pytest.raises(AdapterResponseError):
        adapter.generate(approved.request(""))
    run = SimpleNamespace(agent_id=AGENT_ID, run_id="r", granted_capabilities=frozenset())
    with pytest.raises(AdapterResponseError):
        adapter.authorize(approved.request("r"), run, REGISTRATION, adapter.engine, PublicOnly())
    with pytest.raises(AdapterResponseError):
        adapter._parse_response({"model": "other"}, approved.request(""))
