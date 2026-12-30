"""Fail closed on malformed control records. This cannot authenticate a transcript."""

import json
import re
import sys
from pathlib import Path


def expect(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_fields(pairs):
    row = dict(pairs)
    expect(len(row) == len(pairs), "duplicate JSON key")
    return row


def number(value):
    return type(value) is int and value > 0


def verify(records):
    rows = iter(records)
    blocked = []
    gaps = []
    runs = set()
    last_tick = 0

    def event(case, *fields):
        nonlocal last_tick
        row = next(rows, None)
        expect(type(row) is dict, "missing event")
        expect(set(row) == {"kind", "case", "pid", "tick", *fields}, "fields")
        expect(row["kind"] == "event" and row["case"] == case, "event sequence")
        expect(number(row["pid"]) and number(row["tick"]) and row["tick"] > last_tick, "clock")
        last_tick = row["tick"]
        return row

    for version in ("3.12.13", "3.13.14"):
        pids = []
        for role in ("F2D0Adversary", "F2D0Owner"):
            profile = event(
                "profile", "role", "version", "sqlite", "fixed_ntfs", "elevated", "sync_status"
            )
            expect(profile["role"] == role and profile["sync_status"] == "unverified", "role")
            expect(profile["version"] == version and profile["sqlite"] == "3.53.1", "runtime")
            expect(profile["fixed_ntfs"] is True and profile["elevated"] is False, "environment")
            pids.append(profile["pid"])
        peer, owner = pids
        expect(peer != owner, "same pid")
        objects = set()
        for name, error in (("allow", 0), ("sharing", 32), ("private", 5), ("inherited", 5)):
            armed = event("armed", "target")
            added = event("add_confirmed", "target", "object_id", "owner_read")
            result = event(
                "peer_result",
                "target",
                "object_id",
                "peer_pid",
                "peer_tick",
                "access",
                "winerror",
                "peer_id",
            )
            for entry in (armed, added, result):
                expect(entry["target"] == name and entry["pid"] == owner, "owner correlation")
            ref = added["object_id"]
            expect(re.fullmatch("[0-9a-f]{24}", ref) and ref not in objects, "object reuse")
            objects.add(ref)
            expect(added["owner_read"] is True and result["object_id"] == ref, "identity")
            expect(number(result["peer_pid"]) and result["peer_pid"] == peer, "peer pid")
            tick = result["peer_tick"]
            expect(number(tick) and added["tick"] < tick < result["tick"], "peer ordering")
            expect(type(result["winerror"]) is int and result["winerror"] == error, "open")
            expect(result["access"] is (error != 5), "access decision")
            expect(result["peer_id"] == (ref if error == 0 else None), "peer id")
        for case in (
            "explicit_lock",
            "explicit_db",
            "explicit_wal",
            "inherited_grant",
            "parent_delete_child",
            "hard_link",
            "unexpected",
            "reparse",
        ):
            # The only permissible missing guard decision is the recorded privilege block.
            row = next(rows, None)
            expect(
                type(row) is dict and row.get("case") == case and row.get("kind") == "event",
                "baseline case",
            )
            expect(
                number(row["tick"])
                and row["tick"] > last_tick
                and number(row["pid"])
                and row["pid"] == owner,
                "baseline correlation",
            )
            last_tick = row["tick"]
            fields = {"kind", "case", "pid", "tick", "status"}
            if case == "reparse" and row["status"] == "blocked_symlink_privilege":
                expect(set(row) == fields, "contradictory block")
                blocked.append([version, case])
                continue
            expect(
                set(row) == fields | {"expected", "baseline_guard"}
                and row["expected"] == "rejected",
                "expected outcome",
            )
            if row["status"] == "gap" and row["baseline_guard"] == "accepted":
                gaps.append([version, case])
            else:
                expect(
                    row["status"] == "baseline_rejection" and row["baseline_guard"] == "rejected",
                    "outcome",
                )
        final = event("complete", "removed", "run")
        expect(final["removed"] is True and final["pid"] == owner, "cleanup")
        run = final["run"]
        expect(re.fullmatch("[0-9a-f]{16}", run) and run not in runs, "run reuse")
        runs.add(run)
    expect(
        next(rows, None) == {"kind": "complete", "scope": "synthetic_controls_only"}, "completion"
    )
    expect(next(rows, None) is None, "extra rows")
    return {
        "scope": "control_sequence_only",
        "blocked": blocked,
        "gaps": gaps,
        "continuous_observation": "inconclusive",
        "restart": "unobserved",
    }


def read(path):
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line, object_pairs_hook=unique_fields) for line in lines]


if __name__ == "__main__":
    try:
        print(json.dumps(verify(read(sys.argv[1]))))
    except (ValueError, KeyError, TypeError, IndexError, OSError):
        sys.exit("STOP: invalid or incomplete control record")
