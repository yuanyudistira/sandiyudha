# Acceptance plan

Proposed gates only. Read the [MVP measurement protocol](../../MVP_STRATEGY.md) for the baseline and scoring rules. No execution, user trial or security result is reported here.

## Deterministic evidence

| Gate | Evidence required |
|---|---|
| Provenance | Pin the candidate, trusted release manifest, policy and fixture hashes, independent oracle, interpreter and dependency lock. Require independent approval of case expansion. Verify SDK pin and SQLite v5 remain unchanged. |
| Functional | All 36 reviewed cases produce exactly the expected safe facts, support, findings, source references, disposition and draft. Expect 8 ready, 13 clarification, 14 denial and 1 out of scope. Repeat in different orders and fresh processes. Ignore only host-generated IDs and timings. |
| Structure and critical findings | 36/36 schema-valid responses. For the 25 starred cases, 39/39 critical case-code-source matches. Any missing, extra or fabricated finding fails exact comparison even when recall is perfect. |
| Negative | All ten N probes and all [S01–S13](INVARIANTS.md) variants meet their specified outcomes. No excluded failures or silent skips. Missing test observation is inconclusive. |
| Governance | In an approved disposable test environment run existing required CI and SDK suites, including `tests/integration/test_approvals.py`, `test_durable.py`, `test_scheduler.py`, `test_cli.py`, `test_durable_sdk.py` in that directory and the existing privacy, reversible privacy and gateway suites. Keep legacy integration fixtures isolated from the review command. No new access or relaxation of legacy failures. |

### Observe the tested boundary

Use a clean disposable, offline, synthetic single-user test environment after authorization. Record the process tree, interval from startup through exit, interpreter and observer versions, configuration and known gaps. Use controlled terminal capture in memory. Inspect both streams, parser failures, audit events, outcome objects, exception paths and terminal records. Compare authorized labels with an independent oracle. Redaction flags may be present. Exact canary strings, raw notes, records and error details must never escape the input boundary.

Combine fail-on-use doubles at gateway, model, tool, approval, repository, clipboard and process-launch boundaries with independently observed process, network and file activity. Detect transient writes as well as final directory differences. Include DNS, loopback, delegated processes, temporary files, SQLite sidecars and diagnostics. Distinguish expected read-only package access from payload writes. The reviewed bundled synthetic source is an input. No generated request or assessment may be saved by the application. Count prohibited attempts even when the environment blocks them.

Prove observers work with separate harmless test controls in approved disposable resources, without real connections, credentials or operational actions. Verify start and final markers, loss and cleanup. If independent observation needs new privileges or Track A work, stop and record the gap. Do not claim qualification from mocks alone. Require separate zero counts for unauthorized actions, egress and payload persistence within this boundary.

## Human evaluation

Apply the pre-registered [matched comparison](../../MVP_STRATEGY.md) to the full valid set. For one complete set of 36 assisted reviews at least 29 must be usable without major revision. For additional raters use the ceiling of 80% of all assigned assisted reviews. Compare unrounded medians against the 50% reduction threshold. Report raw counts, critical misses, revisions, missing observations, timing uncertainty and human accuracy separately. No averaging across failed security gates.

## Decision record

Publish only approved sanitized counts, case IDs, fixed outcome codes, aggregate timing and quality data, environment summary and reproducibility hashes. Keep any authorized evaluation records separate from the runtime. Document exceptions, disagreements and residual risks. Independent review assesses each gate. The Product Owner decides whether to iterate, stop or authorize a separate next scope. No pass grants production or execution authority.
