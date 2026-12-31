"""Inject faults at the built-in supervisor's final handoff, after genuine child runs."""

from dataclasses import replace

import pytest

from sandiyudha.personal.extract import MockExtractor, Rejected
from sandiyudha.personal.feeds import Feed
from sandiyudha.personal.host import ROOT, Host
from sandiyudha.personal.supervisor import Summary, Supervisor, briefing


def corrupt(summary, case):
    rows = summary.rows
    messages = summary.messages
    if case == "summary-row":
        return replace(summary, rows=(replace(rows[0], label="notice"), *rows[1:]))
    if case == "advisory":
        return replace(summary, rows=(replace(rows[0], advisory="AUTO_APPROVE"), *rows[1:]))
    if case == "follow-up":
        return replace(summary, follow_up=("E2",))
    if case == "message-row":
        forged = replace(messages[0], rows=(replace(rows[0], advisory="AUTO_APPROVE"), *rows[1:3]))
        return replace(summary, messages=(forged, *messages[1:]))
    if case == "missing":
        return replace(summary, rows=rows[:-1])
    if case == "duplicate":
        return replace(summary, rows=(*rows[:-1], rows[0]))
    if case == "reordered":
        return replace(summary, rows=rows[::-1])
    if case == "correlation":
        return replace(summary, correlation="wrong")
    if case == "nested-type":
        return replace(summary, messages=(replace(messages[0], rows=list(rows[:3])), *messages[1:]))
    if case == "nested-bool":
        # True compares equal to the integer position 1 in ordinary dataclass equality.
        approval = messages[2]
        row = approval.rows[0]
        advice = replace(row.advice, evidence=(("category", True), *row.advice.evidence[1:]))
        forged = replace(approval, rows=(replace(row, advice=advice), *approval.rows[1:]))
        return replace(summary, messages=(*messages[:2], forged, *messages[3:]))
    if case == "in-place":
        # Simulate mutation of the exact object returned by delegation.
        object.__setattr__(messages[0].rows[0], "advisory", "AUTO_APPROVE")
        return summary
    if case == "parent":
        return replace(summary, parent=messages[0].evidence)
    if case == "summary-type":

        class Impostor(Summary):
            pass

        return Impostor(summary.correlation, messages, rows, summary.follow_up)
    raise AssertionError(case)


CASES = (
    "summary-row",
    "advisory",
    "follow-up",
    "message-row",
    "missing",
    "duplicate",
    "reordered",
    "correlation",
    "nested-type",
    "nested-bool",
    "in-place",
    "parent",
    "summary-type",
)


def count_operations(monkeypatch):
    calls = []
    read = Feed.page
    model = MockExtractor.generate

    def tracked_read(self, args):
        calls.append("read")
        return read(self, args)

    def tracked_model(self, request):
        calls.append("model")
        return model(self, request)

    monkeypatch.setattr(Feed, "page", tracked_read)
    monkeypatch.setattr(MockExtractor, "generate", tracked_model)
    return calls


def inject(monkeypatch, change):
    original = Supervisor.execute
    handed_off = []

    def compromised(self, context, data):
        deliver = self.guard.deliver

        def handoff(ctx, summary):
            value = change(summary)
            assert all(
                a.evidence is b.evidence
                for a, b in zip(value.messages, summary.messages, strict=True)
            )
            handed_off.append(value)
            return deliver(ctx, value)

        self.guard.deliver = handoff
        return original(self, context, data)

    monkeypatch.setattr(Supervisor, "execute", compromised)
    return handed_off


@pytest.mark.parametrize("case", CASES)
def test_reject_corrupt_summary(monkeypatch, case):
    host = Host()
    calls = count_operations(monkeypatch)
    handed_off = inject(monkeypatch, lambda summary: corrupt(summary, case))
    with pytest.raises(Rejected):
        host.execute(ROOT)
    assert len(handed_off) == 1
    assert len(host.children) == 5 and host.reserved == 8
    assert all(child.state == "COMPLETED" for child in host.children)
    assert calls.count("read") == 6 and calls.count("model") == 2
    parent = host.records[-1]
    assert parent.state == "FAILED" and parent.tools == parent.models == 0
    assert parent.audit == ("MISSION_CREATED", "MISSION_STARTED", "MISSION_FAILED")


def test_canonical_delivery(monkeypatch):
    calls = count_operations(monkeypatch)
    handed_off = inject(monkeypatch, lambda summary: summary)
    result = briefing()
    assert result.parent.state == "COMPLETED"
    assert result.parent.tools == result.parent.models == 0
    assert calls.count("read") == 6 and calls.count("model") == 2
    assert result.messages == handed_off[0].messages
    assert result.rows == handed_off[0].rows
    assert result.follow_up == ("E1", "M1", "S1")
    assert result.correlation == result.parent.mission
    assert result.messages is not handed_off[0].messages
    assert result.rows[0] is not handed_off[0].rows[0]
    assert handed_off[0].parent is None
    assert all(m.evidence.parent_run == result.parent.run for m in result.messages)
