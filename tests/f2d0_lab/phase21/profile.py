"""Read-only standard lab worker. Pinned native.py definitions precede this source."""

import ctypes as c
import hashlib
import json
import os
import sys
from ctypes import wintypes as w
from pathlib import Path

# Imports are provided in memory by the launcher, never via a writable checkout.
from native import (
    DIRECTORY,
    D,
    P,
    adv,
    bind,
    checked,
    close,
    handle,
    identity,
    info,
    kernel,
    known_local,
    require,
    token,
    token_info,
)


class Group(c.Structure):
    _fields_ = [("sid", P), ("attributes", D)]


class Groups(c.Structure):
    _fields_ = [("count", D), ("items", Group * 1)]


def query(t, kind):
    size = D()
    require(
        not token_info(t, kind, None, 0, c.byref(size))
        and c.get_last_error() == 122
        and 0 < size.value < 1048576,
        "SIZE",
    )
    data = c.create_string_buffer(size.value)
    checked(token_info(t, kind, data, len(data), c.byref(size)))
    return data


def token_summary(t):
    thread = bind(kernel, "GetCurrentThread", P)
    open_thread = bind(adv, "OpenThreadToken", w.BOOL, P, D, w.BOOL, P)
    other = P()
    if open_thread(thread(), 8, True, c.byref(other)):
        checked(close(other))
        raise RuntimeError("IMPERSONATION")
    require(c.get_last_error() == 1008, "THREAD_TOKEN_UNKNOWN")
    label = query(t, 25)
    count = bind(adv, "GetSidSubAuthorityCount", c.POINTER(c.c_ubyte), P)
    sub = bind(adv, "GetSidSubAuthority", c.POINTER(D), P, D)
    sid = Group.from_buffer(label).sid
    level = sub(sid, count(sid)[0] - 1)[0]
    restricted = bind(adv, "IsTokenRestricted", w.BOOL, P)(t)
    has_restrictions = int.from_bytes(query(t, 21).raw, "little")
    elevation_type = D.from_buffer(query(t, 18)).value
    raw = query(t, 2)
    n = D.from_buffer(raw).value
    require(Groups.items.offset + n * c.sizeof(Group) <= len(raw), "GROUPS")
    well_known = bind(adv, "IsWellKnownSid", w.BOOL, P, D)
    groups = (Group * n).from_buffer(raw, Groups.items.offset)
    summary = {}
    for name, kind in (
        ("users", 27),
        ("administrators", 26),
        ("backup_operators", 33),
        ("authenticated", 17),
        ("power_users", 29),
        ("account_operators", 30),
    ):
        summary[name] = [g.attributes for g in groups if well_known(g.sid, kind)]
    require(
        level == 8192 and not restricted and not has_restrictions and elevation_type == 1,
        "TOKEN_CLASS",
    )
    require(
        not any(
            summary[k]
            for k in ("administrators", "backup_operators", "power_users", "account_operators")
        ),
        "PRIVILEGED_GROUP",
    )
    require(all(any(a & 4 for a in summary[k]) for k in ("users", "authenticated")), "GROUP")
    return {
        "groups": summary,
        "group_count": n,
        "integrity": level,
        "restricted": bool(restricted),
        "has_restrictions": bool(has_restrictions),
        "elevation_type": elevation_type,
        "thread_token": False,
    }


def ancestor(path):
    result = {}
    try:
        with handle(path, 128, 7, flags=DIRECTORY) as h:
            key = c.create_string_buffer(24)
            tag = (D * 2)()
            checked(info(h, 18, key, len(key)))
            checked(info(h, 9, tag, c.sizeof(tag)))
            require(not tag[0] & 0x400 and tag[1] == 0, "REPARSE")
            result["id"] = hashlib.sha256(key.raw).hexdigest()[:24]
    except OSError as error:
        result["identity_error"] = error.winerror
    # Only request handles. No delete disposition, write or metadata mutation.
    for label, mask in (
        ("delete", 65536),
        ("delete_child", 64),
        ("add_file", 2),
        ("add_dir", 4),
        ("write_attrs", 256),
        ("write_dac", 262144),
        ("write_owner", 524288),
    ):
        try:
            with handle(path, mask, 7, flags=DIRECTORY):
                result[label] = 0
        except OSError as error:
            result[label] = error.winerror
    return result


def profile():
    role, expected = sys.argv[1:3]
    require(role in ("F2D0Owner", "F2D0Adversary"), "ROLE")
    local = known_local()
    require(
        local == Path("C:/Users") / role / "AppData/Local"
        and local == Path(os.environ["LOCALAPPDATA"]),
        "PROFILE",
    )
    with token() as t:
        require(identity(t) == expected, "IDENTITY")
        summary = token_summary(t)
    target = Path("C:/Users/F2D0Owner/AppData/Local")
    chain = []
    for path in [*reversed(target.parents), target]:
        record = ancestor(path)
        chain.append(record)
        if "identity_error" in record:
            break
    print(
        json.dumps(
            {
                "role": role,
                "token": summary,
                "known_local": True,
                "owner_chain": chain,
                "sync": "operator_confirmation_required",
            }
        )
    )


if __name__ == "__main__":
    try:
        profile()
    except Exception as exc:
        print(json.dumps({"stop": type(exc).__name__, "code": getattr(exc, "winerror", None)}))
        sys.exit(1)
