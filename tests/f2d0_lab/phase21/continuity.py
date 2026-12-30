"""Contract tests for a future scoped collector. No live collector is installed."""

import re


def inconclusive(reason):
    return {"coverage": "inconclusive", "reason": reason}


def assess(rows):
    # One supervisor, one observer epoch and two distinct worker lifetimes.
    steps = (
        ("armed", "observer"),
        ("create", "owner"),
        ("open", "peer"),
        ("access", "peer"),
        ("close", "peer"),
        ("deny", "peer"),
        ("access", "owner"),
        ("exit", "owner"),
        ("close", "kernel"),
        ("restart", "replacement"),
        ("open", "replacement"),
        ("access", "replacement"),
        ("close", "replacement"),
        ("deny", "peer"),
        ("drained", "observer"),
    )
    if len(rows) != len(steps):
        return inconclusive("missing_or_extra")
    identities = {}
    last = 0
    for seq, ((op, actor), row) in enumerate(zip(steps, rows, strict=True)):
        if not isinstance(row, dict) or set(row) != {
            "op",
            "actor",
            "account",
            "pid",
            "epoch",
            "seq",
            "lost",
            "object",
            "tick",
            "result",
        }:
            return inconclusive("schema")
        if any(type(row[k]) is not int for k in ("seq", "lost", "tick", "pid", "result")):
            return inconclusive("type")
        if row["op"] != op or row["actor"] != actor or row["seq"] != seq:
            return inconclusive("order")
        if row["tick"] <= last or row["lost"] != 0:
            return inconclusive("loss_or_clock")
        last = row["tick"]
        if (
            not isinstance(row["epoch"], str)
            or not row["epoch"]
            or row["epoch"] != rows[0]["epoch"]
        ):
            return inconclusive("observer_changed")
        if row["account"] != ("owner" if actor == "replacement" else actor):
            return inconclusive("account")
        if row["pid"] <= 0 or identities.setdefault(actor, row["pid"]) != row["pid"]:
            return inconclusive("pid")
        if len(set(identities.values())) != len(identities):
            return inconclusive("pid_reuse")
        if op in {"armed", "drained", "exit", "restart"}:
            if row["object"] is not None:
                return inconclusive("unexpected_object")
        elif (
            not isinstance(row["object"], str)
            or not re.fullmatch("[0-9a-f]{24}", row["object"])
            or row["object"] != rows[1]["object"]
        ):
            return inconclusive("object")
        if row["result"] != (5 if op == "deny" else 0):
            return inconclusive("result")
    return {"coverage": "synthetic_contract_only"}
