# F2-C · Synthetic approval review

[Independent review](../architecture/F2_C_ACCEPTANCE.md) accepted the architecture in principle for restricted synthetic execution. Formal acceptance and Product Owner merge authorization remain pending. See the [verification report](../reviews/F2_C_VERIFICATION.md). No production permissions. See [ADR 0013](../adr/0013-action-bound-approval.md), [security assumptions](../architecture/F2_C_THREAT_MODEL.md) and [operator procedure](../specifications/F2_C_DEVELOPER_SPEC.md).

## Acceptance matrix and implementation verification

The tests below run against the local SQLite repository and real MissionService in tests/integration/test_approvals.py. Use the durable suite alongside test_durable.py and test_scheduler.py. Both CI workflows require the governed case and check for skips in their mandatory suites.

| Regression | Evidence required |
| --- | --- |
| test_governed, test_cli | Pending denies with zero calls. Approval alone produces nothing. A fresh run after restart effects exactly one grant. Reuse fails after another restart. |
| test_binding, test_direct_dispatch, test_agent_interface | Cross-proposal and changed duration bindings fail. Operator claims confer no authority. No grant dispatch or injected marker in live SQLite files. |
| test_invalid, test_wait_bound, test_rollback_on_propose | Denial for expired, rejected, revoked, unregistered or stale authority. Sixty-fifth outstanding request fails. Rollback during another proposal invalidates prior approval. |
| test_concurrent_and_busy, test_race_before_consumption | One observed effect under contention. Competing process denied. Revocation, expiry or permission loss before commit prevents a new action mission. |
| test_checkpoint | Post-start expiry and implementation replacement yield zero calls and a no-effect receipt. |
| test_schedule, test_v4_schedule | Migration preserves existing mission and definition. A proposal releases the worker. Execution requires a fresh run. Revision change invalidates outstanding authority. |
| test_abort, test_mutate | SQLite triggers interrupt consumption, start, receipt and terminal writes. No false success. Tampering with parameters, actor, binding or event presence breaks verification. |
| test_crash, test_unknown_effect | Eight subprocess exits cover proposal through terminal commit. The child independently prints the effect marker. Restart never invokes the fixture. A generic callback failure retains consumed authority with uncertain outcome. |

## Development evidence

At 9c202d9 the access agent was denied before invocation. No approval CLI or decision repository existed. The initial tests failed on the missing host interfaces. During implementation two tests reproduced incorrect success when time advanced or the method changed after STARTED. Another reproduced approval reuse when a failed proposal rolled back clock evidence. The final checks revalidate at dispatch and commit observed expiry before failing the proposing stage. A separate interface test found the full dispatcher visible to the echo agent and led to the invoke-only facade.

The existing installed-SDK HTTP suite covers the separate protected model path. No model, SDK key or network request is needed for a grant. Cross-platform verdicts belong to the exact published CI runs.
