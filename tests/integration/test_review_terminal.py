"""Exercise the real CLI and inspect retained references after the host releases the run."""

import sys
from datetime import UTC, datetime, timedelta

import pytest

from sandiyudha.bootstrap import compose_review
from sandiyudha.contracts.events import EventType
from sandiyudha.contracts.mission import MissionStatus
from sandiyudha.experience import review
from sandiyudha.runtime.run_registry import RunState


@pytest.mark.parametrize(
    ("fault", "code", "mission_state", "run_state", "event"),
    [
        ("after_audit", 1, "FAILED", "FAILED", "MISSION_FAILED"),
        ("before_transition", 130, "CANCELLED", "CANCELLED", "MISSION_CANCELLED"),
        ("after_transition", 130, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("before_run_completion", 130, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("after_run_completion", 130, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("deadline", 1, "FAILED", "FAILED", "MISSION_FAILED"),
        ("cleanup", 1, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("output", 130, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("mid_run_completion", 130, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
        ("normal", 0, "SUCCEEDED", "COMPLETED", "MISSION_COMPLETED"),
    ],
)
def test_terminal_boundary(monkeypatch, capsys, fault, code, mission_state, run_state, event):
    host = compose_review()
    registry = host.run_registry
    audit = host._audit_log
    real_finish = audit.finish
    real_transition = host._transition_mission
    real_complete = registry.complete
    real_cleanup = host._cleanup_privacy
    write = sys.stdout.write
    transitions = []
    rewrites = []
    runs = []
    writes = []
    injected = []

    def trip(site):
        if site == fault and not injected:
            injected.append(site)
            if site in {"after_audit", "cleanup"}:
                raise RuntimeError("TEST_CANARY")
            raise KeyboardInterrupt

    def transition(mission, target):
        if target == MissionStatus.SUCCEEDED:
            trip("before_transition")
        if mission.is_terminal():
            rewrites.append("mission")
        real_transition(mission, target)
        transitions.append(mission)
        if target == MissionStatus.SUCCEEDED:
            trip("after_transition")

    def finish(*args):
        runs.append(registry.get(args[1]))
        real_finish(*args)
        if fault == "deadline":
            injected.append(fault)
            object.__setattr__(
                runs[0].limit_enforcer._limits, "deadline", datetime.now(UTC) - timedelta(seconds=1)
            )
        trip("after_audit")

    def complete(run_id, state):
        if state == RunState.COMPLETED:
            trip("before_run_completion")
        if not registry.get(run_id).is_active():
            rewrites.append("run")
        if fault == "mid_run_completion":
            registry.get(run_id).state = state
            trip(fault)
        real_complete(run_id, state)
        if state == RunState.COMPLETED:
            trip("after_run_completion")

    def cleanup(run):
        real_cleanup(run)
        trip("cleanup")

    def emit(frame):
        writes.append(1)
        trip("output")
        return write(frame)

    monkeypatch.setattr(review, "compose_review", lambda: host)
    monkeypatch.setattr(host, "_transition_mission", transition)
    monkeypatch.setattr(host, "_cleanup_privacy", cleanup)
    monkeypatch.setattr(audit, "finish", finish)
    monkeypatch.setattr(registry, "complete", complete)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "write", emit)
    status = review.command(["review", "run", "C03"])
    out, err = capsys.readouterr()
    assert injected == ([] if fault == "normal" else [fault])
    assert not rewrites
    assert status == code
    assert len(writes) == int(fault in {"normal", "output"})
    assert not out if code else out.endswith("END OF ADVICE\n")
    assert err == {0: "", 1: "REVIEW_UNAVAILABLE\n", 130: "REVIEW_INTERRUPTED\n"}[code]
    assert not host.executing and not registry.total_count
    assert len(transitions) == 2 and len(runs) == 1
    mission = transitions[-1]
    run = runs[0]
    assert mission.status == MissionStatus[mission_state]
    assert run.state == RunState[run_state] and run.completed_at
    events = audit.get_all_events()
    assert [e.event_type for e in events] == [
        EventType.MISSION_CREATED,
        EventType.MISSION_STARTED,
        EventType[event],
    ]
    assert all(e.mission_id == mission.mission_id for e in events)
    assert all(e.run_id == run.run_id for e in events[1:])
    assert "TEST_CANARY" not in repr(events)


def test_review_completion_cannot_overlap(monkeypatch):
    from sandiyudha.runtime.mission_service import MissionAdmissionError

    host = compose_review()
    audit = host._audit_log
    finish = audit.finish

    def submit():
        return host.execute("synthetic", "review.approval", {"case_id": "C01"})

    def nested(*args):
        finish(*args)
        with pytest.raises(MissionAdmissionError, match="WORKER_BUSY"):
            submit()

    monkeypatch.setattr(audit, "finish", nested)
    assert submit().is_success
    assert audit.event_count == 3
    assert not host.executing and not host.run_registry.total_count
