# F2-C · Local approval contract

Only the host composition root in durable mock mode exposes Application.approvals. The trusted local operator uses the same private absolute state directory for each command. Stop a running scheduler first. A second writer receives OWNER_BUSY.

```sh
sandiyudha --state-dir "$STATE" approvals propose
sandiyudha --state-dir "$STATE" approvals list
sandiyudha --state-dir "$STATE" approvals show "$ID"
sandiyudha --state-dir "$STATE" approvals approve "$ID" --binding "$DIGEST"
sandiyudha --state-dir "$STATE" approvals execute "$ID"
sandiyudha --state-dir "$STATE" approvals show "$ID"
sandiyudha --state-dir "$STATE" audit verify
```

Use the printed proposal ID as ID. Inspect the complete action and use the digest from that review as DIGEST. Use `approvals reject "$ID"` while pending or `approvals revoke "$ID"` after approval. Neither approval nor restart initiates execution. Check the linked run and mission status separately from the action receipt.

## Proposal and decision

MissionService admits demo.access with the fixed synthetic goal and empty input. Its built-in recommendation uses no model or privacy scope. Grant.parse accepts exactly lab-resource-01, lab-user-01 and integer minutes 15 or 30. The fixture proposes 15. The host sets all other fields. Schema 1 canonicalization uses sorted compact ASCII JSON, including nested action, UUIDs, occurrence or null, local principal, capability, agent, lab.grant implementation 1, profile, risk, policy and UTC validity. SHA-256 binds only these closed fields. Changing the proposal ID changes the binding.

SQLite v5 adds proposals and approval_events in the existing migration transaction. Both use the creating audit sequence as primary key. Originating attempt, parent mission and optional occurrence are unique foreign keys. The consumption row uniquely links one proposal and one fresh attempt. Each audit hash covers its typed companion row, event kind, sequence and timestamp. Existing history remains intact. Replay of ordered events projects state.

* PENDING means WAITING_FOR_APPROVAL. The proposing run finishes and releases its registry entry. A scheduled proposal uses schedules create with --proposal and reports PROPOSAL_CREATED. A new schedule revision revokes open proposals.
* PENDING can become APPROVED or REJECTED. An open proposal may expire or be revoked. Only APPROVED can become CONSUMED. All other final decisions are irreversible.
* At most 64 open proposals include approved items awaiting execution. Fixed validity is 15 minutes from creation with no extension. Host UTC observations in the audit chain establish a high-water mark. A detected rollback expires outstanding decisions. Unavailable time blocks authorization. Expiry is evaluated on access.

## Authorization and recovery

The policy distinguishes DENY, ALLOW and REQUIRE_APPROVAL. The ordinary tool interface always denies synthetic grants. Explicit execution creates fresh host authority, limits, mission and run. The SQLite write transaction checks the reviewed action, current principal, registered implementation, capability, policy version, live budget, shutdown and originating schedule. It reserves the proposal ID as the idempotency key and consumes the approval with admission and audit. Revocation committed first wins. No new claim follows consumption.

The gateway reserves a tool operation, verifies the chain and consumed attempt, records authorization and STARTED, then rechecks authority immediately before calling the registered fixture with the reconstructed action. No SQLite transaction spans the callback. The in-process fixture counts calls and records synthetic effects separately from the audit. Only a durable COMPLETED receipt and successful host evaluation with committed mission termination establish success.

| Last committed point | Restart behavior |
| --- | --- |
| Before proposal commit | No proposal. Recover incomplete mission. |
| Proposal or approval | Reviewable within validity. No automatic execution. |
| Consumption rolled back | No action attempt from that transaction. A fresh operator request is required. |
| Consumed before start | NOT_ATTEMPTED. Investigate interrupted attempt. |
| Known denial before invocation after STARTED | FAILED_WITH_NO_EFFECT if recorded. |
| STARTED without receipt, including a possible effect | UNCERTAIN on recovery. Never retry. |
| Receipt before terminal commit | Preserve receipt independently. Recover unfinished mission as interrupted. |
| Terminal | Preserve outcome and deny reuse. |

See the [threat model](../architecture/F2_C_THREAT_MODEL.md) and [verification matrix](../milestones/F2_C.md).
