"""Foreground supervisor. Provider credentials are passed only to the isolated child."""

import hashlib
import json
import re
import secrets
import sys
from pathlib import Path
from threading import Event
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "ops/oa")]

from observation import Limits, start_observer  # noqa: E402
from probe import spawn, start, stop, wait_ready  # noqa: E402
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


def show_draft(advice, *, preview=False):
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    source = "Contoh lokal" if preview else "OpenAI GPT-4o mini"
    root.title(f"SandiYudha | CA-01 | {source}")
    root.geometry("850x500")
    root.minsize(630, 430)
    root.configure(bg="#f1f5f7")
    navy = "#102b42"
    tk.Label(
        root,
        text="SandiYudha    /    CA-01     ·     " + source,
        font=("Segoe UI", 15, "bold"),
        bg=navy,
        fg="white",
        anchor="w",
        padx=22,
        pady=14,
    ).pack(fill="x")
    tk.Label(
        root,
        text="Uji Report-only untuk dua pengguna   ·   Aktivasi ditunda",
        font=("Segoe UI", 12, "bold"),
        bg="#f1f5f7",
        fg=navy,
        anchor="w",
    ).pack(fill="x", padx=22, pady=(18, 4))
    tk.Label(
        root,
        text="Verifikasi autentikasi ulang setelah 8 jam dan pencabutan sesi.",
        font=("Segoe UI", 10),
        bg="#f1f5f7",
        fg=navy,
        anchor="w",
    ).pack(fill="x", padx=22)
    tk.Label(
        root,
        text="Draf balasan untuk ditinjau",
        font=("Segoe UI", 11, "bold"),
        bg="#f1f5f7",
        fg=navy,
        anchor="w",
    ).pack(fill="x", padx=22, pady=(16, 5))
    draft = tk.Text(
        root,
        wrap="word",
        height=7,
        bg="white",
        fg=navy,
        relief="flat",
        font=("Segoe UI", 12),
        padx=14,
        pady=12,
        exportselection=False,
    )
    draft.insert("1.0", advice.draft)
    draft.configure(state="disabled")
    draft.pack(fill="both", expand=True, padx=22)
    footer = tk.Frame(root, bg="#f1f5f7")
    footer.pack(fill="x", padx=22, pady=14)
    ttk.Button(footer, text="Tutup", command=root.destroy).pack(side="right")
    tk.Label(
        footer,
        text="Pilih teks lalu tekan Ctrl+C untuk menyalin.",
        bg="#f1f5f7",
        fg=navy,
        font=("Segoe UI", 10),
    ).pack(side="left")
    root.mainloop()


def desktop(session=None):
    import tkinter as tk

    root = tk.Tk()
    window(root, session)
    root.mainloop()


def run_single(session, mode):
    print(f"Network sampling active. Running {mode} once.", flush=True)
    result = session.assess(ca.CASE if mode == "CA01" else TEXTS["N005"], Event())
    print(mode, result.advice.disposition, " ".join(result.advice.risks))
    print(
        f"{result.duration_ms} ms, {result.input_tokens} input, {result.output_tokens} output, "
        f"estimated USD {result.estimate:.6f}"
    )

    return result


def main():
    mode, *values = sys.argv[1:]
    if mode not in ("Offline", "Mock", "Simulated", "Benchmark", "N005", "CA01", "Workspace"):
        raise ValueError("MODE")
    limits = Limits(*map(int, values))
    if mode == "Offline":
        import tkinter as tk

        from sandiyudha.operational.desk import Desk
        from sandiyudha.operational.workspace import window as workspace

        root = tk.Tk()
        from pilot import Pilot

        desk = Desk(idle=limits.idle, maximum=int(limits.deadline - limits.started))
        desk.pilot = Pilot(desk)
        workspace(root, None, None, None, desk=desk)
        root.mainloop()
        return
    if mode == "Mock":
        desktop()
        return

    online = mode != "Simulated"
    started = monotonic()
    print("Checking the approved inputs and SandiRaksa privacy evidence...", flush=True)
    if mode == "Workspace":
        from sandiyudha.operational.workspace import EXAMPLES

        preflight()
        ca_digests, ca_spec = ca_preflight()
        permitted = [message_hash(text) for text in EXAMPLES.values()]
        if len(set(permitted)) != 105 or ca_digests[0] not in permitted:
            raise ValueError("APPROVAL")
        spec = {"default": schema(), "case_hash": ca_digests[0], "case_schema": ca_spec}
    elif mode == "CA01":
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
    process = spawn(str(interpreter)) if online else start(envelope, str(interpreter))
    observation = None
    session = None
    try:
        if online:
            observation = start_observer(process, limits)
            observation.release(envelope)
            active = observation.active
        else:

            def active():
                return process.poll() is None

        envelope.clear()
        session = Session(token, active=active)
        session.status = "Local proxy ready" if online else "Simulation · No external inference"
        wait_ready(process, token, active)
        print(f"Local proxy ready ({monotonic() - started:.1f}s total).", flush=True)
        if mode == "Workspace":
            import tkinter as tk

            from sandiyudha.operational.workspace import window as workspace

            root = tk.Tk()
            workspace(root, session, observation, observation.close)
            root.mainloop()
        elif mode in ("N005", "CA01"):
            result = run_single(session, mode)
        elif mode == "Benchmark":
            metrics = score(session)
            print(json.dumps(metrics))
            if not metrics["quality_pass"]:
                raise ValueError("QUALITY")
        else:
            desktop(session)
    finally:
        envelope.clear()
        if session is not None:
            session.close()
        try:
            if observation is not None:
                observation.finish()
        finally:
            stop(process)
    if mode == "CA01":
        show_draft(result.advice)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Session blocked or failed. No automatic retry.", file=sys.stderr)
        raise SystemExit(1) from None
