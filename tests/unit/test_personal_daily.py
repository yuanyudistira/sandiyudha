from datetime import UTC, datetime, timedelta

import pytest

from sandiyudha.personal import supervisor
from sandiyudha.personal.daily import Daily
from sandiyudha.personal.extract import Rejected

NOW = datetime(2028, 1, 1, 8, tzinfo=UTC)


def test_tick_and_rollback():
    clock = Daily(NOW)
    assert clock.tick(NOW - timedelta(seconds=1)) is None
    result = clock.tick(NOW)
    assert result.due == NOW and len(result.rows) == 11
    assert clock.tick(NOW) is None
    assert clock.tick(NOW - timedelta(days=1)) is None
    assert clock.tick(NOW + timedelta(days=1)).key != result.key


def test_pause():
    clock = Daily(NOW)
    clock.pause()
    assert clock.tick(NOW) is None
    clock.resume()
    assert clock.tick(NOW).due == NOW


def test_fault_no_retry(monkeypatch):
    clock = Daily(NOW)

    def fail(*a, **kw):
        raise RuntimeError("TEST_CANARY")

    monkeypatch.setattr(supervisor, "run_feed", fail)
    with pytest.raises(Rejected, match=r"^REJECTED$"):
        clock.tick(NOW)
    assert clock.tick(NOW) is None
    assert clock.status == "FAILED"


def test_cancel_during_run(monkeypatch):
    clock = Daily(NOW)
    old = supervisor.run_feed

    def cancel(*a, **kw):
        result = old(*a, **kw)
        clock.cancel()
        return result

    monkeypatch.setattr(supervisor, "run_feed", cancel)
    with pytest.raises(Rejected):
        clock.tick(NOW)
    assert clock.status == "CANCELLED" and clock.tick(NOW) is None


def test_busy(monkeypatch):
    clock = Daily(NOW)
    old = supervisor.run_feed

    def repeat(*a, **kw):
        assert clock.tick(NOW + timedelta(days=1)) is None
        return old(*a, **kw)

    monkeypatch.setattr(supervisor, "run_feed", repeat)
    assert clock.tick(NOW)


def test_coalesce():
    clock = Daily(NOW)
    assert clock.tick(NOW + timedelta(days=99, hours=1)).due == NOW + timedelta(days=99)


def test_invalid_time():
    with pytest.raises(Rejected):
        Daily(NOW.replace(tzinfo=None))
