import importlib
import json
from pathlib import Path
from threading import Event

import pytest

from sandiyudha.operational import inference
from sandiyudha.operational.desk import Desk


@pytest.fixture
def pilot(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "ops/oa"))
    monkeypatch.setattr(inference, "privacy", object)
    monkeypatch.setattr(inference, "inspect_text", lambda *a: None)
    desk = Desk()
    desk.pilot = importlib.import_module("pilot").Pilot(desk)
    return desk.pilot


def test_no_early_start(pilot, monkeypatch):
    monkeypatch.setattr("probe.spawn", lambda *a: pytest.fail())
    with pytest.raises(ValueError):
        pilot.prepare("A01", online=True)
    view = pilot.prepare("A01")
    with pytest.raises(ValueError):
        pilot.run(view)
    pilot.cancel()
    with pytest.raises(ValueError):
        pilot.run(view, human=True)
    assert not pilot.host.audit


def test_stale_before_child(pilot, monkeypatch):
    monkeypatch.setattr("probe.spawn", lambda *a: pytest.fail())
    view = pilot.prepare("A01")
    pilot.desk.change()
    with pytest.raises(ValueError):
        pilot.run(view, human=True)


def test_during_delivery(pilot, monkeypatch):
    view = pilot.prepare("A01")
    ok = Event()
    ok.set()
    pilot.host._observe = ok.is_set

    def exchange(body, timeout):
        ok.clear()
        return json.dumps({})

    monkeypatch.setattr(pilot, "exchange", exchange)
    with pytest.raises(inference.Rejected):
        pilot.host.dispatch(view.preview_id, Event(), human=True)
    assert pilot.host.audit == [("A01", "OUTCOME_UNKNOWN", 2000)]
    ok.set()
    with pytest.raises(inference.Rejected):
        pilot.host.dispatch(view.preview_id, Event(), human=True)
