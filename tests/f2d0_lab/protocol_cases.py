"""Replay the published lab transcript. Mutants and continuity examples stay in RAM."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase21.continuity import assess
from verify_events import read, unique_fields, verify


def continuity_fixture():
    sequence = (
        "armed:observer create:owner open:peer access:peer close:peer deny:peer access:owner "
        "exit:owner close:kernel restart:replacement open:replacement access:replacement "
        "close:replacement deny:peer drained:observer"
    )
    rows = []
    roles = {"observer": 10, "owner": 11, "peer": 12, "kernel": 4, "replacement": 13}
    for index, item in enumerate(sequence.split()):
        op, actor = item.split(":")
        rows.append(
            {
                "op": op,
                "actor": actor,
                "account": "owner" if actor == "replacement" else actor,
                "pid": roles[actor],
                "seq": index,
                "lost": 0,
                "epoch": "synthetic",
                "tick": index + 1,
                "object": None if op in {"armed", "drained", "exit", "restart"} else "a" * 24,
                "result": 5 if op == "deny" else 0,
            }
        )
    return rows


def rejects(rows):
    try:
        verify(rows)
    except (ValueError, KeyError, TypeError):
        return
    raise RuntimeError("unexpected acceptance")


def main():
    path = (
        Path(__file__).resolve().parents[2] / "docs/specifications/F2_D0/phase2/two-account.jsonl"
    )
    rows = read(path)
    result = verify(rows)
    for i in range(len(rows)):
        rejects(rows[:i] + rows[i + 1 :])
        rejects(rows[:i] + rows[i : i + 1] + rows[i:])
    changes = [
        (0, {"role": "F2D0Owner"}),
        (1, {"pid": rows[0]["pid"]}),
        (2, {"tick": rows[1]["tick"]}),
        (4, {"peer_id": "different"}),
        (4, {"peer_tick": rows[3]["tick"]}),
        (4, {"peer_tick": rows[4]["tick"] + 1}),
        (7, {"winerror": 5}),
        (10, {"winerror": False}),
        (10, {"access": True}),
        (13, {"peer_pid": rows[1]["pid"]}),
        (14, {"expected": "accepted"}),
        (21, {"baseline_guard": "accepted"}),
        (22, {"removed": False}),
        (45, {"run": rows[22]["run"]}),
        (2, {"lost": 1}),
    ]
    for i, change in changes:
        altered = rows.copy()
        altered[i] = rows[i] | change
        rejects(altered)
    reused = rows.copy()
    for i in (6, 7):
        reused[i] = rows[i] | {"object_id": rows[3]["object_id"]}
    rejects(reused)
    try:
        json.loads('{"pid":1,"pid":2}', object_pairs_hook=unique_fields)
    except ValueError:
        pass
    else:
        raise RuntimeError("duplicate field")
    trace = continuity_fixture()
    if assess(trace)["coverage"] != "synthetic_contract_only":
        raise RuntimeError("positive fixture")
    faults = [
        (4, {"lost": 1}),
        (8, {"epoch": "changed"}),
        (9, {"pid": 11}),
        (10, {"object": "b" * 24}),
        (11, {"account": "peer"}),
        (13, {"result": 32}),
        (12, {"seq": 11}),
        (7, {"tick": 1}),
    ]
    for index, change in faults:
        copy = trace.copy()
        copy[index] = copy[index] | change
        if assess(copy)["coverage"] != "inconclusive":
            raise RuntimeError("missed discontinuity")
    for index in range(len(trace)):
        if assess(trace[:index] + trace[index + 1 :])["coverage"] != "inconclusive":
            raise RuntimeError("missed loss")
    print(
        json.dumps(
            {
                "replay": result,
                "deleted": len(rows),
                "duplicated": len(rows),
                "contradictions": len(changes) + 2,
                "synthetic_continuity_positive": 1,
                "synthetic_inconclusive": len(faults) + len(trace),
            }
        )
    )


if __name__ == "__main__":
    main()
