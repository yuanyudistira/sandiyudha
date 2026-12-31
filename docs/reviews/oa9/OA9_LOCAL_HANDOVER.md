# Main handover · ff471900011ad6ffcd330f62af54e04c39021a94

Windows CPython 3.12.13. Git main fast-forwarded after each accepted increment. Both untracked technical design files restored byte-identically. Offline app reinstalled without dependency changes. 67 client packages passed dependency checks. 98 application files matched source. Optional Textual installed separately from pinned offline cache with 66 compatible packages and 98 matches. Tk launched and responded. No production service or auto-start.

```powershell
Set-Location C:\YY\GIT\sandiyudha
.\.venv-oa-client\Scripts\sandiyudha.exe doctor
.\.venv-oa-client\Scripts\sandiyudha.exe status
.\ops\oa\Start-Assistant.ps1 -Mode Offline
```

Optional terminal and automation from the same directory

```powershell
.\output\oa-terminal\Scripts\python.exe -I -B -m sandiyudha.operational.terminal
"Akses | Mohon akses VPN untuk subjek 1 selama 8 jam." | .\.venv-oa-client\Scripts\sandiyudha.exe chat
```

CLI returned VPN REQUEST_CLARIFICATION. Bare executable in a TTY opens chat. Textual keyboard and mock PKCE smoke passed, with a warning recommending form_post for the test flow. Tk smoke covered six workflows, edit, preview, stale invalidation, cancel and stop. At #15 cold privacy startup exceeded the five-second preview check three times. A standalone warm-up took 7.77s. The unmodified test then passed and subsequent increments passed. Cold-start timing is an open reliability issue. No new OA9 pilot controls installed on main.

## Previous handover

# Local handover

Verified local main eb31bf20f8f62b7f6e40473f3b048a70ce980c43, src b17e92f294a9c77b3c3e84e55ad8dca5b291de48. Two original untracked SY-TD-OA9-001 copies restored after verified backup. SHA-256 d15a53eacac095bc4a4c31f8702b5c2116d57bc44a49b6266b2e0707c7392595. Keep them intact. Stop if later integration collides.

```powershell
Set-Location C:\YY\GIT\sandiyudha
.\.venv-oa-client\Scripts\sandiyudha.exe doctor
.\ops\oa\Start-Assistant.ps1 -Mode Offline
```

Windows x64 CPython 3.12.13. Installed 0.1.0, 67 packages, 96 source/resource matches. Doctor and responding Tk launch verified. desk_check.py covered six workflows including preview revision, cancellation and stop. offline_check.py recorded 80 allowed, 70 denied and zero guarded calls. No dependency sync on routine offline start. Close the window to end the session. Bare sandiyudha startup awaits the CLI increment. No new live controls installed.
