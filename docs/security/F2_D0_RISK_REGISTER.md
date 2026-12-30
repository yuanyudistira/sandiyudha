# F2-D0 risk register

**Track A is paused.** Independent review accepted Phase 2.2 as a resumable engineering preparation checkpoint only. Native qualification and application enforcement remain on HOLD. Merge is unauthorized. F2-D1 is NO-GO.

| Reference | Immutable record |
|---|---|
| Accepted F2-C baseline on main | [32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9) |
| Reviewed F2-D architecture | [117adbc53ccc2f20fcce51910504e5c7c27602b2](https://github.com/yuanyudistira/sandiyudha/commit/117adbc53ccc2f20fcce51910504e5c7c27602b2) |
| Paused branch | `feat/f2d0-windows-storage-security` |
| Phase 2.2 checkpoint | [c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6) |

## Findings carried forward by independent review

All three findings remain open. The links inspect the frozen checkpoint. The roadmap branch contains no remediation.

| ID | Evidence and consequence | Evidence required for disposition |
|---|---|---|
| P22-01 | [Notification allowlist](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/tests/f2d0_lab/phase22/adapters.py#L11-L19) excludes `owner.lock`. [Custody](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/tests/f2d0_lab/phase22/vm_cases.py#L162-L170) asks this adapter to observe its creation. The boundary check blocks the case before the create call. | Demonstrate the intended lock case under observation and rejection of unexpected names, with no expansion outside the approved namespace. |
| P22-02 | [Custody](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/tests/f2d0_lab/phase22/vm_cases.py#L162-L173) would close and unlink `owner.lock` before yielding to SQLite. Even if P22-01 were resolved, this control would leave exclusive runtime ownership unproven. | Independently establish exclusion through admission, active work, contention, crash, recovery, shutdown and actual quiescence. Account for every ownership transition and attempted competing owner. |
| P22-03 | [Report](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.2/README.md#L30-L36) says 18 fault injections. The [source](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/tests/f2d0_lab/phase22/supervisor.py#L28-L48) lists 19 and the [transcript](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.2/simulation.txt) contains 19 inconclusive fault outcomes. The clean control and 19 comparison steps are separate counts. | Reconcile named faults, expected reasons and actual outcomes per interpreter with reproducible provenance. Keep the historical discrepancy visible. Simulations cannot qualify a native system. |

## Outstanding security evidence

| Gate | Risk if left open | Required evidence |
|---|---|---|
| LR-01 | A destructive trial could escape its fixture. | Isolated disposable Windows 11 Enterprise 25H2 x64 VM, synthetic-only namespace, verified ancestor custody, bounded cleanup and independent snapshot rollback proof. |
| LR-02 | Wrong account, redirected or synchronized storage invalidates isolation. | Distinct standard owner and adversary, separate setup administrator, trusted native guest broker, verified tokens and process lifetimes, genuine unsynchronized LocalAppData on local fixed NTFS and full parent integrity. |
| LR-03 | A missed interval can conceal exposure. | Approved live privileged observation collector independent of workers. Complete coverage from before namespace creation through worker exit, restart and drain. Correlate subject, process generation, operation and object identity. Reject loss, gaps and ambiguous joins. |
| LR-04 | Sharing failures may look like ACL protection. | Matched positive and negative controls with real second-account opens, token-aware access checks and separate proof of replacement, mutation and ownership restrictions under contention. |
| LR-05 | Results may be unverifiable or leak information. | Pinned inputs, build and servicing manifest, script hashes, sanitized raw records, externally retained digests, reproducible results and independent review. |
| Atomic creation | A later private descriptor can hide an earlier unsafe interval. | Prove protection from creation for database, lock, rollback journal, WAL and SHM, including sidecar recreation, checkpoint, crash and restart. Polling and post-create checks alone are insufficient. |
| POSIX parity | Windows work could weaken existing protections. | Separate-UID owner and adversary trials in a disposable POSIX environment plus existing security regressions. |

Earlier [readiness results](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2/Readiness.md) and [Phase 2.1 evidence](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.1/Readiness.md) retain their original scope. No VM gate closes by inheritance. The security reviewer assesses evidence and the Product Owner controls resumption and release decisions.

[Resume checklist](F2_D0_RESUME_CHECKLIST.md) · [Development roadmap](../DEVELOPMENT_ROADMAP.md)
