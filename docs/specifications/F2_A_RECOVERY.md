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

## Local delivery

The initial status is NOT_ATTEMPTED. After restoration authorization and completion, commit STARTED and recheck authorization immediately before the trusted callback. A successful durable receipt means COMPLETED. FAILED records a reported failure and cannot prove the callback had no effects. STARTED without a receipt becomes UNCERTAIN during unsuccessful finalization or recovery. This includes a crash after the sink received plaintext. Keep the status visible and investigate locally without replay.

Success requires the host evaluation, required ordered privacy and model events, and, for reversible execution, authorized restoration, completed delivery and privacy cleanup. The final state and audit commit must succeed before reporting success. If terminal recording fails after a committed receipt, the delivery stays COMPLETED while the mission fails or remains unfinished until recovery. A missing receipt cannot be inferred from an agent result. SQLite and the sink have no shared transaction. Deduplication provides no exactly-once external effect guarantee.
