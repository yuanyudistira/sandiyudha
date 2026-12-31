"""Independent Linux process observation of the installed, synthetic product paths."""

import ast
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(ok):
    if not ok:
        raise RuntimeError("INCONCLUSIVE_OR_BOUNDARY_FAILURE")


def provenance():
    spec = importlib.util.find_spec("sandiyudha")
    package = Path(spec.origin).parent
    require(package.is_relative_to(Path(sys.prefix)) and not package.is_symlink())
    expected = {
        p.relative_to(ROOT / "src/sandiyudha"): p
        for p in (ROOT / "src/sandiyudha").rglob("*")
        if p.suffix in {".py", ".json"}
    }
    installed = {
        p.relative_to(package): p for p in package.rglob("*") if p.suffix in {".py", ".json"}
    }
    require(installed.keys() == expected.keys())
    for key, path in installed.items():
        require(not path.is_symlink() and path.read_bytes() == expected[key].read_bytes())
    require(not any(p.is_symlink() for p in package.rglob("*")))
    return package


def read_allowed(name, package):
    path = Path(name)
    # uv's loader probes shared libraries through the interpreter's bin/../lib.
    loader = str(Path(sys.base_prefix) / "bin") + "/../lib/"
    if name.startswith(loader) and re.fullmatch(r"lib[a-z0-9_]+\.so(?:\.\d+)*", path.name):
        relative = Path(name[len(loader) :])
        return ".." not in relative.parts and (
            len(relative.parts) == 1
            or (
                len(relative.parts) == 3
                and relative.parts[0] == "glibc-hwcaps"
                and relative.parts[1] in {"x86-64-v2", "x86-64-v3", "x86-64-v4"}
            )
        )
    if not path.is_absolute() or ".." in path.parts:
        return False
    if path.is_relative_to(package):
        return (
            path.suffix == ".py"
            or path == package / "agents/review/policy.json"
            or path
            in {
                package / "operational" / name for name in ("cases.json", "demo.json", "terms.json")
            }
            or (path.suffix == ".pyc" and not path.exists())
        )
    if path.is_relative_to(Path(sys.prefix)):
        if (
            path.name == "entry_points.txt"
            and path.parent.name.endswith(".dist-info")
            and path.parent.parent == package.parent
        ):
            return True
        return path.name == "pyvenv.cfg" or (
            "site-packages" in path.parts and path.suffix in {".py", ".pyc", ".so", ".pth"}
        )
    if path.is_relative_to(Path(sys.base_prefix)):
        return path.suffix in {".py", ".pyc", ".so", ".zip", ".pth"} or path.name == "pyvenv.cfg"
    return name in {
        "/etc/ld.so.cache",
        "/etc/ssl/openssl.cnf",
        "/etc/localtime",
        "/proc/self/exe",
        "/dev/urandom",
        "/usr/lib/locale/locale-archive",
        "/usr/share/locale/locale.alias",
        "/usr/lib/locale/C.utf8/LC_CTYPE",
        "/usr/share/zoneinfo/UTC",
        "/usr/lib/x86_64-linux-gnu/gconv/gconv-modules.cache",
        "/proc/self/maps",
        "/proc/self/cgroup",
        "/sys/fs/cgroup/system.slice/hosted-compute-agent.service/cpu.max",
        "/sys/fs/cgroup/system.slice/cpu.max",
        "/sys/fs/cgroup/cpu.max",
        "/proc/self/status",
        "/sys/devices/system/cpu/online",
        "/proc/cpuinfo",
    } or (name.startswith(("/lib/", "/lib64/", "/usr/lib/", "/usr/lib64/")) and ".so" in path.name)


def inspect(lines, package):
    require(lines and lines[0].startswith("execve(") and lines[-1].startswith("exit_group("))
    hits = []
    for line in lines[1:]:
        require("unfinished" not in line and "resumed>" not in line and "detached" not in line)
        op = line.partition("(")[0]
        if op == "exit_group" or line.startswith("--- SIG"):
            continue
        if op in ("write", "writev") and re.match(r"writev?\([12],", line):
            continue
        if op in ("openat", "open") and not re.search(
            r"O_(WRONLY|RDWR|CREAT|TRUNC|TMPFILE|APPEND)", line
        ):
            match = re.match(r'open(?:at)?\((?:AT_FDCWD, )?("[^"]+"),', line)
            if match:
                name = ast.literal_eval(match[1])
                path = Path(name)
                if (
                    "O_DIRECTORY" in line
                    and any(
                        path.is_relative_to(Path(prefix) / "lib" / "python3.12")
                        for prefix in (sys.prefix, sys.base_prefix)
                    )
                    and ".." not in path.parts
                    and path.is_dir()
                ):
                    continue
                if (
                    " = -1 ENOENT" in line
                    and path.parent in {Path(sys.prefix) / "bin", Path(sys.base_prefix) / "bin"}
                    and path.name in {"python._pth", "python3.12._pth", "pybuilddir.txt"}
                ):
                    continue
                if read_allowed(name, package):
                    continue
                if " = -1 ENOENT" in line and name.startswith(("/usr/lib/", "/lib/", "/lib64/")):
                    continue
                hits.append("read:" + name)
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
        hits.append(op)
    return hits


def run(tracer, package, code, *, control=False):
    with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
        root = Path(tmp)
        trace = root / "observed"
        cmd = [
            tracer,
            "-ff",
            "-qq",
            "-s",
            "512",
            "-o",
            str(trace),
            "-e",
            "trace=%file,%network,%process,write,writev,pwrite64,ftruncate",
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
        ]
        proc = subprocess.run(  # noqa: S603 - fixed tracer, interpreter and probe list
            cmd,
            env={"LANG": "C.UTF-8", "HOME": tmp},
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=25,
            check=False,
        )
        require(proc.returncode == 0 and proc.stdout == b"OK\n" and not proc.stderr)
        traces = sorted(root.glob("observed.*"))
        require(len(traces) == (2 if control else 1))
        hits = []
        count = 0
        for path in traces:
            require(path.suffix[1:].isdigit())
            lines = path.read_text(encoding="utf8").splitlines()
            require(lines and lines[-1].startswith("exit_group(0)"))
            if lines[0].startswith("execve("):
                hits.extend(inspect(lines, package))
            elif control:
                hits.append("child")
            else:
                require(False)
            count += len(lines)
        if control:
            require(
                "socket" in hits
                and "write" in hits
                and any(x in hits for x in ("clone", "clone3", "vfork", "fork"))
            )
            require((root / "marker").read_bytes() == b"x")
        else:
            if hits:
                print("Unexpected operations", list(dict.fromkeys(hits))[:40])
            require(not hits and len(list(root.iterdir())) == 1)
        return count


PROBES = {
    "oa-admission": """from sandiyudha.operational.review import CASES, approve, hashes
from sandiyudha.operational.mission import Session
from sandiyudha.personal.extract import Rejected
from threading import Event
assert len(set(hashes()))==105
assert approve(CASES['N001']).source==CASES['N001']
try: Session('0'*64).assess(CASES['N001']+' changed',Event())
except Rejected: pass
else: raise AssertionError()""",
    "manual": """from sandiyudha.personal.manual import review
assert review('minta vpn selama 2 jam').facts.hours==2""",
    "extraction": """from sandiyudha.personal.extract import extract
assert extract('vpn 8').category=='VPN'""",
    "feeds": """from sandiyudha.personal.feeds import run_feed,NAMES
assert sum(len(run_feed(k)) for k in NAMES)==11""",
    "scheduled": """from sandiyudha.personal.daily import Daily
from datetime import UTC,datetime
now=datetime.now(UTC).replace(microsecond=0)
d=Daily(now)
assert len(d.tick(now).rows)==11 and d.tick(now) is None""",
    "supervisor": """from sandiyudha.personal.supervisor import briefing
v=briefing()
assert len(v.messages)==5 and len(v.rows)==11""",
    "command": """from sandiyudha.personal.command import Console
c=Console()
t=c.open('operator')
k=c.submit(t,'security')
assert c.run(t,k).state=='COMPLETED'
c.kill()""",
    "cancel": """from sandiyudha.personal.host import Host,ROOT
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.feeds import Feed
host=Host()
def cancel(*args):
    host.stop.set()
    raise Rejected()
Feed.page=cancel
try:
    host.execute(ROOT)
except Rejected:
    assert len(host.records)==2 and all(x.state=='CANCELLED' for x in host.records)
else:
    raise AssertionError()""",
    "failure": """from sandiyudha.personal.extract import MockExtractor,Rejected
from sandiyudha.personal.manual import review
def fail(*args):
    raise RuntimeError('TEST_CANARY')
MockExtractor.generate=fail
try:
    review('request priv')
except Rejected as error:
    assert str(error)=='REJECTED'
else:
    raise AssertionError()""",
}


def main():
    require(sys.platform == "linux" and os.environ.get("GITHUB_ACTIONS") == "true")
    tracer = shutil.which("strace")
    require(tracer is not None)
    package = provenance()
    control = (
        "import socket,subprocess,sys,pathlib;socket.socket().close();"
        "pathlib.Path('marker').write_bytes(b'x');"
        "subprocess.run([sys.executable,'-I','-B','-c','pass'],check=True);print('OK')"
    )
    run(tracer, package, control, control=True)
    print("Positive controls: local socket, file write, child process")
    for key, probe in PROBES.items():
        total = run(tracer, package, probe + "\nprint('OK')")
        print(key, "PASS", total, "records, unexpected attempts 0, unexpected effects 0")
    print("GUI, native internals and protected SDK observation INCONCLUSIVE")


if __name__ == "__main__":
    main()
