from threading import Event

import pytest

from sandiyudha.operational import enterprise_transport as t
from sandiyudha.operational.services import Connections
from sandiyudha.personal.extract import Rejected


def test_off_by_default(monkeypatch):
    monkeypatch.setattr(t, "HTTPSConnection", lambda *a, **kw: pytest.fail())
    with pytest.raises(Rejected):
        Connections().enterprise().dispatch(Event(), None)


@pytest.mark.parametrize("operation", list(t.ADMIN))
def test_exact_permissions(operation):
    path, permission = t.ADMIN[operation]
    assert t.admin_request(operation, "admin", permission) == (
        "GET",
        "https://graph.microsoft.com" + path,
    )
    with pytest.raises(Rejected):
        t.admin_request(operation, "office", permission)
    with pytest.raises(Rejected):
        t.admin_request(operation, "admin", "Mail.Read")


def test_health_then_revocation(monkeypatch):
    from types import SimpleNamespace

    from sandiyudha.operational.enterprise_lab import LAB

    wire = t.encode({"model": "fixture", "messages": [], "max_tokens": 512}).encode()
    profile = t.Enrollment(LAB, "pin", "lab", 1, t.hashlib.sha256(wire).hexdigest())
    monkeypatch.setattr(t, "ENROLLED", profile)
    monkeypatch.setattr(t, "HTTPSConnection", lambda *a, **kw: object())
    monkeypatch.setattr("sandiyudha.operational.gateway.privacy", object)
    monkeypatch.setattr("sandiyudha.operational.gateway.inspect_text", lambda *a: None)
    manager = Connections()
    manager.network_evidence = SimpleNamespace(matches=lambda *a: True)
    manager.enterprise_credentials = SimpleNamespace(consume=lambda *a: "fixture")
    calls = []

    def fake(conn, path, key, cert, check, body):
        check()
        calls.append(path)
        manager.close()
        return {
            "identity": LAB.identity,
            "principal": LAB.principal,
            "model": LAB.model,
            "capabilities": sorted(t.REQUIRED),
        }

    monkeypatch.setattr(t, "exchange", fake)
    with pytest.raises(Rejected):
        manager.enterprise().dispatch(Event(), SimpleNamespace(consume=lambda *a: wire))
    assert calls == ["/v1/session"]
