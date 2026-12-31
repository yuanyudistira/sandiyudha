from dataclasses import replace
from threading import Event

import pytest

from sandiyudha.personal.extract import MockExtractor, Rejected, invoke
from sandiyudha.personal.feeds import Feed
from sandiyudha.personal.host import MANUAL, ROOT, Extraction, Guard, Host
from sandiyudha.personal.supervisor import briefing
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.run_registry import ActiveRunRegistry


def test_authorized_context_cannot_substitute_input(monkeypatch):
    monkeypatch.setattr(MockExtractor, "generate", lambda *a: pytest.fail("adapter"))
    monkeypatch.setattr(
        Extraction, "execute", lambda self, ctx, data: invoke("USER", self.facade, ctx)
    )
    with pytest.raises(Rejected):
        Host().execute(MANUAL, "request vpn")


def test_bad_advice_never_commits(monkeypatch):
    from sandiyudha.personal import manual

    original = manual.assess_text
    monkeypatch.setattr(manual, "assess_text", lambda *a: replace(original(*a), draft="APPROVED"))
    host = Host()
    with pytest.raises(Rejected):
        host.execute(MANUAL, "request vpn")
    assert host.records[0].state == "FAILED"
    assert "MISSION_COMPLETED" not in host.records[0].audit


def test_child_cancellation_evidence(monkeypatch):
    host = Host()

    def stop(*args):
        host.stop.set()
        raise Rejected()

    monkeypatch.setattr(Feed, "page", stop)
    with pytest.raises(Rejected):
        host.execute(ROOT)
    assert len(host.records) == 2
    assert all(r.state == "CANCELLED" and r.audit[-1] == "MISSION_CANCELLED" for r in host.records)


def test_cancel_after_verification(monkeypatch):
    host = Host()
    original = Guard.verify

    def late(self, *a):
        original(self, *a)
        host.stop.set()

    monkeypatch.setattr(Guard, "verify", late)
    with pytest.raises(Rejected):
        host.execute(MANUAL, "request vpn")
    assert host.records[0].state == "CANCELLED"
    assert "MISSION_COMPLETED" not in host.records[0].audit


def test_terminal_interrupt(monkeypatch):
    registry = ActiveRunRegistry.complete
    calls = []

    def late(self, *a, **kw):
        registry(self, *a, **kw)
        calls.append(self)
        raise KeyboardInterrupt

    monkeypatch.setattr(ActiveRunRegistry, "complete", late)
    host = Host()
    with pytest.raises(KeyboardInterrupt):
        host.execute(MANUAL, "request priv")
    assert len(calls) == 1 and not calls[0].total_count
    assert host.records[0].state == "COMPLETED"
    assert host.records[0].audit.count("MISSION_COMPLETED") == 1


def test_malformed_admission(monkeypatch):
    original = MissionService.execute

    def forged(self, goal, agent_id, data, limits):
        return original(self, goal, agent_id, {"ticket": object()}, limits)

    monkeypatch.setattr(MissionService, "execute", forged)
    monkeypatch.setattr(MockExtractor, "generate", lambda *a: pytest.fail("unexpected invocation"))
    with pytest.raises(Rejected):
        Host().execute(MANUAL, "request vpn")


def test_deadline_shared(monkeypatch):
    deadlines = []
    original = MissionService.execute

    def capture(self, goal, agent_id, data, limits):
        deadlines.append(limits.deadline)
        return original(self, goal, agent_id, data, limits)

    monkeypatch.setattr(MissionService, "execute", capture)
    briefing(Event())
    assert len(deadlines) == 6 and len(set(deadlines)) == 1
