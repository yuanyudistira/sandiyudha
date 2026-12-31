"""Local Tk workspace. The command surface only accepts synthetic inputs."""

import contextlib
from datetime import UTC, datetime

from sandiyudha.personal.command import Console, Denied
from sandiyudha.personal.daily import Daily
from sandiyudha.personal.feeds import NAMES
from sandiyudha.personal.manual import review
from sandiyudha.personal.worker import ReviewFailure, Worker


def display(rows):
    return "\n".join(
        f"{row.record}  {row.label.replace('_', ' ').title()}    {row.advisory.replace('_', ' ')}"
        for row in rows
    )


class Workspace:
    def __init__(self, session=None):
        self.session = session
        self.profile = "Mock"
        self.console = Console()
        self.token = self.console.open("operator")
        self.daily = Daily(self.now())
        self.current = None
        self.closed = False
        self.protected = False

    @staticmethod
    def now():
        return datetime.now(UTC).replace(microsecond=0)

    def check(self):
        if self.closed:
            raise Denied()

    def assess(self, text, signal=None):
        self.check()
        self.console.catalog(self.token)
        if self.profile != "Mock":
            return self.cloud_review(text, signal)
        try:
            result = review(text, protected=self.protected, cancel=signal)
        except Exception:
            return ReviewFailure("REJECTED  ·  Use the synthetic request format.")
        values = dict.fromkeys(("purpose", "scope", "justification", "subject", "identity"))
        values.update(result.details)
        values.update(hours=result.facts.hours, expiry=result.facts.expiry)
        facts = "   ".join(f"{k} {v if v is not None else 'unknown'}" for k, v in values.items())
        positions = "   ".join(f"{key} [{pos}]" for key, pos in result.evidence)
        return (
            f"{result.facts.category}    {result.disposition.replace('_', ' ')}   ·   Advice only\n"
            f"Facts    {facts}\nEvidence (zero-based)    {positions}\n"
            f"Missing    {', '.join(result.missing)}\n"
            f"Risks    {', '.join(result.risks) or 'None identified'}\n\n{result.draft}"
        )

    def cloud_review(self, text, signal):
        from sandiyudha.operational.review import TEXTS

        if self.profile != "Personal" or self.session is None or signal is None:
            return ReviewFailure("BLOCKED  ·  Gateway unavailable.")
        if text not in TEXTS.values():
            return ReviewFailure("REJECTED  ·  Select an approved synthetic request.")
        try:
            result = self.session.assess(text, signal)
        except Exception:
            return ReviewFailure("FAILED  ·  Gateway, privacy or evidence check failed. No retry.")
        if self.closed or signal.is_set():
            raise Denied()
        advice = result.advice
        cost = (
            "Simulated tokens · No charge"
            if self.session.status.startswith("Simulation")
            else f"Estimated USD {result.estimate:.6f}"
        )
        values = advice.facts.model_dump()
        facts = "   ".join(f"{k} {v if v is not None else 'unknown'}" for k, v in values.items())
        proof = "\n".join(f"{key} [{a}:{b}]   {text[a:b]}" for key, a, b in advice.evidence)
        return (
            f"{advice.disposition.replace('_', ' ')}  ·  Advisory only\n"
            f"{result.duration_ms} ms  ·  {result.input_tokens} input / "
            f"{result.output_tokens} output"
            f"  ·  {cost}\n\n"
            f"{facts}\n\nEvidence  ·  zero-based offsets\n{proof}\n\n"
            f"Missing    {', '.join(advice.missing)}\n"
            f"Risks    {', '.join(advice.risks) or 'None identified'}\n\n{advice.draft}"
        )

    def submit(self, key):
        self.check()
        if self.current is not None:
            raise Denied()
        self.current = self.console.submit(self.token, key)
        return "PENDING"

    def cancel(self):
        self.check()
        self.console.cancel(self.token, self.current)
        self.current = None
        return "CANCELLED"

    def run(self, signal=None):
        self.check()
        try:
            result = self.console.run(
                self.token, self.current, signal=signal, protected=self.protected
            )
            return display(result.rows)
        finally:
            self.current = None

    def brief(self, signal=None):
        self.check()
        self.console.catalog(self.token)
        result = self.daily.tick(self.now(), cancel=signal, protected=self.protected)
        if result is None:
            return "Paused or waiting for the next occurrence."
        return display(result.rows) + "\n\nFollow up    " + ", ".join(result.follow_up)

    def close(self):
        self.closed = True
        if self.session is not None:
            self.session.close()
        self.daily.pause()
        self.console.kill()
        self.current = None


def window(root, session=None):
    import tkinter as tk
    from tkinter import ttk

    view = Workspace(session)
    root.title("SandiYudha  |  Personal review")
    root.geometry("1080x810")
    root.minsize(760, 600)
    bg = "#f1f5f7"
    navy = "#102b42"
    teal = "#006c65"
    root.configure(bg=bg)
    bar = tk.Frame(root, bg=navy, padx=20, pady=14)
    bar.pack(fill="x")
    tk.Label(bar, text="SandiYudha", font=("Segoe UI", 18, "bold"), bg=navy, fg="white").pack(
        side="left"
    )
    tk.Label(bar, text="   /   Personal review", bg=navy, fg="#cadfe6", font=("Segoe UI", 11)).pack(
        side="left"
    )
    area = tk.Frame(root, bg=bg, padx=22, pady=14)
    area.pack(fill="both", expand=True)
    status = tk.StringVar(value="Ready   ·   Local simulation   ·   No persistent review state")
    tk.Label(area, textvariable=status, font=("Segoe UI", 10), bg=bg, fg=teal, anchor="w").pack(
        fill="x"
    )

    def heading(text):
        tk.Label(area, text=text, font=("Segoe UI", 13, "bold"), bg=bg, fg=navy, anchor="w").pack(
            fill="x", pady=(12, 4)
        )

    selector = tk.Frame(area, bg=bg)
    selector.pack(fill="x", pady=(8, 0))
    gateway = ttk.Combobox(
        selector, state="readonly", width=25, values=("Mock", "Personal", "Enterprise (disabled)")
    )
    gateway.current(0)
    gateway.pack(side="left")
    examples = ttk.Combobox(selector, state="disabled", width=22)
    examples.pack(side="left", padx=8)
    heading("Manual review")
    row = tk.Frame(area, bg=bg)
    row.pack(fill="x")
    entry = ttk.Entry(row, font=("Segoe UI", 11))
    entry.pack(side="left", fill="x", expand=True, ipady=5)
    heading("Agent catalog")
    actions = tk.Frame(area, bg=bg)
    actions.pack(fill="x")
    agent = ttk.Combobox(actions, state="readonly", values=tuple(NAMES.values()), width=26)
    agent.current(0)
    agent.pack(side="left", ipady=3)
    schedule = tk.Frame(area, bg=bg)
    schedule.pack(fill="x", pady=(10, 0))
    heading("Recommendations   /   Human decision required")
    output = tk.Text(
        area,
        wrap="word",
        bg="white",
        fg=navy,
        relief="flat",
        font=("Segoe UI", 11),
        padx=16,
        pady=12,
        height=8,
        state="disabled",
        exportselection=False,
    )
    output.pack(fill="both", expand=True)
    output.configure(takefocus=True)
    output.bind("<Control-c>", lambda event: "break")

    def show(text):
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", text)
        output.configure(state="disabled")

    mode = tk.StringVar()
    schedule_status = tk.StringVar()
    tk.Label(area, textvariable=mode, font=("Segoe UI", 10), bg=bg, fg=navy, anchor="w").pack(
        fill="x", before=row
    )
    tk.Label(
        area, textvariable=schedule_status, font=("Segoe UI", 9), bg=bg, fg=teal, anchor="w"
    ).pack(fill="x", after=schedule)

    def show_mode():
        if view.profile == "Personal":
            state = view.session.status if view.session is not None else "Disconnected"
            if state.startswith("Simulation"):
                mode.set(
                    "Local simulation   ·   Fixture usage only   ·   SandiRaksa on original text"
                )
                return
            mode.set(
                f"{state}   ·   OpenAI GPT-4o mini   ·   api.openai.com"
                "   ·   SandiRaksa on original text"
            )
            return
        if view.profile != "Mock":
            mode.set("Enterprise disabled   ·   No authorized office gateway")
            return
        privacy = (
            "SandiRaksa required on minimized projection"
            if view.protected
            else "Closed synthetic vocabulary"
        )
        mode.set("Privacy    " + privacy + "   ·   Model    Mock   ·   Real inference blocked")

    show_mode()
    auto = False

    def revoke():
        view.close()
        entry.delete(0, "end")
        for parent in (row, actions, schedule, selector):
            for widget in parent.winfo_children():
                widget.configure(state="disabled")
        schedule_status.set("Schedule discarded on close")

    worker = Worker(root, status, show, revoke)
    view.worker = worker

    def choose(event):
        if worker.thread or worker.stopped:
            gateway.set(view.profile)
            return
        view.profile = gateway.get()
        entry.delete(0, "end")
        show("")
        examples.set("")
        examples.configure(state="disabled")
        if view.profile == "Personal":
            from sandiyudha.operational.review import TEXTS

            examples.configure(values=tuple(TEXTS), state="readonly")
            examples.set("Synthetic request")
        show_mode()

    def select_example(event):
        from sandiyudha.operational.review import TEXTS

        if not worker.thread and not worker.stopped and view.profile == "Personal":
            entry.delete(0, "end")
            entry.insert(0, TEXTS[examples.get()])

    gateway.bind("<<ComboboxSelected>>", choose)
    examples.bind("<<ComboboxSelected>>", select_example)

    def manual():
        if worker.thread or worker.stopped:
            return
        text = entry.get()
        if view.profile == "Mock":
            entry.delete(0, "end")
        worker.start("Manual review", lambda signal: view.assess(text, signal))

    def button(parent, title, fn):
        widget = ttk.Button(parent, text=title, command=fn)
        widget.pack(side="left", padx=(5, 0), ipady=3)
        return widget

    def submit():
        if worker.thread or worker.stopped:
            return
        try:
            status.set(view.submit(tuple(NAMES)[agent.current()]))
            show("Mission queued. Select Run or Cancel.")
        except Denied:
            status.set("Denied")

    def cancel():
        if worker.thread:
            worker.cancel()
            if worker.kind == "Mission":
                with contextlib.suppress(Denied):
                    view.cancel()
            elif worker.kind == "Daily briefing":
                view.daily.cancel()
        elif view.current:
            try:
                status.set(view.cancel())
            except Denied:
                status.set("Denied")

    def briefing():
        if not worker.thread and not worker.stopped:
            worker.start("Daily briefing", view.brief)

    def pause():
        nonlocal auto
        if worker.stopped:
            return
        if auto and not view.daily.paused:
            view.daily.pause()
            if worker.kind == "Daily briefing":
                worker.cancel()
        else:
            auto = True
            view.daily.resume()
        update_schedule()

    def settings():
        if worker.thread or worker.stopped:
            return
        if view.profile != "Mock":
            return
        view.protected = not view.protected
        show_mode()
        show("")

    def update_schedule():
        state = "Off" if not auto else "Paused" if view.daily.paused else "Enabled"
        due = view.daily.next_due.strftime("%d %b %H:%M:%S UTC")
        schedule_status.set(
            f"{state}   ·   Next {due}   ·   Last {view.daily.status}"
            "   ·   Closing discards schedule"
        )

    def poll_schedule():
        if worker.stopped:
            return
        if (
            auto
            and not view.daily.paused
            and not worker.thread
            and view.now() >= view.daily.next_due
        ):
            briefing()
        update_schedule()
        worker.schedule = root.after(250, poll_schedule)

    button(row, "Review", manual)
    entry.bind("<Return>", lambda event: manual())
    button(actions, "Submit", submit)
    button(actions, "Run", lambda: worker.start("Mission", view.run) if view.current else None)
    button(actions, "Cancel", cancel)
    button(schedule, "Daily briefing", briefing)
    button(schedule, "Enable / pause / resume", pause)
    button(schedule, "Privacy mode", settings)
    button(
        schedule,
        "Diagnostics",
        lambda: (
            show("LAB-1   ·   Local operator   ·   Ephemeral state")
            if not worker.thread and not worker.stopped
            else None
        ),
    )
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
    root.protocol("WM_DELETE_WINDOW", worker.close)
    # The worker owns session expiry and scheduled callbacks.
    poll_schedule()
    show("Synthetic only. Example    minta vpn selama 3 jam berakhir 3")
    entry.focus_set()
    return view, entry, manual, show


def main():
    import tkinter as tk

    root = tk.Tk()
    window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
