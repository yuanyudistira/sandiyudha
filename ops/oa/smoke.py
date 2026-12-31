"""Use the real Tk event loop and actual LiteLLM, with an offline upstream fixture."""

import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch

sys.path.insert(0, str(launch.ROOT / "scripts"))
from capture_desktop import capture


def snapshot(process):
    ps = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    cmd = (
        "$ErrorActionPreference = 'Stop'\n"
        f"$p = Get-CimInstance Win32_Process -Filter "
        f"\"ParentProcessId={process.pid} AND Name='python.exe'\"\n"
        f"$ids = @({process.pid}) + @($p.ProcessId)\n"
        f"$app = Get-CimInstance Win32_Process -Filter "
        f"\"ParentProcessId={os.getpid()} AND Name='python.exe'\"\n"
        f"$p=Get-Process -Id ($ids + @({os.getpid()}) + @($app.ProcessId))\n"
        "$p | ForEach-Object {Write-Output ('Memory MiB ' + [math]::Round("
        "$_.WorkingSet64 / 1MB,1))}\n"
        "$s=Get-NetTCPConnection -LocalPort 4000 | Where-Object { $_.OwningProcess -in $ids }\n"
        "if (@($s | Where-Object {$_.LocalAddress -ne '127.0.0.1' -or $_.LocalPort -ne 4000 "
        "-or $_.RemoteAddress -notin '127.0.0.1','0.0.0.0'}).Count) {throw 'Unexpected endpoint'}\n"
        "if (@($s | Where-Object State -eq 'Listen').Count -ne 1) {throw 'Listener'}\n"
        "Write-Output 'Owned proxy TCP snapshot: loopback only'"
    )
    result = subprocess.run(  # noqa: S603 - fixed Windows executable and own process IDs
        [str(ps), "-NoProfile", "-NonInteractive", "-Command", cmd],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if result.returncode or "Owned proxy TCP snapshot" not in result.stdout:
        print("TCP snapshot INCONCLUSIVE", result.returncode, len(result.stderr))
    else:
        print(result.stdout.strip())


def exercise(session):
    root = tk.Tk()
    view, entry, manual, _ = launch.window(root, session)
    path = launch.ROOT / "output"
    path.mkdir(exist_ok=True)
    root.update()
    capture(root, path / "oa-mock.bmp")
    selector = entry.master.master.winfo_children()[1]
    gateway, examples = selector.winfo_children()
    gateway.set("Personal")
    gateway.event_generate("<<ComboboxSelected>>")
    root.update()
    examples.set("N005")
    examples.event_generate("<<ComboboxSelected>>")
    root.update()
    assert entry.get() == launch.TEXTS["N005"]
    manual()
    end = monotonic() + 35
    while view.worker.thread and monotonic() < end:
        root.update()
        root.after(20)
    assert view.worker.status.get().endswith("Completed")
    result = next(w for w in entry.master.master.winfo_children() if w.winfo_class() == "Text")
    content = result.get("1.0", "end")
    assert "CONFLICT" in content and "Advisory only" in content
    assert "Simulated tokens · No charge" in content
    capture(root, path / "oa-review.bmp")
    manual()
    while view.worker.thread and monotonic() < end:
        root.update()
        root.after(20)
    assert "FAILED" in result.get("1.0", "end")
    assert view.worker.status.get().endswith("Failed")
    print("Tk, LiteLLM, synthetic N005, repeat denied PASS")
    view.worker.close()


if __name__ == "__main__":
    launch.desktop = exercise
    ready = launch.wait_ready

    def observe(process, token, active):
        ready(process, token, active)
        snapshot(process)

    launch.wait_ready = observe
    sys.argv[1:] = ["Simulated"]
    launch.main()
