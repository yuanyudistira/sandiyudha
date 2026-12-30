"""Phase 2.2. CLI runs synthetic processes only. No native acceptance verdict."""

import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
from contextlib import ExitStack
from pathlib import Path

STEPS = {
    "owner1": (
        "armed",
        "rollback_journal",
        "first_wal_shm",
        "reader_pinned",
        "restart_checkpoint",
        "wal_reuse",
        "post_truncate",
        "closed",
    ),
    "owner2": ("crash_armed",),
    "owner3": ("before_restart", "recovered", "restart_closed"),
}
CONTROLS = {"allow": 0, "private": 5, "sharing": 32}
FAULTS = {
    "startup": "READY",
    "loss": "LOSS",
    "missing": "COUNT",
    "correlation": "BIND",
    "pid_reuse": "BIND",
    "handle_reuse": "BIND",
    "worker": "EXIT",
    "observer": "EXIT",
    "drain": "DRAIN",
    "extra": "COUNT",
    "access": "ACCESS",
    "tamper": "DIGEST",
    "cleanup": "CLEANUP",
    "marker": "MARKER",
    "profile": "IDENTITY",
    "comparison": "COMPARE",
    "gap": "SEQUENCE",
    "stale": "ORDER",
    "scope": "BOUNDARY",
}


def check(ok, code):
    if not ok:
        raise RuntimeError(code)


def digest(rows):
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def replay(rows, seal, expected):
    """Seal and worker ledger must come from outside the collector."""
    check(digest(rows) == seal, "DIGEST")
    check(len(rows) == len(expected), "COUNT")
    for i, (event, intent) in enumerate(zip(rows, expected, strict=True), 1):
        check(event["sequence"] == i, "SEQUENCE")
        check(event["step"] == intent["step"], "ORDER")
        check(type(event["status"]) is int and event["status"] == intent["status"], "ACCESS")
        check(digest(event) == digest(intent), "BIND")


def supervise(launch, run, accounts, instrument=True):
    """launch is a trusted context factory. Each endpoint owns one process generation."""
    check(len(run) == 32 and all(x in "0123456789abcdef" for x in run), "BOUNDARY")
    check(
        set(accounts) == {"owner", "peer", "observer"}
        and len(set(accounts.values())) == 3
        and all(accounts.values()),
        "IDENTITY",
    )
    ledger = []
    seen = set()
    identities = set()
    with ExitStack() as stack:

        def start(name):
            actor = stack.enter_context(launch(name))
            role = "owner" if name in STEPS else name
            check(
                actor.account == accounts[role]
                and actor.birth
                and actor.pid > 0
                and (actor.pid, actor.birth) not in identities,
                "IDENTITY",
            )
            identities.add((actor.pid, actor.birth))
            return actor

        observer = start("observer") if instrument else None
        if observer:
            check(observer.ask("arm", run) == "ready", "READY")
        peer = start("peer")
        check(peer.ask("arm", run) == "ready", "READY")
        results = []

        def record(actor, step, status):
            if observer:
                observer.alive()
            row = actor.ask("step", step)
            check(type(row["status"]) is int and row["status"] == status, "ACCESS")
            check(row["object"] and row["handle"] and row["epoch"] == len(ledger) + 1, "BIND")
            binding = (actor.pid, actor.birth, row["handle"], row["epoch"])
            check(binding not in seen, "BIND")
            seen.add(binding)
            entry = {
                "run": run,
                "step": step,
                "status": status,
                "account": actor.account,
                "pid": actor.pid,
                "birth": actor.birth,
                "object": row["object"],
                "handle": row["handle"],
                "epoch": row["epoch"],
                "sequence": len(ledger) + 1,
            }
            ledger.append(entry)
            results.append([step, status])
            if observer:
                # Only the simulation uses a synthetic stimulus. Native source must be independent.
                observer.barrier(entry.copy())
            peer.alive()

        for name, steps in STEPS.items():
            owner = start(name)
            check(owner.ask("arm", run) == "ready", "READY")
            for step in steps:
                record(owner, step, 0)
                if step == "armed":
                    for case, code in CONTROLS.items():
                        record(peer, case, code)
                if step in ("rollback_journal", "first_wal_shm", "crash_armed", "recovered"):
                    record(peer, "deny_" + step, 5)
            if name == "owner2":
                owner.end(73)
            else:
                owner.end(0)
            peer.alive()
            if observer:
                observer.alive()
        check(peer.ask("cleanup", run) == "clean", "CLEANUP")
        peer.end(0)
        if observer:
            data = observer.ask("drain", run)
            check(data["drained"] is True and data["run"] == run, "DRAIN")
            check(type(data["lost"]) is int and data["lost"] == 0, "LOSS")
            replay(data["events"], data["seal"], ledger)
            observer.end(0)
        return results


# A separate process for each simulated role. Logical PID aliases make the transcript stable.
ACCOUNTS = {"owner": "test-A", "peer": "test-B", "observer": "test-C"}
RUN = "a" * 32
PLAN = list(STEPS["owner1"][:1]) + list(CONTROLS)
for phase in list(STEPS["owner1"][1:]) + list(STEPS["owner2"]) + list(STEPS["owner3"]):
    PLAN.append(phase)
    if phase in ("rollback_journal", "first_wal_shm", "crash_armed", "recovered"):
        PLAN.append("deny_" + phase)


def simulate_child(name, fault):
    def send(value):
        print(json.dumps(value), flush=True)

    send(os.getpid())
    events = []
    for line in sys.stdin:
        cmd, arg = json.loads(line)
        if cmd == "arm":
            send("failed" if name == "observer" and fault == "startup" else "ready")
        elif cmd == "step":
            n = PLAN.index(arg) + 1
            code = CONTROLS.get(arg, 5 if arg.startswith("deny_") else 0)
            if fault == "access" and arg == "private":
                code = 0
            send({"object": "fixture-" + arg, "handle": 8, "epoch": n, "status": code})
        elif cmd == "sample":
            if fault == "observer" and arg["step"] == "before_restart":
                return 9
            events.append(arg)
            send("saved")
        elif cmd == "cleanup":
            send("failed" if fault == "cleanup" else "clean")
        elif cmd == "drain":
            last = events[-1]
            if fault == "missing":
                events.pop()
            if fault == "extra":
                events.append(dict(last, object="other"))
            for key, field, value in (
                ("correlation", "account", None),
                ("pid_reuse", "birth", "owner1"),
                ("handle_reuse", "epoch", 1),
                ("gap", "sequence", 77),
                ("stale", "step", "armed"),
            ):
                if fault == key:
                    last[field] = value
            seal = digest(events)
            if fault == "tamper":
                last["object"] = "edited"
            send(
                {
                    "run": arg,
                    "drained": fault != "drain",
                    "lost": int(fault == "loss"),
                    "events": events,
                    "seal": seal,
                }
            )
        elif cmd == "end":
            if name == "owner2":
                os._exit(72 if fault == "worker" else 73)
            send("missing" if fault == "marker" else "complete")
            return 0
        else:
            return 7
    return 8


class Sim:
    def __init__(self, name, fault):
        self.birth = name
        self.pid = 10 if name in STEPS else (20 if name == "peer" else 30)
        self.account = ACCOUNTS["owner" if name in STEPS else name]
        if fault == "profile" and name == "peer":
            self.account = "wrong"
        self.fault = fault

    def __enter__(self):
        self.proc = subprocess.Popen(  # noqa: S603
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                str(Path(__file__).resolve()),
                "child",
                self.birth,
                self.fault,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.inbox = queue.Queue()

        def pump():
            for line in self.proc.stdout:
                self.inbox.put(line)
            self.inbox.put(None)

        self.reader = threading.Thread(target=pump, daemon=True)
        self.reader.start()
        try:
            check(self.receive() == self.proc.pid, "IDENTITY")
        except BaseException:
            self.__exit__()
            raise
        return self

    def receive(self):
        line = self.inbox.get(timeout=10)
        check(line is not None, "EXIT")
        return json.loads(line)

    def alive(self):
        check(self.proc.poll() is None, "EXIT")

    def ask(self, cmd, arg):
        self.proc.stdin.write(json.dumps([cmd, arg]) + "\n")
        self.proc.stdin.flush()
        if cmd != "end" or self.birth != "owner2":
            return self.receive()
        return None

    def barrier(self, row):
        check(self.ask("sample", row) == "saved", "MARKER")

    def end(self, code):
        marker = self.ask("end", None)
        check(self.proc.wait(timeout=10) == code, "EXIT")
        self.reader.join(10)
        check(self.inbox.get(timeout=10) is None and self.inbox.empty(), "MARKER")
        check(code == 73 or marker == "complete", "MARKER")

    def __exit__(self, *args):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(timeout=10)
        self.reader.join(10)
        self.proc.stdin.close()
        self.proc.stdout.close()


def suite():
    control = supervise(lambda n: Sim(n, "none"), RUN, ACCOUNTS, False)
    check([s for s, _ in control] == PLAN, "PLAN")
    for fault, expected in {"none": "SIMULATED_ONLY", **FAULTS}.items():
        verdict = "SIMULATED_ONLY"
        try:
            result = supervise(
                lambda n, f=fault: Sim(n, f), "../" if fault == "scope" else RUN, ACCOUNTS
            )
            if fault == "comparison":
                result.pop()
            check(result == control, "COMPARE")
        except RuntimeError as exc:
            verdict = str(exc)
        check(verdict == expected, f"{fault}: {verdict}")
        print(fault, verdict if fault == "none" else "INCONCLUSIVE " + verdict)
    print("simulated steps", len(control), "comparison sha256", digest(control))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "child":
        sys.exit(simulate_child(*sys.argv[2:]))
    check(len(sys.argv) == 1, "USAGE")
    suite()
