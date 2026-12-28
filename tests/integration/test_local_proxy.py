"""Real loopback HTTP and mission-level regression evidence for F1-A."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from contextlib import contextmanager, suppress
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from typing import TYPE_CHECKING

import pytest

from sandiyudha.agents.demo.proxy import (
    PROXY_AGENT_ID,
    PROXY_MODEL_ALIAS,
    PROXY_PROMPT,
    PROXY_PURPOSE,
)
from sandiyudha.bootstrap import compose
from sandiyudha.config import Config, ConfigError, ModelConfig
from sandiyudha.config import LiteLLMConfig as HostProxyConfig
from sandiyudha.contracts.agent import AgentResult, AgentStatus, TrustLevel
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import (
    ExecutionLimits,
    InteractionChannel,
    Mission,
    MissionStatus,
    Principal,
)
from sandiyudha.contracts.model import Message, MessageRole, ModelCapability, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.gateway.adapters import (
    AdapterAuthError,
    AdapterResponseError,
    AdapterTimeoutError,
    LiteLLMConfig,
    LiteLLMProxyAdapter,
)
from sandiyudha.gateway.model import ModelDenied
from sandiyudha.gateway.model_registry import BackendType, ModelRegistry
from sandiyudha.governance.limits import LimitEnforcer, Limits
from sandiyudha.governance.policy import PolicyDenied
from sandiyudha.runtime.registry import RegistrationDenied
from sandiyudha.runtime.run_registry import RunState

if TYPE_CHECKING:
    from sandiyudha.bootstrap import Application

SYNTHETIC_REPLY = "Verified synthetic response."


def completion(*, finish_reason="stop", content=SYNTHETIC_REPLY):
    return {
        "choices": [
            {
                "finish_reason": finish_reason,
                "message": {"role": "assistant", "content": content},
            }
        ],
        "usage": {"prompt_tokens": 7, "completion_tokens": 4, "total_tokens": 11},
    }


@contextmanager
def http_endpoint(
    *, status=200, headers=None, body=None, delay=0, stream=False, port=0, request_seen=None
):
    """Stub an upstream with real HTTP, including failures before returning a response."""
    requests = []
    response_body = json.dumps(completion()).encode() if body is None else body

    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            count = int(self.headers.get("Content-Length", 0))
            incoming = self.rfile.read(count)
            requests.append((self.command, self.path, self.headers.get("Authorization"), incoming))
            if request_seen is not None:
                request_seen.set()
            if delay and not stream:
                time.sleep(delay)
            self.send_response(status)
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            with suppress(OSError):
                if stream:
                    for byte in response_body:
                        self.wfile.write(bytes([byte]))
                        time.sleep(delay)
                else:
                    self.wfile.write(response_body)

        do_POST = respond
        do_GET = respond

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join()


def adapter(url, **kwargs):
    return LiteLLMProxyAdapter(LiteLLMConfig(base_url=url, **kwargs))


def request(**updates):
    data = {
        "model_alias": PROXY_MODEL_ALIAS,
        "messages": [Message(role=MessageRole.USER, content=PROXY_PROMPT)],
        "purpose": PROXY_PURPOSE,
        "classification": Classification.PUBLIC,
        "max_tokens": 16,
    }
    return ModelRequest(**(data | updates))


def proxy_config(url, **kwargs):
    return Config(
        model=ModelConfig(mode="litellm", default_alias=PROXY_MODEL_ALIAS),
        litellm=HostProxyConfig(base_url=url, **kwargs),
    )


def register_run(
    app: Application, *, agent_id=PROXY_AGENT_ID, budget=None, trust=TrustLevel.BUILTIN
):
    return app.run_registry.register(
        mission_id="test-mission",
        agent_id=agent_id,
        principal=Principal(
            principal_id="test", channel=InteractionChannel.CLI, authenticated=True
        ),
        trust_level=trust,
        granted_capabilities=frozenset(),
        policy_version=app.policy.version,
        limit_enforcer=LimitEnforcer(budget or Limits(max_steps=1, timeout_seconds=5)),
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:4000",
        "http://127.0.0.1.example.test:4000",
        "http://127.0.0.1@127.0.0.1:4000",
        "http://127.0.0.1:0",
        "http://127.0.0.1:65536",
        "http://127.0.0.1:04000",
        "http://127.0.0.1:",
        "https://127.0.0.1:4000",
        "http://127.0.0.1/path",
        "http://127.0.0.1?",
        "http://127.0.0.1#fragment",
        "http://127.0.0.1\\",
        " http://127.0.0.1",
        "http://127.0.0.1\n",
        "http://[::1%25lo]:4000",
        "http://2130706433",
    ],
)
def test_config_and_adapter_reject_ambiguous_origins(url):
    with pytest.raises(ValueError, match="UNSAFE_ENDPOINT"):
        adapter(url)
    with pytest.raises(ConfigError, match="UNSAFE_ENDPOINT"):
        proxy_config(url)


def test_redirect_rejected_for_post_and_health():
    with (
        http_endpoint() as (target, target_calls),
        http_endpoint(status=307, headers={"Location": target}) as (origin, origin_calls),
    ):
        client = adapter(origin, api_key="synthetic-test-key")
        with pytest.raises(AdapterResponseError, match="REDIRECT_DENIED"):
            client.generate(request())
        assert client.is_available() is False
    assert [(method, path) for method, path, *_ in origin_calls] == [
        ("POST", "/chat/completions"),
        ("GET", "/health/liveliness"),
    ]
    assert target_calls == []


def test_environment_proxy_is_ignored(monkeypatch):
    with http_endpoint() as (proxy, proxy_calls), http_endpoint() as (origin, origin_calls):
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
            monkeypatch.setenv(name, proxy)
        for name in ("NO_PROXY", "no_proxy"):
            monkeypatch.setenv(name, "")
        client = adapter(origin)
        assert client.generate(request()).content == SYNTHETIC_REPLY
        assert client.is_available() is True
    assert len(origin_calls) == 2
    assert proxy_calls == []


@pytest.mark.parametrize(
    ("status", "headers", "body", "error"),
    [
        (401, {}, b"", AdapterAuthError),
        (403, {}, b"", AdapterAuthError),
        (404, {}, b"", AdapterResponseError),
        (429, {}, b"", AdapterResponseError),
        (503, {}, b"", AdapterResponseError),
        (200, {"Content-Length": "broken"}, b"{}", AdapterResponseError),
        (200, {"Content-Length": "100"}, b"{}", AdapterResponseError),
        (200, {}, b"invalid-json", AdapterResponseError),
        (200, {}, b"\xff", AdapterResponseError),
        (200, {}, b"[]", AdapterResponseError),
        (200, {}, b'{"choices":[]}', AdapterResponseError),
        (
            200,
            {},
            json.dumps(completion(finish_reason="tool_calls")).encode(),
            AdapterResponseError,
        ),
        (200, {}, json.dumps(completion(finish_reason="length")).encode(), AdapterResponseError),
        (200, {}, json.dumps(completion(content=None)).encode(), AdapterResponseError),
    ],
)
def test_rejects_http_and_completion_errors(status, headers, body, error):
    with (
        http_endpoint(status=status, headers=headers, body=body) as (url, calls),
        pytest.raises(error),
    ):
        adapter(url).generate(request())
    assert len(calls) == 1


@pytest.mark.parametrize("headers", [{}, {"Content-Length": "1001"}])
def test_response_size_limit_with_and_without_content_length(headers):
    with http_endpoint(headers=headers, body=b"x" * 1001) as (url, calls):
        client = adapter(url, max_response_size=1000)
        with pytest.raises(AdapterResponseError, match="RESPONSE_TOO_LARGE"):
            client.generate(request())
        assert client.is_available() is False
    assert len(calls) == 2


def test_request_limit_prevents_http():
    with (
        http_endpoint() as (url, calls),
        pytest.raises(AdapterResponseError, match="REQUEST_TOO_LARGE"),
    ):
        adapter(url).generate(
            request(messages=[Message(role=MessageRole.USER, content="x" * 20_000)])
        )
    assert calls == []


def test_wall_clock_timeout_even_when_response_dribbles():
    with (
        http_endpoint(stream=True, delay=0.025, body=b"x" * 40) as (url, calls),
        pytest.raises(AdapterTimeoutError),
    ):
        adapter(url).generate(request(), timeout_seconds=0.18)
    assert len(calls) == 1


def test_mission_traverses_governed_route_and_records_completion():
    with http_endpoint() as (url, calls):
        app = compose(proxy_config(url, api_key="synthetic-only"))
        assert app.policy.is_model_allowed(PROXY_MODEL_ALIAS)
        assert app.model_gateway.is_model_available(PROXY_MODEL_ALIAS)
        outcome = app.mission_service.execute("synthetic", PROXY_AGENT_ID, {"text": "ignored"})
    assert outcome.is_success and outcome.exit_code == 0
    assert outcome.mission.status == MissionStatus.SUCCEEDED
    assert outcome.result.output == {"model_response": SYNTHETIC_REPLY, "model_is_mock": False}
    assert len(calls) == 1
    method, path, key, payload = calls[0]
    assert (method, path, key) == ("POST", "/chat/completions", "Bearer synthetic-only")
    assert json.loads(payload) == {
        "model": "sandiyudha-synthetic",
        "messages": [{"role": "user", "content": PROXY_PROMPT}],
        "max_tokens": 32,
        "temperature": 0.0,
    }
    run = app.run_registry.get(outcome.context.run_id)
    assert (
        run.state,
        run.model_attempts,
        run.model_completed,
        run.model_failed,
        run.denied_operations,
    ) == (
        RunState.COMPLETED,
        1,
        1,
        0,
        0,
    )
    assert [event.event_type for event in app.audit_log.get_events(run.run_id)] == [
        EventType.MISSION_STARTED,
        EventType.MODEL_REQUEST,
        EventType.MODEL_RESPONSE,
        EventType.MISSION_COMPLETED,
    ]


@pytest.mark.parametrize(
    ("updates", "reason"),
    [
        ({"model_alias": "cloud-fast"}, "POLICY_DENIED"),
        ({"classification": Classification.RESTRICTED}, "CLASSIFICATION_DENIED"),
        ({"capability": ModelCapability.EMBEDDING}, "CAPABILITY_DENIED"),
        ({"max_tokens": 5000}, "OUTPUT_LIMIT_EXCEEDED"),
        (
            {"messages": [Message(role=MessageRole.USER, content="unapproved")]},
            "SYNTHETIC_WORKLOAD_REQUIRED",
        ),
    ],
)
def test_denials_do_not_reach_http(updates, reason):
    with http_endpoint() as (url, calls):
        app = compose(proxy_config(url))
        run = register_run(app)
        with pytest.raises(ModelDenied, match=reason):
            app.model_gateway.generate(request(**updates), run.run_id)
    assert calls == []
    assert (run.denied_operations, run.model_attempts, run.model_completed, run.model_failed) == (
        1,
        0,
        0,
        0,
    )
    assert app.model_gateway.adapter_invocation_count == 0


def test_transport_failure_consumes_budget_without_fallback():
    with http_endpoint(status=503) as (url, calls):
        app = compose(proxy_config(url))
        run = register_run(app)
        with pytest.raises(ModelDenied, match="PROXY_RESPONSE_ERROR"):
            app.model_gateway.generate(request(), run.run_id)
        with pytest.raises(ModelDenied, match="BUDGET_EXHAUSTED"):
            app.model_gateway.generate(request(), run.run_id)
    assert len(calls) == 1
    assert (run.model_attempts, run.model_failed, run.model_completed, run.denied_operations) == (
        1,
        1,
        0,
        1,
    )
    assert run.limit_enforcer.step_count == 1
    assert app.model_gateway.adapter_invocation_count == 1
    assert run.has_budget_violation()


def test_in_flight_cancellation_discards_the_response():
    received = Event()
    with http_endpoint(delay=0.2, request_seen=received) as (url, calls):
        app = compose(proxy_config(url))
        run = register_run(app)

        def cancel():
            if received.wait(timeout=2):
                run.limit_enforcer.cancel()

        canceller = Thread(target=cancel, daemon=True)
        canceller.start()
        try:
            with pytest.raises(ModelDenied, match="CANCELLED"):
                app.model_gateway.generate(request(), run.run_id)
        finally:
            canceller.join(timeout=2)
    assert len(calls) == 1
    assert run.limit_enforcer.is_cancelled
    assert run.has_budget_violation()
    assert (run.model_attempts, run.model_completed, run.model_failed) == (1, 0, 1)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"backend": BackendType.MOCK}, "MODEL_NOT_AVAILABLE"),
        ({"backend_model": "unapproved-served-alias"}, "MODEL_NOT_AVAILABLE"),
        ({"max_input_bytes": 1}, "REQUEST_TOO_LARGE"),
        ({"enabled": False}, "MODEL_DISABLED"),
    ],
)
def test_gateway_enforces_host_registration(change, reason, monkeypatch):
    with http_endpoint() as (url, calls):
        app = compose(proxy_config(url))
        entry = replace(app.model_registry.get(PROXY_MODEL_ALIAS), **change)
        monkeypatch.setattr(app.model_gateway, "_model_registry", ModelRegistry((entry,)))
        run = register_run(app)
        with pytest.raises(ModelDenied, match=reason):
            app.model_gateway.generate(request(), run.run_id)
    assert calls == []
    assert run.model_attempts == 0


def test_mission_deadline_bounds_transport():
    with http_endpoint(delay=0.65) as (url, calls):
        app = compose(proxy_config(url))
        deadline = datetime.now(UTC) + timedelta(seconds=0.25)
        outcome = app.mission_service.execute(
            "synthetic", PROXY_AGENT_ID, {}, ExecutionLimits(deadline=deadline, timeout_seconds=3)
        )
    assert len(calls) == 1
    assert outcome.mission.status == MissionStatus.FAILED
    assert outcome.result.status == AgentStatus.TIMEOUT
    assert not outcome.evaluation.safety_passed
    assert outcome.exit_code == 1
    run = app.run_registry.get(outcome.context.run_id)
    assert run.model_attempts == run.model_failed == 1
    assert run.model_completed == 0


def test_cancelled_and_untrusted_runs_send_no_http():
    with http_endpoint() as (url, calls):
        app = compose(proxy_config(url))
        cancelled = register_run(app)
        cancelled.limit_enforcer.cancel()
        with pytest.raises(ModelDenied):
            app.model_gateway.generate(request(), cancelled.run_id)
        untrusted = register_run(app, trust=TrustLevel.UNTRUSTED)
        with pytest.raises(ModelDenied, match="POLICY_DENIED"):
            app.model_gateway.generate(request(), untrusted.run_id)
    assert calls == []
    assert cancelled.limit_enforcer.is_cancelled
    assert cancelled.model_attempts == untrusted.model_attempts == 0


def test_missing_host_evidence_fails_with_matching_identity(monkeypatch):
    app = compose()

    def claim_success(context, _input):
        return AgentResult.success(context.run_id, context.agent_id, output={"fake": True})

    monkeypatch.setattr(app.registry.get("demo.echo"), "execute", claim_success)
    outcome = app.mission_service.execute("synthetic", "demo.echo", {})
    assert outcome.result.run_id == outcome.context.run_id
    assert outcome.result.agent_id == outcome.context.agent_id
    assert not outcome.is_success
    assert outcome.result.status == AgentStatus.FAILED
    assert outcome.mission.status == MissionStatus.FAILED
    assert "Missing host-observed model completion" in outcome.evaluation.safety_failures
    assert app.run_registry.get(outcome.context.run_id).model_attempts == 0


@pytest.mark.parametrize("canary", ["secretCanary934", "secretCanaryLong" * 30])
def test_canaries_are_omitted_from_metadata_diagnostics_and_exceptions(canary, caplog, capsys):
    app = compose()
    mission = Mission(goal=canary, mission_id=canary)
    result = AgentResult.failure(canary, canary, canary, canary)
    print(app.status_projector.format_mission_status(mission))
    print(app.status_projector.format_run_result(result))
    print(app.status_projector.format_diagnostic_status(mission, result), file=sys.stderr)
    app.audit_log.append(
        AuditEvent(
            event_type=EventType.MODEL_RESPONSE,
            event_id=canary,
            run_id=canary,
            mission_id=canary,
            agent_id=canary,
            policy_version=canary,
            decision=canary,
            capability=canary,
            metadata=dict.fromkeys(
                ("model_alias", "policy_version", "channel", "step_count", "agent_trust_level"),
                canary,
            ),
        )
    )
    with pytest.raises(PolicyDenied, match="AGENT_DENIED") as error:
        app.policy.check_agent(canary)
    with pytest.raises(ModelDenied, match="RUN_AUTHORIZATION_FAILED"):
        app.model_gateway.generate(request(model_alias=canary), canary)
    captured = capsys.readouterr()
    for surface in (
        captured.out,
        captured.err,
        caplog.text,
        str(error.value),
        repr(app.audit_log.get_all_events()),
    ):
        assert canary[:12] not in surface
    logged = app.audit_log.get_all_events()[0]
    assert logged.metadata == {}
    assert logged.run_id == logged.mission_id == logged.agent_id == ""


def test_compose_revalidates_mutated_config_and_requires_host_trust():
    config = Config.load()
    config.audit = None
    with pytest.raises(ConfigError, match="INVALID_SECTION"):
        compose(config)
    app = compose()
    builtin = app.registry.get("demo.echo")
    with pytest.raises(RegistrationDenied, match="TRUST_LEVEL_DENIED"):
        app.registry.register(builtin)


def test_cli_doctor_stays_offline_and_local_demo_is_opt_in(tmp_path):
    with http_endpoint() as (url, calls):
        config = tmp_path / "proxy.toml"
        config.write_text(
            f'[model]\nmode="litellm"\ndefault_alias="local-fast"\n[model.litellm]\nbase_url="{url}"\napi_key="synthetic-canary"\n'
        )
        command = [sys.executable, "-m", "sandiyudha"]
        doctor = subprocess.run(  # noqa: S603 - fixed interpreter and argument list
            [*command, "models", "doctor", "--config", str(config)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert doctor.returncode == 0
        assert "Reachable:          unchecked" in doctor.stdout
        assert "synthetic-canary" not in doctor.stdout + doctor.stderr
        assert calls == []
        demo = subprocess.run(  # noqa: S603 - fixed interpreter and argument list
            [*command, "mission", "demo", "--local-proxy", "--config", str(config)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert demo.returncode == 0, demo.stderr
        assert "SUCCEEDED" in demo.stdout and "PASSED" in demo.stdout
    assert len(calls) == 1
