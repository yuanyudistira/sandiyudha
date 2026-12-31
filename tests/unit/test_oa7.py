from dataclasses import replace
from io import BytesIO
from threading import Event
from types import SimpleNamespace

import pytest

from sandiyudha.operational.delegation import Delegation, Proposal
from sandiyudha.operational.profiles import CLAUDE, ENTERPRISE, MOCK, PERSONAL, authorize
from sandiyudha.operational.routing import REQUIRED, Health, Route, Trust, preflight
from sandiyudha.personal.extract import Rejected

PROPOSAL = Proposal("review-contract", "synthetic-fixture")
ENTERPRISE_TEST = replace(
    ENTERPRISE,
    endpoint="https://gateway.example.invalid/v1",
    upstream_model="test-model",
    destination="test-gateway",
)


def fixture(*args, **kwargs):
    return SimpleNamespace(
        stdin=BytesIO(),
        stdout=BytesIO(b'{"kind":"fixture","advisory":true}\n'),
        poll=lambda: 0,
        returncode=0,
    )


def pair(profile, network):
    policy = Trust(
        profile.endpoint,
        profile.destination,
        "synthetic-principal",
        profile.upstream_model,
        profile.classification,
        network,
    )
    health = Health(
        policy.endpoint,
        policy.identity,
        policy.principal,
        policy.model,
        policy.network,
        True,
        True,
        True,
        REQUIRED,
        10,
    )
    return policy, health


def test_explicit_routes():
    assert preflight(MOCK, "PUBLIC").route is Route.OFFLINE
    for profile, network, route, status in (
        (PERSONAL, "loopback", Route.PERSONAL, "FIXED_CASE_ONLY"),
        (ENTERPRISE_TEST, "office", Route.ENTERPRISE, "BLOCKED"),
        (ENTERPRISE_TEST, "approved_vpn", Route.ENTERPRISE, "BLOCKED"),
    ):
        trust, health = pair(profile, network)
        result = preflight(profile, "PUBLIC", trust=trust, health=health, clock=lambda: 12)
        assert result.route is route and result.status == status
    for profile in (CLAUDE, ENTERPRISE, ENTERPRISE_TEST, replace(PERSONAL)):
        with pytest.raises(ValueError):
            authorize(profile)
        with pytest.raises(Rejected):
            preflight(profile, "PUBLIC")


@pytest.mark.parametrize(
    "change",
    [
        {"tls_verified": False},
        {"authenticated": False},
        {"observed": False},
        {"principal": "other"},
        {"identity": "another"},
        {"network": "vpn"},
        {"endpoint": "https://redirect.example.invalid"},
        {"model": "other"},
        {"capabilities": frozenset()},
        {"checked_at": -5},
        {"checked_at": 33},
    ],
)
def test_health_mismatch(change):
    trust, health = pair(ENTERPRISE_TEST, "approved_vpn")
    with pytest.raises(Rejected):
        preflight(
            ENTERPRISE_TEST,
            "PUBLIC",
            trust=trust,
            health=replace(health, **change),
            clock=lambda: 12,
        )


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://gateway.example.invalid",
        "https://user@gateway.example.invalid",
        "https://gateway.example.invalid?redirect=1",
        "https://gateway.example.invalid/other",
        "https://gateway.example.invalid#external",
        "https://gateway.example.invalid:443",
    ],
)
def test_url_rejection(endpoint):
    profile = replace(ENTERPRISE_TEST, endpoint=endpoint)
    trust, health = pair(profile, "office")
    with pytest.raises(Rejected):
        preflight(profile, "PUBLIC", trust=trust, health=health, clock=lambda: 12)


def test_vpn_and_classification_are_not_authority():
    trust, health = pair(ENTERPRISE_TEST, "vpn")
    with pytest.raises(Rejected):
        preflight(ENTERPRISE_TEST, "PUBLIC", trust=trust, health=health, clock=lambda: 12)
    trust, health = pair(PERSONAL, "loopback")
    with pytest.raises(Rejected):
        preflight(PERSONAL, "RESTRICTED", trust=trust, health=health, clock=lambda: 12)


def test_human_and_single_use():
    host = Delegation()
    for proposal in (
        PROPOSAL,
        Proposal("shell", "synthetic-fixture"),
        Proposal("review-contract", "mcp"),
        {"capability": "review-contract"},
    ):
        with pytest.raises(Rejected):
            host.approve(proposal, human=proposal is not PROPOSAL)
    ticket = host.approve(PROPOSAL, human=True)
    with pytest.raises(Rejected):
        Delegation().simulate(ticket, Event(), spawn=fixture)
    assert host.simulate(ticket, Event(), spawn=fixture)
    assert host.audit[0].outcome == "ADVISORY"
    with pytest.raises(Rejected):
        host.simulate(ticket, Event(), spawn=fixture)
    assert len(host.audit) == 1


@pytest.mark.parametrize("reason", ["expired", "cancelled", "forged", "closed"])
def test_reject_without_process(reason):
    now = [0]
    stop = Event()
    host = Delegation(clock=lambda: now[0])
    ticket = host.approve(PROPOSAL, human=True)
    if reason == "expired":
        now[0] = 30
    if reason == "cancelled":
        stop.set()
    if reason == "forged":
        ticket = replace(ticket)
    if reason == "closed":
        host.close()
    with pytest.raises(Rejected):
        host.simulate(ticket, stop, spawn=lambda *a, **kw: pytest.fail("unexpected execution"))


def test_revoked_during_mock():
    host = Delegation()
    ticket = host.approve(PROPOSAL, human=True)

    def close(*args, **kwargs):
        host.close()
        return fixture()

    with pytest.raises(Rejected):
        host.simulate(ticket, Event(), spawn=close)
    assert host.audit[0].outcome == "FAILED"
