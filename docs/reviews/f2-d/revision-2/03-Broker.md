# 03 · Proposed F2-D1 Ephemeral Credential and Session Broker Master Specification

**Synthetic only · AR-02 through AR-05 · Requires D0 acceptance, format approval and explicit implementation authority**

## One operation

The host may request only execution of the already admitted synthetic lab grant for its current run. Internally the gateway resolves the committed intent from the authoritative registry and verified ledger. A run ID or approval digest supplied alone has no authority. No caller supplies a credential, provider, audience, endpoint, arbitrary arguments, timeout extension, callback or output recipient. Only the trusted composition root installs the fixed fixture. The operation returns a closed disposition and non-secret attempt correlation. It never returns a credential, reusable ticket, session handle, transport client, closure or provider object.

The ordinary agent-facing dispatcher continues to deny the grant. AgentTools offers no broker, administration, inspection or secret access. No list-secrets, get-token, arbitrary sign, decrypt, proxy, connect or generic invoke operation. Reject alternate routes including the existing synthetic proxy API-key field. No environment, command-line, file, credential-manager or network acquisition. Model, privacy and restoration paths remain separate.

## Proposed exact binding

Use a separate action contract version 2. Preserve all original proposal fields, including proposal, parent, origin run, optional occurrence, principal, agent, capability, classification, policy ID and version, UTC creation and fixed 15-minute expiry. Require the following closed values. These identifiers are proposed for review.

| Field | Allowed meaning |
|---|---|
| schema, template, implementation | Integer 2, lab.grant.broker, version string 2 |
| profile, broker requirement | synthetic.broker.v2, Boolean true |
| provider, audience, operation | lab.ephemeral.v1, lab.local.fixture.v2, grant |
| target, recipient, minutes | lab-resource-01, lab-user-01, exact integer 15 or 30 |
| authority | Existing host local principal, demo.access agent, tool:synthetic_access_grant capability, HIGH risk, dedicated approved policy version |

Preserve schema 1 semantics for historical reading. Version 2 includes every field exactly once in the reviewed representation. Use sorted compact ASCII JSON with nested keys sorted, fixed UTC precision and explicit null occurrence. Reject duplicates before decoding to a map, unknown fields, noncanonical IDs, non-ASCII substitutions, floats, Boolean integers, coercions, invalid calendar values, mismatched versions and overlong input. Proposed maximum canonical length 4096 bytes. Review the whole action including broker requirement and audience. Bind SHA-256 only to validated canonical synthetic metadata. It authenticates nobody. No hashes of credential material.

## Lifecycle and enforcement

1. Proposing and scheduling are credential-free. The proposing run terminates. A schedule cannot approve or execute the grant. Disablement or replacement invalidates open authority. Review and execution remain separate explicit local host operations. Preserve the existing 64-open limit and approval rollback checks.
2. Fresh MissionService admission requires live principal, registered built-in, exact policy, capability, profile, limits, source revision, trusted time and runtime availability. Reject explicit policy denial even after approval. Commit the single consumption, unique stable idempotency binding, mission and attempt linkage, approval evidence and audit atomically. Do not reopen historical attempts.
3. Only after commit may the gateway reserve the tool budget, verify the consumed claim and obtain one slot. Bind the internal operation to runtime epoch, current run, proposal, canonical action, principal, policy and capability, exact adapter registration, provider generation, audience and deadline. Invalidation cannot return a consumed approval to APPROVED. No lease takeover, pooling, refresh or background queue.
4. The broker owns a fresh per-operation synthetic challenge and matching material. A fixed in-process fixture verifies current generation, audience, one use and material before recording a local synthetic effect. No real privilege changes. A separate observer counts acquisition, adapter entry, successful fixture effect and release without access to material. A negative fixture check cannot authorize an effect.
5. Apply the state matrix in 05 and durable order in 06. Authorization and start evidence precede use. Final live validation and single-use transition serialize with invalidation. Do not hold a transaction or a control lock across native work. A receipt, verified cleanup and committed terminal evaluation are mandatory for success.

## Containment contract

The provider creates synthetic bytes only within the trusted operation. Until a guarded handoff it exclusively owns them, including partial results. The private broker slot then owns the sole intended reference. The fixed verifier borrows narrowly during the synchronous call, retains nothing and cannot forward material to observers. Late or failed results go directly to disposal. Release provider buffers, fixture verification state, references and native handles in bounded cleanup even on cancellation. A cleanup timeout invalidates authority and quarantines the runtime. Never reissue material after restart.

Keep material out of runtime contexts, dataclass fields exposed to callers, captured closures, general exceptions, tracebacks retained by tasks, audit, logs, metrics, crash reports, CLI, diagnostic snapshots, debug hooks, SQLite and sidecars. Disable payload capture and locals tracing. Never serialize an object graph. Reject copying or pickling internal containers and expose only allowlisted metadata. Translate failures inside the trusted boundary to closed codes such as PROVIDER_DENIED, SESSION_INVALID, USE_DENIED and RELEASE_UNCONFIRMED. Discard the original exception before returning a result. Do not chain, stringify, cache or attach it to a future.

A mutable buffer can be overwritten on a best-effort basis. Python, native copies, allocator reuse, dumps and swap preclude guaranteed erasure. Interface restriction provides no process isolation. Equivalent-privilege code can read memory. No real credential or production key is permissible.
