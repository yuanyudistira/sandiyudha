# F2-B scheduler threat model

The supported deployment is a trusted local host, private F2-A directory and one cooperating owner. Scheduling accepts fixed synthetic templates only. Agents receive no scheduler, repository, reservation, clock or lifecycle handle. Administrators must protect the host process and disk. Schedule parameters cannot specify a program, prompt, URL, principal, capability, secret, model or recipient.

| Risk | Control |
|---|---|
| Obsolete authority | The admission transaction checks the current enabled revision, key, runtime owner, agent, principal and profile. MissionService checks live registration, grants, policy and execution limits. |
| Duplicate effects | One foreground worker, unique occurrence and key, ordered append-only steps, exclusive OS ownership, no lease takeover, no replay of interrupted or ambiguous work. |
| History edits | Each schedule, occurrence or step has its own unique audit sequence. For these events the existing canonical audit binding is a two-element array containing a row type and the ordered SQL column values excluding seq. The event sequence, timestamp, type and predecessor remain in the outer chain. Rebuild bindings during verification. Missing, extra or altered bindings fail integrity checks. Views derive the cursor and current state from this history. |
| Missing evidence | Commit reservation and admission evidence before dispatch. SQLite failures roll back. Record storage failure when possible. Fail closed when evidence cannot be written. |
| Clock jumps and long downtime | Anchored arithmetic, explicit grace and lookback, bounded range summaries, no time-based ownership transfer. |
| Diagnostic leakage | CLI output is limited to metadata, outcome or host codes. No model content, SDK key, mapping, restored text or exception details belong in the scheduling tables. |

SQLite is unencrypted. The chain cannot defeat privileged rewriting or rollback. Verification is linear in history and runs before scheduling changes. History and revisions are not pruned. Synthetic operation limits bound live work, not total disk growth. The clock, host and local account are trusted. Disk exhaustion can prevent even error logging. A blocked synchronous callback may delay shutdown. There is no exactly-once delivery guarantee. All [F2-A deferred controls](F2_A_ACCEPTANCE.md) remain deferred, including automated Windows ACL enforcement, external anchoring, production key custody, retention, isolation and confinement.
