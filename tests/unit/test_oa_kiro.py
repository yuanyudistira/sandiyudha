from io import BytesIO
from threading import Event
from types import SimpleNamespace

import pytest

from sandiyudha.operational import kiro
from sandiyudha.personal.extract import Rejected


def fixture(data=b'{"kind":"fixture","advisory":true}\n'):
    return SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data), poll=lambda: 0, returncode=0)


def test_mock_only_command():
    def mock(args, **options):
        assert args[1:] == (
            "chat",
            "--v3",
            "--no-interactive",
            "--workspace-trust=untrusted",
            "--agent",
            "oa-synthetic",
            "--trust-tools=",
            "--output-format",
            "stream-json",
        )
        assert not options["shell"]
        assert set(options["env"]) == {
            "HOME",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "TEMP",
            "TMP",
        }
        assert set(options["env"].values()) == {str(options["cwd"])}
        assert options["cwd"].is_dir()
        assert not list(options["cwd"].iterdir())
        return fixture()

    assert kiro.simulate(kiro.CHECK, Event(), spawn=mock)


@pytest.mark.parametrize(
    "data", [b"", b"not json", b'{"kind":"fixture","advisory":true,"tool":"run"}', b"x" * 8193]
)
def test_disallow_output(data):
    with pytest.raises(Rejected):
        kiro.simulate(kiro.CHECK, Event(), spawn=lambda *a, **kw: fixture(data))


def test_reject_task_and_cancellation():
    for task in (kiro.Task("review-contract", ()), kiro.Task("other", ("shell",)), None):
        with pytest.raises(Rejected):
            kiro.simulate(task, Event(), spawn=lambda *a, **kw: pytest.fail("spawn"))
    stop = Event()
    stop.set()
    with pytest.raises(Rejected):
        kiro.simulate(kiro.CHECK, stop, spawn=lambda *a, **kw: pytest.fail("spawn"))


def test_timeout(monkeypatch):
    child = fixture()
    killed = []
    child.poll = lambda: None
    child.kill = lambda: killed.append(True)
    child.wait = lambda timeout: 0
    monkeypatch.setattr(kiro, "TIMEOUT", 0.01)
    with pytest.raises(Rejected):
        kiro.simulate(kiro.CHECK, Event(), spawn=lambda *a, **kw: child)
    assert killed == [True]
