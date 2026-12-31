from threading import Event

import pytest

from sandiyudha.operational import approval
from sandiyudha.operational.desk import TASKS, Desk, review
from sandiyudha.operational.panel import findings
from sandiyudha.operational.review import CASES, approve
from sandiyudha.personal.desktop import Workspace
from sandiyudha.personal.extract import Rejected


@pytest.mark.parametrize("task", TASKS)
def test_six_workflows(task):
    desk = Desk()
    source = TASKS[task]
    turn = review(task, source, Event())
    desk.commit(turn, desk.revision)
    assert turn.draft and "Bukti" in findings(turn)
    assert all(source[s.start : s.end] in findings(turn) for s in turn.assessment.spans)
    desk.edit("Operator draft")
    assert desk.history[-1].edited
    with pytest.raises(Rejected):
        desk.commit(turn, desk.revision)
    with pytest.raises(Rejected):
        review(task, source, cancelled())
    desk.close()
    assert not desk.history


def cancelled():
    stop = Event()
    stop.set()
    return stop


def test_context_and_restart(monkeypatch):
    seen = []
    monkeypatch.setattr(approval, "privacy", lambda: object())
    monkeypatch.setattr(approval, "inspect_text", lambda engine, text: seen.append(text))
    desk = Desk(retain=2)
    for task in tuple(TASKS)[:3]:
        desk.commit(review(task, TASKS[task], Event()), desk.revision)
    assert len(desk.history) == 2 and desk.context() == (TASKS["Akses"],)
    desk.authorization, p = desk.preview_work()(Event())
    desk.preview = p
    assert seen == [*desk.context(), desk.history[-1].source, p.body]
    desk.edit("changed")
    with pytest.raises(Rejected):
        desk.confirmation_work(human=True)(Event())
    desk.authorization, p = desk.preview_work()(Event())
    desk.preview = p
    assert desk.confirmation_work(human=True)(Event()) == p.digest
    with pytest.raises(Rejected):
        desk.confirmation_work(human=True)(Event())
    desk.close()
    assert Desk().history == [] and not desk.history
    with pytest.raises(Rejected):
        desk.preview_work()(Event())


@pytest.mark.parametrize("elapsed,active", [(9, True), (10, False), (20, False)])
def test_deadlines(elapsed, active):
    clock = [0]
    desk = Desk(idle=10, maximum=20, clock=lambda: clock[0])
    turn = review("Email", TASKS["Email"], Event())
    desk.commit(turn, desk.revision)
    while clock[0] + 9 < elapsed and elapsed == 20:
        clock[0] += 9
        assert desk.active(touch=True)
    clock[0] = elapsed
    assert desk.active() is active
    assert bool(desk.history) is active


def test_stale_cross_task_and_privacy(monkeypatch):
    desk = Desk()
    source = TASKS["Email"]
    turn = review("Email", source, Event())
    old = desk.revision
    desk.change()
    with pytest.raises(Rejected):
        desk.commit(turn, old)
    with pytest.raises(Rejected):
        review("Akses", source, Event())
    desk.commit(turn, desk.revision)
    monkeypatch.setattr(approval, "privacy", lambda: object())
    monkeypatch.setattr(
        approval, "inspect_text", lambda engine, text: (_ for _ in ()).throw(Rejected())
    )
    with pytest.raises(Rejected):
        desk.preview_work()(Event())
    assert desk.preview is None
    with pytest.raises(Rejected):
        approve(source)


@pytest.mark.parametrize(
    "error",
    [ConnectionRefusedError, ConnectionResetError, TimeoutError, PermissionError, ValueError],
)
def test_provider_failure_never_retries(error):
    calls = []

    class Provider:
        def assess(self, *args):
            calls.append(1)
            raise error()

        def close(self):
            pass

    view = Workspace(Provider())
    view.profile = "Personal"
    assert "FAILED" in view.assess(CASES["N001"], Event())
    assert calls == [1]
    view.close()
