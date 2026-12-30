"""F2-A invariants against real files and independent interpreters."""

import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.knowledge.durable import StorageError
from sandiyudha.runtime.mission_service import MissionAdmissionError, MissionDenied


def child(*args):
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", *map(str, args)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def execute(app, key=None):
    return app.mission_service.execute("synthetic", "demo.echo", {}, idempotency_key=key)


def store(path):
    from sandiyudha.knowledge.durable import SQLiteRepository

    return SQLiteRepository(path)


def test_restart_and_terminal(tmp_path):
    key = uuid4().hex
    with compose(state_dir=tmp_path) as app:
        outcome = execute(app, key)
        assert outcome.is_success
        mid = outcome.mission.mission_id
        with pytest.raises(MissionAdmissionError, match="DUPLICATE"):
            execute(app, key)
        with pytest.raises(Exception, match="INVALID_TRANSITION"):
            app.repository.finish(outcome.context.run_id, "RUNNING")
        assert app.repository.show(mid).status == "SUCCEEDED"
        assert "TRANSITION_DENIED" in app.repository.events()
    with compose(state_dir=tmp_path) as app:
        assert not app.run_registry.is_registered(outcome.context.run_id)
        assert app.repository.show(mid).status == "SUCCEEDED"
        with pytest.raises(MissionAdmissionError, match="DUPLICATE"):
            execute(app, key)
        assert app.model_gateway.adapter_invocation_count == 0
        assert app.repository.verify()
    for args in [("missions", "list"), ("missions", "show", mid), ("audit", "verify"), ("doctor",)]:
        result = child("sandiyudha", "--state-dir", tmp_path, *args)
        assert result.returncode == 0
        assert (mid if args[0] == "missions" else "OK") in result.stdout
        assert "Hello from" not in result.stdout


def test_concurrent_duplicate_and_owner(tmp_path):
    key = uuid4().hex
    with compose(state_dir=tmp_path) as app:

        def submit(_):
            try:
                return execute(app, key).is_success
            except MissionAdmissionError as exc:
                assert exc.reason_code == "DUPLICATE"
                return False

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(submit, range(2))) == [False, True]
        assert app.model_gateway.adapter_invocation_count == 1
        result = child("sandiyudha", "--state-dir", tmp_path, "missions", "list")
        assert result.returncode and "OWNER_BUSY" in result.stderr
        assert not app.run_registry.active_count


@pytest.mark.parametrize("defect", ["future", "schema", "audit", "corrupt", "migration"])
def test_invalid_storage(tmp_path, defect):
    with compose(state_dir=tmp_path) as app:
        assert execute(app).is_success
    db = tmp_path / "runtime.sqlite3"
    if defect == "corrupt":
        db.write_bytes(b"private_corruption")
    else:
        conn = sqlite3.connect(db)
        with conn:
            if defect == "future":
                conn.execute("PRAGMA user_version=99")
            if defect == "schema":
                conn.execute("DROP TABLE transitions")
            if defect == "audit":
                conn.execute("UPDATE audit SET kind='MODEL_FAILED' WHERE seq=1")
            if defect == "migration":
                conn.execute("DELETE FROM migrations")
        conn.close()
    result = child("sandiyudha", "--state-dir", tmp_path, "audit", "verify")
    assert result.returncode and "STORAGE_" in result.stderr
    assert "private_corruption" not in result.stderr and str(tmp_path) not in result.stderr
    assert db.exists()


def test_invalid_paths(tmp_path):
    bad = tmp_path / "private_name"
    bad.write_text("secret")
    for path in [bad, tmp_path / "OneDrive" / "state", tmp_path / ".." / "unsafe"]:
        with pytest.raises(Exception, match=r"^STORAGE_PATH$"):
            store(path)
    if os.name == "posix":
        link = tmp_path / "link"
        link.symlink_to(tmp_path)
        with pytest.raises(Exception, match=r"^STORAGE_PATH$"):
            store(link)
        public = tmp_path / "public"
        public.mkdir()
        public.chmod(0o755)
        with pytest.raises(Exception, match=r"^STORAGE_PATH$"):
            store(public)
        (tmp_path / "runtime.sqlite3-wal").symlink_to(bad)
        with pytest.raises(Exception, match=r"^STORAGE_PATH$"):
            store(tmp_path)
    assert bad.read_text() == "secret"


def test_locked_and_failed_admission(tmp_path):
    key = uuid4().hex
    with compose(state_dir=tmp_path) as app:
        conn = sqlite3.connect(tmp_path / "runtime.sqlite3")
        conn.execute("BEGIN IMMEDIATE")
        with pytest.raises(MissionAdmissionError, match="STORAGE_"):
            execute(app, key)
        conn.rollback()
        conn.close()
        db = app.repository._db
        db.execute("""CREATE TEMP TRIGGER abort_admit BEFORE INSERT ON attempts
                    BEGIN SELECT RAISE(ABORT,'private_error'); END""")
        with pytest.raises(MissionAdmissionError, match=r"^STORAGE_WRITE$"):
            execute(app, key)
        assert not app.repository.list_missions()
        assert app.model_gateway.adapter_invocation_count == 0
        db.execute("DROP TRIGGER abort_admit")
        assert execute(app, key).is_success
        assert "STORAGE_FAILURE" in app.repository.events()


def test_full_disk_and_synthetic_boundary(tmp_path):
    with compose(state_dir=tmp_path) as app:
        with pytest.raises(MissionDenied):
            app.mission_service.execute("private_goal", "demo.echo", {"text": "private_input"})
        db = app.repository._db
        db.execute("PRAGMA max_page_count=1")
        db.execute("""CREATE TEMP TRIGGER full BEFORE INSERT ON missions
                     BEGIN INSERT INTO migrations VALUES(3,zeroblob(1048576)); END""")
        with pytest.raises(MissionAdmissionError, match="STORAGE_WRITE"):
            execute(app)
        assert app.model_gateway.adapter_invocation_count == 0
        assert not app.repository.list_missions()


def test_metadata_backends(tmp_path):
    from sandiyudha.knowledge.durable import MemoryRepository

    for repo in [MemoryRepository(), store(tmp_path)]:
        with compose(repository=repo) as app:
            assert execute(app).is_success
            assert repo.list_missions()[0].delivery == "NOT_ATTEMPTED"
            assert repo.verify()


def revert_v5(db):
    db.execute("DROP TABLE approval_events")
    db.execute("DROP TABLE proposals")
    db.execute("DELETE FROM migrations WHERE version=5")
    db.execute("PRAGMA user_version=4")


def revert_v4(db):
    revert_v5(db)
    db.execute("DROP VIEW definitions")
    db.execute("DROP VIEW queue")
    db.execute("DROP TABLE steps")
    db.execute("DROP TABLE occurrences")
    db.execute("DROP TABLE schedules")
    db.execute("DELETE FROM migrations WHERE version=4")
    db.execute("PRAGMA user_version=3")


def test_migration_preserves_attempt_and_rolls_back_crash(tmp_path):
    with compose(state_dir=tmp_path) as app:
        assert execute(app).is_success
        (row,) = app.repository.list_missions()
        before = app.repository.events()
    # Construct the v1 layout and interrupt the next DDL transaction in a child.
    db = tmp_path / "runtime.sqlite3"
    c = sqlite3.connect(db)
    with c:
        revert_v4(c)
        c.execute("DROP INDEX IF EXISTS unfinished")
        c.execute("DELETE FROM migrations WHERE version>=2")
        c.execute("PRAGMA user_version=1")
    c.close()
    crash = subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-c",
            "import sqlite3,os,sys; c=sqlite3.connect(sys.argv[1]); c.execute('BEGIN IMMEDIATE'); "
            "c.execute('CREATE INDEX unfinished ON attempts(ended)'); "
            "c.execute('PRAGMA user_version=2'); os._exit(51)",
            str(db),
        ],
        check=False,
        timeout=30,
    )
    assert crash.returncode == 51
    with compose(state_dir=tmp_path) as app:
        assert app.repository._db.execute("PRAGMA user_version").fetchone() == (5,)
        assert app.repository.show(row.mission_id) == row and app.repository.events() == before


def test_live_owner_retains_running_attempt(tmp_path):
    with compose(state_dir=tmp_path) as app:
        mid, run, key = [uuid4().hex for _ in range(3)]
        app.repository.admit(mid, run, "demo.echo", "local_cli_user", "F0-2024-001", "mock", key)
        other = child("sandiyudha", "--state-dir", tmp_path, "audit", "verify")
        assert other.returncode == 1 and "OWNER_BUSY" in other.stderr
        assert app.repository.show(mid).status == "RUNNING"
        assert "RECOVERY" not in app.repository.events()
        with pytest.raises(Exception, match="EVIDENCE_INCOMPLETE"):
            app.repository.finish(run, "SUCCEEDED")
    with compose(state_dir=tmp_path) as app:
        assert app.repository.show(mid).status == "INTERRUPTED"
        assert app.repository.events().count("RECOVERY") == 1


def test_reject_corrupted_projection_and_chain(tmp_path):
    with compose(state_dir=tmp_path) as app:
        assert execute(app).is_success
        db = app.repository._db
        db.execute("UPDATE missions SET status='RUNNING'")
        with pytest.raises(Exception, match="STORAGE_INTEGRITY"):
            app.repository.verify()


def test_denied_agent_never_persists_claim(tmp_path):
    with compose(state_dir=tmp_path) as app:
        outcome = app.mission_service.execute("synthetic", "private_bad_agent", {})
        assert not outcome.is_success and not app.model_gateway.adapter_invocation_count
        assert "POLICY_DENIED" in app.repository.events()
        for p in tmp_path.glob("runtime.sqlite3*"):
            assert b"private_bad_agent" not in p.read_bytes()


def test_unavailable_path_and_empty_file(tmp_path):
    private = tmp_path / "runtime.sqlite3"
    private.touch(mode=0o600)
    with pytest.raises(Exception, match="STORAGE_SCHEMA"):
        store(tmp_path)
    assert private.stat().st_size == 0


def test_key_is_opaque_host_id(tmp_path):
    with compose(state_dir=tmp_path) as app:
        with pytest.raises(MissionAdmissionError, match="INVALID_ADMISSION"):
            execute(app, "private_key_text")
        assert not app.model_gateway.adapter_invocation_count
        for p in tmp_path.glob("runtime.sqlite3*"):
            assert b"private_key_text" not in p.read_bytes()


def test_missing_audit_binding_prevents_dispatch(tmp_path, monkeypatch):
    with compose(state_dir=tmp_path) as app:
        monkeypatch.setattr(app.audit_log, "bind_host_identity", lambda *args: None)
        assert not execute(app).is_success
        assert app.model_gateway.adapter_invocation_count == 0


def test_direct_cli_and_owner_release(tmp_path):
    key = uuid4().hex
    args = ("sandiyudha", "--state-dir", tmp_path, "mission", "demo", "--idempotency-key", key)
    first = child(*args)
    assert first.returncode == 0 and "SUCCEEDED" in first.stdout
    assert "Hello from" not in first.stdout
    second = child(*args)
    assert second.returncode == 1 and "DUPLICATE" in second.stderr
    empty = child(*args[:-1], "")
    assert empty.returncode == 1 and "INVALID_ADMISSION" in empty.stderr


@pytest.mark.parametrize("end", ["TIMED_OUT", "CANCELLED"])
def test_durable_limits(tmp_path, end, monkeypatch):
    with compose(state_dir=tmp_path) as app:
        register = app.run_registry.register

        def reserve(**kwargs):
            run = register(**kwargs)
            if end == "CANCELLED":
                run.limit_enforcer.cancel()
            else:
                run.limit_enforcer._start_time -= 1000
            return run

        monkeypatch.setattr(app.run_registry, "register", reserve)
        assert not execute(app).is_success
        assert app.repository.list_missions()[0].status == end
        assert not app.model_gateway.adapter_invocation_count


def test_sqlite_owner_crash_without_sdk(tmp_path):
    key = uuid4().hex
    result = child("tests.integration.test_durable", tmp_path, key)
    assert result.returncode == 42
    with compose(state_dir=tmp_path) as app:
        (row,) = app.repository.list_missions()
        assert row.status == "INTERRUPTED" and row.ended
        evidence = app.repository._db.execute(
            "SELECT at FROM audit WHERE kind IN ('INTERRUPTED','RECOVERY')"
        ).fetchall()
        assert evidence == [(row.ended,), (row.ended,)]
        with pytest.raises(MissionAdmissionError, match="DUPLICATE"):
            execute(app, key)
        assert not app.run_registry.is_registered(row.run_id)
        assert app.repository.verify() and not app.model_gateway.adapter_invocation_count


if __name__ == "__main__":
    with compose(state_dir=sys.argv[1]) as runtime:
        runtime.mock_model.generate = lambda *_: os._exit(42)
        execute(runtime, sys.argv[2])


def test_transition_history_and_directory_permissions(tmp_path):
    with compose(state_dir=tmp_path) as app:
        execute(app)
        app.repository._db.execute("DELETE FROM transitions WHERE current='ADMITTED'")
        with pytest.raises(StorageError, match="STORAGE_INTEGRITY"):
            app.repository.verify()


if os.name == "posix":

    def test_inaccessible_directory(tmp_path):
        tmp_path.chmod(0)
        try:
            with pytest.raises(StorageError, match="STORAGE_PATH"):
                store(tmp_path)
        finally:
            tmp_path.chmod(0o700)


@pytest.mark.parametrize("point", ["register", "generate", "cancel", "release_host_identity"])
def test_shutdown_holds_owner_until_return(tmp_path, point, monkeypatch):
    from threading import Event

    entered, release = Event(), Event()
    app = compose(state_dir=tmp_path)
    cancel = point == "cancel"
    if cancel:
        point = "generate"
    target = {
        "register": app.run_registry,
        "generate": app.mock_model,
        "release_host_identity": app.audit_log,
    }[point]
    original = getattr(target, point)

    def block(*args, **kwargs):
        entered.set()
        assert release.wait(30)
        return original(*args, **kwargs)

    monkeypatch.setattr(target, point, block)
    with ThreadPoolExecutor(2) as pool:
        pending = pool.submit(execute, app)
        try:
            assert entered.wait(10)
            if cancel:
                (row,) = app.repository.list_missions()
                app.run_registry.get(row.run_id).limit_enforcer.cancel()
            with pytest.raises(StorageError, match="RUNTIME_BUSY"):
                app.close()
            other = child("sandiyudha", "--state-dir", tmp_path, "missions", "list")
            assert other.returncode and "OWNER_BUSY" in other.stderr
            with pytest.raises(MissionAdmissionError, match="SHUTTING_DOWN"):
                pool.submit(execute, app).result(timeout=3)
            with pytest.raises(StorageError, match="RUNTIME_BUSY"):
                app.close()
        finally:
            release.set()
        assert pending.result(timeout=10).is_success != cancel
    assert app.model_gateway.adapter_invocation_count == 1
    app.close()
    app.close()
    other = child("sandiyudha", "--state-dir", tmp_path, "missions", "list")
    expected = "CANCELLED" if cancel else "SUCCEEDED"
    assert other.returncode == 0 and other.stdout.count(expected) == 1


@pytest.mark.parametrize(
    "mutation",
    [
        "UPDATE transitions SET at='changed' WHERE current='ADMITTED'",
        "UPDATE deliveries SET at='changed'",
        "UPDATE attempts SET ended='changed'",
        "UPDATE attempts SET started='changed'",
    ],
)
def test_time_integrity(tmp_path, mutation):
    with compose(state_dir=tmp_path) as app:
        assert execute(app).is_success
        app.repository._db.execute(mutation)
        with pytest.raises(StorageError, match="STORAGE_INTEGRITY"):
            app.repository.verify()
    with pytest.raises(StorageError, match="STORAGE_INTEGRITY"):
        store(tmp_path)


def test_v2_failure_reclassified_once(tmp_path):
    from sandiyudha.contracts.events import EventType

    mid, run, key = [uuid4().hex for _ in range(3)]
    with compose(state_dir=tmp_path) as app:
        repo = app.repository
        repo.admit(mid, run, "demo.echo", "local_cli_user", "F0-2024-001", "mock", key)
        repo.record(run, EventType.LOCAL_DELIVERY_STARTED)
        repo.record(run, EventType.LOCAL_DELIVERY_FAILED)
        repo.finish(run, "FAILED")
        history = repo.events()
        assert repo.show(mid).delivery == "FAILED"
    with compose(state_dir=tmp_path) as app:
        assert app.repository.show(mid).delivery == "FAILED"
        db = app.repository._db
        revert_v4(db)
        db.execute("DELETE FROM migrations WHERE version=3")
        db.execute("PRAGMA user_version=2")
        db.execute("UPDATE transitions SET at='legacy'")
        db.execute("UPDATE deliveries SET at='legacy'")
        db.execute("UPDATE attempts SET ended='legacy'")
    for _ in range(2):
        with compose(state_dir=tmp_path) as app:
            assert app.repository.events() == [*history, "DELIVERY_UNCERTAIN"]
            assert app.repository.show(mid).delivery == "UNCERTAIN"
            assert app.repository.show(mid).ended != "legacy"
            assert app.model_gateway.adapter_invocation_count == 0
