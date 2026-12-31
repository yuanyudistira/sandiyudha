from dataclasses import replace

import pytest

from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.personal.extract import MockExtractor, Rejected, extract, invoke
from sandiyudha.personal.feeds import Feed, run_feed, verify_rows
from sandiyudha.personal.host import MANUAL, ROOT, Extraction, Host, PersonalAudit
from sandiyudha.personal.manual import review
from sandiyudha.personal.supervisor import Supervisor, briefing, validate
from sandiyudha.runtime.mission_service import MissionAdmissionError, MissionService
from sandiyudha.runtime.registry import AgentRegistry


def test_host_lifecycle(monkeypatch):
    calls = []
    original = MissionService.execute

    def trace(self, *a, **kw):
        calls.append(self)
        return original(self, *a, **kw)

    monkeypatch.setattr(MissionService, "execute", trace)
    host = Host()
    assert host.execute(MANUAL, "request vpn for 8 hours").facts.hours == 8
    assert len(calls) == 1 and not calls[0].run_registry.total_count
    assert host.records[0].agent == MANUAL
    assert host.records[0].audit[-1] == "MISSION_COMPLETED"
    assert host.records[0].models == 1
    with pytest.raises(Rejected):
        host.execute(MANUAL, "request vpn")


@pytest.mark.parametrize(
    "kind", ["foreign", "malformed", "cancelled", "expired", "untrusted", "unsupported"]
)
def test_reject_before_model(monkeypatch, kind):
    monkeypatch.setattr(MockExtractor, "generate", lambda *a: pytest.fail("invoked"))
    host = Host()
    text = "request vpn"
    if kind == "foreign":
        monkeypatch.setattr(
            Extraction,
            "execute",
            lambda self, ctx, data: invoke("VPN", self.facade, ctx.model_copy()),
        )
    if kind == "malformed":
        text = "request vpn TEST_CANARY"
    if kind == "cancelled":
        host.stop.set()
    if kind == "expired":
        from datetime import UTC, datetime

        from sandiyudha.governance.limits import LimitEnforcer, Limits

        host.budget = LimitEnforcer(Limits(deadline=datetime(2020, 1, 1, tzinfo=UTC)))
    if kind == "untrusted":
        register = AgentRegistry.register
        monkeypatch.setattr(
            AgentRegistry,
            "register",
            lambda self, agent, **kw: register(self, agent, trust_level=TrustLevel.UNTRUSTED),
        )
    if kind == "unsupported":
        with pytest.raises(Rejected):
            host.execute("personal.unknown", text)
        return
    with pytest.raises(Rejected):
        host.execute(MANUAL, text)
    assert all(x.models == 0 for x in host.records)


def test_cancel_during_model(monkeypatch):
    host = Host()
    original = MockExtractor.generate

    def cancel(self, request):
        host.stop.set()
        return original(self, request)

    monkeypatch.setattr(MockExtractor, "generate", cancel)
    with pytest.raises(Rejected):
        host.execute(MANUAL, "request user")
    assert host.records[0].state == "CANCELLED"
    assert host.records[0].audit[-1] == "MISSION_CANCELLED"
    assert "MISSION_COMPLETED" not in host.records[0].audit


def test_fault_after_audit(monkeypatch):
    original = PersonalAudit.finish

    def fail(*a):
        original(*a)
        raise RuntimeError("TEST_CANARY")

    monkeypatch.setattr(PersonalAudit, "finish", fail)
    host = Host()
    with pytest.raises(Rejected):
        host.execute(MANUAL, "request user")
    assert host.records[0].state == "FAILED"
    assert host.records[0].audit[-1] == "MISSION_FAILED"
    assert "MISSION_COMPLETED" not in host.records[0].audit


def test_delegation_admission(monkeypatch):
    host = Host()
    original = Supervisor.execute

    def attack(self, context, input_data):
        for fn in (
            lambda: host.delegate(context.model_copy(), "email"),
            lambda: host.delegate(context, "security"),
            lambda: host._issue("personal.email", None, host.root),
            lambda: run_feed("email"),
            lambda: extract("vpn"),
            lambda: review("request user"),
            lambda: host.root.service.execute("synthetic", ROOT, {}, context.limits),
        ):
            with pytest.raises((Rejected, MissionAdmissionError)):
                fn()
        assert not host.children and host.reserved == 0
        return original(self, context, input_data)

    monkeypatch.setattr(Supervisor, "execute", attack)
    report = host.execute(ROOT)
    assert host.reserved == 8 and len(report.messages) == 5
    assert sum(r.tools for r in host.records) == 6
    assert sum(r.models for r in host.records) == 2
    assert len({r.run for r in host.records}) == 6
    assert all(r.parent_run == host.records[-1].run for r in host.children)
    with pytest.raises(Rejected):
        host.delegate(None, "email")


def test_no_inference_during_verification(monkeypatch):
    calls = []
    read = Feed.page
    model = MockExtractor.generate

    def count_model(self, request):
        calls.append("model")
        return model(self, request)

    def count_read(self, args):
        calls.append("read")
        return read(self, args)

    monkeypatch.setattr(Feed, "page", count_read)
    monkeypatch.setattr(MockExtractor, "generate", count_model)
    report = briefing()
    assert calls.count("model") == 2 and calls.count("read") == 6
    assert report.parent.tools == report.parent.models == 0
    before = calls.copy()
    for msg in report.messages:
        verify_rows(msg.source, msg.rows)
    validate(report.correlation, report.messages, parent_run=report.parent.run)
    assert calls == before
    forged = replace(report.messages[0].evidence, parent_run="fake")
    with pytest.raises(Rejected):
        validate(
            report.correlation, (replace(report.messages[0], evidence=forged), *report.messages[1:])
        )
    assert calls == before


def test_wrong_budget(monkeypatch):
    from sandiyudha.personal import host

    monkeypatch.setattr(host, "MAX_OPERATIONS", 2)
    scope = Host()
    with pytest.raises(Rejected):
        scope.execute(ROOT)
    assert len(scope.children) == 1 and scope.reserved == 2
    assert scope.records[-1].state == "FAILED"
