"""Loopback-only LiteLLM ASGI ingress. Never pass administrative routes to clients."""

import asyncio
import hashlib
import hmac
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALIAS = "personal-review-openai"
MODEL = "openai/gpt-4o-mini-2024-07-18"
HOST = "127.0.0.1"
PORT = 4000
MAX_BYTES = 8192
MAX_CALLS = 105
MAX_OUTPUT = 512
RESERVED_MICRO_USD = 2000
MAX_MICRO_USD = 250000
CONFIG_HASH = "1eac7778eb7f3ef9c76122a8c6df600cd32c02269cae17f8004990ed2419f766"


def check_resolution(host, port, online):
    # AnyIO hands CPython a byte hostname. Accept only the exact ASCII provider name.
    if host in (HOST, None, "localhost"):
        return
    if online and host in ("api.openai.com", b"api.openai.com") and port in (443, "443"):
        return
    raise PermissionError("DESTINATION")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("DUPLICATE")
    return result


def config():
    path = ROOT / "openai.yaml"
    if path.is_symlink() or digest(path.read_bytes().replace(b"\r\n", b"\n")) != CONFIG_HASH:
        raise ValueError("CONFIG")
    return path


class Budget:
    def __init__(self, allowed):
        self.allowed = frozenset(allowed)
        self.used = set()
        self.busy = False
        self.current = None

    def reserve(self, body):
        if (
            self.busy
            or len(self.used) >= MAX_CALLS
            or (len(self.used) + 1) * RESERVED_MICRO_USD > MAX_MICRO_USD
        ):
            raise ValueError("BUDGET")
        if type(body) is not bytes or not 1 <= len(body) <= MAX_BYTES:
            raise ValueError("BODY")
        obj = json.loads(body.decode("utf8"), object_pairs_hook=unique)
        if (
            type(obj) is not dict
            or set(obj) != {"model", "messages", "max_tokens"}
            or obj["model"] != ALIAS
            or type(obj["max_tokens"]) is not int
            or obj["max_tokens"] != MAX_OUTPUT
        ):
            raise ValueError("REQUEST")
        messages = obj["messages"]
        if type(messages) is not list or len(messages) != 2:
            raise ValueError("MESSAGES")
        for m, role in zip(messages, ("system", "user"), strict=True):
            if (
                type(m) is not dict
                or set(m) != {"role", "content"}
                or m["role"] != role
                or type(m["content"]) is not str
            ):
                raise ValueError("REQUEST")
        if sum(len(m["content"].encode()) for m in messages) > 2000:
            raise ValueError("INPUT_LIMIT")
        key = digest(
            json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        )
        if key not in self.allowed or key in self.used:
            raise ValueError("ADMISSION")
        self.used.add(key)
        self.current = key
        self.busy = True
        return obj


async def reply(send, status, text=b"DENIED"):
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"text/plain"), (b"cache-control", b"no-store")],
        }
    )
    await send({"type": "http.response.body", "body": text})


class Ingress:
    def __init__(self, app, token, master, budget, schema=None):
        self.app = app
        self.token = b"Bearer " + token.encode("ascii")
        self.master = b"Bearer " + master.encode("ascii")
        self.budget = budget
        self.schema = schema
        self.ready = lambda: False
        self.transport = None

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http":
            return
        headers = dict(scope["headers"])
        if (
            scope["client"][0] != HOST
            or scope["query_string"]
            or len(headers) != len(scope["headers"])
            or headers.get(b"host") != b"127.0.0.1:4000"
            or not hmac.compare_digest(headers.get(b"authorization", b""), self.token)
        ):
            return await reply(send, 403)
        try:
            ready = self.ready()
        except Exception:
            ready = False
        if not ready:
            return await reply(send, 503)
        path = scope["path"]
        if path == "/health/liveliness" and scope["method"] == "GET":
            return await reply(send, 200, b"READY")
        if path != "/chat/completions" or scope["method"] != "POST" or self.schema is None:
            return await reply(send, 403)
        if (
            headers.get(b"content-type") != b"application/json"
            or b"transfer-encoding" in headers
            or not headers.get(b"content-length", b"").isdigit()
            or len(headers[b"content-length"]) > 5
        ):
            return await reply(send, 400)
        length = int(headers[b"content-length"])
        if not 1 <= length <= MAX_BYTES:
            return await reply(send, 413)
        data = bytearray()
        try:
            async with asyncio.timeout(3):
                while True:
                    piece = await receive()
                    if piece["type"] != "http.request":
                        return await reply(send, 400)
                    data.extend(piece["body"])
                    if len(data) > length:
                        return await reply(send, 413)
                    if not piece.get("more_body"):
                        break
            if len(data) != length:
                return await reply(send, 400)
            body = self.budget.reserve(bytes(data))
        except (ValueError, TimeoutError, RecursionError):
            return await reply(send, 403)
        try:
            spec = self.schema
            if "case_hash" in spec:
                spec = (
                    spec["case_schema"]
                    if self.budget.current == spec["case_hash"]
                    else spec["default"]
                )
            if len(json.dumps(spec, ensure_ascii=False, separators=(",", ":")).encode()) > 1800:
                raise ValueError("SCHEMA_LIMIT")
            body["response_format"] = spec
            body["store"] = False
            body["stream"] = False
            self.transport.arm(body)
            raw = json.dumps(body, ensure_ascii=False, allow_nan=False).encode()
            limited = {
                **scope,
                "headers": [
                    (b"host", b"127.0.0.1:4000"),
                    (b"authorization", self.master),
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(raw)).encode()),
                ],
            }
            sent = False

            async def request():
                nonlocal sent
                if sent:
                    return await receive()
                sent = True
                return {"type": "http.request", "body": raw}

            status = 0
            output = bytearray()

            async def response(msg):
                nonlocal status
                if msg["type"] == "http.response.start":
                    status = msg["status"]
                elif msg["type"] == "http.response.body":
                    output.extend(msg["body"])
                    if len(output) > 16384:
                        raise ValueError("OUTPUT")

            async with asyncio.timeout(24):
                await self.app(limited, request, response)
            if status != 200 or not self.transport.sent or not self.ready():
                return await reply(send, 502)
            await send(
                {
                    "type": "http.response.start",
                    "status": 200,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"cache-control", b"no-store"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": bytes(output)})
        except Exception:
            await reply(send, 502)
        finally:
            self.transport.release()
            self.budget.current = None
            self.budget.busy = False
