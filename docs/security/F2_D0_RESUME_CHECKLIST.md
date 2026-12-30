# Track A resume checklist

**Inactive.** The sole coding agent works on one track at a time. This checklist records future decisions. No box authorizes work by itself.

## Before returning to security engineering

- [ ] Product Owner explicitly pauses or concludes Track B, records its handoff and authorizes a bounded Track A scope. No parallel engineering.
- [ ] Verify `feat/f2d0-windows-storage-security` at [c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6). Stop on unexplained drift. Compare intervening changes on main against the [risk register](F2_D0_RISK_REGISTER.md) baseline before planning integration.
- [ ] Re-read the [handover](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/HANDOVER.md), [Windows specification](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/02-Windows.md), [servicing amendment](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/AMENDMENT-001-SERVICING.md), [coverage contract](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.2/Observation.md), [runbook](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.2/Runbook.md) and [manifest](https://github.com/yuanyudistira/sandiyudha/blob/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6/docs/specifications/F2_D0/phase2.2/SHA256SUMS). Preserve SQLite v5 and the pinned SDK source, version and checksum.

## Before requesting a native trial

- [ ] P22-01 — disposition the mismatch between the notification allowlist and the `owner.lock` custody request. Require positive and out-of-scope negative cases.
- [ ] P22-02 — review continuous exclusive ownership across the workload. The current procedure closes and removes the lock before SQLite starts. Define contention and recovery evidence before testing.
- [ ] P22-03 — reconcile the reported 18 cases with the 19 named faults and 19 transcript outcomes. Review clean control and comparison steps separately.
- [ ] Obtain independent review of the guest broker, privileged collector, namespace containment, observation coverage, loss detection and rollback design. Obtain separate approval for administrative setup. No privileged observation or destructive storage experiments on the operational workstation.
- [ ] Establish LR-01 and LR-02 in the isolated guest, verify both pinned Python runtimes and run the approved observation controls before any gated SQLite experiment. Stop on uncertain access, missing pre-creation evidence or an unresolved control.
- [ ] Obtain explicit Product Owner authorization for the native experiments and their exact boundaries. Infrastructure authorization alone leaves native qualification on HOLD.

## Before requesting application enforcement

- [ ] Record independently reviewed evidence for P22-01 through P22-03, including live exclusive ownership under contention through cleanup and restart.
- [ ] Close LR-03 through LR-05 with complete independent observation, matched account controls, hashes, sanitized evidence and verified rollback. Revalidate LR-01 and LR-02 for the actual runs. Record any non-applicability with reviewer rationale.
- [ ] Prove atomic SQLite sidecar protection and effective access throughout the lifecycle. Stop on exposure, incomplete coverage, required weakening of inherited guarantees or a need for a new dependency, native bridge or VFS change outside authorization.
- [ ] Provide separate-UID POSIX results and inherited regression evidence. Record the precise tested platform and independent disposition.
- [ ] Obtain independent review and separate Product Owner approval for enforcement. Keep implementation, merge and production activation as distinct decisions. F2-D1 remains NO-GO until explicitly reconsidered.

[Risk register](F2_D0_RISK_REGISTER.md) · [Development roadmap](../DEVELOPMENT_ROADMAP.md)
