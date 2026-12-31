import sys
from io import StringIO
from threading import Event

import pytest

from sandiyudha.operational import services, shell, vault
from sandiyudha.operational.desk import TASKS, Desk, review
from sandiyudha.operational.services import Binding, Broker, State
from sandiyudha.personal.extract import Rejected

LAB = Binding("personal", "lab-a", "test-a")


def test_broker():
    time = [0]
    broker = Broker(lambda: time[0])
    first = broker.register(LAB)
    broker.check(LAB, first)
    for other in (
        Binding("personal", "lab-b", "test-a"),
        Binding("personal", "lab-a", "test-b"),
        Binding("enterprise", "lab-a", "test-a"),
    ):
        with pytest.raises(Rejected):
            broker.check(other, first)
    new = broker.register(LAB, ttl=5)
    with pytest.raises(Rejected):
        broker.check(LAB, first)
    time[0] = 5
    with pytest.raises(Rejected):
        broker.check(LAB, new)
    ref = broker.register(LAB)
    broker.disconnect(LAB)
    with pytest.raises(Rejected):
        broker.check(LAB, ref)
    broker.close()
    with pytest.raises(Rejected):
        broker.register(LAB)


def test_settings():
    desk = Desk()
    desk.commit(review("Email", TASKS["Email"], Event()), 0)
    desk.configure(LAB)
    assert desk.revision == 2 and desk.connections.status(LAB) == State.BLOCKED
    assert "session-" not in str(desk.connections.describe())
    desk.configure(LAB, disconnect=True)
    assert desk.connections.status(LAB) == State.NOT_CONFIGURED
    desk.close()
    assert desk.connections.status(LAB) == State.STOPPED
    assert Desk().connections.status(LAB) == State.NOT_CONFIGURED


@pytest.mark.parametrize("input_text", ["https://invalid.invalid", "personal\x1b[31m", "unknown"])
def test_no_endpoint_or_escape(input_text, monkeypatch, capsys):
    with pytest.raises(Rejected):
        Binding(input_text, "lab-a", "test-a")
    monkeypatch.setattr(sys, "stdin", StringIO("Akses | VPN access " + input_text + "\n"))
    shell.run(["chat"])
    assert input_text not in capsys.readouterr().out


def test_local_chat(monkeypatch, capsys):
    monkeypatch.setattr(
        sys, "stdin", StringIO("/connect\nAkses | VPN access for 12 hours\n/exit\n")
    )
    assert shell.run(["chat"]) == 0
    output = capsys.readouterr().out
    assert "BLOCKED" in output and "RECOMMEND_DENIAL" in output and "session-" not in output


def test_privacy_unavailable(monkeypatch):
    component = services.PrivacyStartup()
    component.state = State.INITIALIZING
    monkeypatch.setattr(services, "privacy", lambda: (_ for _ in ()).throw(ValueError()))
    component._initialize()
    assert component.state == State.UNAVAILABLE
    component.stop()
    component._initialize()
    assert component.state == State.STOPPED


def test_vault():
    expected = (
        "SYNTHETIC_ROUND_TRIP_AND_TAMPER_DENIAL" if sys.platform == "win32" else "UNAVAILABLE"
    )
    assert vault.self_test() == expected
