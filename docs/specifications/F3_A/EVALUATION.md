# F3-A automated product evaluation

[Evaluation script](../../../scripts/evaluate_f3a.py) · [Transport](../../../scripts/f3a_terminal.py) · [Tests](../../../tests/unit/test_evaluate_f3a.py) · [Accepted amendment](EVALUATION_AMENDMENT.md)

## Recorded full run

The [Linux benchmark](https://github.com/yuanyudistira/sandiyudha/actions/runs/52772430509) evaluated the technically accepted application 8ac8cadddcf1bd5413331dfbb3a66f1c6e689395 using [harness revision e1b70a1](https://github.com/yuanyudistira/sandiyudha/commit/e1b70a1ccfa591534900919df0e224430ff34400). The evidence publication copies its four generated files unchanged. The [candidate rerun](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773556860) confirmed the functional results with separate timing samples.

- [Generated report](benchmark/report.md) and [environment and aggregate results](benchmark/summary.json)
- [Per-case gates and timing](benchmark/results.csv) and [raw numeric measurements](benchmark/performance.csv)
- [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52772430366), [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773031094) and [independent F3-A observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52772430761) for that measurement revision

All 36 assessments passed every measured repetition. All 39 critical findings matched. Recommendation accuracy, Automated Recommendation Utility Proxy and consistency each reached 100% on these fixed examples. All 180 measured CLI launches succeeded without timeouts. The median was 379.0592 ms, P95 392.4108 ms and maximum 400.5625 ms on the recorded Ubuntu runner. The cold-start estimate uses five separate fresh processes, so the nearest-rank P95 equals the maximum. The four exported files were checked against the measurement SHA, per-case counts and independently recalculated aggregate timing statistics.

This run measures agreement on reviewed examples. It cannot estimate usefulness on unseen inputs or human time savings.

## Operator procedure

Use the trusted checkout with the existing locked development environment and a standard interactive terminal. Run from the repository root. No request argument, pasted content, connector, administrator rights or model configuration is needed.

```text
uv run --no-sync python scripts/evaluate_f3a.py
uv run --no-sync python scripts/evaluate_f3a.py --quick
uv run --no-sync python scripts/evaluate_f3a.py --full --repetitions 5 --output-dir output/my-first-run
```

Full is the default. Quick uses C01, C03, C05, C31, C32 and C35 for a smoke test. Select 5 through 20 measured repetitions. Choose a fresh dedicated directory outside application state. The default is a unique directory under `output/`. Existing directories are refused.

Read `report.md` first. `summary.json` records totals, configuration, versions and timing statistics. `results.csv` records case-level checks and per-case latencies. `performance.csv` contains one row per measured launch, with startup samples distinguished from CLI samples. No raw frame, note, request, diagnostic text or individual draft is written by the harness.

**Exit behavior.** Zero denotes a successful smoke run or passed full harness gates. A smoke run never qualifies the dataset. Nonzero indicates a failed or inconclusive full run, execution problem or invalid invocation. Local Windows can exercise a real console. It does not satisfy independent Linux observation. Expect a full local run to return INCONCLUSIVE if the hosted observer is unavailable, even when the functional results pass. For the complete security gate use the [isolated workflow](../../../.github/workflows/f3a-evaluation.yml). CI, SDK Integration and F3-A observation must also pass for the exact published revision. They are verified separately to keep GitHub credentials and network calls outside the harness.

## What is measured

The harness pins the technically accepted application source tree, policy, request cards, dataset design and independent oracle. It checks installed Python and JSON resources against the checkout. Each timed command launches the installed `python -I -B -m sandiyudha review run` in a new process with the fixed case ID, a disposable home and minimal environment. The POSIX child writes to a real raw PTY. Windows uses an inactive private console buffer and normalizes screen cell padding and line endings. No application stream or isatty override is used.

Cold process startup measures parent launch through completion of the CLI module import in a separate interpreter using the shared monotonic high-resolution clock. This is a new process with normal OS caching, without flushing the disk cache. Application end-to-end latency runs from process launch through exit, including interpreter startup, admission, assessment, rendering and write. Terminal allocation, post-exit capture, comparison, environment setup, security regressions and uv overhead are outside that interval. Do not add startup to application latency. Report median, nearest-rank P95 and maximum. Successful process durations feed the latency distribution. Record failed and timed-out attempts separately, including elapsed time. The 30-second transport watchdog is a containment limit. No latency acceptance threshold has been set.

Three warm-ups per case and three separate startup warm-ups are excluded from timing and rate denominators. A failed warm-up still blocks a pass. For each case all measured responses must be complete and consistent. One failed repetition fails the case. Consistency is the share of cases with identical normalized frames across all measured runs. The CLI emits no volatile runtime fields.

## Automated Recommendation Utility Proxy

Compare the displayed facts, policy and every required and supported role and evidence slot against the independent oracle. Check the precise gap and risk labels, evidence sources, disposition, fixed draft, warning and end marker. Unexpected text, extra lines and omitted fields fail closed. This conservative allowlist rejects even benign unapproved wording. It detects deviations without reconstructing the agent's decision logic. Only the fixed approved responses count as free of unauthorized authority or payload text. Runtime actions and egress require separate observation.

A proxy-usable case must pass all those checks in every measured repetition. Divide by all assigned cases. The proxy target is at least 80%. Every functional gate remains mandatory independently. Critical recall counts each of the 39 required case-code-source findings once, only when present in its proper section across every measured repetition for that case. Use the pre-existing 25 starred cases. Missing runs cannot improve the score.

## Observation and limits

The harness runs the existing focused synthetic test set, including fail-on-use probes. An additional untimed process per case installs a Python audit hook after trusted imports and before CLI admission. It permits reads of the three pinned catalog resources, rejects other observed file opens, sockets, SQLite and process actions, and requires the expected reads to occur. No credentials are provided. This cannot cover native libraries bypassing Python audit hooks or activity before hook installation.

The hosted job separately runs the unchanged [independent observer](../../../tests/observe_review.py) with its positive controls, failure traces and no-HOME diagnostic. Its temporary traces use the runner's memory-backed temporary area. The timed repetitions themselves are uninstrumented. Evidence is scoped to the separately observed workload, calls and environment. No privileged Windows observation, universal non-disclosure claim, user judgment or measured labor saving is implied. See [inherited limitations](OBSERVATION.md).
