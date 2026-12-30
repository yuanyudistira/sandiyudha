# Restricted implementation evidence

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
