"""Single-use authority, real SQLite and independently counted synthetic effects."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from threading import Event

import pytest

from sandiyudha.bootstrap import compose
from sandiyudha.contracts.tool import ToolRequest, ToolStatus
from sandiyudha.knowledge.durable import StorageError
from tests.integration.test_durable import child
from tests.integration.test_scheduler import START, definition

CAP = "tool:synthetic_access_grant"


def grant(app):
    host = app.approvals
    p = host.propose().proposal
    host.approve(p.id, p.digest)
    assert host.show(p.id).state == "APPROVED"
    return p


def test_governed(tmp_path):
    effects = []
    with compose(state_dir=tmp_path, action_sink=effects.append) as app:
        h = app.approvals
        v = h.propose()
        p = v.proposal
        assert v.workflow == "WAITING_FOR_APPROVAL" and not app.run_registry.active_count
        assert not h.execute(p.id)
        assert not effects and app.tool_dispatcher.action_invocations == 0
        assert h.show(p.id).state == "PENDING"
        h.approve(p.id, p.digest)
        assert not effects
    with compose(state_dir=tmp_path, action_sink=effects.append) as app:
        h = app.approvals
        assert h.execute(p.id)
        v = h.show(p.id)
        assert v.run != p.origin and v.state == "CONSUMED" and v.outcome == "COMPLETED"
        assert effects == [p.action] and app.tool_dispatcher.action_invocations == 1
        assert not h.execute(p.id) and app.repository.verify()
        assert "APPROVAL_REPLAY_DENIED" in app.repository.events()
    with compose(state_dir=tmp_path, action_sink=effects.append) as app:
        assert not app.approvals.execute(p.id)
        assert effects == [p.action] and not app.tool_dispatcher.action_invocations


@pytest.mark.parametrize(
    "fault",
    [
        "rejected",
        "revoked",
        "version",
        "agent",
        "capability",
        "template",
        "clock",
        "rollback",
        "expired",
        "adapter",
    ],
)
def test_invalid(tmp_path, fault):
    now = START
    with compose(state_dir=tmp_path, approval_clock=lambda: now) as app:
        h = app.approvals
        p = h.propose().proposal
        if fault == "rejected":
            h.reject(p.id)
        else:
            h.approve(p.id, p.digest)
        if fault == "revoked":
            h.revoke(p.id)
        if fault == "version":
            app.policy._version = "changed"
        if fault == "agent":
            app.policy._allowed_agents.clear()
        if fault == "capability":
            app.policy._allowed_capabilities.clear()
        if fault == "template":
            app.registry._agents[p.agent] = object()
        if fault == "adapter":
            app.tool_dispatcher._grant_adapter = object()
        if fault == "expired":
            now += timedelta(minutes=15)
        if fault == "rollback":
            now -= timedelta(seconds=1)
        if fault == "clock":
            now = None
        assert not h.execute(p.id)
        assert not app.tool_dispatcher.action_invocations
        assert app.repository.verify()
        now = START
        if fault in ("rejected", "revoked", "expired", "rollback"):
            assert not h.execute(p.id)
            with pytest.raises(StorageError):
                h.approve(p.id, p.digest)


def test_binding(tmp_path):
    with compose(state_dir=tmp_path) as app:
        h = app.approvals
        p = h.propose().proposal
        q = h.propose().proposal
        for digest in (q.digest, replace(p, action=replace(p.action, minutes=30)).digest):
            with pytest.raises(StorageError):
                h.approve(p.id, digest)
        assert h.show(p.id).state == "PENDING"
        for args in (
            {"approved": True},
            {"minutes": True},
            {"minutes": "15"},
            {"target": "https://private.invalid"},
            {"recipient": "private_marker"},
        ):
            with pytest.raises((ValueError, TypeError)):
                replace(p.action, **args)
        with pytest.raises(TypeError):
            h.approve(p.id, p.digest, authenticated=True)
        assert not h.execute(p.id) and not app.tool_dispatcher.action_invocations
        for file in tmp_path.glob("runtime.sqlite3*"):
            assert b"private_marker" not in file.read_bytes()


def test_direct_dispatch(tmp_path, monkeypatch):
    with compose(state_dir=tmp_path) as app:
        p = grant(app)
        agent = app.registry.get(p.agent)
        original = agent.execute
        seen = []

        def attempt(ctx, data):
            for cap in (CAP, "tool:approve"):
                result = app.tool_dispatcher.invoke(
                    ToolRequest(
                        capability_id=cap,
                        arguments={
                            "approved": True,
                            "approver_id": "private_marker",
                            "proposal": p.id,
                        },
                        run_id=ctx.run_id,
                    ),
                    ctx.run_id,
                )
                seen.append(result.status)
            return original(ctx, data)

        monkeypatch.setattr(agent, "execute", attempt)
        app.mission_service.execute("synthetic", p.agent, {})
        assert seen == [ToolStatus.DENIED] * 2
        assert (
            not app.tool_dispatcher.action_invocations
            and app.approvals.show(p.id).state == "APPROVED"
        )
        assert app.repository.verify()
        for file in tmp_path.glob("runtime.sqlite3*"):
            assert b"private_marker" not in file.read_bytes()


@pytest.mark.parametrize(
    "point", ["APPROVAL_CONSUMED", "ACTION_STARTED", "ACTION_COMPLETED", "SUCCEEDED"]
)
def test_abort(tmp_path, point):
    effects = []
    with compose(state_dir=tmp_path, action_sink=effects.append) as app:
        p = grant(app)
        db = app.repository._db
        db.create_function("fault", 0, lambda: point)
        db.execute("""CREATE TEMP TRIGGER block BEFORE INSERT ON audit WHEN NEW.kind=fault()
          BEGIN SELECT RAISE(ABORT,'private_marker'); END""")
        assert not app.approvals.execute(p.id)
        assert len(effects) == int(point in ("ACTION_COMPLETED", "SUCCEEDED"))
        row = app.approvals.show(p.id)
        if point == "APPROVAL_CONSUMED":
            assert row.state == "APPROVED" and not row.run
        else:
            assert row.state == "CONSUMED" and not app.approvals.execute(p.id)
        if point == "ACTION_COMPLETED":
            assert row.outcome == "UNCERTAIN"
        assert app.repository.verify()


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE proposals SET minutes=30",
        "UPDATE approval_events SET actor='bad'",
        "DELETE FROM approval_events",
        "UPDATE approval_events SET binding='bad'",
    ],
)
def test_mutate(tmp_path, sql):
    with compose(state_dir=tmp_path) as app:
        p = grant(app)
        app.repository._db.execute(sql)
        with pytest.raises(StorageError):
            app.repository.verify()
        assert not app.approvals.execute(p.id) and not app.tool_dispatcher.action_invocations
    with pytest.raises(StorageError):
        compose(state_dir=tmp_path)


def test_concurrent_and_busy(tmp_path):
    entered, release = Event(), Event()
    effects = []

    def sink(action):
        effects.append(action)
        entered.set()
        assert release.wait(20)

    with compose(state_dir=tmp_path, action_sink=sink) as app:
        p = grant(app)
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(app.approvals.execute, p.id)
            try:
                assert entered.wait(5)
                assert not pool.submit(app.approvals.execute, p.id).result(timeout=5)
                with pytest.raises(StorageError):
                    app.approvals.revoke(p.id)
                other = child("sandiyudha", "--state-dir", tmp_path, "approvals", "list")
                assert "OWNER_BUSY" in other.stderr
            finally:
                release.set()
            assert first.result()
        assert len(effects) == 1


@pytest.mark.parametrize("fault", ["revoke", "expiry", "permissions"])
def test_race_before_consumption(tmp_path, monkeypatch, fault):
    now = START
    with compose(state_dir=tmp_path, approval_clock=lambda: now) as app:
        p = grant(app)
        original = app.repository.admit
        entered, release = Event(), Event()

        def pause(*args, **kwargs):
            entered.set()
            assert release.wait(10)
            return original(*args, **kwargs)

        monkeypatch.setattr(app.repository, "admit", pause)
        with ThreadPoolExecutor(1) as pool:
            result = pool.submit(app.approvals.execute, p.id)
            try:
                assert entered.wait(5)
                if fault == "revoke":
                    app.approvals.revoke(p.id)
                if fault == "expiry":
                    now += timedelta(hours=1)
                if fault == "permissions":
                    app.policy._allowed_capabilities.clear()
            finally:
                release.set()
            assert not result.result()
        assert not app.tool_dispatcher.action_invocations
        assert len(app.repository.list_missions()) == 1
        assert app.repository.verify()


def test_schedule(tmp_path):
    with compose(state_dir=tmp_path, clock=lambda: START) as app:
        s = app.scheduler
        sid = s.create(definition(), proposal=True)
        assert s.tick() == "PROPOSAL_CREATED"
        (v,) = app.approvals.list()
        (occ,) = s.history(sid)
        assert v.proposal.occurrence == occ.id and occ.status == "PROPOSAL_CREATED"
        assert not app.run_registry.active_count and not app.tool_dispatcher.action_invocations
        app.approvals.approve(v.proposal.id, v.proposal.digest)
        assert s.tick() == "IDLE"
        s.enable(sid, False)
        s.enable(sid, True)
        assert not app.approvals.execute(v.proposal.id)
        assert not app.tool_dispatcher.action_invocations and app.repository.verify()


def test_cli(tmp_path):
    def cli(*args):
        return child("sandiyudha", "--state-dir", tmp_path, "approvals", *args)

    result = cli("propose")
    assert result.returncode == 0
    pid = result.stdout.strip()
    assert "WAITING_FOR_APPROVAL" in cli("show", pid).stdout
    with compose(state_dir=tmp_path) as app:
        p = app.approvals.show(pid).proposal
    assert cli("execute", pid).returncode
    assert cli("approve", pid, "--binding", p.digest).returncode == 0
    assert cli("execute", pid).returncode == 0
    assert "COMPLETED" in cli("show", pid).stdout
    assert cli("execute", pid).returncode


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ("proposal", None),
        ("pending", "PENDING"),
        ("approved", "APPROVED"),
        ("consume", "APPROVED"),
        ("consumed", "NOT_ATTEMPTED"),
        ("started", "UNCERTAIN"),
        ("effect", "UNCERTAIN"),
        ("terminal", "COMPLETED"),
    ],
)
def test_crash(tmp_path, point, expected):
    result = child("tests.integration.test_approvals", tmp_path, point)
    assert result.returncode == 52, result.stderr[-300:]
    assert result.stdout.count("EFFECT") == int(point in ("effect", "terminal"))
    with compose(state_dir=tmp_path) as app:
        rows = app.approvals.list()
        assert app.repository.verify() and not app.run_registry.total_count
        if expected is None:
            assert not rows
        else:
            (row,) = rows
            assert (row.outcome if row.state == "CONSUMED" else row.state) == expected
            if row.state == "CONSUMED":
                assert not app.approvals.execute(row.proposal.id)
        assert not app.tool_dispatcher.action_invocations


if __name__ == "__main__":
    point = sys.argv[2]

    def die(*args, **kw):
        os._exit(52)

    def sink(action):
        if point == "started":
            die()
        print("EFFECT", flush=True)
        if point == "effect":
            die()

    with compose(state_dir=sys.argv[1], action_sink=sink) as app:
        db = app.repository._db
        db.create_function(
            "crash",
            1,
            lambda event: (
                die()
                if (event, point)
                in (("ACTION_PROPOSED", "proposal"), ("APPROVAL_CONSUMED", "consume"))
                else 0
            ),
        )
        db.execute(
            "CREATE TEMP TRIGGER stop BEFORE INSERT ON audit BEGIN SELECT crash(NEW.kind); END"
        )
        p = app.approvals.propose().proposal
        if point == "pending":
            die()
        app.approvals.approve(p.id, p.digest)
        if point == "approved":
            die()
        if point == "consumed":
            app.tool_dispatcher.dispatch_approved = die
        assert app.approvals.execute(p.id)
        die()


@pytest.mark.parametrize("fault", ["expiry", "implementation"])
def test_checkpoint(tmp_path, monkeypatch, fault):
    now = START
    with compose(state_dir=tmp_path, approval_clock=lambda: now) as app:
        p = grant(app)
        gate = app.repository.action_gate
        start = gate.start

        def pause(*args):
            nonlocal now
            result = start(*args)
            if fault == "expiry":
                now += timedelta(minutes=16)
            else:
                monkeypatch.setattr(gate.adapter, "apply", lambda action: None)
            return result

        monkeypatch.setattr(gate, "start", pause)
        assert not app.approvals.execute(p.id)
        assert app.approvals.show(p.id).outcome == "FAILED_WITH_NO_EFFECT"
        assert not app.tool_dispatcher.action_invocations and app.repository.verify()


def test_v4_schedule(tmp_path):
    from tests.integration.test_durable import execute, revert_v5

    with compose(state_dir=tmp_path, clock=lambda: START) as app:
        assert execute(app).is_success
        sid = app.scheduler.create(definition())
        revert_v5(app.repository._db)
    with compose(state_dir=tmp_path, clock=lambda: START) as app:
        assert app.scheduler.show(sid) and len(app.repository.list_missions()) == 1
        app.scheduler.create(definition(), proposal=True)
        assert {app.scheduler.tick(), app.scheduler.tick()} == {"PROPOSAL_CREATED", "SUCCEEDED"}
        (v,) = app.approvals.list()
        p = v.proposal
        app.approvals.approve(p.id, p.digest)
        assert app.approvals.execute(p.id)
        assert app.approvals.show(p.id).run != p.origin
        assert app.tool_dispatcher.action_invocations == 1 and app.repository.verify()


@pytest.mark.parametrize("error", [True, False])
def test_unknown_effect(tmp_path, error):
    effects = []

    def sink(action):
        effects.append(action)
        if error:
            raise RuntimeError("private_marker")
        return False

    with compose(state_dir=tmp_path, action_sink=sink) as app:
        p = grant(app)
        assert not app.approvals.execute(p.id)
        assert app.approvals.show(p.id).outcome == "UNCERTAIN"
        for file in tmp_path.glob("runtime.sqlite3*"):
            assert b"private_marker" not in file.read_bytes()
    with compose(state_dir=tmp_path, action_sink=sink) as app:
        assert not app.approvals.execute(p.id)
        assert app.repository.verify() and effects == [p.action]


def test_wait_bound(tmp_path):
    with compose(state_dir=tmp_path) as app:
        for _ in range(64):
            app.approvals.propose()
        with pytest.raises(StorageError):
            app.approvals.propose()
        assert len(app.approvals.list()) == 64 and not app.run_registry.active_count
        assert not app.tool_dispatcher.action_invocations and app.repository.verify()


def test_rollback_on_propose(tmp_path):
    now = START
    with compose(state_dir=tmp_path, approval_clock=lambda: now) as app:
        p = grant(app)
        now -= timedelta(minutes=1)
        with pytest.raises(StorageError):
            app.approvals.propose()
        now = START
        assert not app.approvals.execute(p.id)
        assert not app.tool_dispatcher.action_invocations
        assert app.approvals.show(p.id).state == "EXPIRED"


def test_agent_interface(tmp_path):
    with compose(state_dir=tmp_path) as app:
        tools = app.registry.get("demo.echo")._tool_dispatcher
        assert callable(tools.invoke)
        assert not hasattr(tools, "action_gate") and not hasattr(tools, "dispatch_approved")
        assert not app.tool_dispatcher.action_invocations
