"""Exercise real startup and loopback controls without a provider credential."""

import http.client
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def env():
    keep = ("SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "SYSTEMDRIVE", "PATHEXT")
    values = {k: os.environ[k] for k in keep if k in os.environ}
    values["PATH"] = (
        str(Path(sys.executable).parent) + os.pathsep + str(Path(values["SYSTEMROOT"]) / "System32")
    )
    values["USERPROFILE"] = str(ROOT)
    values["HOME"] = str(ROOT)
    values["APPDATA"] = str(ROOT)
    values["LOCALAPPDATA"] = str(ROOT)
    return values


def request(path, token, method="GET", payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", 4000, timeout=3)
    try:
        headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
        connection.request(method, path, body=payload, headers=headers)
        response = connection.getresponse()
        data = response.read(4096)
        return response.status, data
    finally:
        connection.close()


def spawn(interpreter):
    process = subprocess.Popen(  # noqa: S603 - pinned interpreter and fixed server path
        [interpreter, "-B", "-E", "-s", str(ROOT / "boot.py")],
        cwd=ROOT,
        env=env(),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return process


def start(payload, interpreter=sys.executable):
    if payload["mode"] not in ("offline", "simulated") or payload["key"]:
        raise ValueError("SUPERVISION_REQUIRED")
    process = spawn(interpreter)
    process.stdin.write(json.dumps(payload).encode() + b"\n")
    process.stdin.flush()
    return process


def stop(process):
    process.stdin.close()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.wait(timeout=5)
        raise RuntimeError("SHUTDOWN") from None


def wait_ready(process, token, active=None):
    end = time.monotonic() + 90
    while time.monotonic() < end:
        if active is not None and not active():
            raise RuntimeError("OBSERVATION")
        if process.poll() is not None:
            raise RuntimeError("PROXY_EXIT")
        try:
            status, body = request("/health/liveliness", token)
            if status == 503:
                raise RuntimeError("SECURITY_CONFIGURATION")
            if (status, body) == (200, b"READY"):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("STARTUP_TIMEOUT")


def main():
    token = secrets.token_hex(32)
    process = start({"token": token, "mode": "offline", "allow": [], "schema": None, "key": ""})
    try:
        wait_ready(process, token)
        for path in ("/health/liveliness", "/config", "/v1/models", "/key/generate", "/"):
            assert request(path, "invalid")[0] == 403
        for path in ("/config", "/v1/models", "/key/generate", "/"):
            assert request(path, token)[0] == 403
        assert request("/chat/completions", token, "POST", b"{}")[0] == 403
        print("Loopback PASS, authenticated readiness, admin, unknown and offline model denial")
        if sys.argv[1:] == ["offline"]:
            sys.stdout.flush()
            sys.stdin.buffer.read(1)
    finally:
        stop(process)


if __name__ == "__main__":
    main()
