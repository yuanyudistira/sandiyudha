# Implementation plan after separate authorization

**No code changes in this submission.** All paths below are proposals relative to repository root. Confirm the accepted implementation parent at kickoff. See [source map](ARCHITECTURE.md) for preserved behavior. Changes apply only to the closed review profile.

## Proposed production delta

| Path under src/sandiyudha | Proposed responsibility |
|---|---|
| `contracts/review.py` (new) | Strict frozen selector, business policy, fixture, evidence, finding and projection types. Closed enums and bounds. Leave approval contracts unchanged. |
| `agents/review/catalog.py` (new) | Pinned synthetic data and canonical business policy, digest verification, bounded decoder and catalog lookup. No dynamic loader. |
| `agents/review/rules.py` (new) | One pure calculation for bindings, gaps, risks, precedence and fixed response. No test labels, runtime authority or I/O. |
| `agents/review/agent.py` and package initializer (new) | Stateless ManualApprovalReviewAgent implementing AgentProtocol with explicit minimal manifest and fresh result per invocation. |
| `bootstrap.py` | Parameterless compose_review factory using existing host classes. Register only the review agent. No change to default compose, configuration, repository or gateway construction. |
| `runtime/mission_service.py` | Paired profile/ID admission, fixed limits, trusted selection snapshot, pre-invocation registry checks, post-result verification and scoped interruption handling. Reuse lifecycle, policy, run registration, safety, final transitions and cleanup. |
| `experience/review.py` (new) | Fixed display labels and bounded terminal frame. No direct rendering of arbitrary agent fields. |
| `cli.py` | Exact review list/run commands and safe early errors. Single MissionService call, check terminal outcome and audit before projection, handle write failure and release process-local state. |

Keep changes to shared files small and explicitly conditional. No changes to SDK source, checksum, package dependencies, SQLite v5, migrations, F2-D0, F2-D1, connectors, scheduler, ActionGate, policy defaults, model gateway or existing audit vocabulary. Do not add a second runtime.

## Reviewable sequence

1. **Freeze scope.** Obtain independent design review and Product Owner authorization. Finalize reference labels, example policy, limits and manifest trust. Have an independent reviewer verify the fixture expansion and hashes before implementing scoring logic.
2. **Negative tests first.** Add proposed `tests/security/test_review_boundaries.py` for S01–S13 and `tests/integration/test_review_cli.py` for invalid syntax, direct service calls, hostile options, interruption, no persistence and safe output. Record expected failures against the pinned parent. Missing commands alone do not prove controls.
3. **Contracts and rules.** Add `tests/unit/test_review_rules.py` with independent expected facts, support, sources, disposition and draft for each case. Implement types, catalog and deterministic pass. Exercise unknown fields, maximum sizes, ordering, multi-finding precedence and mutations never selectable by the CLI.
4. **Host integration.** Add `tests/integration/test_review_mission.py`. Exercise profile mismatches, real registry, host principal, audit, counters, lifecycle and forged outputs. Integrate the built-in only in compose_review. Verify no changes for other agents. Add terminal projection last.
5. **Regression and evaluation.** Execute the [acceptance protocol](ACCEPTANCE.md) in authorized isolated test resources. Publish exact revisions and sanitized metadata. Keep human timing and recommendations separate from deterministic evidence. Request independent review before any merge.

## Change control

Stop if an existing invariant must be loosened, a new dependency or schema is needed, monitoring is incomplete, or implementation would require arbitrary input, credential custody, real data or a live connection. Report the specific dependency for a separate decision. For rollback discard the unmerged candidate or disable its dedicated route in a separately reviewed revision. No data migration or persistent review records should exist.
