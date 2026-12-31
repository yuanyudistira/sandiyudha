"""Operator path smoke test using real Tk and LiteLLM with no provider socket."""

import sys
import tkinter as tk
from pathlib import Path
from time import monotonic, sleep

rootdir = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(rootdir / "src"), str(rootdir / "ops/oa")]
from pilot import Pilot  # noqa: E402

from sandiyudha.operational.desk import Desk  # noqa: E402
from sandiyudha.operational.pilot_panel import show  # noqa: E402


def run():
    root = tk.Tk()
    root.withdraw()
    desk = Desk()
    pilot = desk.pilot = Pilot(desk)
    try:
        win = show(root, desk)
        frame = win.winfo_children()[0]
        route, case, status, body, actions = frame.winfo_children()
        preview, confirm, _cancel, emergency = actions.winfo_children()

        def wait():
            deadline = monotonic() + 130
            while preview.instate(["disabled"]):
                root.update()
                sleep(0.02)
                if monotonic() >= deadline:
                    raise TimeoutError()

        route.current(1)
        preview.invoke()
        wait()
        assert confirm.instate(["disabled"]) and not pilot.process
        route.current(0)
        preview.invoke()
        wait()
        assert confirm.instate(["!disabled"])
        confirm.invoke()
        wait()
        assert "Draf" in body.get("1.0", "end") and "SIMULASI" in status.cget("text")
        assert pilot.host.audit == [("A01", "SIMULATED", 2000)] and pilot.process is None
        case.current(1)
        case.event_generate("<<ComboboxSelected>>")
        root.update()
        assert not body.get("1.0", "end-1c")
        emergency.invoke()
        assert desk.closed
        print("Tk Pilot PASS: online blocked, A01 validated simulated, stale cleared, stop")
    finally:
        pilot.cancel()
        root.destroy()


if __name__ == "__main__":
    run()
