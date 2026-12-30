"""Real subprocess, installed SDK, governed loopback and recovery."""

import json
import os
import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from sandiyudha.agents.demo.protected_proxy import PROTECTED_PROXY_AGENT_ID
from sandiyudha.bootstrap import compose
from sandiyudha.runtime.mission_service import MissionAdmissionError
from tests.integration.test_durable import child
from tests.integration.test_protected_http_mission import (
    completion,
    http_endpoint,
    protected_proxy_config,
)

MODULE = "tests.integration.test_durable_sdk"


def worker(path, url, fault, key):
    # Capture actual key and ciphertext bytes only inside this disposable test process.
    import secrets

    from sandiraksa.sdk import EphemeralMappingStore

    from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope

    scheduled = fault.startswith("scheduled_")
    fault = fault.removeprefix("scheduled_")
    random_bytes = secrets.token_bytes
    private = []

    def generate(size=None):
        data = random_bytes(size)
        if size == 32:
            private.append(data)
        return data

    clear = EphemeralMappingStore.clear

    def inspect_clear(self):
        for mapping in self._mappings.values():
            private.extend((mapping.encrypted_value, mapping.token_id.encode()))
        clear(self)

    secrets.token_bytes = generate
    EphemeralMappingStore.clear = inspect_clear
    cfg = protected_proxy_config(url, api_key="synthetic-test-key")
    cfg = replace(cfg, privacy=replace(cfg.privacy, mode="reversible"))

    if fault == "protection":
        cfg = replace(
            cfg,
            privacy=replace(
                cfg.privacy, sandiraksa=replace(cfg.privacy.sandiraksa, max_input_bytes=5)
            ),
        )

    def sink(value):
        assert value == "synthetic.person@test.local"
        if fault == "early_raise":
            raise RuntimeError("private_failure")
        print("DELIVERED", flush=True)
        if fault == "shutdown":
            from sandiyudha.knowledge.durable import StorageError

            with pytest.raises(StorageError, match="RUNTIME_BUSY"):
                app.close()
            other = child("sandiyudha", "--state-dir", path, "missions", "list")
            assert other.returncode and "OWNER_BUSY" in other.stderr
        if fault == "negative":
            return False
        if fault == "uncertain":
            os._exit(47)
        if fault == "delivery_failure":
            raise RuntimeError("private_failure")

    with compose(cfg, local_sink=None if fault == "unauthorized" else sink, state_dir=path) as app:
        db = app.repository._db
        if fault == "audit":
            db.execute("""CREATE TEMP TRIGGER block BEFORE INSERT ON audit
            WHEN NEW.kind='MODEL_REQUEST' BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        if fault == "admission":
            db.execute("""CREATE TEMP TRIGGER block BEFORE INSERT ON idempotency
            BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        if fault == "terminal":
            db.execute("""CREATE TEMP TRIGGER block BEFORE INSERT ON audit
            WHEN NEW.kind='SUCCEEDED' BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        if fault == "before_callback":
            db.execute("""CREATE TEMP TRIGGER block BEFORE UPDATE ON deliveries
            WHEN NEW.status='STARTED' BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        if fault == "receipt":
            db.execute("""CREATE TEMP TRIGGER block BEFORE UPDATE ON deliveries
            WHEN NEW.status='COMPLETED' BEGIN SELECT RAISE(ABORT,'private_failure'); END""")
        if fault == "cleanup":

            def fail(self):
                raise RuntimeError("private_failure")

            ReversiblePrivacyScope.close = fail
        if fault == "running":

            def crash(self, *args, **kwargs):
                os._exit(46)

            EphemeralMappingStore.store_or_get = crash
        if scheduled:
            from tests.integration.test_scheduler import START, definition

            scheduler = app.scheduler
            now = START - timedelta(seconds=1)
            scheduler.clock = lambda: now
            if not scheduler.list():
                scheduler.create(definition("interval", seconds=60))
                assert scheduler.tick() == "IDLE"
            if fault == "finished":
                finish = app.repository.finish

                def terminate(*args, **kw):
                    finish(*args, **kw)
                    os._exit(48)

                app.repository.finish = terminate
            now = START + timedelta(seconds=int(key))
            print(scheduler.tick())
            assert app.repository.verify()
        else:
            try:
                outcome = app.mission_service.execute(
                    "synthetic", PROTECTED_PROXY_AGENT_ID, {}, idempotency_key=key
                )
            except MissionAdmissionError as exc:
                print(exc.reason_code)
                return
        assert not app.run_registry.active_count
        if not scheduled:
            print("SUCCESS" if outcome.is_success else "UNSUCCESSFUL")
        if fault == "ok" and (not scheduled or private):
            assert len(private) >= 4
            assert {"runtime.sqlite3", "runtime.sqlite3-wal", "runtime.sqlite3-shm"} <= {
                f.name for f in path.iterdir()
            }
        audit = repr((app.audit_log.get_all_events(), app.repository.events())).encode()
        for file in path.glob("runtime.sqlite3*"):
            check_bytes(file)
            data = file.read_bytes() + audit
            if any(v in data or v.hex().encode() in data for v in private):
                raise AssertionError("private bytes in metadata")
        assert b"[[SR_" not in audit and b"private_failure" not in audit
        print("LIVE_FILES", flush=True)


def check_bytes(file):
    raw = file.read_bytes()
    for marker in (
        b"synthetic.person",
        b"3171231505950001",
        b"628123456789",
        b"[[SR_",
        b"User profile",
        b"synthetic-test-key",
        b"private_failure",
        b"encrypted_value",
        b"_scope_key",
        b"Please verify",
        b"Hello from",
    ):
        assert marker not in raw
    if os.name == "posix":
        assert file.stat().st_mode & 0o077 == 0


def protected_reply(raw):
    from sandiraksa.sdk import REVERSIBLE_TOKEN_PATTERN

    messages = json.loads(raw)["messages"]
    assert len(messages) == 3
    assert all(REVERSIBLE_TOKEN_PATTERN.search(msg["content"]) for msg in messages)
    assert all(v not in raw for v in (b"synthetic.person", b"3171231505950001", b"+628123456789"))
    token = next(
        m[0]
        for m in REVERSIBLE_TOKEN_PATTERN.finditer(messages[0]["content"])
        if "EMAIL" in m["type"]
    )
    return json.dumps(completion(content=token)).encode()


@pytest.mark.parametrize(
    ("fault", "requests", "effects", "delivery"),
    [
        ("ok", 1, 1, "COMPLETED"),
        ("shutdown", 1, 1, "COMPLETED"),
        ("running", 0, 0, "NOT_ATTEMPTED"),
        ("uncertain", 1, 1, "UNCERTAIN"),
        ("audit", 0, 0, "NOT_ATTEMPTED"),
        ("protection", 0, 0, "NOT_ATTEMPTED"),
        ("unauthorized", 1, 0, "NOT_ATTEMPTED"),
        ("admission", 0, 0, None),
        ("terminal", 1, 1, "COMPLETED"),
        ("receipt", 1, 1, "UNCERTAIN"),
        ("cleanup", 1, 1, "COMPLETED"),
        ("delivery_failure", 1, 1, "UNCERTAIN"),
        ("early_raise", 1, 0, "UNCERTAIN"),
        ("negative", 1, 1, "UNCERTAIN"),
        ("before_callback", 1, 0, "NOT_ATTEMPTED"),
    ],
)
def test_durable_http(tmp_path, fault, requests, effects, delivery):
    key = uuid4().hex

    with http_endpoint(body=protected_reply) as (url, calls):
        result = child(MODULE, tmp_path, url, fault, key)
        assert result.returncode == {"running": 46, "uncertain": 47}.get(fault, 0), result.stderr[
            -700:
        ]
        assert result.stdout.count("DELIVERED") == effects
        assert ("SUCCESS" in result.stdout.splitlines()) == (fault in ("ok", "shutdown"))
        assert len(calls) == requests
        for file in tmp_path.glob("runtime.sqlite3*"):
            check_bytes(file)
        with compose(state_dir=tmp_path) as app:
            repo = app.repository
            assert repo.verify() and app.run_registry.total_count == 0
            if delivery is None:
                assert not repo.list_missions()
                return
            (row,) = repo.list_missions()
            assert row.delivery == delivery
            assert (row.status == "SUCCEEDED") == (fault in ("ok", "shutdown"))
            if fault in ("running", "uncertain"):
                assert row.status == "INTERRUPTED" and "RECOVERY" in repo.events()
            if fault == "protection":
                assert "PRIVACY_DENIED" in repo.events()
            if fault == "ok":
                assert "LIVE_FILES" in result.stdout
                for kind in (
                    "RESTORATION_AUTHORIZED",
                    "RESTORATION_COMPLETED",
                    "LOCAL_DELIVERY_COMPLETED",
                    "PRIVACY_CLEANED",
                ):
                    assert kind in repo.events()
            with pytest.raises(MissionAdmissionError, match="CONFLICT"):
                app.mission_service.execute("synthetic", "demo.echo", {}, idempotency_key=key)
        restarted = child(MODULE, tmp_path, url, "ok", key)
        assert restarted.returncode == 0 and "DUPLICATE" in restarted.stdout
        assert "DELIVERED" not in restarted.stdout and len(calls) == requests
        inspection = child(
            "sandiyudha", "--state-dir", tmp_path, "missions", "show", row.mission_id
        )
        assert delivery in inspection.stdout and row.status in inspection.stdout
        for output in (result, restarted, inspection):
            for marker in ("synthetic.person", "private_failure", "[[SR_", "synthetic-test-key"):
                assert marker not in output.stdout + output.stderr


@pytest.mark.parametrize(
    "fault",
    [
        "ok",
        "uncertain",
        "negative",
        "audit",
        "shutdown",
        "admission",
        "protection",
        "running",
        "finished",
        "receipt",
    ],
)
def test_scheduled_http(tmp_path, fault):
    with http_endpoint(body=protected_reply) as (url, calls):

        def cycle(name, offset, effects, code=0):
            result = child(MODULE, tmp_path, url, "scheduled_" + name, str(offset))
            assert result.returncode == code, result.stderr[-300:]
            assert result.stdout.count("DELIVERED") == effects
            for marker in ("synthetic.person", "[[SR_", "private_failure", "synthetic-test-key"):
                assert marker not in result.stdout + result.stderr
            return result.stdout

        count = int(fault not in ("audit", "admission", "protection", "running"))
        first = cycle(
            fault, 0, count, {"uncertain": 47, "running": 46, "finished": 48}.get(fault, 0)
        )
        for file in tmp_path.glob("runtime.sqlite3*"):
            check_bytes(file)
        assert len(calls) == count
        if fault == "ok":
            assert "LIVE_FILES" in first and "SUCCEEDED" in first
        assert "IDLE" in cycle("ok", 0, 0) and len(calls) == count
        with compose(state_dir=tmp_path) as app:
            (sched,) = app.scheduler.list()
            (occ,) = app.scheduler.history(sched.id)
            assert app.repository.verify()
            if fault == "finished":
                assert occ.status == "SUCCEEDED" and occ.delivery == "COMPLETED"
            if fault in ("uncertain", "negative", "receipt"):
                assert occ.delivery == "UNCERTAIN"
            if fault == "ok":
                assert occ.delivery == "COMPLETED" and "PRIVACY_CLEANED" in app.repository.events()
        if fault == "ok":
            assert "SUCCEEDED" in cycle("ok", 60, 1)
            assert "IDLE" in cycle("ok", 60, 0) and len(calls) == 2
            with compose(state_dir=tmp_path) as app:
                history = app.scheduler.history(sched.id)
                assert len({r.mission for r in history}) == len({r.id for r in history}) == 2
                assert app.repository.verify()


if __name__ == "__main__":
    worker(Path(sys.argv[1]), *sys.argv[2:])


@pytest.mark.parametrize(
    ("scenario", "delay", "allowed"),
    [
        ("rollback", -1, False),
        ("late", 31, False),
        ("expired", 86401, False),
        ("obsolete", 60, False),
        ("delayed", 30, True),
        ("disabled", 0, False),
        ("replaced", 0, False),
    ],
)
def test_reserved_http(tmp_path, scenario, delay, allowed):
    from tests.integration.test_scheduler import START, definition

    effects = []

    def sink(value):
        assert value == "synthetic.person@test.local"
        effects.append(True)

    now = START
    interval = 172800 if scenario == "expired" else 60
    missed = "COALESCE_ONE" if scenario in ("expired", "obsolete") else "SKIP"
    with http_endpoint(body=protected_reply) as (url, calls):
        cfg = protected_proxy_config(url, api_key="synthetic-test-key")
        cfg = replace(cfg, privacy=replace(cfg.privacy, mode="reversible"))

        def host():
            return compose(cfg, state_dir=tmp_path, clock=lambda: now, local_sink=sink)

        with host() as app:
            s = app.scheduler
            sid = s.create(definition("interval", seconds=interval, missed=missed))
            s.materialize()
            claim = s.reserve()
            now = START + timedelta(seconds=delay)
            if scenario in ("disabled", "replaced"):
                s.enable(sid, False)
                if scenario == "replaced":
                    s.enable(sid, True)
            try:
                app.mission_service.execute(
                    "synthetic", claim.agent, {}, idempotency_key=claim.key, claim=claim
                )
            except MissionAdmissionError:
                assert not allowed
            assert (len(calls), len(effects), len(app.repository.list_missions())) == (
                int(allowed),
            ) * 3
            assert not app.run_registry.active_count
            (item,) = s.history(sid)
            assert item.id == claim.occurrence
            if scenario in ("disabled", "replaced"):
                assert item.status == "CANCELLED"
            elif allowed:
                assert item.status == "SUCCEEDED" and item.delivery == "COMPLETED"
            else:
                assert item.status == "DENIED" and "OCCURRENCE_DENIED" in app.repository.events()
            assert app.repository.verify()
        now = START
        with host() as app:
            assert app.scheduler.tick() == "IDLE"
            assert len(calls) == len(effects) == int(allowed)
            if scenario == "disabled":
                app.scheduler.enable(sid, True)
            now = START + timedelta(seconds=interval)
            assert app.scheduler.tick() == "SUCCEEDED"
            assert app.scheduler.tick() == "IDLE"
            assert len(calls) == len(effects) == int(allowed) + 1
            assert app.repository.verify()
