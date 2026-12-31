"""A single upstream POST per admitted request. The simulator never opens an upstream socket."""

import json
import ssl

import httpx
from ingress import MODEL, ROOT, unique


class Transport:
    def __init__(self, simulated, active=None):
        self.active = active
        self.simulated = simulated
        self.expected = None
        self.sent = False

    def check(self):
        if not self.simulated and (self.active is None or not self.active()):
            raise PermissionError("OBSERVATION")

    def arm(self, body):
        self.check()
        if self.expected is not None:
            raise ValueError("BUSY")
        self.expected = body
        self.sent = False

    def release(self):
        self.expected = None

    def install(self):
        original = httpx.AsyncHTTPTransport.handle_async_request

        async def guarded(transport, request):
            if (
                self.expected is None
                or self.sent
                or request.method != "POST"
                or str(request.url) != "https://api.openai.com/v1/chat/completions"
            ):
                raise PermissionError("UPSTREAM")
            body = json.loads(request.content, object_pairs_hook=unique)
            if (
                set(body)
                - {
                    "model",
                    "messages",
                    "max_tokens",
                    "temperature",
                    "stream",
                    "store",
                    "response_format",
                }
                or body.get("model") != MODEL.split("/")[1]
                or body.get("messages") != self.expected["messages"]
                or body.get("max_tokens") != 512
                or body.get("response_format") != self.expected["response_format"]
                or body.get("stream", False) is not False
                or body.get("store", False) is not False
                or body.get("temperature", 0) != 0
            ):
                raise PermissionError("UPSTREAM_BODY")
            self.sent = True
            wire = getattr(self, "pilot_wire", None)
            if wire is not None:
                # LiteLLM may omit defaults. Replace only after validating every field.
                normalized = {"store": False, "stream": False, "temperature": 0, **body}
                canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()
                if canonical != wire:
                    raise PermissionError("WIRE")
                headers = {
                    "content-type": "application/json",
                    "authorization": request.headers["authorization"],
                }
                request = httpx.Request(
                    "POST",
                    request.url,
                    headers=headers,
                    content=wire,
                    extensions={"timeout": request.extensions["timeout"]},
                )
                if request.content != wire:
                    raise PermissionError("WIRE")
                if self.simulated:
                    facts = json.loads(body["messages"][1]["content"])
                    result = {
                        "schema": "oa9.result.v1",
                        "fact_ids": ["F001", "F002"],
                        "draft": "Please confirm " + facts["missing"][0] + "?",
                        **{key: facts[key] for key in ("risks", "missing", "disposition")},
                    }
                    return httpx.Response(
                        200,
                        json={
                            "id": "pilot",
                            "object": "chat.completion",
                            "model": body["model"],
                            "created": 1,
                            "choices": [
                                {
                                    "index": 0,
                                    "message": {"role": "assistant", "content": json.dumps(result)},
                                    "finish_reason": "stop",
                                }
                            ],
                            "usage": {
                                "prompt_tokens": 900,
                                "completion_tokens": 180,
                                "total_tokens": 1080,
                            },
                        },
                    )
            if self.simulated:
                fixture = json.loads((ROOT / "../../tests/unit/oa_oracle.json").read_text("utf8"))
                cases = json.loads(
                    (ROOT / "../../src/sandiyudha/operational/cases.json").read_text("utf8")
                )
                case = next(k for k, v in cases.items() if v == body["messages"][1]["content"])
                expected = fixture[case]
                response = json.dumps(
                    {
                        k: {"value": v, "quote": expected["quotes"].get(k)}
                        for k, v in expected["facts"].items()
                    },
                    ensure_ascii=False,
                )
                return httpx.Response(
                    200,
                    json={
                        "id": "fixture",
                        "object": "chat.completion",
                        "created": 1,
                        "model": MODEL.split("/")[1],
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": response},
                                "finish_reason": "stop",
                            }
                        ],
                        "usage": {
                            "prompt_tokens": 900,
                            "completion_tokens": 180,
                            "total_tokens": 1080,
                        },
                    },
                )
            context = transport._pool._ssl_context
            if (
                not isinstance(context, ssl.SSLContext)
                or context.verify_mode != ssl.CERT_REQUIRED
                or not context.check_hostname
            ):
                raise PermissionError("TLS")
            self.check()
            response = await original(transport, request)
            try:
                if (
                    response.status_code != 200
                    or int(response.headers.get("content-length", "0")) > 16384
                ):
                    raise ValueError("PROVIDER_RESPONSE")
                data = bytearray()
                async for item in response.aiter_bytes():
                    data.extend(item)
                    if len(data) > 16384:
                        raise ValueError("PROVIDER_SIZE")
                self.check()
                parsed = json.loads(data, object_pairs_hook=unique)
                if parsed.get("model") != MODEL.split("/")[1]:
                    raise ValueError("PROVIDER_MODEL")
                return httpx.Response(
                    200, content=bytes(data), headers={"content-type": "application/json"}
                )
            finally:
                await response.aclose()

        httpx.AsyncHTTPTransport.handle_async_request = guarded
