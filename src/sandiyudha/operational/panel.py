"""Offline task panel in the existing foreground desktop. No transport or credential path."""

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.worker import Worker

from .desk import TASKS, review


def findings(turn):
    result = turn.assessment
    rows = [f"Rekomendasi · {result.disposition}", "Risiko · " + (", ".join(result.risks) or "—")]
    rows.extend(
        f"{key} · {value if value is not None else 'belum jelas'}" for key, value in result.facts
    )
    rows.append("Perlu verifikasi · " + (", ".join(result.missing) or "—"))
    rows.append("Bukti · posisi karakter mulai dari 0")
    rows.extend(
        f"{s.field} [{s.start}:{s.end}]  {turn.source[s.start : s.end]}" for s in result.spans
    )
    return "\n".join(rows)


def panel(root, desk, bar, area, colors):
    import tkinter as tk
    from tkinter import ttk

    bg, navy, teal = colors
    root.geometry("1120x790")
    root.minsize(850, 620)
    status = tk.StringVar(value="Pilih tugas dan masukkan contoh sintetis.")
    limits = tk.StringVar()
    for value in (limits, status):
        tk.Label(area, textvariable=value, anchor="w", bg=bg, fg=teal).pack(fill="x")
    toolbar = tk.Frame(area, bg=bg)
    toolbar.pack(fill="x", pady=8)
    tasks = ttk.Combobox(toolbar, values=tuple(TASKS), state="readonly", width=20)
    tasks.current(0)
    tasks.pack(side="left")
    history = ttk.Combobox(toolbar, state="readonly", width=23)
    history.pack(side="right")
    history.set("Riwayat sesi")
    body = tk.PanedWindow(area, orient="horizontal", bg=bg, sashwidth=8)
    body.pack(fill="both", expand=True)
    left, right = tk.Frame(body, bg=bg), tk.Frame(body, bg=bg)
    body.add(left, minsize=350)
    body.add(right, minsize=350)

    def field(parent, label, height, editable=False):
        tk.Label(
            parent, text=label, fg=navy, bg=bg, anchor="w", font=("Segoe UI", 10, "bold")
        ).pack(fill="x", pady=(5, 2))
        text = tk.Text(
            parent,
            height=height,
            wrap="word",
            font=("Segoe UI", 10),
            padx=10,
            pady=8,
            relief="flat",
            fg=navy,
            exportselection=False,
            state="normal" if editable else "disabled",
        )
        text.pack(fill="both", expand=True)
        return text

    source = field(left, "Permintaan sintetis · lokal", 6, True)
    report = field(left, "Temuan dan bukti", 12)
    draft = field(right, "Draf yang bisa diedit · keputusan manusia diperlukan", 6, True)
    preview = field(right, "Otorisasi · simulasi tanpa pengiriman", 10)
    pending = None
    visible = None
    writing = False

    def put(widget, text, editable=False):
        nonlocal writing
        writing = True
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.edit_modified(False)
        if not editable:
            widget.configure(state="disabled")
        writing = False

    def clear():
        nonlocal visible
        visible = None
        put(report, "")
        put(draft, "")
        put(preview, "")
        authorize.configure(state="disabled")

    def shutdown():
        desk.close()
        for widget in root.winfo_children():
            if isinstance(widget, tk.Toplevel):
                widget.destroy()
        clear()
        put(source, "")
        history.configure(values=())
        history.set("")
        for widget in toolbar.winfo_children():
            widget.configure(state="disabled")

    def edit(event):
        if writing or worker.stopped or not event.widget.edit_modified():
            return
        event.widget.edit_modified(False)
        if not desk.active(touch=True):
            worker.stop()
            return
        if event.widget is draft and visible is not None:
            desk.edit(draft.get("1.0", "end-1c"))
            put(preview, "")
            authorize.configure(state="disabled")
            status.set("Draf diedit · otorisasi sebelumnya dibatalkan.")
        else:
            desk.change()
            clear()
            status.set("Input berubah · tinjau kembali.")

    def select(event=None):
        if not worker.stopped and desk.active(touch=True):
            desk.change()
            clear()
            put(source, TASKS[tasks.get()], True)

    def restore(event):
        if worker.stopped or not desk.active(touch=True):
            return
        desk.change()
        clear()
        turn = desk.history[history.current()]
        tasks.set(turn.task)
        put(source, turn.source, True)
        put(report, findings(turn))
        put(draft, turn.draft)
        status.set("Riwayat · salinan hanya baca. Tinjau ulang untuk mengubah.")

    def deliver(outcome, value):
        nonlocal visible, pending
        revision, original, action = pending
        pending = None
        if not desk.active():
            worker.stop()
            return
        if revision != desk.revision or source.get("1.0", "end-1c") != original:
            status.set("STALE · hasil lama dibuang.")
            return
        if outcome != "completed":
            status.set(f"{outcome.upper()} · periksa tugas, input dan SDK. Tanpa pengulangan.")
            return
        if action == "Tinjau":
            if value.task != tasks.get():
                status.set("STALE · tugas berubah.")
                return
            try:
                desk.commit(value, revision)
            except Rejected:
                status.set("Permintaan duplikat · lihat riwayat sesi.")
                return
            visible = value
            put(report, findings(value))
            put(draft, value.draft, True)
            history.configure(values=[f"{i} · {t.task}" for i, t in enumerate(desk.history, 1)])
            history.current(len(desk.history) - 1)
            status.set("Selesai · rekomendasi lokal, belum disetujui.")
        elif action == "Pratinjau":
            desk.authorization, desk.preview = value
            p = desk.preview
            put(
                preview,
                f"{p.model} · {p.destination}\n{p.policy} · estimasi USD "
                f"{p.estimate_micro_usd / 1e6:.3f} · berlaku 120 detik\n"
                f"SandiRaksa · teks, konteks dan payload diperiksa\n{p.digest}\n\n{p.body}",
            )
            authorize.configure(state="normal")
            status.set("Periksa payload. Konfirmasi hanya menguji izin lokal.")
        else:
            put(preview, "Izin simulasi telah digunakan.")
            status.set("Konfirmasi simulasi selesai · izin habis. Tidak ada pengiriman.")

    worker = Worker(root, status, lambda _: None, shutdown, expiry_ms=None, delivery=deliver)

    def run(action):
        nonlocal pending
        if worker.stopped or worker.thread:
            return
        if not desk.active(touch=True):
            worker.stop()
            return
        original = source.get("1.0", "end-1c")
        task = tasks.get()
        if action == "Tinjau":
            desk.change()
            clear()

            def work(signal):
                return review(task, original, signal, clock=desk.clock)
        elif visible is None or desk.history[-1].source != original:
            return
        elif action == "Pratinjau":
            put(preview, "")
            authorize.configure(state="disabled")
            work = desk.preview_work()
        else:
            if desk.preview is None:
                return
            authorize.configure(state="disabled")
            work = desk.confirmation_work(human=True)
        pending = desk.revision, original, action
        worker.start(action, work)

    def monitor():
        if worker.stopped:
            return
        if not desk.active():
            worker.stop()
            status.set("Sesi berakhir · riwayat dihapus.")
            return
        if desk.preview and desk.clock() >= desk.preview.expires:
            desk.change()
            put(preview, "Pratinjau kedaluwarsa.")
            authorize.configure(state="disabled")
        limits.set(
            f"Offline · SDK {desk.startup.state} · cloud nonaktif · USD 0,00 · "
            f"{len(desk.history)}/{desk.retain} giliran · "
            f"{int(desk.deadline - desk.clock())} detik tersisa"
        )
        root.after(250, monitor)

    def cancel():
        desk.change()
        authorize.configure(state="disabled")
        put(preview, "")
        worker.cancel()

    for label in ("Tinjau", "Pratinjau", "Konfirmasi simulasi"):
        button = ttk.Button(toolbar, text=label, command=lambda name=label: run(name))
        button.pack(side="left", padx=3)
    authorize = button
    authorize.configure(state="disabled")
    ttk.Button(toolbar, text="Batal", command=cancel).pack(side="left")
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
    source.bind("<<Modified>>", edit)
    draft.bind("<<Modified>>", edit)
    tasks.bind("<<ComboboxSelected>>", select)
    history.bind("<<ComboboxSelected>>", restore)
    from .services import Binding

    def settings():
        if worker.stopped or worker.thread or not desk.active(touch=True):
            return
        dialog = tk.Toplevel(root)
        dialog.title("Pengaturan · sesi sintetis")
        dialog.transient(root)
        info = tk.StringVar()
        choice = ttk.Combobox(
            dialog, values=("personal", "enterprise", "office", "admin"), state="readonly"
        )
        choice.current(0)
        choice.pack(fill="x", padx=15, pady=10)
        ttk.Label(dialog, textvariable=info).pack(padx=15, pady=10)

        def refresh():
            info.set("\n".join(desk.connections.describe()))

        def configure(disconnect):
            if not desk.active(touch=True):
                dialog.destroy()
                return
            desk.configure(Binding(choice.get(), "lab-a", "test-a"), disconnect=disconnect)
            authorize.configure(state="disabled")
            put(preview, "")
            refresh()

        for label, remove in (("Buat / rotasi kredensial uji", False), ("Putuskan", True)):
            ttk.Button(dialog, text=label, command=lambda flag=remove: configure(flag)).pack(
                fill="x"
            )
        from threading import Event

        mailbox = tk.StringVar(value="Office simulasi | ACT-C HOLD")
        ttk.Label(dialog, textvariable=mailbox, wraplength=420).pack()

        def inbox(action):
            service = desk.connections.mailbox(desk)
            if action == "disconnect":
                service.disconnect()
                mailbox.set("Office | sesi ditutup")
                return
            try:
                if service.state != "SIMULATED":
                    service.perform("connect", Event())
                rows = service.perform("list", Event())
                handle, title = rows[0]
                if action == "list":
                    mailbox.set("SIMULATED | " + title)
                else:
                    content = service.perform("body", Event(), handle)
                    tasks.set("Email")
                    desk.change()
                    clear()
                    put(source, content, True)
                    mailbox.set("SIMULATED | teks lokal siap ditinjau")
            except Exception:
                mailbox.set("Office | diblokir")

        for label, action in (
            ("Kotak masuk sintetis", "list"),
            ("Buka pesan uji", "body"),
            ("Keluar Office", "disconnect"),
        ):
            ttk.Button(dialog, text=label, command=lambda a=action: inbox(a)).pack(fill="x")
        refresh()
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

    ttk.Button(bar, text="Pengaturan", command=settings).pack(side="right", padx=8)
    desk.startup.start()
    root.protocol("WM_DELETE_WINDOW", worker.close)
    select()
    monitor()
    source.focus_set()
    return worker
