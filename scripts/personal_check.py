"""Independent synthetic expectations and scoped Python operation tripwires."""

import sys
import tracemalloc
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from personal_holdout import CASES

from sandiyudha.agents.review import catalog
from sandiyudha.personal.command import Console, Denied
from sandiyudha.personal.daily import Daily
from sandiyudha.personal.desktop import Workspace
from sandiyudha.personal.extract import Rejected, extract
from sandiyudha.personal.feeds import run_feed, verify_rows
from sandiyudha.personal.manual import review
from sandiyudha.personal.supervisor import briefing, validate

POLICY = str(Path(catalog.__file__).with_name("policy.json"))


def deny(event, args):
    if event == "open" and args[0] == POLICY and args[1] == "r" and not args[2] & 3:
        return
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
    for text, category, hours, expiry, disposition, risks, gap in CASES:
        result = review(text)
        if (
            result.facts.category,
            result.facts.hours,
            result.facts.expiry,
            result.disposition,
            result.risks,
        ) != (category, hours, expiry, disposition, risks) or gap not in result.missing:
            raise AssertionError("HOLDOUT")
        expected_positions = [("category", 1)]
        if hours is not None:
            expected_positions.append(("hours", 3))
        if expiry is not None:
            expected_positions.append(("expiry", 6 if hours is not None else 3))
        if result.evidence[: len(expected_positions)] != tuple(expected_positions):
            raise AssertionError("SOURCE_OFFSET")
        if result != review(text):
            raise AssertionError("CONSISTENCY")
    expected = {
        "email": ("pending", "meeting", "notice"),
        "approval": ("vpn", "priv"),
        "calendar": ("follow_up", "review"),
        "message": ("change", "retirement"),
        "security": ("high", "low"),
    }
    for key, labels in expected.items():
        rows = run_feed(key)
        if tuple(row.label for row in rows) != labels or rows != run_feed(key):
            raise AssertionError("FEED")
    now = datetime(2030, 1, 1, tzinfo=UTC)
    plan = Daily(now)
    report = plan.tick(now)
    if (
        len(report.rows) != 11
        or report.follow_up != ("E1", "M1", "S1")
        or plan.tick(now) is not None
    ):
        raise AssertionError("SCHEDULE")
    console = Console()
    operator = console.open("operator")
    observer = console.open("observer")
    mission = console.submit(operator, "security")
    try:
        console.status(observer, mission)
    except Denied:
        pass
    else:
        raise AssertionError("ISOLATION")
    if console.run(operator, mission).state != "COMPLETED":
        raise AssertionError("MISSION")
    console.kill()
    view = Workspace()
    if "RECOMMEND DENIAL" not in view.assess("request priv for 5 hours"):
        raise AssertionError("WORKSPACE")
    view.submit("calendar")
    if "M1" not in view.run():
        raise AssertionError("WORKSPACE")
    view.close()
    final = briefing()
    if len(final.messages) != 5 or len(final.rows) != 11 or final.follow_up != ("E1", "M1", "S1"):
        raise AssertionError("DELEGATION")
    if final.parent.models or final.parent.tools:
        raise AssertionError("PARENT_OPERATIONS")
    if (
        sum(m.evidence.tools for m in final.messages) != 6
        or sum(m.evidence.models for m in final.messages) != 2
    ):
        raise AssertionError("CHILD_OPERATIONS")
    for msg in final.messages:
        verify_rows(msg.source, msg.rows)
    validate(final.correlation, final.messages, parent_run=final.parent.run)
    if any(m.correlation != final.correlation for m in final.messages):
        raise AssertionError("TRACE")
    if [r.advisory for r in final.rows if r.source == "approval"] != [
        "REQUEST_CLARIFICATION",
        "RECOMMEND_DENIAL",
    ]:
        raise AssertionError("ADVICE")
    if [r.record for r in final.rows] != [
        "E1",
        "E2",
        "E3",
        "A1",
        "A2",
        "M1",
        "M2",
        "S1",
        "S2",
        "N1",
        "N2",
    ]:
        raise AssertionError("SOURCE_ORDER")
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
        "Personal check PASS 5/5 agents 11/11 records 8/8 holdout 20 batches, "
        "zero guarded attempts, median ms",
        median(times),
        "p95 ms",
        sorted(times)[18],
        "max ms",
        max(times),
        "peak Python bytes",
        peak,
    )
