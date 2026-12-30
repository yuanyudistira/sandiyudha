"""Forward compatibility check. The historical evaluator still requires the accepted tree."""

import subprocess
import tempfile
from pathlib import Path

from evaluate_f3a import benchmark, reference, require

BASE = "762881a7429bd524868f7686bb845c73b39457a9"


def git(*args):
    return subprocess.check_output(["git", *args], timeout=15).decode().strip()  # noqa: S603, S607


def main():
    require(not git("status", "--porcelain"))
    require(
        not git(
            "diff",
            "--name-only",
            BASE,
            "HEAD",
            "--",
            "scripts/evaluate_f3a.py",
            "scripts/f3a_terminal.py",
            "tests/observe_review.py",
            "tests/security/test_review_boundaries.py",
            "tests/unit/review_oracle.json",
            "docs/specifications/F3_A",
            "src/sandiyudha/agents/review",
            "uv.lock",
            "pyproject.toml",
            "DEPENDENCY_MANIFEST.md",
            "src/sandiyudha/knowledge",
        )
    )
    oracle, critical = reference()
    with tempfile.TemporaryDirectory() as home:
        summary, _, _ = benchmark(tuple(oracle), oracle, critical, Path(home), 5)
        require(not any(Path(home).iterdir()))
    print(
        "Forward F3-A regression", git("rev-parse", "HEAD"), git("rev-parse", "HEAD:src"), summary
    )
    require(
        summary["passed"] == 36
        and summary["critical_hits"] == 39
        and summary["recommendation_pct"]
        == summary["consistency_pct"]
        == summary["proxy_pct"]
        == 100
        and not any(summary[k] for k in ("failed", "failures", "timeouts", "warmup_failures"))
    )


if __name__ == "__main__":
    main()
