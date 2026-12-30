"""Local Tk workspace. The command surface only accepts synthetic inputs."""

from datetime import UTC, datetime

from sandiyudha.personal.command import Console, Denied
from sandiyudha.personal.daily import Daily
from sandiyudha.personal.feeds import NAMES
from sandiyudha.personal.manual import review


def display(rows):
    return "\n".join(
        f"{row.record}  {row.label.replace('_', ' ').title()}    {row.advisory.replace('_', ' ')}"
        for row in rows
    )


class Workspace:
    def __init__(self):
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

    def assess(self, text):
        self.check()
        self.console.catalog(self.token)
        try:
            result = review(text, protected=self.protected)
        except Exception:
            return "REJECTED  ·  Use the synthetic request format."
        return (
            f"{result.facts.category}    {result.disposition.replace('_', ' ')}\n\n"
            f"Missing    {', '.join(result.missing)}\n"
            f"Risks    {', '.join(result.risks) or 'None identified'}\n\n{result.draft}"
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

    def run(self):
        self.check()
        try:
            result = self.console.run(self.token, self.current)
            return display(result.rows)
        finally:
            self.current = None

    def brief(self):
        self.check()
        self.console.catalog(self.token)
        result = self.daily.tick(self.now())
        if result is None:
            return "Paused or waiting for the next occurrence."
        return display(result.rows) + "\n\nFollow up    " + ", ".join(result.follow_up)

    def close(self):
        self.closed = True
        self.daily.pause()
        self.console.kill()
        self.current = None


def window(root):
    import tkinter as tk
    from tkinter import ttk

    view = Workspace()
    root.title("SandiYudha  |  Personal review")
    root.geometry("980x680")
    root.minsize(600, 540)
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

    def action(label, fn):
        try:
            value = fn()
            show(value)
            status.set(label + "   ·   Synthetic data   ·   Advice only")
        except Exception:
            show("Request unavailable. Check the session and mission status.")
            status.set("Denied")

    def manual():
        text = entry.get()
        entry.delete(0, "end")
        action("Manual review", lambda: view.assess(text))

    def button(parent, title, fn):
        widget = ttk.Button(parent, text=title, command=fn)
        widget.pack(side="left", padx=(5, 0), ipady=3)
        return widget

    button(row, "Review", manual)
    entry.bind("<Return>", lambda event: manual())
    button(
        actions,
        "Submit",
        lambda: action("Mission", lambda: view.submit(tuple(NAMES)[agent.current()])),
    )
    button(actions, "Run", lambda: action("Mission results", view.run))
    button(actions, "Cancel", lambda: action("Mission", view.cancel))
    button(schedule, "Daily briefing", lambda: action("Daily briefing", view.brief))

    def pause():
        if view.closed:
            return
        if view.daily.paused:
            view.daily.resume()
        else:
            view.daily.pause()
        status.set("Schedule paused" if view.daily.paused else "Schedule active")

    button(schedule, "Pause / resume", pause)

    def settings():
        view.protected = not view.protected
        mode = "SandiRaksa required" if view.protected else "Closed synthetic vocabulary"
        show(
            "Manual privacy profile    "
            + mode
            + "\nDaily schedule    UTC   ·   No notification delivery"
        )
        status.set("Settings   ·   " + mode)

    button(schedule, "Privacy mode", settings)
    button(
        schedule,
        "Diagnostics",
        lambda: show(
            "Mock extraction  ·  LAB-1 policy  ·  In-memory schedule\n"
            + "Session state    "
            + ("Stopped" if view.closed else "Local operator")
        ),
    )

    def stop():
        if view.closed:
            return
        view.close()
        entry.delete(0, "end")
        show("")
        status.set("Stopped   ·   Close this window to exit")
        for parent in (row, actions, schedule):
            for widget in parent.winfo_children():
                widget.configure(state="disabled")

    tk.Button(
        bar,
        text="Emergency stop",
        command=stop,
        fg="white",
        bg="#9e3443",
        relief="flat",
        padx=12,
        pady=5,
    ).pack(side="right")

    def close():
        view.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.after(300000, stop)
    show(
        "Enter a synthetic request in Indonesian or English.\n\n"
        "minta vpn selama 3 jam berakhir 3\nrequest user for 4 hours expires 4"
    )
    entry.focus_set()
    return view, entry, manual, show


def main():
    import tkinter as tk

    root = tk.Tk()
    window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
