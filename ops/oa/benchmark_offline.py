"""Local Windows foreground benchmark. Run from a source checkout with PYTHONPATH=src."""

import json
import statistics
import subprocess
import sys
from time import perf_counter, process_time


def sample(start):
    import tkinter as tk
    from threading import Event

    from sandiyudha.operational.desk import TASKS, Desk, review
    from sandiyudha.operational.workspace import window

    imported = perf_counter()
    desk = Desk()
    root = tk.Tk()
    worker = window(root, None, None, None, desk=desk)
    root.update()
    visible = perf_counter()
    assert root.winfo_viewable()
    latency = []
    for _ in range(20):
        begin = perf_counter()
        review("Akses", TASKS["Akses"], Event())
        root.update()
        latency.append(perf_counter() - begin)
    while desk.startup.state == "INITIALIZING" and perf_counter() - start < 30:
        root.update()
        root.after(10)
    ready = perf_counter()
    assert desk.startup.state == "READY"
    worker.close()
    report(start, imported, visible, ready, latency)


async def terminal_sample(start):
    import asyncio
    from threading import Event

    from sandiyudha.operational.desk import TASKS, review
    from sandiyudha.operational.terminal import Assistant

    imported = perf_counter()
    app = Assistant()
    async with app.run_test(size=(130, 42)) as pilot:
        await pilot.pause()
        visible = perf_counter()
        latency = []
        for _ in range(20):
            begin = perf_counter()
            review("Akses", TASKS["Akses"], Event())
            await asyncio.sleep(0)
            latency.append(perf_counter() - begin)
        while app.desk.startup.state == "INITIALIZING" and perf_counter() - start < 30:
            await asyncio.sleep(0.01)
        ready = perf_counter()
        assert app.desk.startup.state == "READY"
    report(start, imported, visible, ready, latency)


def report(start, imported, visible, ready, latency):
    import ctypes
    from ctypes import wintypes

    counters = (ctypes.c_size_t * 12)()
    handle = ctypes.windll.kernel32.GetCurrentProcess
    handle.restype = wintypes.HANDLE
    get = ctypes.windll.psapi.GetProcessMemoryInfo
    get.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    assert get(handle(), counters, ctypes.sizeof(counters))
    assert ctypes.sizeof(ctypes.c_size_t) == 8
    print(
        json.dumps(
            {
                "interpreter": ENTRY - start,
                "imports": imported - ENTRY,
                "mapped": visible - start,
                "first": visible - start + latency[0],
                "privacy": ready - start,
                "cpu": process_time(),
                "peak_mib": counters[1] / 1048576,
                "local": latency,
            }
        )
    )


ENTRY = perf_counter()
if __name__ == "__main__":
    if len(sys.argv) == 3:
        if sys.argv[2] == "terminal":
            import asyncio

            asyncio.run(terminal_sample(float(sys.argv[1])))
        else:
            sample(float(sys.argv[1]))
    else:
        rows = []
        for _ in range(5):
            rows.append(
                json.loads(
                    subprocess.check_output(  # noqa: S603
                        [
                            sys.executable,
                            "-B",
                            __file__,
                            str(perf_counter()),
                            sys.argv[1] if len(sys.argv) > 1 else "tk",
                        ],
                        timeout=45,
                    )
                )
            )
        for key in rows[0]:
            values = [row[key] for row in rows]
            if key == "local":
                values = [time for batch in values for time in batch]
            values.sort()
            print(
                key,
                *(
                    round(x, 4)
                    for x in (
                        statistics.median(values),
                        values[(len(values) * 95 - 1) // 100],
                        max(values),
                    )
                ),
            )
