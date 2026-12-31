"""Credential-free regressions for the session lease and foreground delivery."""

import asyncio
import hashlib
import io
import json
import sys
from threading import Event
from types import SimpleNamespace

import pytest
from ops.oa import ingress, observation, probe

from sandiyudha.operational.mission import Session
from sandiyudha.operational.review import CASES
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.host import Host
from sandiyudha.personal.worker import Worker


class Clock:
    now = 0

    def __call__(self):
        return self.now


class Process:
    def __init__(self):
        self.stdin = io.BytesIO()
        self.stdout = io.BytesIO()
        self.code = None

    @property
    def returncode(self):
        return self.code

    def poll(self):
        return self.code


def live(clock, idle=1800, maximum=28800):
    service = Process()
    observer = Process()
    gate = observation.Observation(
        service, observer, observation.Limits(idle, maximum, clock=clock)
    )
    gate.started = True
    gate.bound.set()
    return gate


def test_idle_never_extended_by_health_polling():
    clock = Clock()
    gate = live(clock)
    for now in range(1, 1800):
        clock.now = gate.last_seen = now
        assert gate.active()
    clock.now = 1800
    assert not gate.touch()
    assert gate.reason == "IDLE_TIMEOUT"
    assert gate.process.stdin.closed and gate.observer.stdin.closed
    assert not gate.active()


def test_maximum_is_absolute_despite_user_activity():
    clock = Clock()
    gate = live(clock, idle=3, maximum=8)
    for now in range(1, 8):
        clock.now = now
        assert gate.touch()
    clock.now = 8
    assert not gate.touch()
    assert gate.reason == "MAXIMUM_LIFETIME"


@pytest.mark.parametrize("idle,maximum", [(0, 1), (1, 0), (3, 2), (True, 4), (1, 86401)])
def test_reject_bad_limits(idle, maximum):
    with pytest.raises(ValueError):
        observation.Limits(idle, maximum)


@pytest.mark.parametrize(
    "condition", ["no_sample", "observer_dead", "proxy_dead", "eof", "bad_frame"]
)
def test_fail_closed_on_observer_interruptions(condition):
    clock = Clock()
    gate = live(clock)
    if condition == "no_sample":
        clock.now = observation.HEARTBEAT_LIMIT
    elif condition == "observer_dead":
        gate.observer.code = 0
    elif condition == "proxy_dead":
        gate.process.code = 1
    else:
        gate.observer.stdout = io.BytesIO(b"" if condition == "eof" else b"ERROR\n")
        gate._read()
    assert not gate.active()
    assert gate.reason == "OBSERVATION_LOST"
    assert gate.process.stdin.closed
    assert not gate.touch()


def test_missing_observer_cannot_release_credentials():
    gate = observation.Observation(Process(), Process(), observation.Limits())
    gate.observer.code = 1
    with pytest.raises(ValueError):
        gate.release({"mode": "personal", "key": "fixture"})
    gate.reader.join(1)
    gate.watchdog.join(1)
    assert not gate.started
    assert gate.process.stdin.closed


def test_response_cannot_leave_proxy_after_observation_loss():
    gate = live(Clock())
    messages = [
        {"role": "system", "content": "Synthetic review"},
        {"role": "user", "content": "Synthetic request"},
    ]
    key = hashlib.sha256(
        json.dumps(messages, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    raw = json.dumps({"messages": messages, "model": ingress.ALIAS, "max_tokens": 512}).encode()
    sent = []

    async def app(scope, receive, send):
        await receive()
        await send({"type": "http.response.start", "status": 200})
        await send({"type": "http.response.body", "body": b"fixture"})
        gate.observer.code = 1

    async def receive():
        return {"type": "http.request", "body": raw}

    async def send(event):
        sent.append(event)

    proxy = ingress.Ingress(app, "fixture", "master", ingress.Budget([key]), {"type": "object"})
    proxy.ready = gate.active
    proxy.transport = SimpleNamespace(arm=lambda _: None, release=lambda: None, sent=True)
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/chat/completions",
        "client": ("127.0.0.1", 1234),
        "query_string": b"",
        "headers": [
            (b"host", b"127.0.0.1:4000"),
            (b"authorization", b"Bearer fixture"),
            (b"content-type", b"application/json"),
            (b"content-length", str(len(raw)).encode()),
        ],
    }
    asyncio.run(proxy(scope, receive, send))
    assert sent[0]["status"] == 502 and sent[1]["body"] == b"DENIED"
    assert gate.closed.is_set() and not proxy.budget.busy
    assert proxy.budget.used == {key}


def test_proxy_lease_cannot_be_revived_after_missing_heartbeat():
    clock = Clock()
    lease = observation.ProxyLease(clock=clock)
    assert not lease.active()
    assert lease.accept(b"+")
    clock.now = observation.HEARTBEAT_LIMIT
    assert not lease.active()
    assert not lease.accept(b"+")
    assert lease.closed.is_set()
    lost = observation.ProxyLease(clock=clock)
    lost.read(io.BytesIO(b"+"))
    assert not lost.active()


def test_unobserved_probe_cannot_launch_online(monkeypatch):
    monkeypatch.setattr(probe, "spawn", lambda *_: pytest.fail("unobserved process"))
    with pytest.raises(ValueError):
        probe.start({"mode": "personal", "key": "fixture"})


def test_session_fails_before_host_without_observer(monkeypatch):
    monkeypatch.setattr(Host, "execute", lambda *_: pytest.fail("unobserved mission"))
    session = Session("0" * 64)
    with pytest.raises(Rejected):
        session.assess(CASES["N005"], Event())
    assert session._client_token is None


@pytest.mark.parametrize("reason", ["lost", "idle", "maximum", "cancelled"])
def test_late_delivery_is_suppressed(monkeypatch, reason):
    clock = Clock()
    gate = live(clock, 2, 3)
    cancel = Event()
    session = Session("0" * 64, active=gate.active)

    def finish(*_):
        if reason == "lost":
            gate.observer.code = 1
        elif reason == "idle":
            clock.now = 2
        elif reason == "maximum":
            clock.now = 3
        else:
            cancel.set()
        return object()

    monkeypatch.setattr(Host, "execute", finish)
    with pytest.raises(Rejected):
        session.assess(CASES["N005"], cancel)
    if reason != "cancelled":
        assert session._client_token is None
        assert gate.process.stdin.closed


class Callbacks:
    def __init__(self):
        self.next = None
        self.destroyed = False

    def after(self, _, callback):
        self.next = callback
        return 1

    def destroy(self):
        self.destroyed = True


@pytest.mark.parametrize("action", ["complete", "failed", "cancel", "stop", "close"])
def test_worker_delivery_and_shutdown(action):
    root = Callbacks()
    gate = live(Clock())
    delivered = []
    worker = Worker(
        root,
        SimpleNamespace(set=lambda _: None),
        lambda _: None,
        gate.close,
        expiry_ms=None,
        delivery=lambda state, value: delivered.append((state, value)),
    )

    def work(signal):
        if action == "failed":
            raise ValueError("fixture")
        return "synthetic"

    assert worker.start("Review", work)
    worker.thread.join(2)
    if action == "cancel":
        worker.cancel()
    elif action == "stop":
        worker.stop()
    elif action == "close":
        worker.close()
    root.next()
    if action in ("stop", "close"):
        assert delivered == [] and gate.closed.is_set()
        assert not worker.start("Review", work)
        assert root.destroyed == (action == "close")
    else:
        assert delivered == [
            {
                "complete": ("completed", "synthetic"),
                "failed": ("failed", None),
                "cancel": ("cancelled", None),
            }[action]
        ]


@pytest.mark.parametrize("mode", ["Workspace", "N005", "CA01", "Benchmark"])
def test_all_online_modes_fail_closed_before_first_request(monkeypatch, mode):
    from ops.oa import launch

    service = Process()
    observer = Process()
    observer.code = 1
    gate = observation.Observation(service, observer, observation.Limits())
    monkeypatch.setattr(sys, "argv", ["launch.py", mode])
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"sk-" + b"0" * 32)))
    monkeypatch.setattr(launch, "preflight", lambda: None)
    monkeypatch.setattr(launch, "start", lambda *_: pytest.fail("uncontrolled startup"))
    monkeypatch.setattr(
        launch, "ca_preflight", lambda: ([launch.message_hash(launch.ca.CASE)], launch.ca.schema())
    )
    monkeypatch.setattr(launch, "spawn", lambda _: service)
    monkeypatch.setattr(launch, "start_observer", lambda *_: gate)
    monkeypatch.setattr(launch, "stop", lambda p: p.stdin.close())
    monkeypatch.setattr(launch, "wait_ready", lambda *_: pytest.fail("unobserved requests"))
    observer.wait = lambda **kw: 1
    with pytest.raises(ValueError, match="OBSERVATION"):
        launch.main()
    assert gate.closed.is_set() and not gate.started and service.stdin.closed


def test_legacy_personal_mode_is_disabled(monkeypatch):
    from ops.oa import launch

    monkeypatch.setattr(sys, "argv", ["launch.py", "Personal"])
    with pytest.raises(ValueError, match="MODE"):
        launch.main()
