import pytest

from sandiyudha.personal.command import Denied
from sandiyudha.personal.desktop import Workspace


def test_operator_cycle():
    view = Workspace()
    assert "VPN" in view.assess("minta vpn selama 2 jam")
    assert "REJECTED" in view.assess("TEST_CANARY")
    assert "TEST_CANARY" not in view.assess("TEST_CANARY")
    assert view.submit("email") == "PENDING"
    assert "E1" in view.run()
    assert view.submit("security") == "PENDING"
    assert view.cancel() == "CANCELLED"
    assert "A1" in view.brief()
    view.close()
    with pytest.raises(Denied):
        view.submit("email")
    with pytest.raises(Denied):
        view.assess("request vpn")


def test_pending_replacement():
    view = Workspace()
    view.submit("calendar")
    with pytest.raises(Denied):
        view.submit("security")
    view.close()


def test_privacy_mode(monkeypatch):
    from sandiyudha.personal import desktop

    view = Workspace()
    view.protected = True

    def reject(text, *, protected):
        assert protected
        raise ValueError("TEST_CANARY")

    monkeypatch.setattr(desktop, "review", reject)
    assert "REJECTED" in view.assess("minta vpn")
    view.close()
