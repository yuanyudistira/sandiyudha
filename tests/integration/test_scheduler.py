"""Scheduler invariants with real SQLite, foreground execution and process death."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.knowledge.durable import StorageError
from tests.integration.test_durable import child

START = datetime(2024, 2, 28, 17, tzinfo=UTC)


def build(path, now=START):
    return compose(state_dir=path, clock=lambda: now)


def definition(kind="once", **options):
    from sandiyudha.runtime.scheduler import Schedule

    return Schedule(kind, START, **options)


def test_cli(tmp_path):
    def cli(*args):
        return child("sandiyudha", "--state-dir", tmp_path, *args)

    result = cli("schedules", "create", "once", "2090-01-01T00:00:00", "--zone", "Asia/Jakarta")
    assert result.returncode == 0
    sid = result.stdout.strip()
    assert "2089-12-31T17:00:00" in cli("schedules", "show", sid).stdout
    assert cli("schedules", "disable", sid).returncode == 0
    assert cli("schedules", "enable", sid).returncode == 0
    assert sid in cli("schedules", "list").stdout
    assert cli("scheduler", "tick").returncode == 0
    with build(tmp_path):
        assert "OWNER_BUSY" in cli("scheduler", "tick").stderr


@pytest.mark.parametrize(
    ("kind", "args", "delta"),
    [
        ("once", {}, None),
        ("daily", {}, 86400),
        ("interval", {"seconds": 60}, 60),
        ("weekly", {"days": (0, 3)}, 4 * 86400),
    ],
)
def test_calendar(tmp_path, kind, args, delta):
    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition(kind, zone="Asia/Jakarta", **args))
        assert s.tick() == "SUCCEEDED"
        assert s.tick() == "IDLE"
        row = s.show(sid)
        assert row.next_due == ((START + timedelta(seconds=delta)).isoformat() if delta else None)
        assert row.pending == 0 and app.model_gateway.adapter_invocation_count == 1
    with build(tmp_path, START - timedelta(days=1)) as app:
        assert app.scheduler.tick() == "IDLE"
        assert app.repository.verify()


@pytest.mark.parametrize(
    "args",
    [
        {"seconds": 1},
        {"seconds": float("inf")},
        {"seconds": True},
        {"seconds": 60, "zone": "Europe/Paris"},
        {"seconds": 60, "missed": "ALL"},
        {"seconds": 60, "days": (3,)},
    ],
)
def test_bad_parameters(tmp_path, args):
    with build(tmp_path) as app, pytest.raises(StorageError):
        app.scheduler.create(definition("interval", **args))


@pytest.mark.parametrize("policy", ["SKIP", "COALESCE_ONE"])
def test_offline(tmp_path, policy):
    with build(tmp_path) as app:
        sid = app.scheduler.create(definition("interval", seconds=60, missed=policy))
    now = START + timedelta(days=400, seconds=49)
    with build(tmp_path, now) as app:
        s = app.scheduler
        s.tick()
        assert s.tick() == "IDLE"
        assert app.model_gateway.adapter_invocation_count == int(policy == "COALESCE_ONE")
        assert s.show(sid).next_due == (now + timedelta(seconds=11)).isoformat()
        assert 1 <= len(s.history(sid)) <= 2
        assert s.history(sid)[0].status == "SKIPPED"


@pytest.mark.parametrize(
    "stage", ["materialize", "reserve", "register", "generate", "finish", "release_host_identity"]
)
def test_shutdown(tmp_path, stage, monkeypatch):
    app = build(tmp_path)
    s = app.scheduler
    s.create(definition())
    target = {
        "register": app.run_registry,
        "generate": app.mock_model,
        "finish": app.repository,
        "release_host_identity": app.audit_log,
    }.get(stage, s)
    original = getattr(target, stage)
    entered, release = Event(), Event()

    def block(*a, **kw):
        entered.set()
        assert release.wait(45)
        return original(*a, **kw)

    monkeypatch.setattr(target, stage, block)
    with ThreadPoolExecutor(2) as pool:
        pending = pool.submit(s.tick)
        try:
            assert entered.wait(10)
            with pytest.raises(StorageError, match="WORKER_BUSY"):
                pool.submit(s.tick).result(timeout=5)
            with pytest.raises(StorageError, match="RUNTIME_BUSY"):
                app.close()
            with pytest.raises(StorageError, match="SHUTTING_DOWN"):
                s.tick()
            assert (
                "OWNER_BUSY"
                in child("sandiyudha", "--state-dir", tmp_path, "scheduler", "tick").stderr
            )
        finally:
            release.set()
        pending.result(timeout=10)
    assert app.model_gateway.adapter_invocation_count == int(
        stage in ("generate", "finish", "release_host_identity")
    )
    app.close()
    app.close()
    with build(tmp_path) as new:
        assert new.repository.verify()


def test_disable_policy_and_duplicate(tmp_path):
    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition())
        s.materialize()
        taken = s.reserve()
        assert taken and s.reserve() is None
        s.enable(sid, False)
        s.enable(sid, True)
        assert s.show(sid).revision == 3
        assert s.history(sid)[0].status == "CANCELLED"
        assert s.tick() == "IDLE"
        denied = s.create(definition())
        app.policy._allowed_agents.clear()
        assert s.tick() == "DENIED"
        assert s.history(denied)[0].status == "DENIED"
        assert not app.model_gateway.adapter_invocation_count


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE schedules SET principal='bad'",
        "UPDATE occurrences SET due='bad'",
        "UPDATE steps SET owner='bad'",
        "DELETE FROM steps",
    ],
)
def test_mutation(tmp_path, sql):
    with build(tmp_path) as app:
        app.scheduler.create(definition())
        assert app.scheduler.tick() == "SUCCEEDED"
        app.repository._db.execute(sql)
        with pytest.raises(StorageError, match="STORAGE_INTEGRITY"):
            app.repository.verify()
    with pytest.raises(StorageError):
        build(tmp_path)


@pytest.mark.parametrize(
    "kind", ["OCCURRENCE_DUE", "OCCURRENCE_RESERVED", "OCCURRENCE_ADMITTED", "MODEL_REQUEST"]
)
def test_abort(tmp_path, kind):
    with build(tmp_path) as app:
        app.scheduler.create(definition())
        db = app.repository._db
        db.create_function("target", 0, lambda: kind)
        db.execute("""CREATE TEMP TRIGGER fault BEFORE INSERT ON audit WHEN NEW.kind=target()
        BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        try:
            app.scheduler.tick()
        except StorageError as exc:
            assert "private" not in str(exc)
        assert app.model_gateway.adapter_invocation_count == 0
        assert app.repository.verify()


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ("before", "PENDING"),
        ("reserved", "RECOVERY_REQUIRED"),
        ("link", "RECOVERY_REQUIRED"),
        ("running", "INTERRUPTED"),
        ("finished", "SUCCEEDED"),
    ],
)
def test_process_death(tmp_path, point, expected):
    result = child("tests.integration.test_scheduler", tmp_path, point)
    assert result.returncode == 46, result.stderr[-300:]
    with build(tmp_path) as app:
        s = app.scheduler
        (row,) = s.list()
        (occ,) = s.history(row.id)
        assert occ.status == expected
        assert s.tick() == ("SUCCEEDED" if point == "before" else "IDLE")
        assert app.model_gateway.adapter_invocation_count == int(point == "before")
        assert len(app.repository.list_missions()) <= 1
        assert s.history(row.id)[0].id == occ.id
        assert app.repository.verify()


if __name__ == "__main__":
    with build(sys.argv[1]) as app:
        stage = sys.argv[2]
        s = app.scheduler
        s.create(definition())
        db = app.repository._db

        def die(*args, **kw):
            os._exit(46)

        if stage in ("link", "before"):
            db.create_function(
                "kill_here",
                1,
                lambda k: (
                    die()
                    if k == ("OCCURRENCE_ADMITTED" if stage == "link" else "OCCURRENCE_RESERVED")
                    else 0
                ),
            )
            db.execute(
                "CREATE TEMP TRIGGER stop BEFORE INSERT ON audit "
                "BEGIN SELECT kill_here(NEW.kind); END"
            )
        if stage == "reserved":
            app.mission_service.execute = die
        if stage == "running":
            app.mock_model.generate = die
        if stage == "finished":
            finish = app.repository.finish

            def stop(*a, **kw):
                finish(*a, **kw)
                die()

            app.repository.finish = stop
        s.tick()


def test_pending_before_offline_coalesces_only_once(tmp_path):
    with build(tmp_path) as app:
        sid = app.scheduler.create(definition("interval", seconds=60, missed="COALESCE_ONE"))
        app.scheduler.materialize()
    with build(tmp_path, START + timedelta(hours=2)) as app:
        for _ in range(4):
            app.scheduler.tick()
        assert app.model_gateway.adapter_invocation_count == 1
        assert app.scheduler.history(sid)[-1].due == (START + timedelta(hours=2)).isoformat()


def test_policy_revoked_at_registration(tmp_path, monkeypatch):
    with build(tmp_path) as app:
        original = app.run_registry.register

        def revoke(**kwargs):
            run = original(**kwargs)
            app.policy._allowed_agents.clear()
            return run

        monkeypatch.setattr(app.run_registry, "register", revoke)
        app.scheduler.create(definition())
        assert app.scheduler.tick() == "DENIED"
        assert not app.repository.list_missions()
        assert app.model_gateway.adapter_invocation_count == 0


def test_stale_claim_and_key_cannot_bypass(tmp_path):
    from sandiyudha.runtime.mission_service import MissionAdmissionError

    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition())
        s.materialize()
        claim = s.reserve()
        s.enable(sid, False)
        for arg in (claim, None):
            with pytest.raises(MissionAdmissionError):
                app.mission_service.execute(
                    "synthetic", claim.agent, {}, idempotency_key=claim.key, claim=arg
                )
        assert not app.model_gateway.adapter_invocation_count


def test_deferral_keeps_identity(tmp_path, monkeypatch):
    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition())
        original = app.mock_model.generate
        entered, release = Event(), Event()

        def block(*args, **kw):
            entered.set()
            assert release.wait(15)
            return original(*args, **kw)

        monkeypatch.setattr(app.mock_model, "generate", block)
        with ThreadPoolExecutor(1) as pool:
            manual = pool.submit(app.mission_service.execute, "synthetic", "demo.echo", {})
            try:
                assert entered.wait(5)
                assert s.tick() == "IDLE"
                before = app.repository._db.execute("SELECT id,key FROM occurrences").fetchone()
                assert s.history(sid)[0].status == "DEFERRED"
            finally:
                release.set()
            assert manual.result().is_success
        assert s.tick() == "IDLE"
        s.clock = lambda: START + timedelta(seconds=5)
        assert s.tick() == "SUCCEEDED"
        assert (
            app.repository._db.execute("""SELECT q.id,i.key FROM queue q JOIN idempotency i
          ON q.mission=i.mission""").fetchone()
            == before
        )


def test_rollover_and_capacity(tmp_path):
    from sandiyudha.runtime.scheduler import CAPACITY, QUEUE, Schedule

    then = datetime(2024, 12, 31, 17, tzinfo=UTC)
    with build(tmp_path, then) as app:
        s = app.scheduler
        sid = s.create(Schedule("daily", then, zone="Asia/Jakarta"))
        for _ in range(CAPACITY - 1):
            s.create(Schedule("once", then))
        with pytest.raises(StorageError, match="CAPACITY"):
            s.create(Schedule("once", then))
        for _ in range(4):
            s.materialize()
        assert sum(r.pending for r in s.list()) == QUEUE
        assert app.repository.verify()
        assert s.show(sid).enabled


def test_midnight_without_drift(tmp_path):
    from sandiyudha.runtime.scheduler import Schedule

    start = datetime(2024, 12, 31, 0, tzinfo=UTC)
    with build(tmp_path, start + timedelta(seconds=25)) as app:
        sid = app.scheduler.create(Schedule("daily", start))
        assert app.scheduler.tick() == "SUCCEEDED"
        assert app.scheduler.show(sid).next_due == "2025-01-01T00:00:00+00:00"


def test_foreground_wait_and_close(tmp_path, monkeypatch):
    app = build(tmp_path)
    s = app.scheduler
    reached = Event()
    original = s.stop.wait

    def signal(timeout):
        reached.set()
        return original(timeout)

    monkeypatch.setattr(s.stop, "wait", signal)
    with ThreadPoolExecutor(1) as pool:
        loop = pool.submit(s.run)
        assert reached.wait(5)
        with pytest.raises(StorageError, match="RUNTIME_BUSY"):
            app.close()
        loop.result(timeout=5)
    app.close()
    with build(tmp_path) as app:
        assert "SCHEDULER_SHUTDOWN" in app.repository.events()


def test_upgrade_from_v3(tmp_path):
    from tests.integration.test_durable import execute, revert_v4

    with build(tmp_path) as app:
        assert execute(app).is_success
        before = app.repository.events()
        rows = app.repository.list_missions()
        revert_v4(app.repository._db)
    with build(tmp_path) as app:
        assert app.repository.events() == before
        assert app.repository.list_missions() == rows
        assert app.repository._db.execute("PRAGMA user_version").fetchone() == (4,)
        assert app.scheduler.tick() == "IDLE"


def test_busy_scheduled_worker_cannot_overlap_manual_execution(tmp_path, monkeypatch):
    from sandiyudha.runtime.mission_service import MissionAdmissionError

    with build(tmp_path) as app:
        app.scheduler.create(definition())
        original = app.mock_model.generate
        entered, release = Event(), Event()

        def block(*args, **kw):
            if not entered.is_set():
                entered.set()
                assert release.wait(10)
            return original(*args, **kw)

        monkeypatch.setattr(app.mock_model, "generate", block)
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(app.scheduler.tick)
            try:
                assert entered.wait(5)
                with pytest.raises(MissionAdmissionError, match="WORKER_BUSY"):
                    app.mission_service.execute("synthetic", "demo.echo", {})
            finally:
                release.set()
            assert future.result() == "SUCCEEDED"
        assert app.model_gateway.adapter_invocation_count == 1


def test_cli_invalid_data_redacted(tmp_path):
    result = child(
        "sandiyudha",
        "--state-dir",
        tmp_path,
        "schedules",
        "create",
        "once",
        "2099-12-31T00:00:00",
        "--prompt",
        "private_marker",
    )
    assert result.returncode and "private_marker" not in result.stderr + result.stdout


def test_disable_admitted_work_requests_cancellation(tmp_path, monkeypatch):
    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition())
        entered, release = Event(), Event()
        original = app.mock_model.generate

        def block(*a, **kw):
            entered.set()
            assert release.wait(10)
            return original(*a, **kw)

        monkeypatch.setattr(app.mock_model, "generate", block)
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(s.tick)
            try:
                assert entered.wait(5)
                s.enable(sid, False)
                assert not pending.done()
            finally:
                release.set()
            assert pending.result() == "CANCELLED"
        assert s.history(sid)[0].status == "CANCELLED"
        assert s.tick() == "IDLE"


def test_profile_change_does_not_fall_back(tmp_path):
    with build(tmp_path) as app:
        sid = app.scheduler.create(definition())
        app.scheduler.profile = "reversible"
        assert app.scheduler.tick() == "DENIED"
        assert app.scheduler.history(sid)[0].status == "DENIED"
        assert not app.repository.list_missions()


def test_scheduler_blob_mutation_fails_safely(tmp_path):
    with build(tmp_path) as app:
        app.scheduler.create(definition())
        app.repository._db.execute("UPDATE schedules SET agent=zeroblob(64)")
        with pytest.raises(StorageError, match="STORAGE_INTEGRITY"):
            app.scheduler.tick()
        assert not app.model_gateway.adapter_invocation_count


def test_cli_foreground_sigint(tmp_path, monkeypatch):
    import signal
    from argparse import Namespace

    from sandiyudha import cli

    app = build(tmp_path)
    sid = app.scheduler.create(definition())
    monkeypatch.setattr(cli, "compose", lambda **kw: app)
    original = app.mock_model.generate
    entered, release = Event(), Event()
    observed = []

    def block(*args, **kwargs):
        signal.raise_signal(signal.SIGINT)
        signal.raise_signal(signal.SIGINT)
        entered.set()
        assert release.wait(20)
        return original(*args, **kwargs)

    monkeypatch.setattr(app.mock_model, "generate", block)

    def inspect():
        try:
            assert entered.wait(10)
            (row,) = app.repository.list_missions()
            observed.append(app.run_registry.get(row.run_id).limit_enforcer.is_cancelled)
            other = child("sandiyudha", "--state-dir", tmp_path, "scheduler", "tick")
            assert other.returncode and "OWNER_BUSY" in other.stderr
            with pytest.raises(StorageError, match="SHUTTING_DOWN"):
                app.scheduler.tick()
        finally:
            release.set()

    old = signal.getsignal(signal.SIGINT)
    with ThreadPoolExecutor(1) as pool:
        observer = pool.submit(inspect)
        assert (
            cli.cmd_scheduler(Namespace(command="scheduler", action="run", state_dir=tmp_path)) == 0
        )
        observer.result()
    assert signal.getsignal(signal.SIGINT) == old
    app.close()
    assert observed == [True]
    assert not app.run_registry.active_count
    with build(tmp_path) as new:
        assert new.scheduler.history(sid)[0].status == "CANCELLED"
        assert new.scheduler.tick() == "IDLE" and new.model_gateway.adapter_invocation_count == 0
        assert new.repository.verify()


def test_stop_is_scoped_to_scheduled_call(tmp_path, monkeypatch):
    from sandiyudha.runtime.mission_service import MissionAdmissionError

    with build(tmp_path) as app:
        app.scheduler.create(definition())
        assert app.scheduler.tick() == "SUCCEEDED"
        (first,) = app.repository.list_missions()
        previous = app.run_registry.get(first.run_id)
        original = app.mock_model.generate

        def stop_during_manual_call(*args, **kwargs):
            app.scheduler.stop.notify()
            return original(*args, **kwargs)

        monkeypatch.setattr(app.mock_model, "generate", stop_during_manual_call)
        assert app.mission_service.execute("synthetic", "demo.echo", {}).is_success
        assert not previous.limit_enforcer.is_cancelled
        with pytest.raises(MissionAdmissionError, match="SHUTTING_DOWN"):
            app.mission_service.execute("synthetic", "demo.echo", {})
    with build(tmp_path) as new:
        new.scheduler.create(definition())
        assert new.scheduler.tick() == "SUCCEEDED"
        assert new.model_gateway.adapter_invocation_count == 1


def test_unavailable_admission_clock(tmp_path):
    from sandiyudha.runtime.mission_service import MissionAdmissionError

    with build(tmp_path) as app:
        s = app.scheduler
        sid = s.create(definition())
        s.materialize()
        claim = s.reserve()
        observed = []

        def unavailable():
            observed.append(app.repository._db.in_transaction)
            raise ValueError("private_failure")

        s.clock = unavailable
        with pytest.raises(MissionAdmissionError, match=r"^SCHEDULE_DENIED$"):
            app.mission_service.execute(
                "synthetic", claim.agent, {}, claim=claim, idempotency_key=claim.key
            )
        assert observed == [True]
        assert s.history(sid)[0].status == "DENIED"
        assert not app.repository.list_missions() and not app.model_gateway.adapter_invocation_count
        assert app.repository.events().count("OCCURRENCE_DENIED") == 1
