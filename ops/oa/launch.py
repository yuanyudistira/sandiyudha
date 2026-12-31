"""Foreground supervisor. Provider credentials are passed only to the isolated child."""

import hashlib
import json
import re
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "ops/oa")]

from probe import start, stop, wait_ready  # noqa: E402 - isolated interpreter with explicit source roots
from score import score  # noqa: E402 - isolated interpreter with explicit source roots

from sandiyudha.operational.gateway import inspect_text, privacy  # noqa: E402 - isolated interpreter with explicit source roots
from sandiyudha.operational.mission import Session  # noqa: E402 - isolated interpreter with explicit source roots
from sandiyudha.operational.review import SYSTEM, TEXTS, hashes, schema  # noqa: E402 - isolated interpreter with explicit source roots
from sandiyudha.personal.desktop import window  # noqa: E402 - isolated interpreter with explicit source roots


def preflight():
    engine = privacy()
    for text in (SYSTEM, json.dumps(schema(), separators=(",", ":")), *TEXTS.values()):
        inspect_text(engine, text)
    digests = hashes()
    if len(set(digests)) != 105:
        raise ValueError("APPROVAL")
    batch = hashlib.sha256("".join(digests).encode()).hexdigest()
    schema_hash = hashlib.sha256(
        (SYSTEM + json.dumps(schema(), separators=(",", ":"))).encode()
    ).hexdigest()
    if (
        batch != "37919140b679b07be755c0ae3576c75190e3cab0ac09e0fb0e2d4bb906449d06"
        or schema_hash != "5bea894eec75e6d42544437cf2627599d583eeff57707bdcaf97b946df292e63"
    ):
        raise ValueError("UNAPPROVED_BATCH")


def desktop(session=None):
    import tkinter as tk

    root = tk.Tk()
    window(root, session)
    root.mainloop()


def main():
    (mode,) = sys.argv[1:]
    if mode == "Mock":
        desktop()
        return
    if mode not in ("Personal", "Benchmark", "Simulated"):
        raise ValueError("MODE")
    online = mode != "Simulated"
    preflight()
    token = secrets.token_hex(32)
    envelope = {
        "mode": "personal" if online else "simulated",
        "token": token,
        "allow": hashes(),
        "schema": schema(),
        "key": "",
    }
    interpreter = ROOT / ".venv-oa-proxy/Scripts/python.exe"
    if online:
        key = sys.stdin.buffer.readline(512).strip().decode("ascii")
        if not re.fullmatch(r"sk-[A-Za-z0-9_-]{20,480}", key):
            raise ValueError("CREDENTIAL")
        envelope["key"] = key
        del key
    process = start(envelope, str(interpreter))
    envelope.clear()
    session = Session(token)
    session.status = "Connected" if online else "Simulation · No external inference"
    try:
        wait_ready(process, token)
        if mode == "Benchmark":
            metrics = score(session)
            print(json.dumps(metrics))
            if not metrics["quality_pass"]:
                raise ValueError("QUALITY")
        else:
            desktop(session)
    finally:
        session.close()
        stop(process)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Session blocked or failed. No automatic retry.", file=sys.stderr)
        raise SystemExit(1) from None
