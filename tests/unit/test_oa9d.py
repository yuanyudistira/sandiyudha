from dataclasses import replace
from threading import Event

import pytest

from sandiyudha.operational.desk import Desk
from sandiyudha.operational.enterprise_lab import LAB, Probe
from sandiyudha.operational.routing import REQUIRED, Health
from sandiyudha.personal.extract import Rejected

OK = Health(
    LAB.endpoint, LAB.identity, LAB.principal, LAB.model, LAB.network, True, True, True, REQUIRED, 0
)


@pytest.mark.parametrize(
    "field",
    [
        "endpoint",
        "principal",
        "identity",
        "model",
        "network",
        "tls_verified",
        "authenticated",
        "observed",
        "checked_at",
        "capabilities",
    ],
)
def test_denied(field):
    bad = replace(OK, **{field: -16 if field == "checked_at" else False})
    with pytest.raises(Rejected):
        Probe(Desk(), lambda: bad, lambda: 0).simulate(Event(), lambda *a, **kw: pytest.fail())


@pytest.mark.parametrize("state", ["ok", "vpn", "late", "redirect", "cancel"])
def test_sensitive_race(state):
    t = [0]
    evidence = [OK]
    stop = Event()
    probe = Probe(Desk(), lambda: evidence[0], lambda: t[0])

    def fixture(url, **kw):
        assert url == LAB.endpoint + "/chat/completions" and kw["tls"] and not kw["redirects"]
        if state == "vpn":
            evidence[0] = replace(OK, network="public")
        if state == "late":
            t[0] = 11
        if state == "cancel":
            stop.set()
        return 302 if state == "redirect" else 200

    if state == "ok":
        assert probe.simulate(stop, fixture) == "SIMULATED_BLOCKED"
    else:
        with pytest.raises(Rejected):
            probe.simulate(stop, fixture)
    with pytest.raises(Rejected):
        probe.simulate(stop, fixture)
    with pytest.raises(Rejected):
        probe.dispatch()
