"""Disposable POSIX guest only. Launch independently as two distinct ordinary UIDs."""

import os
import re
import stat
import sys
from pathlib import Path


def check(value):
    if not value:
        raise RuntimeError("INCONCLUSIVE")


def run(role, nonce, a, b):
    check(
        sys.platform.startswith("linux")
        and os.environ.get("F2D0_DISPOSABLE") == nonce
        and re.fullmatch("[0-9a-f]{32}", nonce)
    )
    owner, peer = int(a), int(b)
    check(
        min(owner, peer) > 0
        and owner != peer
        and os.getuid() == os.geteuid() == {"owner": owner, "peer": peer}[role]
    )
    base = Path("/f2d0-lab")
    st = base.lstat()
    check(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o755)
    root = base / nonce
    st = root.lstat()
    check(stat.S_ISDIR(st.st_mode) and st.st_uid == owner and stat.S_IMODE(st.st_mode) == 0o711)
    allow = root / "allow"
    deny = root / "deny"
    if role == "owner":
        check(not any(root.iterdir()))
        for path, mode in ((deny, 0o600), (allow, 0o644)):
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, mode)
            with os.fdopen(fd, "wb") as f:
                f.write(nonce.encode())
    for path, mode in ((allow, 0o644), (deny, 0o600)):
        st = path.lstat()
        check(
            stat.S_ISREG(st.st_mode)
            and st.st_nlink == 1
            and st.st_uid == owner
            and stat.S_IMODE(st.st_mode) == mode
        )
        for flag in (os.O_RDONLY, os.O_WRONLY):
            expected = role == "owner" or (path == allow and flag == os.O_RDONLY)
            try:
                fd = os.open(path, flag | os.O_NOFOLLOW)
            except PermissionError as exc:
                check(exc.errno == 13 and not expected)
            else:
                try:
                    check(expected and os.path.samestat(st, os.fstat(fd)))
                    if flag == os.O_RDONLY:
                        check(os.read(fd, 33) == nonce.encode())
                finally:
                    os.close(fd)
    print(role, "controls complete", nonce)


if __name__ == "__main__":
    run(*sys.argv[1:])
