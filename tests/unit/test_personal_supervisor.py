from dataclasses import replace
from threading import Event

import pytest

from sandiyudha.personal import supervisor
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.host import Host


def test_briefing():
    result = supervisor.briefing()
    assert len(result.messages) == 5
    assert len(result.rows) == 11
    assert all(x.correlation == result.correlation for x in result.messages)
    assert result.follow_up == ("E1", "M1", "S1")
    assert any(r.record == "A2" and r.advisory == "RECOMMEND_DENIAL" for r in result.rows)


def test_cancel_before_start(monkeypatch):
    stop = Event()
    stop.set()
    monkeypatch.setattr(Host, "delegate", lambda *a, **k: pytest.fail("unexpected call"))
    with pytest.raises(Rejected):
        supervisor.briefing(stop)


def test_fault(monkeypatch):
    calls = []

    def fail(self, context, source):
        calls.append(source)
        raise RuntimeError("TEST_CANARY")

    monkeypatch.setattr(Host, "delegate", fail)
    with pytest.raises(Rejected, match=r"^REJECTED$"):
        supervisor.briefing()
    assert len(calls) == 1


def test_cancel_midway(monkeypatch):
    calls = []
    old = Host.delegate
    stop = Event()

    def cancel(self, context, source):
        rows = old(self, context, source)
        calls.append(source)
        stop.set()
        return rows

    monkeypatch.setattr(Host, "delegate", cancel)
    with pytest.raises(Rejected):
        supervisor.briefing(stop)
    assert len(calls) == 1


def test_wrong_message():
    result = supervisor.briefing()
    messages = result.messages
    with pytest.raises(Rejected):
        supervisor.validate(
            result.correlation, (replace(messages[0], correlation="other"), *messages[1:])
        )
    with pytest.raises(Rejected):
        supervisor.validate(result.correlation, (messages[0], *messages[:-1]))
    with pytest.raises(Rejected):
        supervisor.validate(result.correlation, messages[:-1])


def test_no_grant():
    agent = supervisor.Supervisor(Event())
    assert not agent.manifest.requested_permissions
    assert not agent.manifest.capabilities


def test_forged_advisory():
    report = supervisor.briefing()
    first = report.messages[0]
    false = replace(first.rows[0], advisory="AUTO_APPROVE")
    corrupted = replace(first, rows=(false, *first.rows[1:]))
    with pytest.raises(Rejected):
        supervisor.validate(report.correlation, (corrupted, *report.messages[1:]))


def test_duplicate_or_malformed_message():
    report = supervisor.briefing()
    with pytest.raises(Rejected):
        supervisor.validate(report.correlation, ({"grant": "tool:approve"}, *report.messages[1:]))


def test_schedule_integrates_supervisor(monkeypatch):
    from datetime import UTC, datetime

    from sandiyudha.personal.daily import Daily

    calls = []
    original = supervisor.briefing

    def track(stop):
        result = original(stop)
        calls.append(result)
        return result

    monkeypatch.setattr(supervisor, "briefing", track)
    now = datetime(2030, 1, 1, tzinfo=UTC)
    schedule = Daily(now)
    summary = schedule.tick(now)
    assert summary.rows == calls[0].rows
    assert schedule.tick(now) is None
    assert len(calls) == 1
