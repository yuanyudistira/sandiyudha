"""Local-only command contract. Session handles are process-local object identities."""

import contextlib
from dataclasses import dataclass, field
from threading import Event, RLock
from time import monotonic
from uuid import uuid4

from sandiyudha.personal.feeds import NAMES, Finding, run_feed


class Denied(ValueError):
    def __init__(self):
        super().__init__("DENIED")


@dataclass(frozen=True)
class Status:
    state: str
    rows: tuple[Finding, ...] = ()


@dataclass
class Mission:
    agent: str
    stop: Event = field(default_factory=Event)
    status: Status = Status("PENDING")


@dataclass
class Session:
    role: str
    start: float
    calls: list = field(default_factory=list)
    missions: dict = field(default_factory=dict)


class Console:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.lock = RLock()
        self.closed = False
        self.sessions = {}
        self.issued = []

    def open(self, identity):
        with self.lock:
            now = self.clock()
            for token, session in tuple(self.sessions.items()):
                if now - session.start >= 300:
                    self.revoke(token)
            self.issued = [t for t in self.issued if now - t < 60]
            if (
                type(identity) is not str
                or identity not in ("operator", "observer")
                or self.closed
                or len(self.sessions) >= 4
                or len(self.issued) >= 4
            ):
                raise Denied()
            token = object()
            self.sessions[token] = Session(identity, now)
            self.issued.append(now)
            return token

    def revoke(self, token):
        with self.lock:
            if type(token) is not object or token not in self.sessions:
                raise Denied()
            session = self.sessions.pop(token)
            for mission in session.missions.values():
                mission.stop.set()

    def kill(self):
        with self.lock:
            self.closed = True
            for token in tuple(self.sessions):
                self.revoke(token)

    def _authorize(self, token, write=False):
        if type(token) is not object or token not in self.sessions or self.closed:
            raise Denied()
        session = self.sessions[token]
        now = self.clock()
        if not 0 <= now - session.start < 300:
            self.revoke(token)
            raise Denied()
        session.calls = [t for t in session.calls if now - t < 60]
        if len(session.calls) >= 12:
            raise Denied()
        session.calls.append(now)
        if write and session.role != "operator":
            raise Denied()
        return session

    def list_pending(self, token):
        with self.lock:
            session = self._authorize(token)
            return tuple((k, m.agent, m.status.state) for k, m in session.missions.items())

    def catalog(self, token):
        with self.lock:
            self._authorize(token)
            return tuple(NAMES)

    def submit(self, token, agent):
        with self.lock:
            session = self._authorize(token, True)
            if type(agent) is not str or agent not in NAMES or len(session.missions) >= 16:
                raise Denied()
            key = uuid4().hex
            session.missions[key] = Mission(agent)
            return key

    def _mission(self, token, key, write=False):
        session = self._authorize(token, write)
        if type(key) is not str or len(key) != 32 or key not in session.missions:
            raise Denied()
        return session.missions[key]

    def status(self, token, key):
        with self.lock:
            return self._mission(token, key).status

    def cancel(self, token, key):
        with self.lock:
            mission = self._mission(token, key, True)
            if mission.status.state not in ("PENDING", "RUNNING"):
                raise Denied()
            mission.stop.set()
            mission.status = Status(
                "CANCELLING" if mission.status.state == "RUNNING" else "CANCELLED"
            )

    def run(self, token, key, *, signal=None, protected=False):
        with self.lock:
            mission = self._mission(token, key, True)
            if mission.status.state != "PENDING":
                raise Denied()
            if signal is not None:
                if signal.is_set():
                    mission.status = Status("CANCELLED")
                    raise Denied()
                mission.stop = signal
            mission.status = Status("RUNNING")
        try:
            rows = run_feed(mission.agent, cancel=mission.stop, protected=protected)
            with self.lock:
                if mission.stop.is_set() or token not in self.sessions:
                    raise Denied()
                session = self.sessions[token]
                if not 0 <= self.clock() - session.start < 300:
                    self.revoke(token)
                    raise Denied()
                mission.status = Status("COMPLETED", rows)
                return mission.status
        except Exception:
            raise Denied() from None
        finally:
            with self.lock:
                if mission.status.state in ("RUNNING", "CANCELLING"):
                    mission.status = Status("CANCELLED" if mission.stop.is_set() else "FAILED")


def window(root):
    import tkinter as tk
    from tkinter import ttk

    console = Console()
    token = console.open("operator")
    root.title("SandiYudha  |  Local commands")
    root.geometry("380x490")
    root.minsize(300, 390)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(4, weight=1)
    title = ttk.Label(root, text="Synthetic review", font=("Segoe UI", 15, "bold"))
    title.grid(row=0, column=0, pady=14)
    choice = ttk.Combobox(root, values=console.catalog(token), state="readonly")
    choice.current(0)
    choice.grid(row=1, column=0, padx=16, sticky="ew")
    state = tk.StringVar(value="Ready")
    ttk.Label(root, text="Closed vocabulary  ·  Mock  ·  Inference blocked", anchor="center").grid(
        row=6, column=0, pady=6
    )
    ttk.Label(root, textvariable=state).grid(row=3, column=0, pady=10)
    display = tk.Message(root, text="Select an agent and submit a review.", anchor="nw")
    display.grid(row=4, column=0, padx=16, sticky="nsew")
    display.bind("<Configure>", lambda event: display.configure(width=max(120, event.width - 12)))
    current = None

    from .worker import Worker

    def show(text):
        display.configure(text=text)

    def revoke():
        console.kill()
        choice.configure(state="disabled")
        for btn in controls.winfo_children():
            btn.configure(state="disabled")

    worker = Worker(root, state, show, revoke)
    console.worker = worker

    def act(action):
        nonlocal current
        if worker.stopped:
            return
        try:
            if action == "Cancel" and worker.thread is not None:
                worker.cancel()
                if current:
                    with contextlib.suppress(Denied):
                        console.cancel(token, current)
                return
            if worker.thread is not None:
                return
            if action == "Submit":
                if current and console.status(token, current).state in ("PENDING", "RUNNING"):
                    raise Denied()
                current = console.submit(token, choice.get())
                show("Select Run or Cancel.")
            elif action == "Run":

                def run(signal):
                    result = console.run(token, current, signal=signal)
                    return "\n".join(f"{r.record}  {r.advisory}" for r in result.rows)

                worker.start("Mission", run)
                return
            else:
                console.cancel(token, current)
                show("Cancelled.")
            state.set(console.status(token, current).state)
        except Denied:
            show("")
            state.set("Denied")

    controls = ttk.Frame(root)
    controls.grid(row=2, column=0, padx=12, pady=10, sticky="ew")
    for i, label in enumerate(("Submit", "Run", "Cancel")):
        controls.columnconfigure(i, weight=1)
        ttk.Button(controls, text=label, command=lambda label=label: act(label)).grid(
            row=0, column=i, sticky="ew", padx=3, ipady=5
        )
    ttk.Button(root, text="Emergency stop", command=worker.stop).grid(
        row=5, column=0, sticky="ew", padx=16, pady=16
    )
    root.protocol("WM_DELETE_WINDOW", worker.close)
    # The worker owns session expiry.
    return console


if __name__ == "__main__":
    import tkinter as tk

    root = tk.Tk()
    window(root)
    root.mainloop()
