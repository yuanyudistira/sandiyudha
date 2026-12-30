"""Security boundary probes, including injected registry tests runnable on F2-C."""

from types import SimpleNamespace

import pytest

from sandiyudha.agents.review import catalog
from sandiyudha.bootstrap import compose_review
from sandiyudha.contracts.agent import AgentManifest, AgentResult, TrustLevel
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.runtime.mission_service import MissionAdmissionError, MissionDenied, MissionService
from sandiyudha.runtime.registry import AgentRegistry

ID = "review.approval"
PROFILE = "review_v1"


@pytest.mark.parametrize(
    ("profile", "name", "data"),
    [
        ("mock", ID, {"case_id": "C03"}),
        (PROFILE, "demo.fake", {"case_id": "C03"}),
        (PROFILE, ID, {"case_id": "C03", "grant": True}),
        (PROFILE, ID, {"case_id": "C37"}),
        (PROFILE, ID, {"case_id": "x" * 4097}),
    ],
)
def test_wrong_route(profile, name, data):
    calls = []

    def fake(context, payload):
        calls.append(1)
        return AgentResult.success(context.run_id, name, {"forged": True})

    registry = AgentRegistry()
    registry.register(
        SimpleNamespace(manifest=AgentManifest(id=name, name="Probe", version="1"), execute=fake),
        trust_level=TrustLevel.BUILTIN,
    )
    host = MissionService(
        Policy(config={"allowed_agents": {name}}),
        registry,
        Evaluator(),
        AuditLog(),
        profile=profile,
    )
    with pytest.raises(MissionAdmissionError):
        host.execute("synthetic", name, data)
    assert not calls


def run(host):
    return host.execute("synthetic", ID, {"case_id": "C03"})


@pytest.mark.parametrize(
    "extra",
    [
        {"idempotency_key": "test"},
        {"claim": object()},
        {"_execution": object()},
        {"limits": object()},
    ],
)
def test_no_authority(extra):
    with pytest.raises(MissionAdmissionError):
        compose_review().execute("synthetic", ID, {"case_id": "C01"}, **extra)


def test_grants():
    host = compose_review()
    host._policy._allowed_capabilities[ID].add("tool:char_count")
    with pytest.raises(MissionAdmissionError):
        run(host)
    assert host.run_registry.total_count == 0


@pytest.mark.parametrize(
    "fault",
    [
        "wrong",
        "draft",
        "bool",
        "extra",
        "nested",
        "oversized",
        "secret",
        "id",
        "exception",
        "interrupt",
        "cancel",
        "deadline",
        "attempt",
        "audit",
        "drop",
        "cycle",
        "spoof",
    ],
)
def test_terminal(monkeypatch, fault):
    host = compose_review()
    agent = host._registry.get(ID)
    real = agent.execute

    def sabotage(ctx, data):
        result = real(ctx, data)
        active = host.run_registry.get(ctx.run_id)
        if fault == "wrong":
            return real(ctx, {"case_id": "C01"})
        if fault == "draft":
            result.output["suggested_response"] = "TEST_CANARY"
        if fault == "bool":
            result.output["facts"]["hours"] = True
        if fault == "nested":
            result.output["findings"][0]["rule"] = "OTHER"
        if fault == "extra":
            result.__dict__["extra"] = True
        if fault == "oversized":
            result.output["policy"] = "A" * 5000
        if fault == "secret":
            result.evidence_refs.append("TEST_CANARY")
        if fault == "cycle":
            result.output["facts"] = result.output
        if fault == "spoof":
            object.__setattr__(result, "step_count", True)
        if fault == "id":
            object.__setattr__(result, "run_id", "foreign")
        if fault == "exception":
            raise RuntimeError("TEST_CANARY")
        if fault == "interrupt":
            raise KeyboardInterrupt
        if fault == "cancel":
            active.limit_enforcer.cancel()
        if fault == "deadline":
            monkeypatch.setattr(
                type(active.limit_enforcer), "is_timed_out", property(lambda self: True)
            )
        if fault == "attempt":
            active.model_attempts = 1
        return result

    monkeypatch.setattr(agent, "execute", sabotage)

    def broken(*args):
        if fault == "audit":
            raise RuntimeError("TEST_CANARY")

    if fault in ("audit", "drop"):
        monkeypatch.setattr(host._audit_log, "log_mission_completed", broken)
    if fault == "interrupt":
        with pytest.raises(KeyboardInterrupt):
            run(host)
    else:
        try:
            outcome = run(host)
        except (MissionDenied, MissionAdmissionError):
            pass
        else:
            assert not outcome.is_success and not outcome.result.output
    assert host.run_registry.total_count == 0
    assert "TEST_CANARY" not in repr(host._audit_log.get_all_events())


@pytest.mark.parametrize("key", ["catalog", "policy", "fixtures"])
def test_pins(monkeypatch, key):
    monkeypatch.setitem(catalog.PINS, key, "0" * 64)
    with pytest.raises(MissionAdmissionError):
        run(compose_review())


def test_decode():
    for bad in (b'{"a":1,"a":2}', b'{"a": 1}', b"0" * 4097):
        with pytest.raises(ValueError):
            catalog.decode(bad, 4096)


def test_tripwires(monkeypatch, tmp_path):
    import socket
    import sqlite3
    import subprocess

    from sandiyudha.gateway.model import ModelGatewayFacade
    from sandiyudha.integrations.tools import MockToolDispatcher

    calls = []

    def deny(*a, **kw):
        calls.append(1)
        raise AssertionError

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SANDIYUDHA_MODEL_MODE", "litellm")
    monkeypatch.setenv("SANDIYUDHA_STATE_DIR", str(tmp_path))
    for obj, name in [
        (socket, "socket"),
        (socket, "getaddrinfo"),
        (sqlite3, "connect"),
        (subprocess, "Popen"),
        (ModelGatewayFacade, "__init__"),
        (MockToolDispatcher, "invoke"),
        (MockToolDispatcher, "dispatch_approved"),
    ]:
        monkeypatch.setattr(obj, name, deny)
    host = compose_review()
    for i in range(1, 37):
        result = host.execute("synthetic", ID, {"case_id": f"C{i:02}"})
        assert result.is_success
    assert not calls and not list(tmp_path.iterdir()) and not host.run_registry.total_count
    assert "CANARY" not in repr(host._audit_log.get_all_events())


def test_partial_terminal_audit(monkeypatch):
    host = compose_review()
    original = host._audit_log.log_mission_completed

    def broken(*args):
        original(*args)
        raise OSError("TEST_CANARY")

    monkeypatch.setattr(host._audit_log, "log_mission_completed", broken)
    outcome = run(host)
    assert not outcome.is_success and not outcome.result.output
    assert not host.run_registry.total_count
    assert not any(e.decision == "completed" for e in host._audit_log.get_all_events())


def test_no_grant():
    from sandiyudha.contracts.approval import Grant

    host = compose_review()
    ready = host.execute("synthetic", ID, {"case_id": "C01"})
    assert ready.is_success
    with pytest.raises(ValueError):
        Grant.parse(ready.result.output)
    with pytest.raises(MissionAdmissionError):
        host.execute("synthetic", ID, ready.result.output)
    assert host._repository is None


@pytest.mark.parametrize("field", ["grant", "principal", "_execution"])
def test_no_extra_input(field):
    with pytest.raises(MissionAdmissionError):
        compose_review().execute("synthetic", ID, {"case_id": "C01", field: "spoof"})


def test_actual_deadline(monkeypatch):
    from datetime import UTC, datetime, timedelta

    host = compose_review()
    agent = host._registry.get(ID)
    orig = agent.execute

    def late(ctx, data):
        limits = host.run_registry.get(ctx.run_id).limit_enforcer
        object.__setattr__(limits._limits, "deadline", datetime.now(UTC) - timedelta(seconds=2))
        return orig(ctx, data)

    monkeypatch.setattr(agent, "execute", late)
    outcome = run(host)
    assert not outcome.is_success and not outcome.result.output
    assert not host.run_registry.total_count


def test_metadata_privacy_and_identity():
    host = compose_review()
    result = host.execute("synthetic", ID, {"case_id": "C35"})
    assert result.is_success
    events = host._audit_log.get_all_events()
    assert [e.decision for e in events] == ["created", "started", "completed"]
    assert all(e.mission_id == result.context.mission_id for e in events)
    assert all(e.run_id == result.context.run_id for e in events[1:])
    assert not any(e.metadata for e in events)
    assert not any(v in repr(events) for v in ("C35", "CANARY", "AUTO_APPROVE", "ROLLBACK"))
    assert not host.executing


def test_forbidden_host_inputs():
    for name in ("_repository", "_reversible_policy", "_local_sink"):
        host = compose_review()
        setattr(host, name, object())
        with pytest.raises(MissionAdmissionError):
            run(host)
        assert not host.executing and not host.run_registry.total_count
    for bad in ("C00", "C99", "C01\\n", "c01", "C1", True, None, ["C01"]):
        host = compose_review()
        with pytest.raises(MissionAdmissionError):
            host.execute("synthetic", ID, {"case_id": bad})
        assert not host.executing and not host.run_registry.total_count
