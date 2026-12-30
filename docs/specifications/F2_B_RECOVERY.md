# Schedule state and admission reconciliation

Definitions are append-only. Creation produces enabled revision 1. Disable and enable append the next revision on state change. Both invalidate unadmitted queued work without deleting prior evidence. Disable signals cancellation for a matching admitted run. The existing host owns termination. Completion does not renew an exhausted one-time schedule.

```mermaid
stateDiagram-v2
    [*] --> PENDING
    [*] --> SKIPPED
    PENDING --> DEFERRED
    PENDING --> SKIPPED
    PENDING --> CANCELLED
    DEFERRED --> CANCELLED
    DEFERRED --> SKIPPED
    DEFERRED --> RESERVED
    PENDING --> RESERVED
    RESERVED --> CANCELLED
    RESERVED --> DENIED
    RESERVED --> RECOVERY_REQUIRED
    RESERVED --> ADMITTED
    ADMITTED --> RUNNING
    RUNNING --> SUCCEEDED
    RUNNING --> FAILED
    RUNNING --> TIMED_OUT
    RUNNING --> DENIED
    RUNNING --> CANCELLED
    RUNNING --> INTERRUPTED
```

ADMITTED and RUNNING commit together. From linkage onward, status comes from the attempt. The COMPLETED journal step means the attempt reached a terminal outcome, including unsuccessful outcomes. Delivery remains a separate projection. No terminal state has a return edge.

## Transactions and crashes

SQLite v4 adds schedule revisions, occurrence ranges and lifecycle steps with foreign keys into the F2-A chain. Definitions and queue are views. Schedule ID, revision and due instant are unique together. Occurrence ID and idempotency key are distinct random identifiers. Persist the key and cursor before selection. One committed reservation binds the occurrence to an opaque runtime owner. Only the F2-A OS lock establishes process ownership.

| Crash point | Next exclusive owner |
|---|---|
| Before reservation commits | SQLite rolls back to pending. Recheck eligibility using the original key. |
| After reservation, before admission | Append RECOVERY_REQUIRED. Never automatically release the reservation for reuse. |
| Inside admission before linkage commits | Mission, attempt, key reservation and linkage all roll back. Reconcile the outstanding reservation as ambiguous. |
| After admission or during execution | F2-A marks the attempt INTERRUPTED and records the coupled scheduler interruption. |
| After local effect without receipt | Preserve UNCERTAIN. Never repeat delivery. |
| After terminal commit | Mission and occurrence are already terminal. No separate scheduler finalization is needed. |

On open acquire the exclusive lock, migrate, verify schema and chain, recover unfinished attempts, then classify unlinked reservations. The first explicit scheduler cycle applies missed policy before selecting work. No old scope, session, capability or active run is restored. No database transaction spans inference or delivery. Unavailability or evidence failure blocks admission. A failed terminal transaction cannot claim success. Investigate unresolved states locally. F2-B provides no replay or manual state-reset command.

Shutdown seals scheduler work and MissionService admission. A busy close requests cooperative cancellation of scheduled work and retains ownership until all calls return, including durable finalization and cleanup. A cancellation flag, clock advance or reservation age never establishes quiescence.
