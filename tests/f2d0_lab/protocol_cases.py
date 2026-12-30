"""Synthetic verifier tests only. These rows must never enter native evidence."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from verify_events import verify


def example():
    for version in ("3.12.13", "3.13.14"):
        for pid, role in enumerate(("F2D0Adversary", "F2D0Owner"), 1):
            yield {
                "case": "profile",
                "pid": pid,
                "version": version,
                "role": role,
                "fixed_ntfs": True,
                "elevated": False,
                "sqlite": "3.53.1",
            }
        for target, error in (("allow", 0), ("sharing", 32), ("private", 5), ("inherited", 5)):
            data = {"pid": 2, "target": target}
            yield {**data, "case": "armed", "tick": 1}
            yield {
                **data,
                "case": "add_confirmed",
                "tick": 2,
                "object_id": target,
                "owner_read": True,
            }
            yield {
                **data,
                "case": "peer_result",
                "tick": 3,
                "object_id": target,
                "peer_pid": 1,
                "access": error != 5,
                "winerror": error,
                "peer_id": target if not error else None,
            }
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
            yield {
                "case": case,
                "pid": 2,
                "status": "baseline_rejection",
                "baseline_guard": "rejected",
            }
        yield {"case": "complete", "pid": 2, "removed": True}
    yield {"kind": "complete", "scope": "synthetic_controls_only"}


def main():
    verify(example())
    rows = list(example())
    invalid = [rows[:-1], rows[:3] + rows[4:], [*rows, rows[-1]]]
    for index, change in (
        (4, {"peer_id": "different"}),
        (7, {"winerror": 5}),
        (10, {"winerror": 0}),
        (13, {"peer_pid": 2}),
    ):
        altered = list(rows)
        altered[index] = {**rows[index], **change}
        invalid.append(altered)
    for case in invalid:
        try:
            verify(case)
        except (ValueError, StopIteration, KeyError):
            continue
        raise RuntimeError("accepted invalid transcript")
    print(f"simulated: 1 complete sequence accepted, {len(invalid)} defects rejected")


if __name__ == "__main__":
    main()
