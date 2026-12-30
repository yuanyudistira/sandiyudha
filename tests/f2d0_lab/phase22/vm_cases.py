"""Only for the independently authorized guest broker. No standalone launch.

The trusted broker owns VM attestation, authenticated channels, timeouts,
observer readiness, directory descriptor policy and continuous custody.
"""

import ctypes as c
import hashlib
import re
import sqlite3
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path

import lifecycle
from accounts import check_profile, directory
from adapters import notification
from baseline import guards
from native import (
    DIRECTORY,
    READ,
    D,
    allowed,
    checked,
    descriptor,
    file_identity,
    handle,
    identity,
    info,
    inspect,
    require,
    token,
)
from phase21.profile import token_summary
from phase21.reparse_cases import exercise
from supervisor import STEPS

OWNER = "F2D0Owner"
PEER = "F2D0Adversary"
LOCAL = Path("C:/Users/F2D0Owner/AppData/Local")
DB = "fixture.db"
WAL = {DB, DB + "-wal", DB + "-shm"}
FILES = WAL | {DB + "-journal", "owner.lock", "allow", "sharing", "private"}
RIGHTS = (0x10000, 0x40000, 0x80000, 0x100, 0x10)
GATES = {
    "isolated_vm",
    "approval",
    "no_sync_both",
    "snapshot",
    "collector_prearmed",
    "audit_scope",
    "runtime_hashes",
    "no_redirect",
    "trusted_launch",
    "positive_controls",
}


@contextmanager
def admission(grant, role):
    require(set(grant["verified"]) == GATES and role in (OWNER, PEER), "VM_GATE")
    require(
        sys.version.split()[0] == grant["version"] in ("3.12.13", "3.13.14")
        and c.sizeof(c.c_void_p) == 8
        and sqlite3.sqlite_version == "3.53.1",
        "RUNTIME",
    )
    require(re.fullmatch("[a-f0-9]{32}", grant["nonce"]), "NONCE")
    require(
        grant[OWNER] != grant[PEER]
        and all(re.fullmatch(r"S-1-5-21-(\d+-){3}\d+", grant[r]) for r in (OWNER, PEER)),
        "SID",
    )
    with token() as t:
        token_summary(t)
        require(identity(t) == grant[role], "IDENTITY")
        check_profile(role, t, grant[role])
        yield t, LOCAL / ("F2D0-Probe-" + grant["nonce"])


def directory_id(h):
    buf = c.create_string_buffer(24)
    tag = (D * 2)()
    checked(info(h, 18, buf, len(buf)))
    checked(info(h, 9, tag, c.sizeof(tag)))
    require(not tag[0] & 0x400 and not tag[1] and tag[0] & 16, "TAG")
    return hashlib.sha256(buf.raw).hexdigest()


@contextmanager
def pin(parts):
    with ExitStack() as stack:
        ids = []
        for p in parts:
            h = stack.enter_context(handle(p, 128, 3, flags=DIRECTORY))
            ids.append(directory_id(h))
        yield ids
        for path, expected in zip(parts, ids, strict=True):
            with handle(path, 128, 3, flags=DIRECTORY) as h:
                require(directory_id(h) == expected, "REPLACED")


def access(path, mask, is_dir=False):
    with ExitStack() as live:
        try:
            h = live.enter_context(handle(path, mask, 7, flags=DIRECTORY if is_dir else 0))
        except OSError as exc:
            if exc.winerror not in (5, 32):
                raise
            return exc.winerror, None
        return 0, file_identity(h) if mask == READ and not is_dir else None


def peer_directory(grant, index, sd):
    """Receive descriptor privately from independent pinned handle, never from path lookup."""
    with admission(grant, PEER) as (t, root), descriptor(sd) as acl:
        parts = [*reversed(root.parents), root]
        require(0 <= index < len(parts), "INDEX")
        rights = (*RIGHTS, 64, 2, 4)
        observed = {}
        for mask in rights:
            status, _ = access(parts[index], mask, True)
            require(status in (0, 5) and allowed(acl, t, mask) == (status == 0), "UNRESOLVED")
            if mask not in (2, 4) or index >= 2:
                require(status == 5, "REPLACEMENT")
            observed[mask] = status
        return observed


def peer_file(grant, name, sd, expected_id):
    with admission(grant, PEER) as (t, root), descriptor(sd) as acl:
        require(name in FILES, "NAME")
        expected = {"allow": 0, "sharing": 32}.get(name, 5)
        require(allowed(acl, t, READ) == (expected != 5), "EFFECTIVE_READ")
        code, ref = access(root / name, READ)
        require(code == expected and (code or ref == expected_id), "OPEN")
        for mask in (*RIGHTS, 2, 4):
            require(not allowed(acl, t, mask) and access(root / name, mask)[0] == 5, "MUTATION")
        return code


def inspect_file(t, root, name, h, broker):
    obj, text, read = inspect(h, t)
    require(read and name in FILES, "OWNER")
    require(broker.verify_descriptor(name, obj, text) is True, "DESCRIPTOR")
    expected = {"allow": 0, "sharing": 32}.get(name, 5)
    require(broker.peer_file(name, text, obj) == expected, "PEER")
    require(file_identity(h) == obj, "CHANGED")
    return obj


@contextmanager
def custody(grant, broker):
    """Independent owner custodian spans all three SQLite processes."""
    with admission(grant, OWNER) as (t, root), pin(list(reversed(root.parents))) as ancestors:
        owner, peer = grant[OWNER], grant[PEER]
        acl = f"O:{owner}D:P(A;OICI;FA;;;{owner})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
        require(broker.verify_chain(ancestors) and broker.ready(root.name), "PRECREATE")
        directory(root, acl + f"(A;;0x20;;;{peer})")
        with pin([root]) as ids:
            require(broker.verify_chain(ancestors + ids) and broker.audit_ready(ids[0]), "CHAIN")
            for name in ("allow", "private", "sharing", "owner.lock"):
                extra = f"(A;;FR;;;{peer})" if name in ("allow", "sharing") else ""
                with descriptor(acl + extra) as sd, ExitStack() as stack:
                    with notification(root, name):
                        h = stack.enter_context(
                            handle(root / name, READ, 0 if name == "sharing" else 7, sd)
                        )
                    inspect_file(t, root, name, h, broker)
                (root / name).unlink()
            require(not any(root.iterdir()), "RESIDUE")
            yield ids[0]
            require(broker.finished(ids[0]), "MISSING_COMPLETION")
        # Preserve the entire guest for sealed evidence and snapshot rollback.


def run_worker(grant, broker, generation):
    actions = {
        "owner1": lifecycle.exercise,
        "owner2": lifecycle.crash_child,
        "owner3": lifecycle.restart_child,
    }
    with admission(grant, OWNER) as (t, root), pin([*reversed(root.parents), root]) as ids:
        require(broker.verify_chain(ids) and broker.ready(root.name), "CUSTODY")
        if generation == "reparse":
            guard = guards(broker.baseline_source())
            cases = list(exercise(root, grant[OWNER], guard))
            require(len(cases) == 4 and all(v == "rejected" for _, _, v in cases), "REPARSE_CASE")
            return cases
        pending = list(STEPS[generation])

        def observe(step):
            require(pending and pending.pop(0) == step and broker.ready(root.name), "ORDER")
            names = {p.name for p in root.iterdir()}
            expected = {
                "armed": set(),
                "rollback_journal": {DB, DB + "-journal"},
                "closed": {DB},
                "restart_closed": {DB},
            }.get(step, WAL)
            require(names == expected, "SIDECARS")
            refs = {}
            for name in sorted(names):
                with handle(root / name) as h:
                    refs[name] = inspect_file(t, root, name, h, broker)
            require(broker.checkpoint(step, refs), "COLLECTOR")

        require(generation in actions, "GENERATION")
        if generation != "owner1":
            with handle(root / DB) as h:
                require(broker.same_database(inspect_file(t, root, DB, h, broker)), "RESTART_ID")
        actions[generation](root, observe)
        require(not pending and generation != "owner2", "EXIT")
        return "complete"
