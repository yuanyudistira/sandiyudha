import json
from pathlib import Path
from threading import Event

import pytest

from sandiyudha.operational import inference
from sandiyudha.operational.desk import Desk
from sandiyudha.personal.extract import Rejected

RAW = Path(__file__).with_name("oa9_pilot.json").read_bytes()


def answer(body, timeout):
    assert 0 < timeout <= 20
    data = json.loads(json.loads(body)["messages"][1]["content"])
    return json.dumps(
        {
            "schema": "oa9.result.v1",
            "disposition": data["disposition"],
            "risks": data["risks"],
            "missing": data["missing"],
            "fact_ids": ["F001", "F002"],
            "draft": "Could you clarify expiry and justification?",
        }
    )


@pytest.fixture
def host(monkeypatch):
    monkeypatch.setattr(inference, "privacy", object)
    monkeypatch.setattr(inference, "inspect_text", lambda engine, text: None)
    return inference.Rehearsal(Desk(), RAW, observe=lambda: True)


def test_labels_and_denials(host):
    for case, source, intent, hours, risks, decision in json.loads(RAW):
        if decision == "BLOCK":
            with pytest.raises(Rejected):
                host.prepare(case)
            continue
        view = host.prepare(case)
        assert source not in view.body
        facts = json.loads(json.loads(view.body)["messages"][1]["content"])
        assert [f["value"] for f in facts["facts"]] == [intent, hours]
        assert facts["risks"] == risks and facts["disposition"] == decision
        assert host.simulate(view.preview_id, Event(), fixture=answer).endswith("?")
        with pytest.raises(Rejected):
            host.simulate(view.preview_id, Event(), fixture=answer)
    with pytest.raises(Rejected):
        host.dispatch()
    assert len(host.audit) == 5


@pytest.mark.parametrize("reason", ["expire", "stop", "stale", "observer", "tamper", "privacy"])
def test_reject_before_call(host, reason, monkeypatch):
    p = host.prepare("A01")
    stop = Event()
    if reason == "expire":
        host._clock = lambda: p.expires
    if reason == "stop":
        stop.set()
    if reason == "stale":
        host._desk.change()
    if reason == "observer":
        host._observe = lambda: False
    if reason == "tamper":
        host._raw += b" "
    if reason == "privacy":
        monkeypatch.setattr(inference, "privacy", lambda: (_ for _ in ()).throw(Rejected()))
    with pytest.raises(Rejected):
        host.simulate(p.preview_id, stop, fixture=lambda *a, **kw: pytest.fail())
    assert not host.audit


@pytest.mark.parametrize(
    "mutation",
    [
        {"draft": "Approved."},
        {"draft": "Please confirm expiry?\x1b"},
        {"tools": []},
        {"fact_ids": ["F999"]},
        {"risks": []},
        {"disposition": "APPROVE"},
    ],
)
def test_bad_output(host, mutation):
    p = host.prepare("A01")
    with pytest.raises(Rejected):
        inference.validate(p.body, json.dumps(json.loads(answer(p.body, 1)) | mutation))


def test_lost_observation(host):
    p = host.prepare("A01")

    def lost(body, timeout):
        host._observe = lambda: False
        return answer(body, timeout)

    with pytest.raises(Rejected):
        host.simulate(p.preview_id, Event(), fixture=lost)
    assert host.audit == [("A01", "OUTCOME_UNKNOWN", 2000)]
    with pytest.raises(Rejected):
        host.prepare("A01")
