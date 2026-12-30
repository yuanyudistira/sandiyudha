# SQLite metadata classification

Treat the database, lock and all sidecars as private host metadata. The only permitted fields are listed below.

| Table | Permitted data |
|---|---|
| missions | Random mission ID, approved demo agent, local_cli_user, policy version, profile and state |
| attempts | Random run ID, mission foreign key, UTC start and terminal time, state. Principal and policy come from the immutable mission binding |
| transitions | Sequence, run, previous and current state and UTC time |
| idempotency | Unique random UUID4 hex key and unique mission reference |
| deliveries | Run, delivery state and change time |
| audit and head | Ordered event type, optional run, UTC time, chain links and head sequence |
| migrations | Applied version and UTC time |

No goals, payloads, content fingerprints, exception text, session authority, mappings, tokens, plaintext, secrets or arbitrary object serialization. Audit hashes cover metadata only. No encryption at rest is provided. Use a protected OS account and encrypted local disk. Retention and archival require operator planning. There is no automatic pruning.

The default is ~/.local/state/sandiyudha on POSIX or %LOCALAPPDATA%/SandiYudha on Windows. Use a dedicated unsynchronized local directory with trusted parents and private Windows ACLs. The host rejects relative paths, parent traversal, UNC paths, Git working trees, common sync directory names, symlinks and Windows junctions. It checks the leaf and known files for reparse points and rejects hard-linked files. POSIX checks ownership and rejects group or other access. Creation uses 0700 and 0600. SQLite WAL, SHM and journal files share the directory. Windows relies on the local profile ACL, especially on Python 3.12. Name checks cannot identify every sync client, mounted share, redirected profile or same-account path race.

## Migration contract

On first use create v1 tables, foreign keys, parent and audit indexes, initial head and migration row. Version 2 indexes unfinished attempts. PRAGMA user_version, ordered migration records and expected schema definitions must agree. Startup uses BEGIN IMMEDIATE for migration, quick_check, foreign_key_check, chain verification and recovery. Unsupported versions, unexpected DDL and pre-existing zero-length files fail closed. SQLite rolls back an interrupted upgrade. Preserve suspect files for offline review. Never delete and recreate them automatically.

Foreign keys are enabled, trusted_schema is off, temporary storage uses memory and runtime values are bound parameters. WAL with synchronous FULL favors committed evidence over write throughput. A 400 ms busy timeout bounds lock contention per SQLite wait. No runtime transaction spans inference or delivery. A failed SQL write rolls back and attempts a separate STORAGE_FAILURE event when writable. Unavailable storage cannot reliably record its own failure. No fallback is permitted.

## Version 3

In the startup transaction validate the legacy chain and states and derive previously unbound transition, end and delivery timestamps from the chained events. Preserve attempt starts already bound into the chain. A legacy FAILED receipt cannot distinguish a pre-invocation denial from a callback exception. Preserve the historical event and append one DELIVERY_UNCERTAIN correction per such receipt. Version 3 failures require established absence of effects. Verify the upgraded projections before commit. Failure rolls back the migration.

## Windows storage prerequisite

Use a dedicated directory under the current user's local, unsynchronized NTFS profile, normally %LOCALAPPDATA%\SandiYudha. A custom local path is supported for synthetic use only when an operator has verified equivalent protection. The owner and trusted administrators must control the directory and its parent replacement rights. Only the runtime account, SYSTEM and trusted local administrators may read, create, replace, delete or change permissions on the directory, database, lock, journal, WAL and SHM. Check effective access including inherited ACEs, group memberships and inheritance for newly created files. Reject shared, redirected and synced locations or broad grants such as Users, Everyone and Authenticated Users.

F2-A does not inspect or enforce Windows DACLs. Passing path validation gives no assurance of private access. Mandatory automated private ACL verification and enforcement, including fail-closed handling of unsafe existing files and sidecars, is a prerequisite for F2-D Credential and Session Broker, F2.1 sensitive organizational retrieval or indexing and every production workload with durable storage.
