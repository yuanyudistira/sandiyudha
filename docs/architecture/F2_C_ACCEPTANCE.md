# F2-C architecture review record

**Architecture accepted for restricted synthetic execution.** Independent review of [5813aaf3cb4b26b4a3256e22fd76fc190a3dc059](https://github.com/yuanyudistira/sandiyudha/commit/5813aaf3cb4b26b4a3256e22fd76fc190a3dc059) identified no critical or high-severity blocking architectural defect within this boundary. The final review also accepted [documentation revision fd6dd2621a4b79eadf79d65b8bc21accd2c5c342](https://github.com/yuanyudistira/sandiyudha/commit/fd6dd2621a4b79eadf79d65b8bc21accd2c5c342) with no new blocking findings. Product Owner merge authorization remains pending.

## Scope of the decision

The local operator reviews a closed synthetic grant, approves its exact binding and explicitly requests execution. Approval alone produces no effect. The proposing run ends before the wait. MissionService establishes fresh authority and limits, rechecks live policy and atomically consumes one approval with admission. The gateway rechecks the linked action before invoking the local fixture. Consumption survives failure. The host requires durable outcome evidence before reporting success.

The decision covers SQLite v5 and the local synthetic fixture only. It grants no production access, connector activation, organizational data processing, external inference or F2-D authority. Existing privacy, restoration, destination and cleanup controls remain mandatory.

## Inherited guarantees

All [F2-A](F2_A_ACCEPTANCE.md) and [F2-B](F2_B_ACCEPTANCE.md) requirements remain in force.

- Retain exclusive ownership through actual quiescence and cleanup. Shutdown blocks admission. Cooperative cancellation alone cannot establish termination. Verify chained metadata and timestamp projections before recovery. Never restore old run authority or reopen terminal attempts.
- Preserve stable occurrence identity, idempotency, bounded missed schedules, atomic occurrence linkage and trusted admission-time eligibility. The foreground scheduler may propose only. Disablement or revision change invalidates outstanding schedule authority. Explicit execution uses a fresh linked run.
- Preserve conservative delivery and action outcomes. Investigate interrupted or ambiguous attempts. Never automatically replay uncertain effects or admitted work.

## Limits carried forward

- The trusted local OS account supplies operator authority without independent human authentication. The approval digest binds fields and proves no human identity. Enterprise segregation of duties and authenticated time remain deferred.
- Python interfaces restrict accidental access without providing process isolation. Adapter version binding provides no cryptographic attestation of implementation bytes.
- Time-of-check to time-of-use (TOCTOU) races remain after the final checkpoint. Durable consumption and an external effect cannot commit atomically. External exactly-once execution is not guaranteed.
- The audit chain lacks external anchoring. A privileged local rewrite remains possible. Review historical ledger growth and verification performance before scaling. The open-proposal limit leaves historical volume unbounded.
- Credential and key custody and automated Windows ACL verification and enforcement remain deferred. Existing private storage prerequisites still apply.
- Independent verification of the CI SDK artifact bytes remains incomplete following HTTP 403. See the [verification report](../reviews/F2_C_VERIFICATION.md).

[ADR 0013](../adr/0013-action-bound-approval.md) is accepted within this scope. The [milestone](../milestones/F2_C.md) records the behavioral evidence.
