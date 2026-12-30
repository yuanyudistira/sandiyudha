# F2-B acceptance matrix

Use the [SDK-free scheduler suite](../../tests/integration/test_scheduler.py) alongside the F2-A tests. The [installed SDK suite](../../tests/integration/test_durable_sdk.py) exercises actual protected loopback HTTP.

| Invariant | Exercise | Required observation |
|---|---|---|
| Bounded calendar | calendar, midnight_without_drift, bad_parameters | Once, daily, interval and selected weekdays follow original instants through Jakarta midnight, leap day, year rollover and clock rollback. Invalid zones, intervals and combinations fail. |
| Missed work | offline, pending_before_offline_coalesces_only_once | A 400-day absence produces at most two ranges. An older queued item cannot become a second catch-up execution. |
| Capacity and deferral | rollover_and_capacity, deferral_keeps_identity | No more than 64 definitions or 16 queued items. One pre-reservation deferral uses the original key. |
| Exclusive execution | shutdown, busy_scheduled_worker_cannot_overlap_manual_execution, foreground_wait_and_close | A concurrent worker and second process are denied. Stop interrupts waiting. Registration, model execution, persistence and cleanup retain ownership. |
| Revocation | disable_policy_and_duplicate, stale_claim_and_key_cannot_bypass, policy_revoked_at_registration, profile_change_does_not_fall_back, disable_admitted_work_requests_cancellation | Stale and disabled work cannot obtain new authority. A matching active run receives cooperative cancellation. |
| Atomic recovery | process_death, upgrade_from_v3 | Five real process exits distinguish rolled-back reservation, unlinked reservation, aborted linkage, running and committed terminal work. Existing v3 records survive. |
| Audit integrity | mutation, scheduler_blob_mutation_fails_safely, abort | Edited schedule, occurrence, step or invalid binary data fails closed. SQLite aborts prevent model dispatch. |
| CLI | cli, cli_invalid_data_redacted | Private state ownership applies to management commands. Invalid arguments are not echoed. |
| Real reversible pipeline | scheduled_http | One protected request and one authorized local effect per genuinely due instant. No extra request or effect after restart. Durable privacy cleanup and terminal linkage verified. |
| Recovery and leakage | scheduled_http fault variants | No dispatch on admission, audit or protection failure. Interrupted, uncertain, receipt loss and post-commit exits do not repeat. Check live SQLite sidecars, metadata and diagnostics for fixture markers and captured private SDK bytes. |

## R1 acceptance cases

| Test | Required behavior |
|---|---|
| test_reserved_http | Rollback, grace expiry, lookback expiry, supersession, disable and revision replacement yield no mission, HTTP or delivery. The inclusive grace boundary executes once. Reopen without replay and execute the next instant once. |
| test_unavailable_admission_clock | Confirm the clock is read in a real SQLite transaction. A clock exception yields a single durable denial and no dispatch. |
| test_cli_foreground_sigint | Two in-process SIGINTs through the foreground CLI handler cancel the blocked run. Another interpreter receives OWNER_BUSY. Release, record CANCELLED, restore the handler and restart without replay. |
| test_stop_is_scoped_to_scheduled_call | A prior completed run and an unrelated manual call remain unaffected. Stop prevents new admission. A fresh runtime executes new work normally. |
