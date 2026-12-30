# ADR 0013 · Separate proposal and single-use execution

**Proposed for formal acceptance.** [Independent review](../architecture/F2_C_ACCEPTANCE.md) accepted the design in principle for restricted synthetic execution. Formal acceptance and Product Owner merge authorization remain pending. The [verification report](../reviews/F2_C_VERIFICATION.md) records the reviewed revision and evidence limits.

Waiting inside an admitted run would preserve expired execution authority and block the scheduler. Finish the proposing mission and project waiting from append-only SQLite v5 events. Require a separate local operator decision bound to canonical schema 1 and a separate explicit MissionService admission. Commit consumption with admission. Check the linked claim again in the Integration Gateway. Keep conservative outcome evidence separate from decision state.

This preserves one host, one database and the existing policy and recovery boundaries. An interrupted claim may need human investigation even when no effect occurred. There is no automatic retry. See the [contract](../specifications/F2_C_DEVELOPER_SPEC.md).
