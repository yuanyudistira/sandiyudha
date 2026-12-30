# Appendix A · Separate format proposal V6, pending independent approval

**No version change performed. AR-03 remains open for binary demonstration.**

## What the actual F2-C source establishes

At [32a48ee](https://github.com/yuanyudistira/sandiyudha/tree/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9/src/sandiyudha), governance/approvals.py lines 167–175 and 213–216 call the decision path before execution. knowledge/approvals.py lines 58–61 rebuild a Proposal from stored columns and compare its canonical representation with the stored one. contracts/approval.py lines 60–66 fix lab.grant, implementation 1, mock and schema 1. A v2 representation must differ, even with the same recipient and minutes. The old reader raises INVALID_BINDING before MissionService execution. A broker flag stored only in an ignored audit event would leave the v1 representation executable. Reject that design.

This record-level check does not disable the older writer or prevent new legacy proposals. For a store-wide barrier, knowledge/durable.py lines 276–300 accept user versions 0 through 5 only. A store reporting 6 takes STORAGE_VERSION. Lines 222–233 set WAL before calling the version check, then verify, recover and mark ready only after successful migration checks. Thus an old process may open SQLite or touch sidecars. The guarantee sought is zero admission, recovery mutation or effect, not zero filesystem contact. A v5 header over v6 objects should independently fail the exact schema or migration history check. Do not rely solely on that secondary failure.

## Proposed version decision

Reserve v6 only if separately approved. Use a distinct mandatory broker-format record bound to the verified audit history, an immutable versioned proposal extension referencing its origin, and typed run-event evidence sufficient to verify the three projections in 06. Enforce unique consumption and a single terminal receipt per attempt. Require exact schema, migration history, foreign-key consistency and canonical event verification. No secret-bearing columns. No changes to existing proposal bytes, decision bindings, event hashes or terminal states.

Proposed conversion order for a later authorized maintenance window:

1. Quiesce and retire all legacy writers and runnable snapshots. Detect unsafe Windows storage first. Acquire exclusive ownership, verify v5 integrity and resolve unfinished attempts through approved legacy recovery. Refuse unresolved active claims. Inventory legacy schedules and pending decisions. Record externally reviewed recovery instructions before conversion.
2. In one SQLite transaction retain the original history as an immutable prefix, append the format boundary and migration evidence, invalidate outstanding v1 authority through explicit new retirement events, disable legacy grant schedules by audited revision and cancel unadmitted legacy grant occurrences. Preserve unrelated schedules and existing terminal evidence. Never map v1 to v2. Bind the new version and metadata to the boundary. Set the v6 marker transactionally and verify before commit.
3. On interruption, accept only the verified old or verified new complete format. Keep broker disabled on any mismatch. Require a new explicit authorization after conversion. No down-migration, destructive reset or restoration of an old live store. Preserve backups offline with the same access protections. An arbitrary old executable and a separate old snapshot cannot be fenced without deployment controls or external trust.

## Required demonstration after authorization

Build and retain a hash-identified F2-C executable from the immutable merge in an isolated environment without newer imports. Record platform, package path, interpreter, build manifest and executable hash. Use disposable synthetic fixtures created by independently verified readers. No edits to real state.

| Fixture | Actual legacy process test | Evidence to retain |
|---|---|---|
| Valid v5 control | Run the original governed synthetic workflow on an isolated copy. | Positive effect witness proves the fixture and observation method work. |
| Well-chained v5 with deliberately incompatible v2 canonical record | Invoke explicit execute on that proposal. Distinguish canonical mismatch from general chain corruption. | Non-success, denial trace at binding, zero new admission, adapter entries and effects. |
| Valid proposed v6 with pending, approved, consumed and unfinished synthetic examples | Separately launch old CLI inspection, proposal, approval, execution and scheduler tick against isolated copies. | STORAGE_VERSION, nonzero exits, unchanged logical tables, audit head and unfinished states, zero provider, adapter, model, delivery and effect counts. Record incidental WAL activity separately. |
| v6 objects with v5 header, partial conversion, wrong history | Test both reader generations and power-loss copies. | Safe rejection or verified all-old rollback. No partial authority. |
| New reader with valid converted store | Verify historical bytes and current dispositions. Attempt legacy replay and then an explicitly approved fresh v2 action. | Exact prefix, zero legacy effects and one independently observed fresh effect. |

Use independent process observation and durable before/after comparisons. Do not stub the old authorization path. If the original executable exposes insufficient observability, record the gap and block acceptance. Source reasoning is not an executed binary test. No executable was launched or fixture generated for this draft.
