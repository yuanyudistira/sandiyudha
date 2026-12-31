"""Desk-owned synthetic pilot window."""

from queue import Empty, SimpleQueue
from threading import Thread
from time import monotonic


def show(root, desk):
    import tkinter as tk
    from tkinter import simpledialog, ttk

    pilot = desk.pilot
    dialog = tk.Toplevel(root)
    dialog.title("SandiYudha | Pilot sintetis")
    dialog.geometry("780x590")
    dialog.transient(root)
    dialog.grab_set()
    frame = ttk.Frame(dialog, padding=18)
    frame.pack(fill="both", expand=True)
    status = tk.StringVar(value="Pilih kasus dan periksa payload sebelum mengizinkan.")
    route = ttk.Combobox(
        frame, state="readonly", values=("LiteLLM lokal · simulasi", "OpenAI · ACT-A HOLD")
    )
    route.current(0)
    route.pack(fill="x")
    case = ttk.Combobox(frame, state="readonly", values=[f"A{i:02}" for i in range(1, 6)])
    case.current(0)
    case.pack(fill="x", pady=6)
    ttk.Label(frame, textvariable=status, wraplength=720).pack(anchor="w")
    body = tk.Text(frame, wrap="word", height=18, padx=12, pady=12, state="disabled")
    body.pack(fill="both", expand=True, pady=10)
    actions = ttk.Frame(frame)
    actions.pack(fill="x")
    current = None
    pending = False
    replies = SimpleQueue()

    def display(text):
        body.configure(state="normal")
        body.delete("1.0", "end")
        body.insert("1.0", text)
        body.configure(state="disabled")

    def reset(event=None):
        nonlocal current
        current = None
        display("")
        confirm.configure(state="disabled")
        status.set("Pratinjau diperlukan.")

    def cancel():
        pilot.cancel()
        reset()
        status.set("Dibatalkan. Pengiriman sebelumnya tidak dapat ditarik kembali.")

    def close():
        cancel()
        dialog.destroy()

    def emergency():
        close()
        desk.close()

    def submit(send):
        nonlocal pending, current
        if pending or not desk.active(touch=True):
            return
        selected = case.get()
        online = route.current() == 1
        view = current
        key = ""
        if send:
            if not view or monotonic() >= view.expires:
                reset()
                return
            if online:
                key = simpledialog.askstring("OpenAI", "Kunci khusus sesi", show="*", parent=dialog)
                if not key:
                    cancel()
                    return
        reset()
        pending = True
        started = monotonic()
        revision = desk.revision
        status.set("LiteLLM sedang dimulai…" if send else "Pemeriksaan SandiRaksa…")
        for control in (route, case, preview):
            control.configure(state="disabled")

        def work():
            try:
                result = (
                    pilot.run(view, human=True, key=key)
                    if send
                    else pilot.prepare(selected, online=online)
                )
            except Exception:
                result = None
            replies.put(result)

        def poll():
            nonlocal pending, current
            try:
                value = replies.get_nowait()
            except Empty:
                dialog.after(80, poll)
                return
            pending = False
            route.configure(state="readonly")
            case.configure(state="readonly")
            preview.configure(state="normal")
            if not desk.active() or pilot.cancelled.is_set() or revision != desk.revision:
                status.set("Hasil dibatalkan atau kedaluwarsa.")
            elif value is None:
                status.set("Diblokir atau gagal. Tanpa pengulangan otomatis.")
            elif send:
                label = "OpenAI" if online else "SIMULASI · tanpa akses eksternal"
                status.set(
                    f"{selected} · {label} · {monotonic() - started:.1f} s · token {pilot.usage}"
                )
                display("Draf untuk ditinjau manusia\n\n" + value)
            else:
                current = value
                status.set(
                    f"{selected} · {value.model} · 120 detik · estimasi maksimum USD 0.002"
                    if online
                    else f"{selected} · Simulasi lokal · tanpa biaya API · 120 detik"
                )
                display(value.body)
                confirm.configure(state="normal")

        Thread(target=work, daemon=False).start()
        poll()

    preview = ttk.Button(actions, text="Pratinjau", command=lambda: submit(False))
    confirm = ttk.Button(
        actions, text="Izinkan sekali", command=lambda: submit(True), state="disabled"
    )
    for item in (
        preview,
        confirm,
        ttk.Button(actions, text="Batal", command=cancel),
        ttk.Button(actions, text="Emergency stop", command=emergency),
    ):
        item.pack(side="left", padx=4)
    case.bind("<<ComboboxSelected>>", reset)
    route.bind("<<ComboboxSelected>>", reset)
    dialog.protocol("WM_DELETE_WINDOW", close)
    return dialog
