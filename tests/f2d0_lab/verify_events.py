"""Offline structural checks on sanitized PowerShell JSONL. Does not attest its origin."""

import json
import sys
from pathlib import Path


def expect(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(records):
    rows = iter(records)
    blocked = []
    gaps = []
    for version in ("3.12.13", "3.13.14"):
        peer, owner = next(rows), next(rows)
        for profile, role in ((peer, "F2D0Adversary"), (owner, "F2D0Owner")):
            expect(profile["case"] == "profile" and profile["role"] == role, "profile")
            expect(profile["version"] == version and profile["sqlite"] == "3.53.1", "versions")
            expect(profile["fixed_ntfs"] and not profile["elevated"], "environment")
        expect(peer["pid"] != owner["pid"], "same pid")
        for name, error in (("allow", 0), ("sharing", 32), ("private", 5), ("inherited", 5)):
            armed, added, result = next(rows), next(rows), next(rows)
            for entry, op in zip(
                (armed, added, result), ("armed", "add_confirmed", "peer_result"), strict=True
            ):
                expect(entry["case"] == op and entry["target"] == name, "event sequence")
                expect(entry["pid"] == owner["pid"], "owner pid")
            expect(armed["tick"] < added["tick"] <= result["tick"], "owner order")
            expect(added["owner_read"] and result["object_id"] == added["object_id"], "identity")
            expect(result["peer_pid"] == peer["pid"], "peer pid")
            expect(result["access"] == (error != 5) and result["winerror"] == error, "control")
            expect(result["peer_id"] == (added["object_id"] if error == 0 else None), "peer id")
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
            entry = next(rows)
            expect(entry["case"] == case and entry["pid"] == owner["pid"], "baseline")
            if case == "reparse" and entry["status"] == "blocked_symlink_privilege":
                blocked.append([version, case])
            elif entry["status"] == "gap" and entry["baseline_guard"] == "accepted":
                gaps.append([version, case])
            else:
                expect(
                    entry["status"] == "baseline_rejection"
                    and entry["baseline_guard"] == "rejected",
                    "outcome",
                )
        final = next(rows)
        expect(
            final["case"] == "complete" and final["removed"] and final["pid"] == owner["pid"],
            "owner completion",
        )
    expect(next(rows) == {"kind": "complete", "scope": "synthetic_controls_only"}, "completion")
    expect(next(rows, None) is None, "extra rows")
    return {"scope": "control_sequence_only", "blocked": blocked, "gaps": gaps}


if __name__ == "__main__":
    try:
        lines = Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines()
        print(json.dumps(verify(json.loads(line) for line in lines)))
    except (ValueError, KeyError, TypeError, StopIteration, OSError):
        sys.exit("STOP: invalid or incomplete control record")
