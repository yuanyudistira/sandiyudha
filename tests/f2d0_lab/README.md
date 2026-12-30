# F2-D0 · Native lab kit

These are manual synthetic tests for the [Phase 2 review](../../docs/specifications/F2_D0/phase2/Readiness.md). The application never imports this directory. No installation or test account provisioning is included. Use the approved laptop and the isolated owner/adversary pair only.

## Reproduce the non-writing Windows checks

From the repository root in ordinary Windows PowerShell, verify the [manifest](../../docs/specifications/F2_D0/phase2/SHA256SUMS) against the reviewed Git blobs. The two commands below use the pre-existing versioned interpreters of the engineering account. Python must be x64 and non-elevated. JSON goes to stdout. The guard loader pins normalized durable.py bytes to the F2-C digest before compiling four definitions. It installs a process-local audit hook to stop unexpected directory writes in this check.

```powershell
foreach ($version in '3.12.13','3.13.14') {
    $python = "$env:APPDATA\uv\python\cpython-$version-windows-x86_64-none\python.exe"
    & $python -I -S -B tests\f2d0_lab\baseline.py src\sandiyudha\knowledge\durable.py
    if ($LASTEXITCODE) { throw 'Baseline failed' }
    & $python -I -S -B tests\f2d0_lab\controls.py
    if ($LASTEXITCODE) { throw 'Controls failed' }
    & $python -I -S -B tests\f2d0_lab\protocol_cases.py
    if ($LASTEXITCODE) { throw 'Verifier self-test failed' }
}
```

## Two-account control run

Use a verified local copy of the launcher and its five pinned modules in a private, unsynchronized operator directory. The launcher reads durable.py from the designated F2-D0 worktree and starts the approved lab copies of Python. Confirm the test profiles are disposable and unsynchronized. Stop on unexpected redirection, unknown rights or untrusted script bytes. Run from an ordinary desktop shell outside redirected sandbox storage. Do not launch as administrator.

```powershell
$kit = Join-Path $env:USERPROFILE 'Downloads\F2D0-Phase2'
& "$kit\Invoke-F2D0Phase2.ps1" -CheckOnly
& "$kit\Invoke-F2D0Phase2.ps1"
```

Enter only the two local test credentials at the secure prompts. They are passed to Windows process creation in memory and disposed at the end. Do not send passwords to the reviewer. Workers receive fixed module sources and a per-run configuration over standard input. SDDL stays inside the worker exchange. The launcher writes a new JSONL file alongside itself and prints its name. Use an operator directory outside Git. Inspect output before sharing. Never commit an unreviewed trace.

The observer is started first. Its profile record precedes the owner's profile record. The owner creates a unique disposable folder under its LocalAppData with a traversal-only grant for the peer. Files contain no application data. The peer requests the same read mask and shares read/write/delete in all four cases. The name watch is armed before each create and verified while the handle is live. The owner requests the peer open only after the added-name notification arrives. A peer request does not measure the very first instant of access.

| Case | Descriptor and owner share | Expected peer outcome |
|---|---|---|
| allow | explicit peer read, share all | AccessCheck true, open succeeds, IDs agree |
| sharing | same grant, share none | AccessCheck true, open fails with 32 |
| private | owner/SYSTEM/Administrators, share all | AccessCheck false, open fails with 5 |
| inherited | CRT exclusive creation under inheritable private grants | AccessCheck false, open fails with 5 |

The CRT case is a creation control. SQLite may use different flags. The follow-on F2-C fixtures exercise _directory in isolated subdirectories. A test recording `gap` means the current guard accepted an intended rejection. A missing symlink privilege is a blocker. Do not enable Developer Mode or obtain broader privileges to make a test pass.

If a controller fails, retain diagnostics, stop and inspect only the unique test fixture under the test account. Successful runs remove only named fixtures and empty directories. No recursive cleanup. Unexpected artifacts, an absent end marker, access mismatch or unexpected success invalidate the run. Record any leftover synthetic directory for individually reviewed cleanup.

Validate a reviewed JSONL file using `python -I -S -B tests/f2d0_lab/verify_events.py <file>` from the repository root with a trusted interpreter. The verifier checks role ordering, process IDs, positive object identity, outcomes and end markers. The evidence is unsigned. It cannot establish the truth of unobserved operations.

## Gated cases

- **Wrong owner and dangerous parent.** In a separately approved isolated fixture, have the other standard user create a synthetic child. Confirm actual owner SID by handle and independently test permission to read. Expected application outcome is denial before lock acquisition. Repeat with an empty parent granting only DELETE_CHILD, a child granting only DELETE, and neither grant. Verify unrelated operations remain denied. Do not grant those rights on a profile or workstation ancestor.
- **Unsupported configuration.** Test missing API and insufficient buffers first. A real non-NTFS volume, network root, redirected profile and reparse tags requiring administrative setup are pending separate lab authorization. Do not use operational shares.
- **SQLite lifecycle.** `lifecycle.py` is a workload for a future independently approved supervisor. It is deliberately absent from the launcher. Require trusted root pins, a clean synthetic directory, tested creation-time inheritance and an independent observer before calling it. The observer must reject missed records and unexpected IDs or access. Use a new namespace for each run. Run exercise, then crash_child in a dedicated disposable process with expected exit 73, then restart_child in a new process. Retain observation across all three. Check rollback journal, WAL/SHM, blocked checkpoint progress under a reader, restart checkpoint, WAL reset, truncate and recovery of committed rows only. Confirm reuse via WAL identity/header counters rather than assuming it from a checkpoint return. Require zero unauthorized opens or mutations. Never run the crash step in an application, user shell or supervisor.
- **POSIX.** In a separately approved disposable POSIX checkout with existing test dependencies run `python -m pytest tests/f2d0_lab/posix_cases.py tests/integration/test_durable.py tests/integration/test_scheduler.py tests/integration/test_approvals.py`. Use one isolated subprocess for umask changes. Repeat under both minor versions and use an independent UID to test access. Do not treat a skip as a pass.
