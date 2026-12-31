"""A foreground synthetic lab. The host owns the connection and the approved batch."""

from types import MappingProxyType

from sandiyudha.personal.worker import Worker

from . import conditional_access as ca
from .review import TEXTS

EXAMPLES = MappingProxyType({"CA-01": ca.CASE, **{k: v for k, v in TEXTS.items() if k != "D5"}})


def window(root, session, observer, shutdown):
    import tkinter as tk
    from tkinter import ttk

    root.title("SandiYudha | Personal Review")
    root.geometry("980x730")
    root.minsize(700, 540)
    bg, navy, teal = "#f1f5f7", "#102b42", "#006c65"
    root.configure(bg=bg)
    bar = tk.Frame(root, bg=navy, padx=18, pady=12)
    bar.pack(fill="x")
    tk.Label(
        bar,
        text="SandiYudha   /   Personal Review",
        font=("Segoe UI", 16, "bold"),
        bg=navy,
        fg="white",
    ).pack(side="left")
    area = tk.Frame(root, bg=bg, padx=20, pady=12)
    area.pack(fill="both", expand=True)
    status = tk.StringVar(value="Proxy siap · Pilih kasus atau ketik contoh sintetis")
    tk.Label(area, textvariable=status, anchor="w", bg=bg, fg=teal, font=("Segoe UI", 10)).pack(
        fill="x"
    )
    tk.Label(
        area,
        anchor="w",
        bg=bg,
        fg=navy,
        font=("Segoe UI", 10),
        text="OpenAI GPT-4o mini  ·  SandiRaksa  ·  Teks baru diproses lokal",
    ).pack(fill="x", pady=(2, 10))
    controls = tk.Frame(area, bg=bg)
    controls.pack(fill="x")
    examples = ttk.Combobox(controls, values=tuple(EXAMPLES), width=14, state="readonly")
    examples.current(0)
    examples.pack(side="left")
    entry = tk.Text(
        area,
        height=6,
        wrap="word",
        font=("Segoe UI", 11),
        padx=12,
        pady=10,
        relief="flat",
        fg=navy,
        exportselection=False,
    )
    entry.pack(fill="x", pady=8)
    entry.insert("1.0", ca.CASE)
    tk.Label(
        area, text="Draf untuk ditinjau", font=("Segoe UI", 12, "bold"), fg=navy, bg=bg, anchor="w"
    ).pack(fill="x", pady=(6, 5))
    output = tk.Text(
        area,
        wrap="word",
        font=("Segoe UI", 12),
        padx=14,
        pady=12,
        relief="flat",
        fg=navy,
        state="disabled",
        exportselection=False,
    )
    output.pack(fill="both", expand=True)

    drafts = {}

    def show(value):
        if not value and not worker.stopped:
            return
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", value)
        output.configure(state="disabled")

    def revoke():
        session.close()
        drafts.clear()
        shutdown()
        for child in controls.winfo_children():
            child.configure(state="disabled")
        entry.delete("1.0", "end")
        entry.configure(state="disabled")

    worker = Worker(root, status, show, revoke, expiry_ms=None)
    tk.Button(
        bar,
        text="Emergency stop",
        command=worker.stop,
        fg="white",
        bg="#9e3443",
        relief="flat",
        padx=12,
        pady=5,
    ).pack(side="right")

    def select(event):
        if worker.thread or worker.stopped:
            return
        entry.delete("1.0", "end")
        entry.insert("1.0", EXAMPLES[examples.get()])

    def run(cloud):
        if worker.thread or worker.stopped:
            return
        source = entry.get("1.0", "end-1c")
        if cloud and source not in EXAMPLES.values():
            status.set("Teks baru hanya bisa ditinjau secara lokal. Pilih Review lokal.")
            return
        if cloud and source in drafts:
            show(drafts[source])
            status.set("Draf sesi ini ditampilkan kembali tanpa panggilan tambahan.")
            return
        if cloud and observer.poll() is not None:
            worker.stop()
            return

        def assess(signal):
            if not cloud:
                return "Lokal · Aturan sintetis\n\n" + ca.local_review(source, cancel=signal)
            result = session.assess(source, signal)
            if observer.poll() is not None:
                raise ValueError("OBSERVATION")
            advice = result.advice
            draft = (
                f"OpenAI · {result.duration_ms} ms · {result.input_tokens} masuk / "
                f"{result.output_tokens} keluar · Estimasi USD {result.estimate:.6f}\n"
                f"{advice.disposition} · {', '.join(advice.risks)}\n\n{advice.draft}"
            )
            if not signal.is_set():
                drafts[source] = draft
            return draft

        worker.start("OpenAI" if cloud else "Lokal", assess)

    def monitor():
        if worker.stopped:
            return
        if observer.poll() is not None:
            worker.stop()
            status.set("Pengamatan jaringan berhenti. Sesi ditutup.")
            return
        root.after(500, monitor)

    examples.bind("<<ComboboxSelected>>", select)
    for title, callback in (
        ("Review lokal", lambda: run(False)),
        ("Review OpenAI", lambda: run(True)),
        ("Batal", worker.cancel),
    ):
        ttk.Button(controls, text=title, command=callback).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", worker.close)
    root.after(500, monitor)
    entry.focus_set()
    return worker
