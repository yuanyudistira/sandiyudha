# F2-A developer specification

Scope is local synthetic execution only. MissionService remains the coordinator. The host resolves the agent, principal, policy and budget and registers a fresh ActiveRun before repository admission. A durable attempt accepts only the literal goal `synthetic` and empty inputs. The host supplies all protected fixture messages. Existing loopback, classification, strict privacy evidence, response validation and local restoration checks still apply.

Use `with compose(state_dir=absolute_path) as app` and call `app.mission_service.execute("synthetic", "demo.echo", {}, idempotency_key=uuid4().hex)`. The trusted host generates an opaque random key per intended operation and retains it across duplicate submissions. Omission generates a fresh identity on each call. Never derive this key from content. Reuse with the same agent, principal, policy and profile returns DUPLICATE. Changed binding returns CONFLICT. Both stop before dispatch. Failed admission rolls back the reservation. One attempt per admitted mission is supported today. Any future retry needs new host authorization.

The MissionRepository contract has file-backed SQLiteRepository and transient MemoryRepository implementations. The latter uses SQLite in memory for equivalent transaction semantics. Plain compose() retains lightweight ephemeral operation. Arbitrary run scratch in InMemoryStateStore never crosses the persistence boundary. Close the application after all execution has ended.

## CLI

On an offline host with a private local home, run these commands in separate processes.

```sh
sandiyudha doctor
sandiyudha mission demo --durable
sandiyudha missions list
sandiyudha missions show "$MISSION_ID"
sandiyudha audit verify
```

Set MISSION_ID to the printed identifier. For deterministic deduplication add `--idempotency-key` followed by a fresh lowercase UUID4 hex string to the demo. Global `--state-dir ABSOLUTE_DIRECTORY` before the command selects a private directory and enables persistence for demo or verification for doctor. Plain doctor does not open storage. Every repository open obtains ownership and performs recovery, including inspection. Use list and show to inspect INTERRUPTED and UNCERTAIN. There is no resume command. The CLI demo exercises the offline agent. The protected demonstration uses the installed SDK and trusted test sink in [the integration suite](../../tests/integration/test_durable_sdk.py).

See [storage](F2_A_STORAGE.md), [state and recovery](F2_A_RECOVERY.md) and [audit](../architecture/F2_A_AUDIT.md).
