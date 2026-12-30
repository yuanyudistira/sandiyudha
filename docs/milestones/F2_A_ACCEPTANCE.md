# F2-A acceptance matrix

The [repository suite](../../tests/integration/test_durable.py) runs without the SDK. The [HTTP suite](../../tests/integration/test_durable_sdk.py) uses an installed immutable SDK, actual child processes and the existing synthetic loopback receiver.

| Invariant | Exercise | Required observation |
|---|---|---|
| State survives restart | restart_and_terminal, metadata_backends | Same outcome, no active authority, reopening denied |
| Only one live owner | live_owner_retains_running_attempt | Competing CLI receives OWNER_BUSY and leaves RUNNING intact |
| One reservation | concurrent_duplicate_and_owner, HTTP resubmission | One dispatch, repeated key rejected after restart, different operation conflicts |
| Atomic admission | locked_and_failed_admission, full_disk_and_synthetic_boundary | No model invocation or partial reservation, rolled-back key usable |
| Fail closed | invalid_storage, invalid_paths, unavailable_path_and_empty_file, inaccessible_directory on POSIX | Invalid schema, version, migration, directory or chain blocks startup |
| Consistent projections | reject_corrupted_projection_and_chain, transition_history_and_directory_permissions | Edited mission or missing transition rejected |
| Transactional upgrade | migration_preserves_attempt_and_rolls_back_crash | Interrupted DDL rolled back, v3 preserves completed record and events |
| Host controls | durable_limits, missing_audit_binding_prevents_dispatch, denied_agent_never_persists_claim | No dispatch after cancellation, deadline, lost binding or policy denial |
| Interrupted work | sqlite_owner_crash_without_sdk, HTTP running | Process death releases ownership, one interruption, no scope recovery |
| Governed success | HTTP ok | Three protected messages, one HTTP request, one exact authorized delivery, cleanup and verified restart |
| No dispatch | HTTP admission, audit, protection | Zero requests and deliveries |
| No unauthorized plaintext | HTTP unauthorized | One protected request, zero sink calls |
| Uncertain delivery | HTTP uncertain, receipt | Sink invoked once, missing receipt remains UNCERTAIN without replay |
| No false success | HTTP terminal, cleanup, delivery_failure | Mission unsuccessful even if sink was invoked |
| Metadata only | HTTP live and reopened file scans | No tested private markers in database or sidecars, audit exports or process output |

## R1 regressions

| Exercise | Required observation |
|---|---|
| shutdown_holds_owner_until_return, HTTP shutdown | Busy while registering, generating, delivering or releasing identity. A second process cannot recover live work. New calls are sealed. After drain, repeated close permits a new owner without replay. |
| HTTP before_callback, early_raise, delivery_failure, negative, receipt, uncertain | A failed start leaves NOT_ATTEMPTED. Exceptions, False and receipt loss after invocation leave UNCERTAIN across restart. |
| time_integrity | Direct SQLite edits to admission, start, end or delivery time fail both verification and reopen. |
| v2_failure_reclassified_once | Historical failed event remains and a single uncertainty correction survives multiple opens. |
