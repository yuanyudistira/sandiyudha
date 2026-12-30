"""Inspect the registered default of the SQLite library loaded by this interpreter."""

import ctypes as c
import json
import sqlite3
import sys
from pathlib import Path


class Header(c.Structure):
    _fields_ = [
        ("version", c.c_int),
        ("size", c.c_int),
        ("max_path", c.c_int),
        ("next", c.c_void_p),
        ("name", c.c_char_p),
    ]


def main():
    kernel = c.WinDLL("kernel32", use_last_error=True)
    loaded = kernel.GetModuleHandleW
    loaded.argtypes = [c.c_wchar_p]
    loaded.restype = c.c_void_p
    filename = Path(sys.base_prefix) / "DLLs" / "sqlite3.dll"
    module = loaded(str(filename))
    if not module or module != loaded("sqlite3.dll"):
        raise RuntimeError("AMBIGUOUS_LIBRARY")
    library = c.CDLL(str(filename))
    if library._handle != module:
        raise RuntimeError("MODULE_CHANGED")
    source = library.sqlite3_sourceid
    source.argtypes = []
    source.restype = c.c_char_p
    find = library.sqlite3_vfs_find
    find.argtypes = [c.c_char_p]
    find.restype = c.POINTER(Header)
    conn = sqlite3.connect(":memory:")
    try:
        expected = conn.execute("SELECT sqlite_source_id()").fetchone()[0]
        if source().decode("ascii") != expected:
            raise RuntimeError("SOURCE_MISMATCH")
        ptr = find(None)
        if not ptr or not ptr.contents.name:
            raise RuntimeError("NO_VFS")
        name = ptr.contents.name.decode("ascii")
        if name not in {"win32", "win32-longpath"}:
            raise RuntimeError("UNKNOWN_VFS")
        print(
            json.dumps(
                {
                    "python": sys.version.split()[0],
                    "sqlite": sqlite3.sqlite_version,
                    "source_id": expected,
                    "default_vfs": name,
                    "abi": ptr.contents.version,
                    "scope": "loaded_dll_and_memory_only",
                }
            )
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
