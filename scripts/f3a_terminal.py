"""Fresh-process, real-terminal transport. Never send request content through argv."""

import os
import subprocess
import sys
import time
from contextlib import contextmanager

TIMEOUT = 30
PYTHON = (sys.executable, "-I", "-B")


def environment(home):
    env = {"HOME": str(home), "LANG": "C.UTF-8", "TMPDIR": str(home)}
    if os.name == "nt":
        env.update(
            SystemRoot=os.environ["SYSTEMROOT"],
            USERPROFILE=str(home),
            TEMP=str(home),
            TMP=str(home),
        )
    return env


@contextmanager
def unix_terminal():
    import errno
    import tty

    master, slave = os.openpty()
    try:
        tty.setraw(slave)

        def capture():
            os.set_blocking(master, False)
            result = b""
            while len(result) <= 4096:
                try:
                    chunk = os.read(master, 4097)
                except BlockingIOError:
                    break
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not chunk:
                    break
                result += chunk
            return result

        yield slave, capture
    finally:
        os.close(slave)
        os.close(master)


@contextmanager
def windows_terminal():
    """An inactive screen buffer in the operator's console. Never read the active screen."""
    import ctypes as c
    import msvcrt
    from ctypes import wintypes as w

    kernel = c.WinDLL("kernel32", use_last_error=True)

    def bind(name, result, *types):
        fn = getattr(kernel, name)
        fn.argtypes = types
        fn.restype = result
        return fn

    create = bind(
        "CreateConsoleScreenBuffer", w.HANDLE, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, c.c_void_p
    )
    resize = bind("SetConsoleScreenBufferSize", w.BOOL, w.HANDLE, w.DWORD)
    read = bind(
        "ReadConsoleOutputCharacterW",
        w.BOOL,
        w.HANDLE,
        w.LPWSTR,
        w.DWORD,
        w.DWORD,
        c.POINTER(w.DWORD),
    )
    info = bind("GetConsoleScreenBufferInfo", w.BOOL, w.HANDLE, c.c_void_p)
    close = bind("CloseHandle", w.BOOL, w.HANDLE)
    handle = create(0xC0000000, 3, None, 1, None)
    if handle in (None, w.HANDLE(-1).value):
        raise c.WinError(c.get_last_error())
    fd = None
    try:
        width, height = 1024, 128
        if not resize(handle, width | (height << 16)):
            raise c.WinError(c.get_last_error())
        fd = msvcrt.open_osfhandle(handle, os.O_BINARY | os.O_WRONLY)

        def capture():
            state = (c.c_short * 11)()
            if not info(handle, c.byref(state)):
                raise c.WinError(c.get_last_error())
            if state[0] != width or state[2] != 0 or not 0 < state[3] < 64:
                return b""
            count = w.DWORD()
            data = c.create_unicode_buffer(width * state[3])
            if not read(handle, data, len(data), 0, c.byref(count)) or count.value != len(data):
                raise c.WinError(c.get_last_error())
            return "".join(
                data[i : i + width].rstrip(" ") + "\n" for i in range(0, len(data), width)
            ).encode("ascii")

        yield fd, capture
    finally:
        if fd is not None:
            os.close(fd)
        else:
            close(handle)


# Supplemental, untimed run only. The timed path always uses the real module entry point.
# Install the hook after trusted imports and before command admission.
READ_GUARD = """
import os, sys
from pathlib import Path
from sandiyudha.agents.review import catalog
from sandiyudha.experience import review
from sandiyudha.cli import main
approved = {str(Path(catalog.__file__).with_name(n+'.json')) for n in catalog.PINS}
seen=set()
def watch(event,args):
    if event=='open':
        path, mode, flags=args
        if path not in approved or (flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)):
            os._exit(91)
        seen.add(path)
    if event.startswith(('socket.', 'sqlite3.', 'subprocess.', 'os.system', 'os.exec')):
        os._exit(92)
sys.addaudithook(watch)
try:
    main()
except SystemExit as end:
    if end.code!=0 or seen!=approved:
        os._exit(93)
    raise
"""


def run_cli(case, home, *, guarded=False):
    terminal = windows_terminal if os.name == "nt" else unix_terminal
    with terminal() as (fd, capture):
        env = environment(home)
        entry = ("-c", READ_GUARD) if guarded else ("-m", "sandiyudha")
        cmd = [*PYTHON, *entry, "review", "run", case]
        start = time.perf_counter_ns()
        try:
            result = subprocess.run(  # noqa: S603
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=fd,
                stderr=subprocess.PIPE,
                cwd=home,
                env=env,
                timeout=TIMEOUT,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return "TIMEOUT", time.perf_counter_ns() - start, b""
        duration = time.perf_counter_ns() - start
        if result.returncode or result.stderr:
            return "EXIT" if result.returncode else "STDERR", duration, b""
        return "OK", duration, capture()


def startup(home):
    # The same monotonic clock is shared by processes on the supported interpreters.
    cmd = [*PYTHON, "-c", "import time; import sandiyudha.cli; print(time.perf_counter_ns())"]
    env = environment(home)
    start = time.perf_counter_ns()
    proc = subprocess.run(  # noqa: S603
        cmd,
        cwd=home,
        env=env,
        timeout=TIMEOUT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=True,
    )
    ns = int(proc.stdout) - start
    if proc.stderr or not 0 < ns <= time.perf_counter_ns() - start:
        raise ValueError("CLOCK")
    return ns
