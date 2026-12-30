# Attempt transitions and crash recovery

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> ADMITTED
    CREATED --> DENIED
    ADMITTED --> RUNNING
    ADMITTED --> INTERRUPTED
    RUNNING --> SUCCEEDED
    RUNNING --> FAILED
    RUNNING --> CANCELLED
    RUNNING --> TIMED_OUT
    RUNNING --> DENIED
    RUNNING --> INTERRUPTED
```

Creation, reservation, admission and start commit together. Early policy rejection can leave a POLICY_DENIED event without storing the rejected identity. Each move updates both projections, transition history and chained evidence in one transaction. All leaves are terminal. Invalid terminal changes generate TRANSITION_DENIED. Approval and authentication waits are reserved for future specifications.

An exclusive OS lock precedes verification and recovery. Every unfinished committed run becomes INTERRUPTED with RECOVERY evidence. Fresh registries start empty. No token store, credential, session, capability, callable or active scope is reconstructed. Never resume work or dispatch, restore or deliver during recovery.

## Shutdown and ownership

Application.close() seals MissionService admission under the same lock used to count entering calls. Calls admitted before this point drain synchronously through final cleanup. The host receives SHUTTING_DOWN for later submissions, including after close. If a call is still executing or the registry has active runs, close immediately raises StorageError with RUNTIME_BUSY and retains the OS lock. Wait for callers to return and call close again. Repeated closes after quiescence are safe. Neither cancellation nor a terminal registry entry proves the call has returned. The host must use Application.close() and must never close its repository independently. The supported callbacks are synchronous.

## Local delivery

| Durable state | Evidence |
|---|---|
| NOT_ATTEMPTED | No delivery start committed. The callback was never invoked. |
| STARTED | The host committed intent after restoration and before final authorization and callback invocation. |
| FAILED | The host established no effect, for example final authorization refused before invocation. Generic callbacks provide no trusted no-effect guarantee. |
| COMPLETED | The authorized callback succeeded and its receipt committed. |
| UNCERTAIN | Invocation raised or returned False, or a committed start lacks a reliable receipt at finalization or recovery. |

A callback may produce an effect before raising. Even an exception before an observable effect cannot establish absence of delivery. A crash between STARTED and invocation is indistinguishable from a crash after delivery. Never replay an uncertain operation. Keep mission failure distinct from delivery uncertainty.

Success requires the host evaluation, required ordered privacy and model events, and, for reversible execution, authorized restoration, completed delivery and privacy cleanup. The final state and audit commit must succeed before reporting success. If terminal recording fails after a committed receipt, the delivery stays COMPLETED while the mission fails or remains unfinished until recovery. A missing receipt cannot be inferred from an agent result. SQLite and the sink have no shared transaction. Deduplication provides no exactly-once external effect guarantee.
