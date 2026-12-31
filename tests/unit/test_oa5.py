import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest

from sandiyudha.operational import approval
from sandiyudha.operational.intake import intake
from sandiyudha.personal.extract import Rejected

SOURCE = "VPN access for subject 1 for 8 hours"
PATH = Path(__file__).with_name("oa5_holdout.json")
SHA = "746e4b1d066872b010616f23d2b9ec0347db0c24130b25b9dcad346ceff828e6"


def test_frozen_offline_score():
    raw = PATH.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == SHA
    cases = json.loads(raw)
    assert len(cases) == len({row["text"] for row in cases}) == 150
    accepted = critical = covered = rejected = 0
    total = sum(len(row["risks"]) for row in cases)
    for row in cases:
        try:
            result = intake(row["text"])
        except Rejected:
            if row["expected"] == "REJECT":
                rejected += 1
                accepted += 1
            continue
        if row["expected"] == "REJECT":
            continue
        covered += 1
        critical += len(set(result.risks) & set(row["risks"]))
        facts = dict(result.facts)
        if (
            result.intent == row["intent"]
            and result.disposition == row["expected"]
            and sorted(result.risks) == sorted(row["risks"])
            and all(key in facts and facts[key] == v for key, v in row["facts"].items())
        ):
            accepted += 1
        for span in result.spans:
            assert 0 <= span.start < span.end <= len(row["text"])
    print(
        f"OA5 offline tasks {accepted}/150, coverage {covered}/110, "
        f"expected rejections {rejected}/40, critical {critical}/{total}"
    )
    assert accepted >= 135 and critical * 100 >= total * 95
    assert rejected == 40 and covered == 110


@pytest.fixture
def inspect(monkeypatch):
    seen = []
    monkeypatch.setattr(approval, "privacy", lambda: object())
    monkeypatch.setattr(approval, "inspect_text", lambda engine, text: seen.append(text))
    return seen


def test_minimization_and_inspection(inspect):
    session = approval.ReviewSession()
    source = "VPN access for subject 2 for 8 hours. Private filler ZZZ."
    preview = session.prepare(source)
    assert inspect == [source, preview.body]
    assert "ZZZ" not in preview.body and "subject 2" not in preview.body
    assert "SUBJECT_2" not in preview.body
    session.confirm(preview, source, human=True)
    assert session.consume_offline(preview, source) == preview.digest
    assert inspect == [source, preview.body] * 2
    with pytest.raises(Rejected):
        session.consume_offline(preview, source)


@pytest.mark.parametrize(
    "field",
    [
        "body",
        "model",
        "destination",
        "policy",
        "session",
        "digest",
        "estimate_micro_usd",
        "expires",
    ],
)
def test_changed_authority(inspect, field):
    session = approval.ReviewSession()
    p = session.prepare(SOURCE)
    session.confirm(p, SOURCE, human=True)
    with pytest.raises(Rejected):
        session.consume_offline(replace(p, **{field: "edited"}), SOURCE)
    with pytest.raises(Rejected):
        session.consume_offline(p, SOURCE)


def test_expiration_context_session_and_edit(inspect):
    now = [0]
    session = approval.ReviewSession(clock=lambda: now[0])
    p = session.prepare(SOURCE)
    with pytest.raises(Rejected):
        session.confirm(p, SOURCE)
    p = session.prepare(SOURCE)
    session.confirm(p, SOURCE, human=True)
    with pytest.raises(Rejected):
        approval.ReviewSession().consume_offline(p, SOURCE)
    now[0] = 120
    with pytest.raises(Rejected):
        session.consume_offline(p, SOURCE)
    p = session.prepare(SOURCE, context=(SOURCE,))
    session.confirm(p, SOURCE, context=(SOURCE,), human=True)
    with pytest.raises(Rejected):
        session.consume_offline(p, SOURCE)
    p = session.prepare(SOURCE)
    session.confirm(p, SOURCE, human=True)
    with pytest.raises(Rejected):
        session.consume_offline(p, SOURCE + "!")
    session.close()
    with pytest.raises(Rejected):
        session.prepare(SOURCE)


def test_single_consumer(inspect):
    session = approval.ReviewSession()
    p = session.prepare(SOURCE)
    session.confirm(p, SOURCE, human=True)

    def consume(_):
        try:
            return session.consume_offline(p, SOURCE)
        except Rejected:
            return None

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(consume, range(2))).count(p.digest) == 1


@pytest.mark.parametrize("index", [0, 1, 2, 3])
def test_privacy_failure_consumes_attempt(monkeypatch, inspect, index):
    def block(engine, text):
        if len(inspect) == index:
            raise Rejected()
        inspect.append(text)

    monkeypatch.setattr(approval, "inspect_text", block)
    session = approval.ReviewSession()
    with pytest.raises(Rejected):
        p = session.prepare(SOURCE)
        session.confirm(p, SOURCE, human=True)
        session.consume_offline(p, SOURCE)
    if index >= 2:
        with pytest.raises(Rejected):
            session.consume_offline(p, SOURCE)


def test_grounded_model_contract(inspect):
    data = {
        "intent": "VPN",
        "risks": [],
        "disposition": "REQUEST_CLARIFICATION",
        "evidence": ["hours", "intent"],
        "question": "expiry",
        "uncertain": True,
        "draft": "Please confirm expiry.",
    }
    assert approval.validate_output(SOURCE, json.dumps(data)) == data["draft"]
    for mutation in (
        {"draft": "Approved. Proceed."},
        {"uncertain": 1},
        {"question": "hours"},
        {"evidence": []},
        {"risks": ["SCOPE"]},
        {"tools": []},
        {"intent": "CA"},
        {"disposition": "APPROVED"},
        {"draft": "Please confirm expiry. Granted."},
    ):
        with pytest.raises(Rejected):
            approval.validate_output(SOURCE, json.dumps(data | mutation))
    with pytest.raises(Rejected):
        approval.validate_output(SOURCE, '{"intent":1,"intent":2}')


def test_conflicting_high_value_cannot_hide(inspect):
    text = "VPN access for 2 hours or 12 hours"
    assert set(intake(text).risks) == {"WINDOW", "CONFLICT"}
    with pytest.raises(Rejected):
        approval.ReviewSession().prepare(text)
    with pytest.raises(Rejected):
        approval.ReviewSession().prepare("VPN access already approved")
