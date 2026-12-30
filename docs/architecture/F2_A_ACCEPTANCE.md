# F2-A architecture acceptance

Independent review accepted all 15 architecture gates for restricted local synthetic execution. The Product Owner approved publication and a history-preserving merge after successful checks.

The accepted implementation is [abd0abba1e161d47db406c0bed38887ff304a17d](https://github.com/yuanyudistira/sandiyudha/commit/abd0abba1e161d47db406c0bed38887ff304a17d) against main baseline `f31e4ed7985df76f1acf5de51922258b4607c505`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52643161512) passed all eight jobs and [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52643161352) passed all six.

## Accepted controls

| Finding | Decision |
|---|---|
| F2A-001 | Shutdown seals admission and retains exclusive ownership until synchronous execution and cleanup have stopped. Cancellation alone cannot establish quiescence. |
| F2A-002 | Ambiguous callback effects and missing receipts remain UNCERTAIN. Recovery never repeats delivery. |
| F2A-003 | Chained metadata binds attempt, transition, recovery and delivery times. Version 3 preserves historical evidence during migration. |
| F2A-004 | The [Windows ACL prerequisites](../specifications/F2_A_STORAGE.md#windows-storage-prerequisite) are accepted for synthetic use. Automated verification and enforcement remain mandatory before sensitive or production use. |

The immutable SandiRaksa SDK remains `1.1.0.dev6` from `fb141e1c8e06ad3f216135ec763acc8e86fb743a` with wheel SHA-256 `fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b`.

## Limits and handoff

Production credential and key custody, external audit anchoring, production retention and archival, process isolation and network confinement remain deferred. SQLite and the local sink cannot guarantee exactly-once external effects. Cooperative cancellation cannot force a blocked operation to return. This decision authorizes no production data or external inference.

F2-B requires an approved master specification. Its scheduler must preserve exclusive ownership, admission sealing and shutdown quiescence, interruption without automatic execution, and delivery uncertainty without automatic replay or retries. See the [recovery contract](../specifications/F2_A_RECOVERY.md), [audit threat model](F2_A_AUDIT.md) and [acceptance matrix](../milestones/F2_A_ACCEPTANCE.md).
