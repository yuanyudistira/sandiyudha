# F2-B architecture acceptance

Independent review accepted all 18 gates for restricted synthetic execution. The Product Owner approved publication and a history-preserving merge after successful checks.

The accepted implementation is [73bb44442b07da2b7ffa39f5121b1e63ac55f19a](https://github.com/yuanyudistira/sandiyudha/commit/73bb44442b07da2b7ffa39f5121b1e63ac55f19a) against main baseline `c80046458809c53673f1ac0abac0d405b55fc594`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52671608778) passed all eight jobs and [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52671608719) passed all six.

## Accepted controls

- F2B-001 rechecks the trusted clock, missed window and successor during admission. An ineligible reservation cannot create a mission or trigger dispatch.
- F2B-002 propagates foreground stop to the matching scheduled execution. The host retains ownership until actual execution and cleanup return.
- SQLite v4 preserves stable occurrence identity and idempotency. Mission admission and occurrence linkage commit together. Recovery reconciles committed work and prevents duplicate execution.

See the [acceptance matrix](../milestones/F2_B_ACCEPTANCE.md), [verification report](../reviews/F2_B_VERIFICATION.md) and [ADR 0012](../adr/0012-foreground-scheduler.md).

The immutable SandiRaksa SDK remains `1.1.0.dev6` from `fb141e1c8e06ad3f216135ec763acc8e86fb743a` with wheel SHA-256 `fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b`.

## Scope and deferred controls

One foreground worker requires a running host and an awake laptop. Jakarta uses fixed UTC+7. Console signal routing varies by platform and cooperative cancellation cannot force a blocked operation to return. External effects have no exactly-once guarantee. Interrupted work and uncertain deliveries must never replay automatically.

Automated Windows ACL verification and enforcement, production credential and key custody, process isolation, network confinement, external audit anchoring and durable history retention and archival remain deferred. The [threat model](F2_B_THREAT_MODEL.md) applies. This acceptance authorizes no production workload, organizational data or external inference.

## F2-C inheritance

A schedule never constitutes human approval. F2-C requires an approved master specification. MissionService must retain execution authority and validate current policy and capabilities. Preserve atomic admission and linkage, stable occurrence identity and idempotency, admission-time eligibility, exclusive runtime ownership, safe shutdown, conservative delivery uncertainty and metadata-only durable audit. Never automatically replay work after admission.
