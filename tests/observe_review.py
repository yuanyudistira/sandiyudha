"""Independent process observation on a disposable hosted Linux runner only."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def require(ok):
    if not ok:
        raise RuntimeError("INCONCLUSIVE_OR_BOUNDARY_FAILURE")


def observe(root, tracer, args, expected, *, home=True):
    trace = root / "trace"
    master, slave = os.openpty()
    try:
        proc = subprocess.run(  # noqa: S603
            [
                tracer,
                "-ff",
                "-qq",
                "-s",
                "120",
                "-o",
                str(trace),
                "-e",
                "trace=%file,%network,%process,write,writev,pwrite64,ftruncate",
                sys.executable,
                "-I",
                "-B",
                *args,
            ],
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=slave,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
            env={"LANG": "C.UTF-8", "HOME": str(root)} if home else {"LANG": "C.UTF-8"},
        )
        require(proc.returncode == expected)
        output = os.read(master, 8192) if expected == 0 else proc.stderr
        require(b"TEST_CANARY" not in output + proc.stderr)
    finally:
        os.close(slave)
        os.close(master)
    # A per-PID stream avoids interleaving a blocking parent wait with child events.
    streams = []
    for path in sorted(root.glob("trace.*")):
        require(path.suffix[1:].isdigit())
        records = path.read_text().splitlines()
        require(records and "exit_group(" in records[-1])
        require(not any("unfinished" in line or "resumed>" in line for line in records))
        streams.append(records)
        path.unlink()
    require(streams and streams[0][0].startswith("execve("))
    lines = [line for stream in streams for line in stream]
    hits = []
    for line in lines[1:]:
        match = re.match(r"(\w+)\(", line)
        if not match:
            require("--- SIG" in line)
            continue
        op = match[1]
        if op == "exit_group":
            continue
        if op in {"write", "writev"} and re.search(r"writev?\([12],", line):
            continue
        if op in {"open", "openat"} and not re.search(
            r"O_(WRONLY|RDWR|CREAT|TRUNC|TMPFILE|APPEND)", line
        ):
            continue
        if op in {
            "access",
            "readlink",
            "readlinkat",
            "newfstatat",
            "stat",
            "lstat",
            "statx",
            "getcwd",
            "faccessat",
            "faccessat2",
            "statfs",
        }:
            continue
        if op == "connect":
            print(
                "connect family",
                "unix" if "AF_UNIX" in line else "other",
                "name-service cache",
                "/nscd/socket" in line,
                "failed",
                " = -1 " in line,
            )
        hits.append((op, " = -1 " not in line))
    return hits, output, len(lines)


def main():
    require(sys.platform == "linux" and os.environ.get("GITHUB_ACTIONS") == "true")
    tracer = shutil.which("strace")
    if not tracer:
        raise RuntimeError("INCONCLUSIVE: runner has no strace")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Separate control only. Local unnamed socket, no connection, disposable marker.
        control = (
            "import socket,subprocess,sys,pathlib;socket.socket().close();"
            "pathlib.Path('marker').write_bytes(b'x');"
            "subprocess.run([sys.executable,'-I','-B','-c','pass'],check=True);print('ok')"
        )
        hits, _, _ = observe(root, tracer, ["-c", control], 0)
        require({"socket", "execve", "write"} <= {op for op, ok in hits if ok})
        (root / "marker").unlink()
        print("positive controls: socket, file write and child exec observed")
        # Startup diagnostic only, never run a mission without an isolated HOME.
        print("diagnostic: no HOME, importing CLI only, no request")
        diagnostic, _, _ = observe(
            root, tracer, ["-c", "import sandiyudha.cli;print('ok')"], 0, home=False
        )
        print("diagnostic operations", diagnostic)
        require(all(op == "socket" or (op == "connect" and not ok) for op, ok in diagnostic))
        count = 0
        for key in ["list", *(f"C{i:02}" for i in range(36, 0, -1)), "C37"]:
            args = ["-m", "sandiyudha", "review"] + (["list"] if key == "list" else ["run", key])
            hits, out, n = observe(root, tracer, args, 2 if key == "C37" else 0)
            if hits:
                print("unexpected operations and syscall success flags", hits[:10])
            require(not hits and not list(root.iterdir()))
            if key == "C37":
                require(b"INVALID_REVIEW_ARGUMENTS" in out)
            elif key == "list":
                require(b"C36" in out)
            else:
                require(b"END OF ADVICE" in out and key.encode() in out)
            count += n
        print("38 independent traces, unexpected attempts 0, unexpected effects 0, records", count)
        for failure, exit_code in (("KeyboardInterrupt", 130), ("RuntimeError", 1)):
            probe = (
                "from sandiyudha.agents.review.agent import ManualApprovalReviewAgent as A;"
                "from sandiyudha.cli import main;"
                f"A.execute=lambda *a: (_ for _ in ()).throw({failure}('TEST_CANARY'));main()"
            )
            hits, _, _ = observe(root, tracer, ["-c", probe, "review", "run", "C35"], exit_code)
            require(not hits and not list(root.iterdir()))
        print("two fault traces complete, no unexpected calls")
        print("scope: installed Python -I -B command through exit, traced syscall classes only")


if __name__ == "__main__":
    main()
