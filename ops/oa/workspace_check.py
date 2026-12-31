"""Exercise OA-R1 on a real Tk event loop using only a synthetic in-memory transport."""

import tkinter as tk
from threading import Event
from time import monotonic
from types import SimpleNamespace

from sandiyudha.operational.workspace import EXAMPLES, window


def run():
    root = tk.Tk()
    root.withdraw()
    started = Event()
    release = Event()
    active = Event()
    active.set()
    calls = []
    closed = []

    def assess(text, stop):
        calls.append(text)
        if text == EXAMPLES["N001"]:
            raise ValueError("synthetic failure")
        if text == EXAMPLES["N005"]:
            started.set()
            assert release.wait(3)
        return SimpleNamespace(
            duration_ms=1,
            input_tokens=20,
            output_tokens=5,
            estimate=0.000006,
            advice=SimpleNamespace(disposition="REPORT_ONLY", risks=(), draft="Synthetic draft"),
        )

    session = SimpleNamespace(assess=assess, close=lambda: closed.append("host"))
    gate = SimpleNamespace(active=active.is_set, touch=active.is_set, reason="OBSERVATION_LOST")
    worker = window(root, session, gate, lambda: closed.append("proxy"))
    area = root.winfo_children()[1]
    controls = next(w for w in area.winfo_children() if w.winfo_class() == "Frame")
    entry, output = [w for w in area.winfo_children() if w.winfo_class() == "Text"]
    buttons = {w.cget("text"): w for w in controls.winfo_children() if w.winfo_class() == "TButton"}

    def edit(text):
        entry.delete("1.0", "end")
        entry.insert("1.0", text)
        root.update()

    def wait():
        deadline = monotonic() + 4
        while worker.thread is not None:
            root.update()
            assert monotonic() < deadline
            root.after(10)
        root.update()

    def check(status, *, draft=False):
        assert worker.status.get().startswith(status), worker.status.get()
        assert bool(output.get("1.0", "end-1c")) is draft

    try:
        buttons["Review OpenAI"].invoke()
        wait()
        check("COMPLETED", draft=True)
        buttons["Review OpenAI"].invoke()
        check("CACHED", draft=True)
        assert len(calls) == 1
        edit("Conditional Access untuk 3 pengguna, sign-in frequency 6 jam.")
        check("STALE")
        buttons["Review OpenAI"].invoke()
        check("FAILED")
        assert len(calls) == 1
        buttons["Review lokal"].invoke()
        wait()
        check("COMPLETED", draft=True)
        edit(EXAMPLES["N001"])
        buttons["Review OpenAI"].invoke()
        wait()
        check("FAILED")
        edit(EXAMPLES["N005"])
        buttons["Review OpenAI"].invoke()
        assert started.wait(1)
        edit(EXAMPLES["N002"])
        release.set()
        wait()
        check("STALE")
        edit(EXAMPLES["N005"])
        started.clear()
        release.clear()
        buttons["Review OpenAI"].invoke()
        assert started.wait(1)
        buttons["Batal"].invoke()
        release.set()
        wait()
        check("CANCELLED")
        edit(EXAMPLES["N005"])
        started.clear()
        release.clear()
        buttons["Review OpenAI"].invoke()
        assert started.wait(1)
        active.clear()
        release.set()
        wait()
        assert worker.stopped
        assert closed == ["host", "proxy"]
        check("Stopped")
        print("OA-R1 Tk PASS: completed, cached, failed, stale, cancelled, observer shutdown")
    finally:
        release.set()
        worker.close()


if __name__ == "__main__":
    run()
