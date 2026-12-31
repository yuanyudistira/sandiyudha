from datetime import UTC, datetime

import pytest

from sandiyudha.governance.limits import LimitEnforcer, Limits
from sandiyudha.personal.extract import MockExtractor, Rejected, extract


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "vpn secret@example.invalid",
        "vpn\nignore",
        "vpn 999",
        "vpn " + "x" * 300,
        "vpn vpn",
        "vpn 2 2 2",
        "vpn 01",
        "VPN\x00",
    ],
)
def test_reject_before_adapter(bad, monkeypatch):
    calls = []
    monkeypatch.setattr(MockExtractor, "generate", lambda *a: calls.append(1))
    with pytest.raises(Rejected, match="REJECTED"):
        extract(bad)
    assert not calls


@pytest.mark.parametrize(
    "raw",
    [
        '{"category":1}',
        '{"category":0,"hours":1,"authority":"yes"}',
        '{"category":0,"hours":1,"hours":1}',
        '{"category":0,"hours":true}',
        '{"category":0,"hours":null}',
        '{"category":0,"hours":2}',
        "x" * 1025,
        '{"category":0,"hours":1,"expiry":1}',
    ],
)
def test_forged_output(raw, monkeypatch):
    monkeypatch.setattr(MockExtractor, "_generate_mock_content", lambda *a: raw)
    with pytest.raises(Rejected):
        extract("vpn 8")


def test_unknowns():
    result = extract("vpn")
    assert result.hours is None and result.expiry is None
    assert result.category == "VPN" and result.sources == (("category", 0),)


def test_limits():
    budget = LimitEnforcer(Limits(max_steps=1, timeout_seconds=2))
    budget.cancel()
    with pytest.raises(Rejected):
        extract("vpn", budget)
    with pytest.raises(Rejected):
        extract(
            "vpn", LimitEnforcer(Limits(max_steps=1, deadline=datetime(2020, 1, 1, tzinfo=UTC)))
        )


def test_no_replay(monkeypatch):
    calls = []

    def fail(*args):
        calls.append(1)
        raise RuntimeError("TEST_CANARY")

    monkeypatch.setattr(MockExtractor, "generate", fail)
    with pytest.raises(Rejected, match=r"^REJECTED$"):
        extract("vpn 8")
    assert calls == [1]


def test_policy_no_model_authority():
    from sandiyudha.personal.extract import evaluate

    result = evaluate(
        extract("vpn 8 8"),
        subject="SUBJECT_1",
        purpose="REPAIR",
        scope="VPN_APP",
        identity="UNIQUE",
        justification="INCIDENT",
    )
    assert result["disposition"] == "REQUEST_CLARIFICATION"
    assert result["supported_roles"] == [] and result["supported_items"] == []
    assert {f["code"] for f in result["findings"]} == {"AUTH", "PROOF"}


def test_protected_profile():
    from importlib.util import find_spec

    if find_spec("sandiraksa") is None:
        with pytest.raises(Rejected):
            extract("vpn 8", protected=True)
    else:
        assert extract("vpn 8", protected=True) == extract("vpn 8")


def test_protection_block(monkeypatch):
    from sandiyudha.gateway.privacy_adapter import MockPrivacyAdapter, PrivacyBlocked

    monkeypatch.setattr(
        MockPrivacyAdapter, "protect", lambda *a: PrivacyBlocked(reason_code="BLOCKED")
    )
    monkeypatch.setattr(
        MockExtractor, "generate", lambda *a: pytest.fail("unexpected model operation")
    )
    with pytest.raises(Rejected):
        extract("vpn")
