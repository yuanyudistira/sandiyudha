"""Manual Phase 2 controls. The local launcher relays a bounded request/reply protocol."""

import ctypes as c
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from baseline import guards, path_result
from native import (
    ATTR,
    DIRECTORY,
    READ,
    Attributes,
    allowed,
    bind,
    checked,
    descriptor,
    file_identity,
    handle,
    identity,
    inspect,
    kernel,
    known_local,
    mkdir,
    require,
    token,
    w,
)
from watch import observe_add

get_drive = bind(kernel, "GetDriveTypeW", w.UINT, w.LPCWSTR)
get_volume = bind(
    kernel,
    "GetVolumeInformationW",
    w.BOOL,
    w.LPCWSTR,
    c.c_void_p,
    w.DWORD,
    c.c_void_p,
    c.c_void_p,
    c.c_void_p,
    w.LPWSTR,
    w.DWORD,
)


def event(case, **fields):
    print(
        json.dumps(
            dict(kind="event", case=case, pid=os.getpid(), tick=time.perf_counter_ns(), **fields)
        ),
        flush=True,
    )


def exchange(request):
    print(json.dumps(request), flush=True)
    reply = json.loads(input())
    require(reply["kind"] == "reply", "PEER_FAILURE")
    return reply


def check_profile(role, t, sid):
    require(identity(t) == sid, "TOKEN")
    local = known_local()
    expected = Path("C:/Users") / role / "AppData/Local"
    require(local == expected and Path(os.environ["LOCALAPPDATA"]) == local, "PROFILE")
    fs = c.create_unicode_buffer(64)
    checked(get_volume(local.anchor, None, 0, None, None, None, fs, len(fs)))
    require(get_drive(local.anchor) == 3 and fs.value == "NTFS", "VOLUME")
    for part in [*reversed(local.parents), local]:
        require(not part.lstat().st_file_attributes & 0x400, "PROFILE_REPARSE")
    event(
        "profile",
        role=role,
        fixed_ntfs=True,
        elevated=False,
        version=sys.version.split()[0],
        sqlite=sqlite3.sqlite_version,
        sync_status="unverified",
    )
    return local


def request_access(root, t):
    cases = {"allow", "sharing", "private", "inherited"}
    while True:
        request = json.loads(input())
        if request["kind"] == "finish":
            return
        name = request["case"]
        require(name in cases and request["kind"] == "open", "BAD_REQUEST")
        with descriptor(request["sd"]) as sd:
            access = allowed(sd, t, READ)
        ref = None
        with ExitStack() as live:
            try:
                h = live.enter_context(handle(root / name, access=READ))
            except OSError as exc:
                code = exc.winerror
            else:
                ref = file_identity(h)
                code = 0
        reply = {
            "kind": "reply",
            "role": "adversary",
            "pid": os.getpid(),
            "case": name,
            "access": access,
            "winerror": code,
            "observed_id": ref,
            "tick": time.perf_counter_ns(),
        }
        print(json.dumps(reply), flush=True)


def paired_controls(root, t, private, peer):
    for name, expected in (("allow", 0), ("sharing", 32), ("private", 5), ("inherited", 5)):
        grant = expected != 5
        acl = private + (f"(A;;FR;;;{peer})" if grant else "")
        with ExitStack() as live:
            if name == "inherited":
                with observe_add(root, name):
                    event("armed", target=name)
                    fd = os.open(root / name, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
                    live.callback(os.close, fd)
                h = live.enter_context(handle(root / name))
            else:
                sd = live.enter_context(descriptor(acl))
                with observe_add(root, name):
                    event("armed", target=name)
                    h = live.enter_context(
                        handle(root / name, READ, 0 if expected == 32 else 7, sd)
                    )
            ref, text, owner_read = inspect(h, t)
            require(owner_read, "OWNER_DENIED")
            event("add_confirmed", target=name, object_id=ref, owner_read=True)
            response = exchange({"kind": "open", "case": name, "sd": text})
            require(response["case"] == name, "WRONG_CASE")
            event(
                "peer_result",
                target=name,
                object_id=ref,
                peer_pid=response["pid"],
                peer_tick=response["tick"],
                access=response["access"],
                winerror=response["winerror"],
                peer_id=response["observed_id"],
            )
            require(response["access"] == grant and response["winerror"] == expected, "CONTROL")
            if expected == 0:
                require(ref == response["observed_id"], "OBJECT_CHANGED")
            require(file_identity(h) == ref, "OWNER_CHANGED")
        (root / name).unlink()


def directory(path, acl):
    with descriptor(acl) as sd:
        attrs = Attributes(c.sizeof(Attributes), sd, False)
        checked(mkdir(str(path), c.byref(attrs)))


def baseline_cases(root, guard, private, peer):
    # These ACL defects apply only to empty synthetic objects inside the private lab.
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
        folder = root / case
        grant = f"(A;;FR;;;{peer})"
        acl = private
        if case == "parent_delete_child":
            acl += f"(A;;0x40;;;{peer})"
        if case == "inherited_grant":
            acl += f"(A;OICI;FR;;;{peer})"
        directory(folder, acl)
        names = {"explicit_lock": "owner.lock", "explicit_wal": "runtime.sqlite3-wal"}
        target = folder / names.get(case, "runtime.sqlite3")
        if case == "unexpected":
            target = folder / "unexpected.bin"
        if case == "reparse":
            try:
                target.symlink_to("absent-synthetic-target")
            except OSError as error:
                if error.winerror != 1314:
                    raise
                event(case, status="blocked_symlink_privilege")
                folder.rmdir()
                continue
        elif case == "inherited_grant":
            with target.open("xb"):
                pass
        else:
            text = private + grant if case.startswith("explicit_") else private
            with descriptor(text) as sd, handle(target, sd=sd):
                pass
        if case == "hard_link":
            os.link(target, folder / "second")
        outcome = path_result(guard, folder)
        event(
            case,
            baseline_guard=outcome,
            expected="rejected",
            status="gap" if outcome == "accepted" else "baseline_rejection",
        )
        if case == "hard_link":
            (folder / "second").unlink()
        target.unlink()
        folder.rmdir()


def run(config, source):
    role, nonce = config["role"], config["nonce"]
    require(re.fullmatch("[0-9a-f]{32}", nonce), "NONCE")
    require(role in ("F2D0Owner", "F2D0Adversary"), "ROLE")
    require(
        sys.version.split()[0] == config["version"] and sqlite3.sqlite_version == "3.53.1",
        "RUNTIME",
    )
    leaf = "F2D0-Probe-" + nonce
    with token() as t:
        local = check_profile(role, t, config[role])
        if role == "F2D0Adversary":
            request_access(Path("C:/Users/F2D0Owner/AppData/Local") / leaf, t)
            return
        guard = guards(source)
        owner, peer = config[role], config["F2D0Adversary"]
        require(owner != peer, "SAME_ACCOUNT")
        private = f"O:{owner}D:P(A;OICI;FA;;;{owner})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
        root = local / leaf
        with handle(local, share=3, flags=DIRECTORY):
            directory(root, private + f"(A;;0x20;;;{peer})")
            with handle(root, access=ATTR, share=3, flags=DIRECTORY):
                paired_controls(root, t, private, peer)
                baseline_cases(root, guard, private, peer)
            root.rmdir()
        event("complete", removed=True, run=hashlib.sha256(nonce.encode()).hexdigest()[:16])
