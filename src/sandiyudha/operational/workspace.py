"""A foreground synthetic lab. The host owns the connection and the approved batch."""

from types import MappingProxyType

from sandiyudha.personal.worker import Worker

from . import conditional_access as ca
from .review import TEXTS

EXAMPLES = MappingProxyType({"CA-01": ca.CASE, **{k: v for k, v in TEXTS.items() if k != "D5"}})


def window(root, session, observer, shutdown, *, desk=None):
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
    if desk is not None:
        from .panel import panel

        return panel(root, desk, bar, area, (bg, navy, teal))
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
    current = ca.CASE
    pending = None
    revision = 0
    case_names = {text: key for key, text in EXAMPLES.items()}

    def show(value):
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", value)
        output.configure(state="disabled")

    def revoke():
        nonlocal pending
        pending = None
        session.close()
        drafts.clear()
        shutdown()
        for child in controls.winfo_children():
            child.configure(state="disabled")
        entry.delete("1.0", "end")
        entry.configure(state="disabled")

    def update_input():
        nonlocal revision, current
        source = entry.get("1.0", "end-1c")
        if source == current or worker.stopped:
            return
        revision += 1
        current = source
        examples.set(case_names.get(source, "Teks baru"))
        show("")
        status.set("STALE · Input berubah. Tinjau kembali sebelum menggunakan draf.")

    def edited(event):
        if entry.edit_modified():
            entry.edit_modified(False)
            if not worker.stopped:
                observer.touch()
                update_input()

    def deliver(outcome, draft):
        nonlocal pending
        update_input()
        request, pending = pending, None
        if not observer.active():
            worker.stop()
            return
        if request is None or request[0] != revision or request[1] != current:
            show("")
            status.set("STALE · Input berubah. Hasil lama tidak ditampilkan.")
            return
        _, source, channel = request
        label = case_names.get(source, f"Teks lokal {revision}")
        if outcome != "completed":
            show("")
            status.set(f"{outcome.upper()} · {channel} · {label} · Tidak ada draf")
            return
        if channel == "OpenAI":
            drafts[source] = draft
        show(draft)
        status.set(f"COMPLETED · {channel} · {label}")

    worker = Worker(root, status, show, revoke, expiry_ms=None, delivery=deliver)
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
        if not worker.stopped and observer.touch() and examples.get() in EXAMPLES:
            entry.delete("1.0", "end")
            entry.insert("1.0", EXAMPLES[examples.get()])
            update_input()

    def run(cloud):
        nonlocal pending
        if worker.thread or worker.stopped:
            return
        if not observer.touch():
            worker.stop()
            return
        update_input()
        source = current
        if cloud and source not in case_names:
            show("")
            status.set("FAILED · Teks baru hanya bisa ditinjau secara lokal. Pilih Review lokal.")
            return
        if cloud and source in drafts:
            show(drafts[source])
            status.set(f"CACHED · OpenAI · {case_names[source]} · Tanpa panggilan tambahan")
            return

        def assess(signal):
            if not cloud:
                return "Lokal · Aturan sintetis\n\n" + ca.local_review(source, cancel=signal)
            result = session.assess(source, signal)
            advice = result.advice
            return (
                f"OpenAI · {result.duration_ms} ms · {result.input_tokens} masuk / "
                f"{result.output_tokens} keluar · Estimasi USD {result.estimate:.6f}\n"
                f"{advice.disposition} · {', '.join(advice.risks)}\n\n{advice.draft}"
            )

        channel = "OpenAI" if cloud else "Lokal"
        pending = (revision, source, channel)
        worker.start(channel, assess)

    def monitor():
        if worker.stopped:
            return
        if not observer.active():
            worker.stop()
            status.set(f"STOPPED · {observer.reason} · Sesi ditutup")
            return
        root.after(200, monitor)

    entry.edit_modified(False)
    entry.bind("<<Modified>>", edited)
    examples.bind("<<ComboboxSelected>>", select)
    for title, callback in (
        ("Review lokal", lambda: run(False)),
        ("Review OpenAI", lambda: run(True)),
        ("Batal", worker.cancel),
    ):
        ttk.Button(controls, text=title, command=callback).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", worker.close)
    root.after(200, monitor)
    entry.focus_set()
    return worker
