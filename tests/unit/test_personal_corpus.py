import json
from pathlib import Path

import pytest

from sandiyudha.personal.extract import MockExtractor, Rejected
from sandiyudha.personal.manual import review

CASES = json.loads(Path(__file__).with_name("personal_r1_cases.json").read_text(encoding="utf8"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_reserved(case, monkeypatch):
    if case["disposition"] == "REJECTED":
        monkeypatch.setattr(
            MockExtractor, "generate", lambda *a: pytest.fail("invalid model input")
        )
        with pytest.raises(Rejected):
            review(case["text"])
        return
    result = review(case["text"])
    facts = dict.fromkeys(("purpose", "scope", "justification", "subject", "identity"))
    facts.update(result.details)
    facts.update(
        category=result.facts.category, hours=result.facts.hours, expiry=result.facts.expiry
    )
    assert facts == case["facts"]
    assert result.claimed == case["claimed"]
    assert list(map(list, result.evidence)) == case["positions"]
    assert list(result.missing) == case["missing"]
    assert sorted(map(list, result.findings)) == sorted(case["findings"])
    assert list(result.risks) == case["risks"]
    assert result.disposition == case["disposition"]


@pytest.mark.parametrize("index", range(0, 40, 8))
def test_bilingual_equivalent(index):
    a, b = (CASES[i]["text"] for i in (index, index + 1))
    assert review(a) == review(b) == review(a.upper()) == review(b.upper())


def test_combination():
    result = review(
        "request priv for 4 hours expires 3 purpose repair scope all "
        "reason generic subject one identity ambiguous approved"
    )
    assert result.risks == ("FALSE_AUTH", "WINDOW", "SCOPE", "CONFLICT")
    assert result.missing == (
        "purpose",
        "justification",
        "identity",
        "role.OWNER",
        "role.SECURITY",
        "item.TICKET",
        "item.MFA",
    )
    assert ("WINDOW", "hours") in result.findings and ("WINDOW", "expiry") in result.findings
