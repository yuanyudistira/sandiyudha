# F2-B developer specification

The trusted local host can schedule fixed synthetic templates. No scheduling capability is granted to agents. Use a private F2-A state directory. The default lightweight application without a repository has no scheduler. Opening the database performs recovery without executing work. Only an explicit tick or foreground run evaluates due schedules.

## Host API

```python
from datetime import UTC, datetime
from pathlib import Path
from sandiyudha.bootstrap import compose
from sandiyudha.runtime.scheduler import Schedule

with compose(state_dir=Path.home() / ".local" / "state" / "sandiyudha") as app:
    scheduler = app.scheduler
    start = datetime(2030, 1, 1, tzinfo=UTC)
    sid = scheduler.create(Schedule("interval", start, seconds=3600))
    print(scheduler.show(sid))
    print(scheduler.tick())
    print(scheduler.history(sid))
    scheduler.enable(sid, False)
```

The example assumes the default offline configuration and a private POSIX home. Use the [Windows storage prerequisites](F2_A_STORAGE.md) on Windows. To test time, supply compose with a clock callable returning an aware datetime. Only scheduling uses the injected clock. The F2-A audit and monotonic mission budget remain independent.

The profile is captured from host configuration. Mock uses demo.echo. Sandiraksa and reversible profiles use demo.protected_proxy. The trusted embedding host supplies the approved loopback configuration and, for restoration, the local sink. The scheduler never stores either. Every submission uses the fixed synthetic goal and empty input. MissionService establishes local_cli_user, checks the registered agent and current policy, allocates limits, and controls all output. No principal, prompt, endpoint, code or capability arguments exist in the schedule contract.

## CLI

```sh
sandiyudha schedules create once 2030-01-01T08:00:00
sandiyudha schedules create interval 2030-01-01T00:00:00 --seconds 3600
sandiyudha schedules create daily 2030-01-01T07:00:00 --zone Asia/Jakarta
sandiyudha schedules create weekly 2030-01-01T09:00:00 --days 1,3 --missed COALESCE_ONE
sandiyudha schedules list
sandiyudha schedules show "$SCHEDULE_ID"
sandiyudha schedules disable "$SCHEDULE_ID"
sandiyudha schedules enable "$SCHEDULE_ID"
sandiyudha scheduler tick
sandiyudha scheduler run
```

Set SCHEDULE_ID to a returned ID. An optional global --state-dir precedes the command. Creation returns an opaque host ID. List and show report revision, template, principal, profile, creation and modification times, enabled state, next UTC cursor, zone, missed policy, queued count, skipped ranges, latest occurrence and mission outcomes, delivery and recovery count. A disabled cursor is dormant. A null cursor means exhausted. History exposes safe occurrence IDs and links in the host API. The CLI exposes no raw keys or payloads. Another CLI process receives OWNER_BUSY while the foreground owner runs. Stop it before inspecting or modifying through another process.

A tick materializes bounded work and attempts at most one execution. IDLE can include housekeeping such as skipping or deferring. Run waits interruptibly for two seconds between cycles. Ctrl-C requests stop. Close through Application, wait for active callers after RUNTIME_BUSY and retry close. Never close the underlying repository independently. No execution is promised while the laptop sleeps, is off, or has no running host.

See [time and missed schedules](F2_B_TIME.md), [state and recovery](F2_B_RECOVERY.md) and [security boundaries](../architecture/F2_B_THREAT_MODEL.md).
