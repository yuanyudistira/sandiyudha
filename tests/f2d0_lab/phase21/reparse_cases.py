"""Preparation only. A separately reviewed owner supervisor supplies a pinned empty root."""

import ctypes as c
import os
import re
import subprocess
from ctypes import wintypes as w
from pathlib import Path

from baseline import path_result
from native import DIRECTORY, bind, handle, identity, kernel, known_local, require, token


def exercise(root, owner_sid, guard):
    """Run as the standard owner only after isolation and observer gates close."""
    with token() as t:
        require(identity(t) == owner_sid, "OWNER")
    local = known_local()
    require(local == Path("C:/Users/F2D0Owner/AppData/Local"), "PROFILE")
    require(root.parent == local and re.fullmatch("F2D0-Probe-[a-f0-9]{32}", root.name), "BOUNDARY")
    require(not root.lstat().st_file_attributes & 0x400 and not any(root.iterdir()), "UNSAFE_ROOT")
    create_link = bind(kernel, "CreateSymbolicLinkW", c.c_ubyte, w.LPCWSTR, w.LPCWSTR, w.DWORD)
    with handle(root, share=3, flags=DIRECTORY):
        target = root / "target"
        target.mkdir()
        (target / "existing").mkdir()
        for kind, tag in (("junction", 0xA0000003), ("symlink", 0xA000000C)):
            for position in ("leaf", "ancestor"):
                link = root / "link"
                require(not os.path.lexists(link), "COLLISION")
                if kind == "junction":
                    # All arguments are fixed. Only the disposable working directory varies.
                    subprocess.run(
                        [
                            r"C:\Windows\System32\cmd.exe",
                            "/d",
                            "/c",
                            "mklink",
                            "/J",
                            "link",
                            "target",
                        ],
                        check=True,
                        cwd=root,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                elif not create_link(str(link), str(target), 3):
                    code = c.get_last_error()
                    if code == 1314:
                        yield kind, position, "blocked_privilege"
                        continue
                    raise c.WinError(code)
                require(link.lstat().st_reparse_tag == tag, "TAG")
                require(link.resolve(strict=True) == target, "REDIRECTION")
                path = link if position == "leaf" else link / "existing"
                outcome = path_result(guard, path)
                require(link.lstat().st_reparse_tag == tag, "CHANGED")
                os.rmdir(link)
                require((target / "existing").is_dir(), "TARGET_CHANGED")
                yield kind, position, outcome
        (target / "existing").rmdir()
        target.rmdir()
