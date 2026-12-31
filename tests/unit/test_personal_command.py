from threading import Event, Thread

import pytest

from sandiyudha.personal import command
from sandiyudha.personal.command import Console, Denied


def test_session_boundary():
    c = Console()
    alice = c.open("operator")
    bob = c.open("observer")
    mission = c.submit(alice, "email")
    with pytest.raises(Denied):
        c.status(bob, mission)
    with pytest.raises(Denied):
        c.cancel(bob, mission)
    with pytest.raises(Denied):
        c.submit(bob, "email")
    c.revoke(alice)
    with pytest.raises(Denied):
        c.status(alice, mission)


def test_reject_invalid():
    c = Console()
    token = c.open("operator")
    for target in ("admin", "approve", "../email", None, ["email"]):
        with pytest.raises(Denied):
            c.submit(token, target)
    with pytest.raises(Denied):
        c.open("anonymous")
    with pytest.raises(Denied):
        c.status(object(), "anything")


def test_rate_expiry():
    now = [0]
    c = Console(lambda: now[0])
    token = c.open("operator")
    for _ in range(12):
        c.catalog(token)
    with pytest.raises(Denied):
        c.catalog(token)
    now[0] = 61
    assert c.catalog(token)
    now[0] = 301
    with pytest.raises(Denied):
        c.catalog(token)


def test_cancel():
    c = Console()
    token = c.open("operator")
    mission = c.submit(token, "calendar")
    c.cancel(token, mission)
    assert c.status(token, mission).state == "CANCELLED"
    with pytest.raises(Denied):
        c.run(token, mission)


def test_kill_during_work(monkeypatch):
    c = Console()
    token = c.open("operator")
    mission = c.submit(token, "email")
    entered = Event()
    release = Event()

    def work(*args, **kwargs):
        entered.set()
        release.wait(2)
        return ()

    monkeypatch.setattr(command, "run_feed", work)

    def execute():
        with pytest.raises(Denied):
            c.run(token, mission)

    worker = Thread(target=execute)
    worker.start()
    assert entered.wait(2)
    c.kill()
    release.set()
    worker.join(2)
    assert not worker.is_alive()
    with pytest.raises(Denied):
        c.status(token, mission)
    with pytest.raises(Denied):
        c.open("operator")


def test_complete_once():
    c = Console()
    t = c.open("operator")
    m = c.submit(t, "security")
    assert c.run(t, m).state == "COMPLETED"
    assert c.status(t, m).rows[0].label == "high"
    with pytest.raises(Denied):
        c.run(t, m)
    with pytest.raises(Denied):
        c.cancel(t, m)


def test_open_limit():
    c = Console()
    for _ in range(4):
        c.open("operator")
    with pytest.raises(Denied):
        c.open("observer")


def test_expire_during_execution(monkeypatch):
    now = [0]
    c = Console(lambda: now[0])
    token = c.open("operator")
    key = c.submit(token, "email")

    def end(*args, **kwargs):
        now[0] = 301
        return ()

    monkeypatch.setattr(command, "run_feed", end)
    with pytest.raises(Denied):
        c.run(token, key)
    assert token not in c.sessions
