"""Foreground supervisor. Provider credentials are passed only to the isolated child."""

import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from threading import Event
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "ops/oa")]

from probe import start, stop, wait_ready  # noqa: E402 - isolated interpreter with explicit source roots
from score import score  # noqa: E402 - isolated interpreter with explicit source roots

from sandiyudha.operational import conditional_access as ca  # noqa: E402
from sandiyudha.operational.gateway import inspect_text, privacy  # noqa: E402 - isolated interpreter with explicit source roots
from sandiyudha.operational.mission import Session  # noqa: E402 - isolated interpreter with explicit source roots
from sandiyudha.operational.review import SYSTEM, TEXTS, hashes, message_hash, schema  # noqa: E402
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


def ca_preflight():
    payload = message_hash(ca.CASE)
    spec = ca.schema()
    serialized = json.dumps(spec, separators=(",", ":"))
    if (
        payload != "224d0ed196079a18cadddf3dd89262b7aff803ea2ad43e259c38cdb28961b447"
        or hashlib.sha256(serialized.encode()).hexdigest()
        != "e2834ac06c7d71c37e56cb36031c462da9efbf45b6641ff719aa9ccf95cd3159"
    ):
        raise ValueError("UNAPPROVED_CASE")
    engine = privacy()
    for text in (ca.CASE, ca.INSTRUCTION, serialized):
        inspect_text(engine, text)
    return [payload], spec


def show_draft(result):
    import tkinter as tk

    root = tk.Tk()
    view, entry, _, show = window(root)
    root.title("SandiYudha | CA-01 | Draf untuk ditinjau")
    entry.insert(0, ca.CASE)
    entry.configure(state="readonly")
    view.worker.status.set("CA-01  ·  OpenAI GPT-4o mini  ·  Draf untuk keputusan manusia")
    show(
        "Uji Report-only untuk dua pengguna  ·  Aktivasi ditunda\n"
        "Autentikasi ulang dan pencabutan sesi perlu dibuktikan.\n\n" + result.advice.draft
    )
    root.mainloop()


def desktop(session=None):
    import tkinter as tk

    root = tk.Tk()
    window(root, session)
    root.mainloop()


def run_single(process, session, mode):
    from sandiyudha.operational.review import CASES

    ps = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = [
        str(ps),
        "-NoProfile",
        "-NonInteractive",
        "-File",
        str(ROOT / "ops/oa/Observe-N005.ps1"),
        "-ClientPid",
        str(os.getpid()),
        "-ProxyPid",
        str(process.pid),
    ]
    with subprocess.Popen(  # noqa: S603 - fixed observer and own process identifiers
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as observer:
        try:
            first = observer.stdout.readline(80).strip()
            if first != b"READY" or observer.poll() is not None:
                if re.fullmatch(rb"OBSERVATION_FAILED [A-Z]+", first):
                    print(first.decode("ascii"), flush=True)
                raise ValueError("OBSERVATION")
            print(f"Network sampling active. Running {mode} once.", flush=True)
            result = session.assess(ca.CASE if mode == "CA01" else CASES["N005"], Event())
        finally:
            observer.stdin.close()
            try:
                observer.wait(timeout=12)
            except subprocess.TimeoutExpired:
                observer.kill()
                observer.wait(timeout=5)
                raise ValueError("OBSERVATION_TIMEOUT") from None
            summary = observer.stdout.readline(80).strip()
            if observer.returncode or not re.fullmatch(rb"SAMPLES [0-9]+ HTTPS [0-9]+", summary):
                raise ValueError("OBSERVATION")
            print("TCP", summary.decode("ascii"), flush=True)
    print(mode, result.advice.disposition, " ".join(result.advice.risks))
    print(
        f"{result.duration_ms} ms, {result.input_tokens} input, {result.output_tokens} output, "
        f"estimated USD {result.estimate:.6f}"
    )

    return result


def main():
    (mode,) = sys.argv[1:]
    if mode == "Mock":
        desktop()
        return
    if mode not in ("Personal", "Benchmark", "Simulated", "N005", "CA01"):
        raise ValueError("MODE")
    online = mode != "Simulated"
    started = monotonic()
    print("Checking the approved inputs and SandiRaksa privacy evidence...", flush=True)
    if mode == "CA01":
        permitted, spec = ca_preflight()
    else:
        preflight()
        permitted = [message_hash(TEXTS["N005"])] if mode == "N005" else hashes()
        spec = schema()
    print(f"Privacy checks passed ({monotonic() - started:.1f}s). Starting LiteLLM...", flush=True)
    token = secrets.token_hex(32)
    envelope = {
        "mode": "personal" if online else "simulated",
        "token": token,
        "allow": permitted,
        "schema": spec,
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
    session.status = "Local proxy ready" if online else "Simulation · No external inference"
    try:
        wait_ready(process, token)
        print(f"Local proxy ready ({monotonic() - started:.1f}s total).", flush=True)
        if mode in ("N005", "CA01"):
            result = run_single(process, session, mode)
        elif mode == "Benchmark":
            metrics = score(session)
            print(json.dumps(metrics))
            if not metrics["quality_pass"]:
                raise ValueError("QUALITY")
        else:
            desktop(session)
    finally:
        session.close()
        stop(process)
    if mode == "CA01":
        show_draft(result)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Session blocked or failed. No automatic retry.", file=sys.stderr)
        raise SystemExit(1) from None
