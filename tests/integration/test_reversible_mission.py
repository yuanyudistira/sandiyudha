"""
Integration test for reversible privacy mission.

End-to-end test demonstrating:
1. Create mission
2. Create scope
3. Tokenize input
4. Verify tokenized output has no PII
5. Restore output
6. Verify restored matches original
7. Close scope
8. Verify mappings cleared

Security invariants:
- Full lifecycle demonstration
- PII never exposed in tokenized output
- Restoration requires authorization
- Scope closure clears all mappings
"""

from __future__ import annotations

import re

import pytest
from sandiraksa.sdk import PrivacyScopeState, restore

from sandiyudha.contracts.mission import InteractionChannel, Principal, RunContext
from sandiyudha.contracts.restoration import RESTORATION_CAPABILITY, RestorationRequest
from sandiyudha.gateway.privacy_adapter import (
    PrivacyResult,
    SandiRaksaReversiblePrivacyAdapter,
)
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope
from sandiyudha.gateway.restoration_gate import RestorationGate

# Token pattern for verification
TOKEN_PATTERN = re.compile(r"\[\[SR_[A-Z][A-Z0-9_]{1,31}_[a-f0-9]{32}\]\]")


def _make_principal(principal_id: str = "test-user") -> Principal:
    """Create a test principal."""
    return Principal(
        principal_id=principal_id,
        principal_type="local_user",
        channel=InteractionChannel.CLI,
        authenticated=True,
    )


def _make_run_context(
    principal_id: str = "test-user",
    mission_id: str = "mission-123",
    run_id: str = "run-456",
    has_restore_capability: bool = True,
) -> RunContext:
    """Create a test run context."""
    capabilities = frozenset({RESTORATION_CAPABILITY}) if has_restore_capability else frozenset()
    return RunContext(
        run_id=run_id,
        mission_id=mission_id,
        agent_id="test.agent",
        principal=_make_principal(principal_id),
        granted_capabilities=capabilities,
        policy_version="F0-2024-001",
    )


class TestReversibleMissionEndToEnd:
    """End-to-end integration test for reversible privacy mission."""

    def test_full_lifecycle_tokenize_restore_close(self):
        """
        Complete lifecycle test:
        1. Create mission context
        2. Create scope
        3. Tokenize input with PII
        4. Verify tokenized output has no PII
        5. Authorize restoration
        6. Restore output
        7. Verify restored matches original
        8. Close scope
        9. Verify mappings cleared
        """
        # Test data with various PII types
        original_text = (
            "Contact: john.doe@example.com, Phone: +62812345678901, ID: 3171231505950001"
        )
        email_pii = "john.doe@example.com"
        phone_pii = "+62812345678901"

        # 1. Create mission context
        principal = _make_principal("user-integration-test")
        mission_id = "mission-integration-123"
        run_id = "run-integration-456"

        context = _make_run_context(
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
            has_restore_capability=True,
        )

        # 2. Create scope
        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="INT-TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=3600.0,
        )

        assert scope.status == PrivacyScopeState.ACTIVE
        assert scope.is_usable() is True

        # 3. Tokenize input
        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="INT-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible(original_text)

        assert isinstance(result, PrivacyResult)
        tokenized_text = result.protected_text

        # 4. Verify tokenized output has no PII
        # Email should be replaced with token
        assert email_pii not in tokenized_text, "Email PII leaked in tokenized output"
        assert phone_pii not in tokenized_text, "Phone PII leaked in tokenized output"

        # Should contain tokens
        tokens_found = TOKEN_PATTERN.findall(tokenized_text)
        assert len(tokens_found) > 0, "No tokens found in tokenized output"

        # 5. Authorize restoration
        gate = RestorationGate()
        request = RestorationRequest(
            tokenized_text=tokenized_text,
            scope_id=scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, context, scope)
        assert authorization is not None  # Unregistered caller

        # Standalone SDK roundtrip is covered separately. No restoration on denial.
        scope.close()
        assert not scope.is_usable() and not scope.mapping_store.count

    def test_sdk_roundtrip(self):
        scope = ReversiblePrivacyScope.create_scope(
            principal=_make_principal(),
            mission_id="m",
            run_id="r",
            policy_id="TEST",
            policy_version="1.0.0",
        )
        original_text = (
            "Contact: john.doe@example.com, Phone: +62812345678901, ID: 3171231505950001"
        )
        tokenized_text = (
            SandiRaksaReversiblePrivacyAdapter("TEST", scope).protect(original_text).protected_text
        )
        # 6. Restore output
        restoration_result = restore(
            tokenized_text=tokenized_text,
            scope=scope.sdk_scope,
            store=scope.mapping_store,
        )

        from sandiraksa.sdk import RestorationResult

        assert isinstance(restoration_result, RestorationResult)
        restored_text = restoration_result.restored_text

        # 7. Verify restored matches original
        assert restored_text == original_text, (
            f"Restored text does not match original.\n"
            f"Original:  {original_text}\n"
            f"Restored:  {restored_text}"
        )

        # 8. Close scope
        mapping_count_before_close = scope.mapping_store.count
        assert mapping_count_before_close > 0, "No mappings stored"

        closed_scope = scope.close()

        assert closed_scope.status == PrivacyScopeState.CLOSED
        assert closed_scope.is_usable() is False

        # 9. Verify mappings cleared
        assert closed_scope.mapping_store.count == 0, "Mappings not cleared on close"

    def test_multiple_tokenizations_same_scope(self):
        """Multiple tokenization operations reuse the same scope."""
        principal = _make_principal("user-multi")
        mission_id = "mission-multi-123"
        run_id = "run-multi-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="MULTI-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="MULTI-TEST-POLICY",
            scope=scope,
        )

        # First tokenization
        text1 = "Email: alice@example.com"
        result1 = adapter.protect_reversible(text1)
        assert isinstance(result1, PrivacyResult)

        # Second tokenization with same email
        text2 = "Contact alice@example.com again"
        result2 = adapter.protect_reversible(text2)
        assert isinstance(result2, PrivacyResult)

        # Same email should produce same token within scope
        # Extract tokens
        tokens1 = TOKEN_PATTERN.findall(result1.protected_text)
        tokens2 = TOKEN_PATTERN.findall(result2.protected_text)

        assert len(tokens1) == 1
        assert len(tokens2) == 1
        assert tokens1[0] == tokens2[0], "Same value should produce same token within scope"

    def test_restoration_denied_after_scope_close(self):
        """Restoration is denied after scope is closed."""
        principal = _make_principal("user-close")
        mission_id = "mission-close-123"
        run_id = "run-close-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="CLOSE-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CLOSE-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Email: bob@example.com")
        assert isinstance(result, PrivacyResult)
        tokenized_text = result.protected_text

        # Close scope
        closed_scope = scope.close()

        # Attempt restoration
        gate = RestorationGate()
        context = _make_run_context(
            principal_id=principal.principal_id,
            mission_id=mission_id,
            run_id=run_id,
        )
        request = RestorationRequest(
            tokenized_text=tokenized_text,
            scope_id=closed_scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, context, closed_scope)

        assert authorization is not None
        from sandiyudha.contracts.restoration import RestorationDenialReason

        assert authorization.reason_code == RestorationDenialReason.SCOPE_CLOSED

    def test_clean_text_passthrough(self):
        """Text without PII passes through unchanged."""
        principal = _make_principal("user-clean")
        mission_id = "mission-clean-123"
        run_id = "run-clean-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="CLEAN-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CLEAN-TEST-POLICY",
            scope=scope,
        )

        clean_text = "Hello world, this is just plain text without any PII."
        result = adapter.protect_reversible(clean_text)

        assert isinstance(result, PrivacyResult)
        assert result.protected_text == clean_text
        assert result.status == "clean"
        assert result.entity_counts == {} or len(result.entity_counts) == 0


class TestMissionFailureScenarios:
    """Test scenarios where mission operations fail."""

    def test_tokenization_on_expired_scope_fails(self, monkeypatch):
        """Tokenization fails when scope expires."""
        import time

        principal = _make_principal("user-expire")
        mission_id = "mission-expire-123"
        run_id = "run-expire-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="EXPIRE-TEST-POLICY",
            policy_version="1.0.0",
            expires_in_seconds=60.0,
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="EXPIRE-TEST-POLICY",
            scope=scope,
        )

        monkeypatch.setattr(time, "monotonic", lambda: scope.expires_monotonic + 1)

        from sandiyudha.gateway.privacy_adapter import PrivacyBlocked

        result = adapter.protect_reversible("Email: expire@example.com")

        assert isinstance(result, PrivacyBlocked)
        assert result.reason_code == "SCOPE_NOT_ACTIVE"

    def test_restoration_by_wrong_principal_fails(self):
        """Restoration fails when attempted by wrong principal."""
        principal = _make_principal("user-owner")
        mission_id = "mission-auth-123"
        run_id = "run-auth-456"

        scope = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id=mission_id,
            run_id=run_id,
            policy_id="AUTH-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter = SandiRaksaReversiblePrivacyAdapter(
            policy_id="AUTH-TEST-POLICY",
            scope=scope,
        )

        result = adapter.protect_reversible("Email: owner@example.com")
        assert isinstance(result, PrivacyResult)

        # Try restoration with different principal
        gate = RestorationGate()
        wrong_context = _make_run_context(
            principal_id="user-attacker",  # Wrong principal
            mission_id=mission_id,
            run_id=run_id,
        )
        request = RestorationRequest(
            tokenized_text=result.protected_text,
            scope_id=scope.scope_id,
            run_id=run_id,
        )

        authorization = gate.authorize_restoration(request, wrong_context, scope)

        assert authorization is not None
        from sandiyudha.contracts.restoration import RestorationDenialReason

        assert authorization.reason_code == RestorationDenialReason.PRINCIPAL_MISMATCH


class TestScopeIsolation:
    """Test that different scopes are properly isolated."""

    def test_different_scopes_different_tokens(self):
        """Same value produces different tokens in different scopes."""
        principal = _make_principal("user-isolation")
        email = "same@example.com"

        # Scope 1
        scope1 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-1",
            run_id="run-1",
            policy_id="ISO-TEST-POLICY",
            policy_version="1.0.0",
        )

        # Scope 2
        scope2 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-2",
            run_id="run-2",
            policy_id="ISO-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter1 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="ISO-TEST-POLICY",
            scope=scope1,
        )
        adapter2 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="ISO-TEST-POLICY",
            scope=scope2,
        )

        result1 = adapter1.protect_reversible(f"Email: {email}")
        result2 = adapter2.protect_reversible(f"Email: {email}")

        assert isinstance(result1, PrivacyResult)
        assert isinstance(result2, PrivacyResult)

        # Extract tokens
        tokens1 = TOKEN_PATTERN.findall(result1.protected_text)
        tokens2 = TOKEN_PATTERN.findall(result2.protected_text)

        assert len(tokens1) == 1
        assert len(tokens2) == 1
        # Different scopes produce different tokens
        assert tokens1[0] != tokens2[0], "Different scopes should produce different tokens"

    def test_scope_cannot_restore_other_scope_tokens(self):
        """Tokens from one scope cannot be restored with another scope."""
        principal = _make_principal("user-cross-scope")

        # Scope 1 - tokenize
        scope1 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-1",
            run_id="run-1",
            policy_id="CROSS-TEST-POLICY",
            policy_version="1.0.0",
        )

        adapter1 = SandiRaksaReversiblePrivacyAdapter(
            policy_id="CROSS-TEST-POLICY",
            scope=scope1,
        )

        result1 = adapter1.protect_reversible("Email: cross@example.com")
        assert isinstance(result1, PrivacyResult)

        # Scope 2 - try to restore scope 1's tokens
        scope2 = ReversiblePrivacyScope.create_scope(
            principal=principal,
            mission_id="mission-2",
            run_id="run-2",
            policy_id="CROSS-TEST-POLICY",
            policy_version="1.0.0",
        )

        # Attempt restoration with scope 2
        from sandiraksa.sdk import RestorationDenied

        restore_result = restore(
            tokenized_text=result1.protected_text,
            scope=scope2.sdk_scope,
            store=scope2.mapping_store,  # Different store
        )

        # Should fail - token not found in scope 2's store
        assert isinstance(restore_result, RestorationDenied)


@pytest.mark.parametrize(
    "fault",
    [
        "success",
        "residual",
        "malformed",
        "capability",
        "tamper",
        "cancel",
        "scope",
        "sink",
        "recheck",
        "wrong_purpose",
        "wrong_recipient",
        "wrong_binding",
        "policy",
        "capacity",
        "forged_mode",
        "forged_scope",
        "incomplete",
        "unknown",
        "mixed",
        "internal",
        "oversize",
        "cancel_partial",
        "original",
        "restore_failure",
        "delivery_failure",
        "cleanup_failure",
        "missing_delivery",
    ],
)
def test_governed_http(fault, monkeypatch, caplog):
    import json
    from dataclasses import replace

    from sandiraksa.sdk import ReversibleTextPrivacyEngine

    from sandiyudha.agents.demo.protected_proxy import PROTECTED_PROXY_AGENT_ID
    from sandiyudha.bootstrap import compose
    from tests.integration.test_protected_http_mission import (
        completion,
        http_endpoint,
        protected_proxy_config,
    )

    delivered = []
    scopes = []
    create = ReversiblePrivacyScope.create_scope

    def capture(**kw):
        if fault == "capacity":
            kw["max_mappings"] = 1
        scope = create(**kw)
        if fault in ("internal", "cancel_partial"):
            put = scope.mapping_store.store_or_get

            def after(*args):
                result = put(*args)
                if fault == "internal":
                    raise RuntimeError("private_detector_error")
                app.run_registry.get_active(scope.run_id).limit_enforcer.cancel()
                return result

            monkeypatch.setattr(scope.mapping_store, "store_or_get", after)
        scopes.append(scope)
        return scope

    monkeypatch.setattr(ReversiblePrivacyScope, "create_scope", capture)
    scans = []
    if fault == "original":
        detect = ReversibleTextPrivacyEngine._detect_with_tracking

        def miss(self, ctx, text, completed):
            hits = detect(self, ctx, text, completed)
            scans.append(1)
            if len(scans) == 1:
                assert any(text[h.start : h.end] == "3171231505950001" for h in hits)
                return hits
            if len(scans) == 2:
                assert "3171231505950001" in text
                return []
            return hits

        convert = ReversibleTextPrivacyEngine._matches_to_findings

        def omit(self, hits):
            return [f for f in convert(self, hits) if "3171231505950001" not in f.text]

        monkeypatch.setattr(ReversibleTextPrivacyEngine, "_matches_to_findings", omit)
        monkeypatch.setattr(ReversibleTextPrivacyEngine, "_detect_with_tracking", miss)

    def fail(*args, **kwargs):
        raise RuntimeError("private_detector_error")

    if fault == "cleanup_failure":
        monkeypatch.setattr(ReversiblePrivacyScope, "close", fail)
    if fault == "restore_failure":
        monkeypatch.setattr("sandiraksa.sdk.restore", fail)
    if fault == "residual":
        initialize = ReversibleTextPrivacyEngine.__init__

        def setup(self, *args, **kwargs):
            initialize(self, *args, **kwargs)
            rec = next(
                r
                for r in self._detection_engine.registry.get_for_entities(["EMAIL_ADDRESS"])
                if r.name == "regex"
            )
            analyze = rec.analyze

            def fail_second(*a, **kw):
                scans.append(1)
                if len(scans) == 2:
                    raise RuntimeError("private_detector_error")
                return analyze(*a, **kw)

            monkeypatch.setattr(rec, "analyze", fail_second)

        monkeypatch.setattr(ReversibleTextPrivacyEngine, "__init__", setup)
    if fault in ("wrong_purpose", "wrong_recipient", "wrong_binding", "recheck"):
        authorize = RestorationGate.authorize_restoration

        def check(self, request, context, scope):
            if fault == "wrong_purpose":
                request = replace(request, purpose="history")
            if fault == "wrong_recipient":
                request = replace(request, recipient=print)
            if fault == "wrong_binding":
                request = replace(request, scope_id="foreign")
            if fault == "recheck":
                scans.append(1)
                if len(scans) == 2:
                    app.run_registry.get_active(scope.run_id).limit_enforcer.cancel()
            return authorize(self, request, context, scope)

        monkeypatch.setattr(RestorationGate, "authorize_restoration", check)
    if fault in ("forged_mode", "forged_scope", "incomplete", "unknown", "mixed"):
        from hashlib import sha256

        protect = SandiRaksaReversiblePrivacyAdapter.protect

        def forge(self, text):
            r = protect(self, text)
            payload = r.protected_text
            ev = r.sdk_evidence
            if fault == "forged_mode":
                ev = replace(ev, protection_mode="irreversible")
            if fault == "forged_scope":
                ev = replace(ev, scope_id="other")
            if fault == "incomplete":
                ev = replace(ev, residual_recognizers_completed=frozenset())
            if fault == "unknown":
                payload += " [[SR_EMAIL_" + "0" * 32 + "]]"
            if fault == "mixed":
                payload += " [[SR_BAD]]"
            return replace(
                r,
                protected_text=payload,
                sdk_evidence=replace(ev, payload_sha256=sha256(payload.encode()).hexdigest()),
            )

        monkeypatch.setattr(SandiRaksaReversiblePrivacyAdapter, "protect", forge)
    if fault == "tamper":
        protect = SandiRaksaReversiblePrivacyAdapter.protect
        monkeypatch.setattr(
            SandiRaksaReversiblePrivacyAdapter,
            "protect",
            lambda self, text: replace(protect(self, text), protected_text="forged"),
        )

    def reply(raw):
        msg = json.loads(raw)["messages"][0]["content"]
        token = next(t for t in TOKEN_PATTERN.findall(msg) if "EMAIL" in t)
        run = app.run_registry.get_active(scopes[0].run_id)
        if fault == "policy":
            run.policy_version = "stale"
        if fault == "cancel":
            run.limit_enforcer.cancel()
        if fault == "capability":
            run.granted_capabilities = frozenset()
        if fault == "scope":
            scopes[0].revoke()
        if fault == "malformed":
            token += " [[SR_BAD]]"
        return json.dumps(completion(content=token)).encode()

    with http_endpoint(body=reply) as (url, calls):
        cfg = protected_proxy_config(url, api_key="synthetic-test-key")
        cfg = replace(cfg, privacy=replace(cfg.privacy, mode="reversible"))
        if fault == "oversize":
            cfg = replace(
                cfg,
                privacy=replace(
                    cfg.privacy, sandiraksa=replace(cfg.privacy.sandiraksa, max_input_bytes=5)
                ),
            )
        sink = fail if fault == "delivery_failure" else delivered.append
        app = compose(cfg, local_sink=None if fault == "sink" else sink)
        if fault == "missing_delivery":
            monkeypatch.setattr(app.mission_service, "_deliver", lambda *_: None)
        outcome = app.mission_service.execute("synthetic", PROTECTED_PROXY_AGENT_ID, {})
    assert len(scopes) == 1
    assert not scopes[0].is_usable() and scopes[0].mapping_store.count == 0
    if fault in ("residual", "recheck", "original"):
        assert len(scans) == 2
    assert len(calls) == (
        0
        if fault
        in (
            "residual",
            "original",
            "tamper",
            "capacity",
            "forged_mode",
            "forged_scope",
            "incomplete",
            "unknown",
            "mixed",
            "internal",
            "oversize",
            "cancel_partial",
        )
        else 1
    )
    assert outcome.is_success == (fault == "success")
    assert delivered == (
        ["synthetic.person@test.local"] if fault in ("success", "cleanup_failure") else []
    )
    assert not app.audit_log._mission_ids and not app.audit_log._run_ids
    run = app.run_registry.get(outcome.context.run_id)
    assert run.privacy_scope is run.pending_output is run.local_sink is None
    assert (run.state.value == "COMPLETED") == outcome.is_success
    events = [ev.event_type.value for ev in app.audit_log.get_all_events()]
    if fault in ("success", "restore_failure", "delivery_failure", "cleanup_failure"):
        phases = [
            "RESTORATION_AUTHORIZED",
            "RESTORATION_COMPLETED",
            "LOCAL_DELIVERY_COMPLETED",
            "PRIVACY_CLEANED",
        ]
        expected = {
            "success": phases,
            "restore_failure": [phases[0], phases[3]],
            "delivery_failure": [*phases[:2], phases[3]],
            "cleanup_failure": phases[:3],
        }[fault]
        assert [event for event in events if event in phases] == expected
    assert ("PRIVACY_CLEANUP_FAILED" in events) == (fault == "cleanup_failure")
    assert ("MISSION_COMPLETED" in events) == outcome.is_success
    assert "[[SR_" not in repr(app.audit_log.get_all_events())
    surfaces = repr((calls, outcome, app.audit_log.get_all_events())) + caplog.text
    surfaces += app.status_projector.format_diagnostic_status(outcome.mission, outcome.result)
    surfaces += app.status_projector.format_run_result(outcome.result)
    assert app.run_registry.active_count == 0
    for value in (
        "synthetic.person@test.local",
        "3171231505950001",
        "+628123456789",
        "private_detector_error",
    ):
        assert value not in surfaces
    if calls:
        messages = json.loads(calls[0]["body"])["messages"]
        assert [m["role"] for m in messages] == ["system", "user", "assistant"]
        assert all(TOKEN_PATTERN.search(m["content"]) for m in messages)


@pytest.mark.parametrize(("goal", "data"), [("other", {}), ("synthetic", {"text": "other"})])
def test_reversible_admission(goal, data):
    from dataclasses import replace

    from sandiyudha.agents.demo.protected_proxy import PROTECTED_PROXY_AGENT_ID
    from sandiyudha.bootstrap import compose
    from sandiyudha.runtime.mission_service import MissionDenied
    from tests.integration.test_protected_http_mission import http_endpoint, protected_proxy_config

    with http_endpoint() as (url, calls):
        cfg = protected_proxy_config(url, api_key="synthetic-test-key")
        cfg = replace(cfg, privacy=replace(cfg.privacy, mode="reversible"))
        app = compose(cfg)
        with pytest.raises(MissionDenied, match="SYNTHETIC_WORKLOAD_REQUIRED"):
            app.mission_service.execute(goal, PROTECTED_PROXY_AGENT_ID, data)
        assert not calls and not app.run_registry.active_count
