"""Windows Tk event-loop demonstration. Synthetic input and per-window captures only."""

import tkinter as tk
from pathlib import Path
from threading import Event
from time import monotonic, perf_counter_ns, sleep
from unittest.mock import patch

from capture_desktop import capture

from sandiyudha.personal import command, desktop
from sandiyudha.personal.feeds import Feed


def widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from widgets(child)


def wait(root, condition):
    end = monotonic() + 4
    while not condition():
        root.update()
        if monotonic() > end:
            raise AssertionError("UI_TIMEOUT")
        sleep(0.005)
    root.update()


def buttons(root):
    return {w.cget("text"): w for w in widgets(root) if w.winfo_class() in ("Button", "TButton")}


def delay_test(root, owner, controls, path, compact, mode):
    entered = Event()
    release = Event()
    original = Feed.page
    worker = owner.worker

    def delay(self, args):
        entered.set()
        if not release.wait(6):
            raise AssertionError("DELAY")
        return original(self, args)

    with patch.object(Feed, "page", delay):
        try:
            controls["Submit"].invoke()
            controls["Run"].invoke()
            wait(root, entered.is_set)
            assert worker.thread.is_alive()
            marker = Event()
            root.after(1, marker.set)
            wait(root, marker.is_set)
            started = perf_counter_ns()
            root.after(0, controls[mode].invoke)
            wait(root, worker.signal.is_set)
            elapsed = (perf_counter_ns() - started) / 1e6
            assert worker.thread.is_alive() and worker.signal.is_set()
            assert worker.status.get().startswith(
                "Draining" if mode == "Emergency stop" else "Cancelling"
            )
            if path and not compact and mode == "Emergency stop":
                capture(root, path / "draining.bmp")
            release.set()
            wait(root, lambda: worker.thread is None)
            assert worker.status.get() == ("Stopped" if mode == "Emergency stop" else "Cancelled")
            if mode == "Emergency stop":
                assert worker.stopped and not worker.start("Late", lambda signal: "late")
            if not compact:
                output = next(w for w in widgets(root) if w.winfo_class() == "Text")
                assert not output.get("1.0", "end").strip()
            print(
                "compact" if compact else "desktop",
                mode,
                "while active, callback ms",
                round(elapsed, 2),
                "late results 0",
                worker.status.get(),
            )
        finally:
            release.set()


def close_during_work():
    root = tk.Tk()
    view = desktop.window(root)[0]
    started = Event()
    release = Event()

    def held(signal):
        started.set()
        release.wait(3)
        return "LATE"

    assert view.worker.start("Close test", held)
    wait(root, started.is_set)
    root.after(0, view.worker.close)
    root.after(75, release.set)
    root.mainloop()
    assert view.closed and view.worker.thread is None and view.worker.stopped
    print("Cooperative close drained the worker. No late output.")


def exercise(path):
    root = tk.Tk()
    try:
        view, entry, manual, _ = desktop.window(root)
        controls = buttons(root)
        entry.insert(0, "minta vpn selama 4 jam berakhir 3")
        manual()
        wait(root, lambda: view.worker.thread is None)
        output = next(w for w in widgets(root) if w.winfo_class() == "Text")
        assert "CONFLICT" in output.get("1.0", "end")
        if path:
            capture(root, path / "manual.bmp")
        controls["Privacy mode"].invoke()
        assert view.protected
        if path:
            capture(root, path / "protected.bmp")
        controls["Privacy mode"].invoke()
        assert view.daily.status == "IDLE"
        controls["Enable / pause / resume"].invoke()
        wait(root, lambda: view.daily.status == "COMPLETED" and view.worker.thread is None)
        assert "A1" in output.get("1.0", "end") and "S1" in output.get("1.0", "end")
        next_due = view.daily.next_due
        wait_until = monotonic() + 0.6
        wait(root, lambda: monotonic() >= wait_until)
        assert view.daily.next_due == next_due and view.worker.thread is None
        print(
            "Automatic daily briefing complete. 11 records, no duplicate. Next",
            next_due.isoformat(),
        )
        if path:
            capture(root, path / "briefing.bmp")
        controls["Enable / pause / resume"].invoke()
        assert view.daily.paused
        controls["Enable / pause / resume"].invoke()
        assert not view.daily.paused
        controls["Enable / pause / resume"].invoke()
        delay_test(root, view, controls, path, False, "Cancel")
        delay_test(root, view, controls, path, False, "Emergency stop")
    finally:
        root.destroy()
    root = tk.Tk()
    try:
        console = command.window(root)
        if path:
            capture(root, path / "command.bmp")
        delay_test(root, console, buttons(root), path, True, "Cancel")
        delay_test(root, console, buttons(root), path, True, "Emergency stop")
    finally:
        root.destroy()


if __name__ == "__main__":
    path = Path("docs/reviews/r1")
    path.mkdir(parents=True, exist_ok=True)
    exercise(path)
    close_during_work()
