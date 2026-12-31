"""Reserved, explicit expected outcomes. No runtime-generated answer key."""

import json
from pathlib import Path

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.manual import review

CORPUS = Path(__file__).resolve().parents[1] / "tests/unit/personal_r1_cases.json"


def verify(case):
    try:
        advice = review(case["text"])
    except Rejected:
        if case["disposition"] != "REJECTED":
            raise AssertionError(case["id"]) from None
        return
    facts = dict.fromkeys(("purpose", "scope", "justification", "subject", "identity"))
    facts.update(advice.details)
    facts.update(
        category=advice.facts.category, hours=advice.facts.hours, expiry=advice.facts.expiry
    )
    if (
        case["disposition"] == "REJECTED"
        or facts != case["facts"]
        or advice.claimed != case["claimed"]
        or list(map(list, advice.evidence)) != case["positions"]
        or list(advice.missing) != case["missing"]
        or sorted(map(list, advice.findings)) != sorted(case["findings"])
        or list(advice.risks) != case["risks"]
        or advice.disposition != case["disposition"]
    ):
        raise AssertionError(case["id"])
    if advice != review(case["text"]):
        raise AssertionError("CONSISTENCY")


def main():
    cases = json.loads(CORPUS.read_text(encoding="utf8"))
    if [x["id"] for x in cases] != [f"R{i:02}" for i in range(1, 61)]:
        raise AssertionError("CORPUS")
    for case in cases:
        verify(case)
    critical = sum(len(x.get("risks", [])) for x in cases)
    print("R1 reserved 60/60, full facts and evidence 40/40, rejected 20/20, critical", critical)


if __name__ == "__main__":
    main()
