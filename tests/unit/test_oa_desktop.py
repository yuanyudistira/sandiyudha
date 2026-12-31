from threading import Event

from sandiyudha.operational.mission import Session
from sandiyudha.operational.review import CASES
from sandiyudha.personal.desktop import Workspace


def test_disabled_profiles_and_unapproved_text(monkeypatch):
    view = Workspace(Session("0" * 64))
    calls = []
    monkeypatch.setattr(view.session, "assess", lambda *args: calls.append(1))
    view.profile = "Enterprise (disabled)"
    assert "BLOCKED" in view.assess(CASES["N001"], Event())
    view.profile = "Personal"
    assert "REJECTED" in view.assess(CASES["N001"] + " more", Event())
    assert calls == []
    view.close()
    assert view.session._closed


def test_failure_and_stop_do_not_fallback(monkeypatch):
    view = Workspace(Session("0" * 64))
    view.profile = "Personal"
    monkeypatch.setattr(view.session, "assess", lambda *args: (_ for _ in ()).throw(ValueError()))
    assert "FAILED" in view.assess(CASES["N001"], Event())
    view.close()
