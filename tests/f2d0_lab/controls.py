"""Offline ABI, token, observer-loss and SQLite configuration checks, without file IO."""

import ctypes as c
import json
import sqlite3
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from native import (
    READ,
    D,
    P,
    adv,
    allowed,
    bind,
    checked,
    close,
    descriptor,
    free,
    identity,
    require,
    security,
    token,
    w,
)
from watch import create_event, decode


def token_cases():
    get_owner = bind(adv, "GetSecurityDescriptorOwner", w.BOOL, P, P, P)
    equal = bind(adv, "EqualSid", w.BOOL, P, P)
    from_string = bind(adv, "ConvertStringSidToSidW", w.BOOL, w.LPCWSTR, P)
    results = {}
    with token() as t:
        sid = identity(t)
        expected = P()
        checked(from_string(sid, c.byref(expected)))
        try:
            with descriptor("O:SYG:SYD:P(A;;FR;;;WD)") as sd:
                owner = P()
                defaulted = w.BOOL()
                checked(get_owner(sd, c.byref(owner), c.byref(defaulted)))
                require(not equal(owner, expected) and allowed(sd, t, READ), "OWNER_CONTROL")
                results["wrong_owner_despite_read"] = True
        finally:
            require(not free(expected), "FREE")
        for group in ("WD", "AU", "BU"):
            with descriptor(f"O:SYG:SYD:P(A;;FR;;;{group})") as sd:
                results[f"read_via_{group}"] = allowed(sd, t, READ)
        with descriptor(f"O:SYG:SYD:P(D;;FR;;;{sid})(A;;FR;;;WD)") as sd:
            require(not allowed(sd, t, READ), "DENY_PRECEDENCE")
            results["broad_grant_masked_by_deny"] = True
        # Exercise the descriptor lifetime on a private, anonymous kernel object.
        h = checked(create_event(None, True, False, None))
        try:
            ptr = P()
            require(security(h, 6, 7, None, None, None, None, c.byref(ptr)) == 0, "GET_SECURITY")
            require(not free(ptr), "FREE")
            results["kernel_descriptor_released"] = True
        finally:
            checked(close(h))
    return results


def observer_cases():
    record = struct.pack("<III", 0, 1, 2) + b"a\x00"
    require(decode(record) == [(1, "a")], "POSITIVE")
    rejected = 0
    for buf in (b"", record[:8], record[:-1], struct.pack("<I", 4) + record[4:]):
        try:
            decode(buf)
        except RuntimeError:
            rejected += 1
    require(rejected == 4, "LOSS_ACCEPTED")
    return rejected


def api_cases():
    from accounts import get_drive, get_volume

    tiny = c.create_unicode_buffer(1)
    c.set_last_error(0)
    require(not get_volume("C:\\", None, 0, None, None, None, tiny, 1), "VOLUME_TRUNCATION")
    failure = c.get_last_error()
    require(failure != 0, "NO_VOLUME_ERROR")
    fs = c.create_unicode_buffer(64)
    checked(get_volume("C:\\", None, 0, None, None, None, fs, len(fs)))
    require(get_drive("C:\\") == 3 and fs.value == "NTFS", "VOLUME")
    try:
        bind(adv, "F2D0_Unsupported_Synthetic_API", D)
    except AttributeError:
        return {"missing_export_rejected": True, "short_fs_buffer_error": failure}
    raise RuntimeError("UNKNOWN_EXPORT")


def memory_sql():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    try:
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA trusted_schema=OFF")
        mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        require(mode == "memory", "UNEXPECTED_WAL")
        return {
            "requested_wal": mode,
            "source_id": conn.execute("SELECT sqlite_source_id()").fetchone()[0],
        }
    finally:
        conn.close()


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "python": sys.version.split()[0],
                "token": token_cases(),
                "sql": memory_sql(),
                "observer_invalid_buffers_rejected": observer_cases(),
                "api": api_cases(),
                "scope": "current_non_elevated_token_no_lab_files",
            },
            sort_keys=True,
        )
    )
