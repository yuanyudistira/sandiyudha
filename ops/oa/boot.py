"""Start the installed LiteLLM proxy in a fresh, isolated process."""

import asyncio
import importlib.metadata
import json
import logging
import os
import secrets
import socket
import sys
import threading

import uvicorn
from ingress import HOST, PORT, Budget, Ingress, check_resolution, config
from observation import ProxyLease


def restrict_network(online, lease=None):
    endpoints = set()

    def audit(event, args):
        if online and event in ("socket.getaddrinfo", "socket.connect") and not lease.active():
            raise PermissionError("OBSERVATION")
        if event == "socket.getaddrinfo":
            check_resolution(*args[:2], online)
        if event == "socket.bind" and args[1] != (HOST, PORT):
            raise PermissionError("BIND")
        if event == "socket.connect":
            address = args[1]
            if address not in endpoints or not online:
                raise PermissionError("DESTINATION")
        if event in ("subprocess.Popen", "os.system", "os.spawn", "os.exec"):
            raise PermissionError("PROCESS")

    sys.addaudithook(audit)
    if online:
        for _, _, _, _, address in socket.getaddrinfo(
            "api.openai.com", 443, type=socket.SOCK_STREAM
        ):
            endpoints.add(address)
        if not endpoints:
            raise ValueError("DNS")


async def main():
    envelope = json.loads(sys.stdin.buffer.readline(65536))
    token = envelope["token"]
    online = envelope["mode"] == "personal"
    if set(envelope) != {"token", "mode", "key", "allow", "schema"} or len(token) != 64:
        raise ValueError("SESSION")
    if envelope["mode"] not in ("personal", "offline", "simulated") or (
        not online and envelope["key"]
    ):
        raise ValueError("PROFILE")
    if online and (not envelope["key"] or not envelope["schema"] or not envelope["allow"]):
        raise ValueError("APPROVAL")
    lease = ProxyLease()
    if online:
        if not lease.accept(sys.stdin.buffer.read(1)):
            raise ValueError("OBSERVATION")
        threading.Thread(target=lease.read, args=(sys.stdin.buffer,), daemon=True).start()
    master = "sk-" + secrets.token_hex(32)
    os.environ.update(
        {
            "LITELLM_MASTER_KEY": master,
            "OPENAI_API_KEY": envelope["key"] or "offline-disabled",
            "CONFIG_FILE_PATH": str(config()),
            "LITELLM_TELEMETRY_DISABLED": "true",
            "LITELLM_LOCAL_MODEL_COST_MAP": "True",
            "LITELLM_LOCAL_ANTHROPIC_BETA_HEADERS": "true",
            "LITELLM_OFFLINE_MODE": "true",
            "LITELLM_MODE": "PRODUCTION",
            "LITELLM_SUPPRESS_STARTUP_OUTPUT": "true",
            "HF_HUB_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "DO_NOT_TRACK": "1",
            "AWS_EC2_METADATA_DISABLED": "true",
            "LITELLM_DONT_SHOW_FEEDBACK_BOX": "true",
            "OTEL_SDK_DISABLED": "true",
            "LITELLM_LOG": "ERROR",
        }
    )
    logging.disable(logging.CRITICAL)
    restrict_network(online, lease)
    if importlib.metadata.version("litellm") != "1.116.0":
        raise ValueError("VERSION")
    import litellm
    from litellm.proxy import proxy_server
    from litellm.proxy.telemetry.settings import load_settings

    if not load_settings().disabled:
        raise ValueError("TELEMETRY")
    application = Ingress(
        proxy_server.app,
        token,
        master,
        Budget(envelope["allow"]),
        envelope["schema"] if envelope["mode"] != "offline" else None,
    )
    from transport import Transport

    application.transport = Transport(not online, lease.active)
    if type(envelope["schema"]) is dict and "pilot" in envelope["schema"]:
        from pilot import approved

        wire = envelope["schema"]["pilot"].encode()
        if online and not approved(wire):
            raise ValueError("ACT_A")
        application.transport.pilot_wire = wire
        application.schema = {"type": "json_object"}
    application.transport.install()
    server = uvicorn.Server(
        uvicorn.Config(
            application,
            host=HOST,
            port=PORT,
            workers=1,
            loop="asyncio",
            http="h11",
            ws="none",
            lifespan="on",
            proxy_headers=False,
            log_config=None,
            access_log=False,
            timeout_keep_alive=2,
            timeout_graceful_shutdown=3,
            limit_concurrency=4,
            server_header=False,
        )
    )

    def settings_ok():
        checks = (
            proxy_server.prisma_client is None,
            proxy_server.disable_spend_logs,
            proxy_server.general_settings.get("disable_error_logs") is True,
            proxy_server.general_settings.get("store_model_in_db") is False,
            litellm.turn_off_message_logging is True,
            litellm.ssl_verify is True,
            litellm.redact_messages_in_exceptions,
            litellm.redact_user_api_key_info,
            all(
                type(item).__module__.startswith("litellm.proxy.hooks.")
                or type(item).__module__ == "litellm._service_logger"
                for items in (litellm.callbacks, litellm.success_callback, litellm.failure_callback)
                for item in items
            ),
            len(proxy_server.llm_model_list or ()) == 1,
            proxy_server.llm_model_list[0]["model_name"] == "personal-review-openai",
            proxy_server.llm_model_list[0]["litellm_params"]["model"]
            == "openai/gpt-4o-mini-2024-07-18",
            load_settings().disabled,
        )
        return all(checks)

    application.ready = lambda: (not online or lease.active()) and settings_ok()

    def on_close():
        sys.stdin.buffer.read(1)
        server.should_exit = True

    if not online:
        threading.Thread(target=on_close, daemon=True).start()
        await server.serve()
        return
    if not lease.active():
        raise ValueError("OBSERVATION")
    serving = asyncio.create_task(server.serve())
    while not serving.done() and lease.active():
        await asyncio.sleep(0.1)
    server.should_exit = True
    await serving


if __name__ == "__main__":
    asyncio.run(main())
