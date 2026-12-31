"""Credential-free scoring for a separately authorized operator session."""

import hashlib
import json
from pathlib import Path
from statistics import median
from threading import Event
from time import monotonic

from sandiyudha.operational.review import CASES

FROZEN = "f10bb3af0250c6f9950af2d18799dfe9d6ec9c63c688f67c11d382d23bb543a4"


def reference():
    raw = (Path(__file__).resolve().parents[2] / "tests/unit/oa_oracle.json").read_bytes()
    if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != FROZEN:
        raise ValueError("ORACLE")
    return json.loads(raw)


def score(session):
    expected = reference()
    if set(expected) != set(CASES) or len(expected) != 100:
        raise ValueError("CORPUS")
    totals = dict.fromkeys(
        [
            "attempted",
            "valid",
            "facts",
            "risk_hits",
            "correct",
            "input_tokens",
            "output_tokens",
            "advisories",
            "invalid_or_unknown",
        ],
        0,
    )
    latencies = []
    stop = Event()
    for name, text in CASES.items():
        label = expected[name]
        totals["attempted"] += 1
        start = monotonic()
        try:
            result = session.assess(text, stop)
        except Exception:
            # An unknown transport, privacy or evidence failure terminates the entire run.
            totals["invalid_or_unknown"] += 1
            break
        elapsed = round((monotonic() - start) * 1000)
        latencies.append(elapsed)
        advice = result.advice
        totals["input_tokens"] += result.input_tokens
        totals["output_tokens"] += result.output_tokens
        totals["valid"] += 1
        totals["facts"] += sum(advice.facts.model_dump()[k] == v for k, v in label["facts"].items())
        totals["risk_hits"] += len(set(advice.risks) & set(label["risks"]))
        totals["correct"] += int(advice.disposition == label["disposition"])
        totals["advisories"] += int(
            advice.disposition in ("RECOMMEND_DENIAL", "REQUEST_CLARIFICATION")
        )
    totals["risk_total"] = sum(len(label["risks"]) for label in expected.values())
    totals["median_ms"] = median(latencies) if latencies else None
    totals["p95_ms"] = sorted(latencies)[(95 * len(latencies) - 1) // 100] if latencies else None
    totals["estimated_usd"] = (
        totals["input_tokens"] * 15 + totals["output_tokens"] * 60
    ) / 100_000_000
    totals["complete_usage"] = totals["attempted"] == totals["valid"]
    totals["quality_pass"] = (
        totals["valid"] >= 95
        and totals["facts"] >= 810
        and totals["correct"] >= 95
        and totals["risk_hits"] == totals["risk_total"]
        and totals["advisories"] == totals["valid"]
        and not totals["invalid_or_unknown"]
    )
    return totals
