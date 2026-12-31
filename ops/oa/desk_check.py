"""Real Tk foreground smoke test. The client SDK and a display are required."""

import tkinter as tk
from time import monotonic

from sandiyudha.operational.desk import TASKS, Desk
from sandiyudha.operational.workspace import window


def run():
    root = tk.Tk()
    root.withdraw()
    desk = Desk()
    worker = window(root, None, None, None, desk=desk)
    toolbar = root.winfo_children()[1].winfo_children()[2]
    widgets = toolbar.winfo_children()
    tasks = widgets[0]
    buttons = {w.cget("text"): w for w in widgets if w.winfo_class() == "TButton"}
    panes = root.winfo_children()[1].winfo_children()[3].winfo_children()
    source = panes[0].winfo_children()[1]
    draft = panes[1].winfo_children()[1]

    def wait():
        deadline = monotonic() + 5
        while worker.thread is not None:
            root.update()
            assert monotonic() < deadline
            root.after(10)
        root.update()

    try:
        root.update()
        for i in range(len(TASKS)):
            tasks.current(i)
            tasks.event_generate("<<ComboboxSelected>>")
            root.update()
            buttons["Tinjau"].invoke()
            wait()
            assert len(desk.history) == i + 1, worker.status.get()
            assert draft.get("1.0", "end-1c")
        buttons["Pratinjau"].invoke()
        wait()
        assert desk.preview, worker.status.get()
        draft.insert("end", " Revisi")
        root.update()
        assert desk.history[-1].edited and not desk.preview
        buttons["Pratinjau"].invoke()
        wait()
        buttons["Konfirmasi simulasi"].invoke()
        wait()
        assert worker.status.get().startswith("Konfirmasi simulasi selesai")
        source.insert("end", " update")
        root.update()
        assert not draft.get("1.0", "end-1c")
        buttons["Tinjau"].invoke()
        buttons["Batal"].invoke()
        wait()
        assert len(desk.history) == 6
        worker.stop()
        assert not desk.history and not source.get("1.0", "end-1c")
        print("OA6 Tk PASS: six workflows, edit, preview, confirmation, stale, cancel, stop")
    finally:
        worker.close()


if __name__ == "__main__":
    run()
