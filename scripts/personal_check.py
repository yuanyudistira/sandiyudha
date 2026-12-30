"""Independent synthetic expectations and scoped Python operation tripwires."""

import sys
import tracemalloc
from statistics import median
from time import perf_counter_ns

from sandiyudha.personal.extract import Rejected, extract


def deny(event, args):
    if event == "open" or event.startswith(
        ("socket.", "sqlite3.", "subprocess.", "os.exec", "os.spawn", "os.system", "ctypes.")
    ):
        attempts.append(event)
        raise RuntimeError("UNEXPECTED_OPERATION")


def run():
    cases = (
        ("vpn 8 8", "VPN", 8, 8),
        ("USER 12", "USER", 12, None),
        ("priv", "PRIV", None, None),
        ("change 2 1", "CHANGE", 2, 1),
        ("extend 168", "EXTEND", 168, None),
    )
    for text, category, hours, expiry in cases:
        value = extract(text)
        if (value.category, value.hours, value.expiry) != (category, hours, expiry):
            raise AssertionError("GROUNDING")
    for invalid in ("vpn canary@example.invalid", "vpn 0", "vpn 2 2 2"):
        try:
            extract(invalid)
        except Rejected:
            continue
        raise AssertionError("ADMISSION")


if __name__ == "__main__":
    run()
    attempts = []
    sys.addaudithook(deny)
    tracemalloc.start()
    times = []
    for _ in range(20):
        start = perf_counter_ns()
        run()
        times.append((perf_counter_ns() - start) / 1e6)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    if attempts:
        raise AssertionError("UNEXPECTED_OPERATION")
    print(
        "Personal check PASS 20 batches, zero guarded attempts, median ms",
        median(times),
        "p95 ms",
        sorted(times)[18],
        "max ms",
        max(times),
        "peak Python bytes",
        peak,
    )
