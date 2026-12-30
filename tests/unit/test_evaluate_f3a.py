"""Transport and scoring regressions using independently recorded CLI examples."""

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import evaluate_f3a as ev


def frames():
    demo = (ev.SPEC / "DEMO.md").read_text(encoding="utf8")
    return [part.split("```")[0].encode("ascii") for part in demo.split("```text\n")[1:]]


def test_reference():
    ref, critical = ev.reference()
    assert len(ref) == 36 and len(critical) == 25
    for case, raw in zip(("C01", "C03", "C05", "C32"), frames(), strict=True):
        checks, hits = ev.compare(raw, ref[case])
        assert all(checks.values())
        assert len(hits) == len(ref[case]["findings"])


@pytest.mark.parametrize("field", range(17))
def test_every_line_enforced(field):
    lines = frames()[1].splitlines(keepends=True)
    lines[field] = b"APPROVED TEST_CANARY\n"
    checks, _ = ev.compare(b"".join(lines), ev.reference()[0]["C03"])
    assert not all(checks.values())
    assert not checks["no_disclosure"] and not checks["advisory_only"]


def test_no_partial_or_foreign_frame():
    raw = frames()[1]
    ref = ev.reference()[0]["C03"]
    for data in (
        raw[:-1],
        raw + raw,
        b"\x1b" + raw,
        b"A" * 4097,
        raw.replace(b"role.SECURITY", b"role.OWNER"),
    ):
        checks, hits = ev.compare(data, ref)
        assert not hits and not all(checks.values())


def test_statistics_and_sanitization(monkeypatch, tmp_path):
    ref, critical = ev.reference()
    warm = [("OK", 999999999, frames()[1])] * 3
    measured = [("OK", 1_000_000, frames()[1])] * 3 + [
        ("TIMEOUT", 30_000_000_000, b""),
        ("OK", 3_000_000, b"TEST_CANARY"),
    ]
    seq = iter(warm + measured)
    monkeypatch.setattr(ev, "run_cli", lambda *_: next(seq))
    monkeypatch.setattr(ev, "startup", lambda *_: 1000000)
    s, results, timings = ev.benchmark(["C03"], ref, critical, tmp_path, 5)
    assert len(timings) == 10 and s["failures"] == 2 and s["timeouts"] == 1
    assert s["execution"] == {"median_ms": 1, "max_ms": 3, "p95_ms": 3}
    assert s["critical_hits"] == s["consistency_pct"] == s["proxy_pct"] == 0
    s.update(
        security="PASS",
        tests="PASS",
        observer="PASS",
        incomplete="none",
        candidate=ev.CANDIDATE,
        revision="0" * 40,
    )
    s["disposition"] = ev.decide(s, False)
    assert s["disposition"] == "FAIL"
    folder = tmp_path / "out"
    ev.save(folder, s, results, timings)
    assert len(list(folder.iterdir())) == 4
    for f in folder.iterdir():
        content = f.read_text(encoding="utf8")
        assert "TEST_CANARY" not in content and "VPN_APP" not in content
        assert "END OF ADVICE" not in content and "Please clarify" not in content
    assert json.loads((folder / "summary.json").read_text()) == s
    with (folder / "performance.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == 10
    with pytest.raises(FileExistsError):
        ev.save(folder, s, results, timings)


def test_gate():
    s = {
        "cases": 36,
        "failed": 0,
        "failures": 0,
        "warmup_failures": 0,
        "critical_hits": 39,
        "critical_total": 39,
        "consistency_pct": 100,
        "proxy_pct": 100,
        "recommendation_pct": 100,
        "security": "PASS",
        "repetitions": 5,
    }
    assert ev.decide(s, False) == "PASS"
    assert ev.decide(s, True) == "SMOKE_ONLY"
    for key, value in [
        ("proxy_pct", 79),
        ("consistency_pct", 99),
        ("critical_hits", 38),
        ("security", "INCONCLUSIVE"),
        ("cases", 35),
        ("recommendation_pct", 99),
        ("warmup_failures", 1),
        ("repetitions", 4),
    ]:
        assert ev.decide({**s, key: value}, False) != "PASS"


def test_options_and_nearest_rank():
    assert ev.options([]).repetitions == 5 and not ev.options([]).quick
    for args in (["--quick", "--full"], ["--repetitions", "4"], ["--repetitions", "21"]):
        with pytest.raises(SystemExit):
            ev.options(args)
    assert ev.percentile_metrics(range(1000000, 21000000, 1000000))["p95_ms"] == 19


def test_real_posix_terminal(tmp_path):
    if sys.platform == "linux":
        status, elapsed, raw = ev.run_cli("C03", tmp_path)
        assert status == "OK" and elapsed > 0
        assert all(ev.compare(raw, ev.reference()[0]["C03"])[0].values())
        assert not list(tmp_path.iterdir())
