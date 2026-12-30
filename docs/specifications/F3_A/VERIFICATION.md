# Restricted implementation evidence

## F3-A-R1 targeted remediation

Independent review conditionally accepted [3571f16f89ec1fde095a9a9da7103569b025a824](https://github.com/yuanyudistira/sandiyudha/commit/3571f16f89ec1fde095a9a9da7103569b025a824) as a functional synthetic prototype. This documentation-only successor to the implementation below passed all 15 jobs. These run IDs belong to the reviewed parent. R1 needs its own checks on the published SHA.

| Reviewed parent workflow | Result |
|---|---|
| [CI 52738699781](https://github.com/yuanyudistira/sandiyudha/actions/runs/52738699781) | 8/8 |
| [SDK Integration 52738701796](https://github.com/yuanyudistira/sandiyudha/actions/runs/52738701796) | 6/6 |
| [F3-A Observation 52738699758](https://github.com/yuanyudistira/sandiyudha/actions/runs/52738699758) | 1/1 |

### FA-R01 · Terminal consistency

The review host admits one command at a time. Completion evidence remains provisional until mission success. Recheck limits after audit verification. On a pre-commit error, discard provisional evidence before recording failure or cancellation. After mission success, reconcile an unfinished run with the committed mission, retain a single completion and release registration. Never invoke the agent again to reconcile bookkeeping. A terminal output failure can leave a successful computation with an unusable display. A complete frame and exit zero are both required.

[CLI fault injection](../../../tests/integration/test_review_terminal.py) initially reproduced five failures in nine scenarios on the parent. The Windows CPython 3.12.13 focused suite passed 73 tests after remediation, including eleven new tests. Run the reproduction command below with `tests/integration/test_review_terminal.py` appended.

| Boundary | Expected terminal evidence and delivery |
|---|---|
| Exception just after verified completion or deadline reached during verification | Failed mission and run, one failure event, no advice. |
| Keyboard interrupt before mission transition | Cancelled mission and run, one cancellation event, no advice. |
| Interrupt after mission success or before, during or after registry completion | Successful computation and completed run, one completion event, exit 130 without delivery. |
| Cleanup failure after success | Same successful computation evidence. Exit 1 without delivery. |
| Interrupt while writing | Computation remains successful. Exit 130, no second write. |
| Normal completion and nested command probe | One successful terminal event for the admitted command. Overlap denied before registration. |

The tests inspect retained mission and run objects after registry removal, event sequence, host IDs, timestamps, disclosure and writes. They cover single injected faults in the in-memory host. Process death, persistent storage and independent proof of human receipt are outside the claim.

### FA-R02 · Persistent observation

The [workflow](../../../.github/workflows/f3a-observation.yml) now runs on pushes to main and the F3-A branch, all pull requests targeting main and manual dispatch once available on the default branch. The hosted Linux job, immutable action pins, read-only repository permissions, disabled checkout credential persistence and strict [observer](../../../tests/observe_review.py) are unchanged. Only the feature push can be exercised here without integrating into main or opening a pull request.

### FA-R03 · Evidence reconciliation

The reviewed final runs above supplement the historical implementation records below. The [RM-01 through RM-06 mapping](../../DEVELOPMENT_STATUS.md#original-roadmap-findings) now follows the original independent findings. Final technical review remains separate from [operator scoring](OPERATOR.md). Human usefulness and time savings remain unmeasured. No merge, activation or F3-B authorization follows.

## Historical implementation evidence

Implementation candidate [50eb374260bd19456e43a952033fbcc41fe72381](https://github.com/yuanyudistira/sandiyudha/commit/50eb374260bd19456e43a952033fbcc41fe72381) on `feat/f3a-manual-approval-review`. The evidence publication is documentation-only above that candidate. Select the corresponding exact SHA in [GitHub Actions](https://github.com/yuanyudistira/sandiyudha/actions) for subsequent reruns. The evaluated base and decisions are in [preflight](PREFLIGHT.md).

## Reproduction

Use a fresh disposable worktree, the committed dependency lock and an approved interpreter. Run `uv sync --locked --extra dev` followed by

```text
uv run --no-sync pytest tests/unit/test_review_rules.py tests/security/test_review_boundaries.py tests/integration/test_review_cli.py
```

Before adding production logic, registry-injected tests against the reviewed parent failed five times with DID NOT RAISE MissionAdmissionError. These exercised the existing service with an explicitly permitted synthetic stub, mismatched ID/profile, extra fields, unknown selector and oversized selector. The baseline lacked the F3-A route restrictions. This was a test configuration, not evidence of an exposed production command.

The catalog and independent oracle were frozen before scoring implementation. The oracle used the reviewed table's dispositions, labels and independent delta expansion, with shared vocabulary and base templates. It imports no runtime evaluator. Shared transcription errors remain possible. SHA-256 values below cover canonical JSON excluding terminal line endings.

| Resource | SHA-256 |
|---|---|
| [Business policy](../../../src/sandiyudha/agents/review/policy.json) | `870a224f912810201e6e828e1dcab46bc18a955a268050b88dad4e7b931dfd05` |
| [Catalog](../../../src/sandiyudha/agents/review/catalog.json) | `7b57c8bd18b5907dd0989f5f100d376ca55ebc5e9e32bdc1d44c3e6877e08145` |
| [Ordered fixture digests](../../../src/sandiyudha/agents/review/fixtures.json) | `3f5cf7aca3d10f0f25371e8a3c4f5c428c78391f570935d6efb3d171fa3a462e` |
| [Test-only oracle](../../../tests/unit/review_oracle.json) | `c17b17eac9b1c862fc502d994afbe6b19749b881315259156fa9eb40fecb3259` |

## Results

- Windows CPython 3.12.13, 62 focused tests passed. Exact structured comparisons passed for all 36 cases forward and reverse, including all 39 critical matches on 25 marked cases. The oracle compares facts, source bindings, gaps, role and evidence lists, disposition and response. Cross-ID mutations at each limit and one hour over tested rules independently of case selection.
- Fresh interactive Windows processes delivered all 36 frames with exit 0. Distribution was 8 ready, 13 clarification, 14 denial and 1 out of scope. [Four demonstrations](DEMO.md) matched the application renderer after terminal normalization.
- [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737964473) passed all 8 jobs. Both regular Python suites reported 543 passed and 24 conditional skips each. The four mandatory durable jobs reported 124 or 125 passes each. No mandatory check was disabled. [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737967060) passed all six jobs including Linux and Windows on Python 3.12 and 3.13. The build reported wheel SHA-256 `fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b` for this run. The configured source and SDK pin remain unchanged.

- [Actual invariant outcomes](OUTCOMES.md) distinguish execution probes from reviewed design. [Observation](OBSERVATION.md) reports scoped syscall counts and earlier failures. No measured productivity results, approval acts or production security claims.

The implementation adds a host validation module and ephemeral ReviewAudit specialization to keep completion rollback local. It also adds an isolated observation workflow. The existing MissionService remains the sole mission execution path. No changes to SDK pin, dependencies, SQLite v5 or paused Track A.
