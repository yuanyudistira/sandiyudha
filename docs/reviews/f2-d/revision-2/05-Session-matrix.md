# 05 · Formal session transition and concurrency matrix

**Proposed linearization model · No executable authority in durable state**

Let G identify the runtime incarnation and N a never-reused per-attempt generation. One host-owned slot, at most one active provider operation, no queued request. Store G and N only in memory. Every completion compares both and its owning attempt. CLOSED is terminal for that generation. A new generation requires a fresh admitted attempt.

## Serialization

One host coordination gate orders lifecycle sealing, session state, policy and provider generation changes, schedule invalidation and use. All relevant writers must participate, including host administration. Acquire the gate before the repository transaction, then take only bounded registry snapshots. Never wait for the gate while holding a repository or registry lock. No callbacks, joins, provider work or adapter work under these locks. If the lock order cannot be proved, reject the design. A signal handler sets a stop notice only. Host checkpoints read the notice and cancellation flags, including after storage waits.

Admission linearizes at the SQLite commit of consumption and attempt linkage. A competing revocation committed first prevents admission. After consumption, revoke cannot restore the approval. An authorized stop or any observed policy, source, approval expiry or registration invalidation irreversibly seals the operation generation. A changed-back value cannot rearm it. Before use, persist STARTED as a write-ahead marker, not evidence of invocation. While retaining the coordination gate, recheck the verified claim, registry, current generations, shutdown, cancellation and both clocks after the commit. **Use linearizes at the guarded READY → IN_USE transition** which marks the sole use spent. Release the gate before invoking the bound verifier. An earlier serialized invalidation wins. A later stop requests cancellation only. If a post-transition stop is observed before entry, suppress the call and record proven absence. The remaining interval to actual native execution cannot be eliminated.

| From | Stimulus and guard | Atomic change and resulting obligation |
|---|---|---|
| EMPTY | Committed claim, budget, no closing or quarantine, fresh generation | Reserve slot as ACQUIRING. Commit acquisition intent before entering provider. Failure before provider entry closes with no acquisition. |
| ACQUIRING | Matching completion, current authority, valid clocks, no stop | Transfer ownership once under gate to READY. Required readiness evidence must commit before use. |
| ACQUIRING | Stop, invalidation, timeout or provider error | Under gate permanently mark N cancelled and enter DRAINING. Request cooperative cancellation outside gate. No slot reuse. |
| DRAINING or stale generation | Late provider returns any result | Never publish READY. Provider disposes its own result exactly once. Await acknowledgement and callback exit. A mismatched completion cannot touch a successor. |
| READY | Stop, evidence failure, expiry, source or policy change | Seal N and enter DRAINING. No adapter entry. Preserve consumed state. |
| READY | All final predicates true after mandatory evidence | Spend N and enter IN_USE once. Duplicate acquisition or use is denied and audited. |
| IN_USE | Stop, expiry, cancellation or owner shutdown | Enter DRAINING with in-flight flag. Cancel cooperatively. Keep material valid only for safe return of the existing borrow. No second use. |
| IN_USE or DRAINING | Call returns or raises | Capture outcome once for matching attempt. Enter or remain DRAINING until receipt handling and all borrows finish. |
| DRAINING | Last borrow and provider completion retired | Elect one disposer under gate. Release outside gate, record result and acknowledge completion. |
| DRAINING | Release confirmed, no pending work | CLOSED. Finalize evidence and remove slot only after host finalization. Storage failure seals runtime. |
| DRAINING | Cleanup error, deadline or unconfirmed worker | QUARANTINED. Stop admissions, return RUNTIME_BUSY if work remains. Only observe late completion or perform trusted cleanup. |
| QUARANTINED | Actual quiescence independently established | Remain sealed. Preserve failure history. Allow orderly close only after cleanup disposition and safe finalization. No runtime reuse. |
| CLOSED | Any old reference, repeated stop or result | Deny use. Stop is idempotent. Never release a successor's resources. |

All unlisted transitions deny. In-flight flags cover provider entry through callback retirement, adapter, verifier, observers, release, persistence and mission cleanup. A lost callback cannot be assumed finished.

## Proposed bounds

Use monotonic time for waiting. Acquisition gets at most 5 seconds from reservation. Session expiry is the earliest of 60 seconds from issuance, remaining mission deadline and remaining approval validity converted to a monotonic upper bound. Independently compare trusted host UTC to approval expiry at admission and use. Detect rollback against chained high-water time. Reject invalid time, equality at deadline and suspend/resume ambiguity. No extension on wall-clock rollback.

A busy slot denies immediately. Bound individual gate or database waits by the smaller of 250 ms and remaining budget. Recheck after any blocking step. Stop publishes a sticky admission seal before waiting. A pending notice blocks new claims. Cancellation linearizes when the host seals the matching generation under the gate. Pre-existing work may already have crossed use. Repeated requests share the same drain obligation. Allow up to 2 seconds per close call including coordination and cleanup waits. Return RUNTIME_BUSY on timeout without surrendering the OS lock. Completion of the calling thread is not proof of quiescence.

An uninterruptible native call can exceed every deadline. These limits bound cooperative waits, never native execution. A blocked execution thread cannot promise its own timely return. A responsive host caller may report busy. Otherwise the process remains unavailable. Never detach, kill a thread, transfer a lease, drop a borrowed buffer or unlock on timeout. Process death releases OS ownership. Only a new exclusive owner may reconcile metadata, never resume the operation.
