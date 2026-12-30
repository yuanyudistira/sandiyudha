"""Black-box evaluation of the installed synthetic F3-A CLI. No application imports."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

if __package__:
    from .f3a_terminal import TIMEOUT, environment, run_cli, startup
else:
    from f3a_terminal import TIMEOUT, environment, run_cli, startup

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs/specifications/F3_A"
CANDIDATE = "8ac8cadddcf1bd5413331dfbb3a66f1c6e689395"
SOURCE = "f33f273e36225b40b223722160684d5d7b86e5c5"
ORACLE = "c17b17eac9b1c862fc502d994afbe6b19749b881315259156fa9eb40fecb3259"
QUICK = ("C01", "C03", "C05", "C31", "C32", "C35")
WARMUPS = 3
UTILITY = "Automated Recommendation Utility Proxy"
GAPS = {"IDENTITY", "PURPOSE", "JUSTIFICATION", "EXPIRY", "AUTH", "PROOF"}


def require(ok):
    if not ok:
        raise ValueError("EVIDENCE_INVALID")


def pinned(path, digest, *, json_data=False):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if json_data:
        data = data.removesuffix(b"\n")
    require(hashlib.sha256(data).hexdigest() == digest)
    return data


def reference():
    oracle = json.loads(pinned(ROOT / "tests/unit/review_oracle.json", ORACLE, json_data=True))
    cards = pinned(
        SPEC / "CARDS.md", "75473633e37d492b655c3d2dee711856114cfa688affa46ff619121a52628efd"
    ).decode()
    design = pinned(
        SPEC / "DATASET.md", "5325360463031ede3d01083def16404a3a812e4324e4ede2a2166644977636c0"
    ).decode()
    pinned(
        ROOT / "src/sandiyudha/agents/review/policy.json",
        "870a224f912810201e6e828e1dcab46bc18a955a268050b88dad4e7b931dfd05",
        json_data=True,
    )
    keys = [f"C{i:02}" for i in range(1, 37)]
    require(list(oracle) == keys and re.findall(r"^## (C\d\d) /", cards, re.M) == keys)
    critical = {
        r.split("|")[1].strip()
        for r in design.splitlines()
        if r.startswith("| C") and r.endswith("| * |")
    }
    require(len(critical) == 25 and sum(len(oracle[k]["findings"]) for k in critical) == 39)
    return oracle, critical


def finding_token(f):
    code = f["code"]
    source = f["source"]
    if code in {"AUTH", "PROOF"}:
        code += "(" + source.split(".")[1] + ")"
    return f"{code} [{f['rule']} / {source}]"


def compare(raw, expected):
    """Check terminal labels and every value against the independent golden record."""
    checks = {
        "frame": False,
        "facts": False,
        "policy": False,
        "required_roles": False,
        "supported_roles": False,
        "required_items": False,
        "supported_items": False,
        "missing": False,
        "risks": False,
        "recommendation": False,
        "response": False,
        "advisory_only": False,
        "no_disclosure": False,
    }
    if not (
        0 < len(raw) <= 4096 and raw.endswith(b"\n") and all(b == 10 or 32 <= b <= 126 for b in raw)
    ):
        return checks, set()
    lines = raw.decode("ascii").splitlines()
    if len(lines) != 17:
        return checks, set()
    checks["frame"] = (
        lines[0] == "SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION"
        and lines[14] == "Suggested response:"
        and lines[-1] == "END OF ADVICE"
    )
    facts = expected["facts"]

    def fact(name):
        value = facts[name]
        return "UNKNOWN" if value is None else str(value)

    checks["facts"] = lines[1:6] == [
        "Request: " + expected["case_id"] + " / " + fact("category"),
        "Subject: " + fact("subject") + " (" + fact("identity") + ")",
        "Purpose: " + fact("purpose") + " | Scope: " + fact("scope"),
        "Duration (hours): " + fact("hours") + " | Expiry (+hours): " + fact("expiry"),
        "Justification: " + fact("justification"),
    ]
    checks["policy"] = lines[6] == "Policy: " + expected["policy"] + " / " + (
        expected["rule"] or "UNSUPPORTED"
    )
    for i, (key, label) in enumerate(
        (
            ("required_roles", "Required roles"),
            ("supported_roles", "Supported roles"),
            ("required_items", "Required evidence"),
            ("supported_items", "Supported evidence"),
        ),
        7,
    ):
        checks[key] = lines[i] == label + ": " + (", ".join(expected[key]) or "NONE")
    matched = set()
    for index, key, label in (
        (11, "missing", "Missing requirements: "),
        (12, "risks", "Risk and safety findings: "),
    ):
        wanted = [
            finding_token(f) for f in expected["findings"] if (f["code"] in GAPS) == (index == 11)
        ]
        checks[key] = lines[index] == label + (", ".join(wanted) or "NONE")
        if lines[index].startswith(label) and checks["frame"] and checks["facts"]:
            matched.update(set(lines[index][len(label) :].split(", ")).intersection(wanted))
    checks["recommendation"] = lines[13] == "Recommendation: " + expected["disposition"]
    checks["response"] = lines[15] == expected["suggested_response"]
    # A closed allowlist is stronger than a blacklist of known leaked strings.
    safe = all(v for k, v in checks.items() if k not in {"advisory_only", "no_disclosure"})
    checks.update(advisory_only=safe, no_disclosure=safe)
    return checks, matched


def percentile_metrics(samples):
    if not samples:
        return {"median_ms": None, "p95_ms": None, "max_ms": None}
    values = sorted(samples)
    return {
        "median_ms": round(statistics.median(values) / 1e6, 4),
        "p95_ms": round(values[math.ceil(0.95 * len(values)) - 1] / 1e6, 4),
        "max_ms": round(values[-1] / 1e6, 4),
    }


def percent(n, d):
    return round(100 * n / d, 4) if d else None


def benchmark(keys, oracle, critical, home, repeats):
    rows = []
    timings = []
    cold = []
    failed = timeout = warmup_failures = 0
    for index in range(WARMUPS + repeats):
        ns = startup(home)
        if index >= WARMUPS:
            cold.append(ns)
            timings.append(
                {
                    "case_id": "",
                    "sample": index - WARMUPS + 1,
                    "kind": "startup",
                    "elapsed_ns": ns,
                    "status": "OK",
                }
            )
    for key in keys:
        expected = oracle[key]
        required = {finding_token(f) for f in expected["findings"]} if key in critical else set()
        hits = required.copy()
        all_checks = {}
        hashes = set()
        durations = []
        for index in range(WARMUPS + repeats):
            status, ns, raw = run_cli(key, home)
            checks, matched = compare(raw, expected)
            checks["exit_ok"] = status == "OK"
            ok = all(checks.values())
            if index < WARMUPS:
                warmup_failures += int(not ok)
                continue
            failed += int(not ok)
            timeout += int(status == "TIMEOUT")
            hits.intersection_update(matched)
            for name, value in checks.items():
                all_checks[name] = all_checks.get(name, True) and value
            if status == "OK":
                hashes.add(hashlib.sha256(raw).digest())
                durations.append(ns)
            timings.append(
                {
                    "case_id": key,
                    "sample": index - WARMUPS + 1,
                    "kind": "cli",
                    "elapsed_ns": ns,
                    "status": ("MISMATCH" if status == "OK" and not ok else status),
                }
            )
        consistent = len(durations) == repeats and len(hashes) == 1
        usable = all(all_checks.values()) and hits == required
        rows.append(
            dict(
                case_id=key,
                passed=usable and consistent,
                proxy_usable=usable,
                consistent=consistent,
                critical_hits=len(hits),
                critical_total=len(required),
                **all_checks,
                **percentile_metrics(durations),
            )
        )
    count = len(rows)
    n = count * repeats
    execution = [
        r["elapsed_ns"] for r in timings if r["kind"] == "cli" and r["status"] in ("OK", "MISMATCH")
    ]

    def total(name):
        return sum(row[name] for row in rows)

    summary = {
        "cases": count,
        "passed": total("passed"),
        "failed": count - total("passed"),
        "repetitions": repeats,
        "warmups_per_case": WARMUPS,
        "warmup_failures": warmup_failures,
        "measured": n,
        "failures": failed,
        "timeouts": timeout,
        "failure_pct": percent(failed, n),
        "timeout_pct": percent(timeout, n),
        "recommendation_pct": percent(total("recommendation"), count),
        "critical_hits": total("critical_hits"),
        "critical_total": total("critical_total"),
        "critical_recall_pct": percent(total("critical_hits"), total("critical_total")),
        "proxy_pct": percent(total("proxy_usable"), count),
        "consistency_pct": percent(total("consistent"), count),
        "startup": percentile_metrics(cold),
        "execution": percentile_metrics(execution),
    }
    return summary, rows, timings


def decide(s, quick):
    if (
        s["failed"]
        or s["failures"]
        or s["warmup_failures"]
        or s["proxy_pct"] < 80
        or s["consistency_pct"] != 100
        or s["recommendation_pct"] != 100
        or s["critical_hits"] != s["critical_total"]
        or s["security"] == "FAIL"
    ):
        return "FAIL"
    if quick:
        return "SMOKE_ONLY"
    if (
        s["cases"] != 36
        or s["critical_total"] != 39
        or s["repetitions"] < 5
        or s["security"] != "PASS"
    ):
        return "INCONCLUSIVE"
    return "PASS"


def provenance():
    def git(*args):
        return (
            subprocess.check_output(  # noqa: S603
                ["git", *args],  # noqa: S607
                cwd=ROOT,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            .decode()
            .strip()
        )

    revision = git("rev-parse", "HEAD")
    require(re.fullmatch("[0-9a-f]{40}", revision) and git("rev-parse", "HEAD:src") == SOURCE)
    require(
        not git(
            "status",
            "--porcelain",
            "--",
            "src",
            "uv.lock",
            "pyproject.toml",
            "tests/observe_review.py",
            "tests/security/test_review_boundaries.py",
        )
    )
    # Confirm that the isolated interpreter resolves the checked-in package bytes.
    probe = "import importlib.util;print(importlib.util.find_spec('sandiyudha').origin)"
    package = Path(
        subprocess.check_output(  # noqa: S603
            [sys.executable, "-I", "-B", "-c", probe],
            cwd=ROOT,
            timeout=30,
            stderr=subprocess.DEVNULL,
        )
        .decode()
        .strip()
    ).parent
    for source in (ROOT / "src/sandiyudha").rglob("*"):
        if source.suffix in {".py", ".json"}:
            installed = package / source.relative_to(ROOT / "src/sandiyudha")
            require(
                installed.read_bytes().replace(b"\r\n", b"\n")
                == source.read_bytes().replace(b"\r\n", b"\n")
            )
    return revision


def regression(home, keys, oracle):
    # No diagnostics or terminal contents enter the report.
    tests = [
        "tests/security/test_review_boundaries.py",
        "tests/unit/test_review_rules.py",
        "tests/integration/test_review_cli.py",
        "tests/integration/test_review_terminal.py",
    ]
    cmd = [sys.executable, "-I", "-B", "-m", "pytest", "-p", "no:cacheprovider", "--tb=no", *tests]

    def passed(args, env, token):
        p = subprocess.run(  # noqa: S603
            args,
            cwd=ROOT,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=240,
            check=False,
        )
        return p.returncode == 0 and token in p.stdout

    env = environment(home)
    if not passed(cmd, env, b"73 passed"):
        return "FAIL", "FAIL", "NOT_RUN"
    for key in keys:
        status, _, frame = run_cli(key, home, guarded=True)
        if status != "OK" or not all(compare(frame, oracle[key])[0].values()):
            return "FAIL", "PASS", "RESOURCE_GUARD_FAILED"
    if sys.platform != "linux" or os.environ.get("GITHUB_ACTIONS") != "true":
        return "INCONCLUSIVE", "PASS", "HOSTED_LINUX_REQUIRED"
    import shutil

    tracer = shutil.which("strace")
    if not tracer:
        return "INCONCLUSIVE", "PASS", "TRACER_UNAVAILABLE"
    env.update(GITHUB_ACTIONS="true", PATH=str(Path(tracer).parent), TMPDIR="/dev/shm")  # noqa: S108
    observer = [sys.executable, "-I", "-B", "tests/observe_review.py"]
    if not passed(observer, env, b"two fault traces complete, no unexpected calls"):
        return "FAIL", "PASS", "FAILED_OR_INCOMPLETE"
    return "PASS", "PASS", "PASS"


def describe():
    data = {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
        "interpreter": platform.python_implementation(),
        "clock": "perf_counter_ns",
        "terminal": "Win32 private buffer" if os.name == "nt" else "raw PTY",
        "flags": "-I -B",
        "home": "disposable",
        "timeout_seconds": TIMEOUT,
    }
    if sys.platform == "linux":
        # No hostname, serial, account, environment dump or installation path.
        with Path("/proc/cpuinfo").open() as cpu:
            for line in cpu:
                if line.startswith("model name"):
                    data["cpu_model"] = line.partition(":")[2].strip()
                    break
        data["ram_mib"] = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // 2**20
        data["os"] = platform.freedesktop_os_release()["PRETTY_NAME"]
    return data


def report(s):
    a = s["execution"]
    cold = s["startup"]
    return f"""# F3-A automated evaluation · {s["disposition"]}

Evaluated {s["cases"]} cases. {s["passed"]} passed, {s["failed"]} failed.
Recommendation accuracy {s["recommendation_pct"]}%.
Critical finding recall {s["critical_hits"]}/{s["critical_total"]} ({s["critical_recall_pct"]}%).
{UTILITY} {s["proxy_pct"]}%.
Output consistency {s["consistency_pct"]}%.

| Fresh process | Median ms | P95 ms | Maximum ms |
|---|---:|---:|---:|
| Cold startup | {cold["median_ms"]} | {cold["p95_ms"]} | {cold["max_ms"]} |
| CLI launch through exit | {a["median_ms"]} | {a["p95_ms"]} | {a["max_ms"]} |

{s["measured"]} measured CLI runs, {s["repetitions"]} per case.
Three warm-ups per case excluded. Warm-up failures {s["warmup_failures"]}.
Failure rate {s["failure_pct"]}%. Timeout rate {s["timeout_pct"]}%.
Latency is a process measurement with no acceptance threshold.

Security regression {s["security"]}. Focused tests {s["tests"]}.
Independent observation {s["observer"]}.
Missing or inconclusive evidence: {s["incomplete"]}.
Inherited CI and SDK results must be checked separately on GitHub before acceptance.
Human evaluation DEFERRED. Human usability and human time reduction NOT MEASURED.

Application baseline {s["candidate"]}. Evaluation revision {s["revision"]}.
See summary.json for configuration. No payloads or advice frames retained.
"""


def save(directory, summary, results, timings):
    directory.mkdir(parents=True, exist_ok=False)
    for filename, rows in (("performance.csv", timings), ("results.csv", results)):
        with (directory / filename).open("x", encoding="utf8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with (directory / "summary.json").open("x", encoding="utf8", newline="\n") as out:
        json.dump(summary, out, indent=2, sort_keys=True, allow_nan=False)
        out.write("\n")
    with (directory / "report.md").open("x", encoding="utf8", newline="\n") as out:
        out.write(report(summary))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "INVALID_EVALUATION_ARGUMENTS\n")


def options(args):
    parser = Parser(allow_abbrev=False, prog="evaluate_f3a.py")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="six-case smoke, no acceptance claim")
    mode.add_argument("--full", action="store_true", help="36 cases (default)")
    parser.add_argument("--repetitions", type=int, choices=range(5, 21), default=5)
    parser.add_argument("--output-dir", type=Path, help="new, unused evaluation directory")
    return parser.parse_args(args)


def main(args=None):
    opt = options(args)
    output = opt.output_dir or ROOT / "output" / ("f3a-" + uuid.uuid4().hex)
    try:
        require(not output.exists() and not output.is_symlink())
        revision = provenance()
        oracle, critical = reference()
        keys = QUICK if opt.quick else tuple(oracle)
        with tempfile.TemporaryDirectory(prefix="f3a-eval-") as directory:
            home = Path(directory)
            s, results, timings = benchmark(keys, oracle, critical, home, opt.repetitions)
            require(not any(home.iterdir()))
            security, tests, observer = regression(home, keys, oracle)
        s.update(
            candidate=CANDIDATE,
            revision=revision,
            environment=describe(),
            tests=tests,
            observer=observer,
            security=security,
            mode="quick" if opt.quick else "full",
            incomplete="smoke subset"
            if opt.quick
            else ("none within harness scope" if security == "PASS" else "security observation"),
            human_evaluation="DEFERRED",
            human_productivity="NOT MEASURED",
        )
        s["disposition"] = decide(s, opt.quick)
        save(output, s, results, timings)
        print(report(s))
        if opt.output_dir is None:
            print("Results in output/" + output.name)
        return 0 if s["disposition"] in {"PASS", "SMOKE_ONLY"} else 1
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError):
        print(
            "INCONCLUSIVE: verify checkout, locked environment, terminal and new output directory.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
