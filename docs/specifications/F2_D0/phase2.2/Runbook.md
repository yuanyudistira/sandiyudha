# Disposable guest deployment and qualification procedure

**Review only.** Each administrative block, broker, provider scope and native run
needs separate approval. Never run on an operational endpoint. No workstation policy
changes, no host credentials, shared drives, passthrough, clipboard, host profiles,
cloud accounts, production data, network sync, or security-agent exemptions.

## 1. Build, attest and freeze

Use a clean standalone Windows 11 Enterprise 25H2 x64 guest with local fixed NTFS C:,
a trusted console and enough space for audit retention and snapshots. Record exact
build/UBR, servicing date and exceptions under the accepted amendment. No claim about
other targets. Disconnect networking before lab accounts and fixtures. Take S0 before
setup. Designate a distinct local setup administrator, an independently controlled
collector with only approved observation rights, and two ordinary local accounts.
Use guest Computer Management, Local Users and Groups, Users, New User to create
F2D0Owner and F2D0Adversary with unique temporary secrets entered on the console.
Keep only ordinary Users membership. Sign in once per role and sign out.
Never transmit secrets to a supervisor, log or repository.

Guest administrator verification after separate review, on an English image

```powershell
Get-LocalUser -Name F2D0Owner,F2D0Adversary | Select-Object Name,SID,Enabled
Get-LocalGroupMember -Group Users
Get-LocalGroupMember -Group Administrators
Get-Volume -DriveLetter C | Select-Object DriveType,FileSystem,SizeRemaining
```

Keep full SIDs guest-local in a protected launch manifest. Inspect effective profile
policy, local accounts, installed sync/backup agents and configured roots for both
profiles. Require an independent signed confirmation of no profile container, roaming,
folder redirection or synchronization covering LocalAppData. Check known-folder API,
environment, actual local NTFS volume, every ancestor's tag, identity and descriptor
under retained handles. Reconcile with effective access and real peer handle opens.
A path match or an absent agent process cannot close LR-02. Unknown means stop.

Stage an administrator-controlled read-only release from the pinned commit using a
verified Git archive with LF bytes. Keep the code, two previously verified portable
runtime trees and broker on an admin-owned non-reparse path with no untrusted write,
delete-child, owner or DACL rights on ancestors. Grant workers read/execute only.
Use a separate protected evidence directory inaccessible to workers. Never expose
an operator's uv cache. Verify the externally pinned script manifest before import
and validate **every** runtime file against separately trusted source SHA-256 inventories,
including relative paths, counts, DLLs and absence of extras or links. Retain
inventory digests. Example guest checks from the release root

```powershell
$ErrorActionPreference = 'Stop'
Get-Content docs/specifications/F2_D0/phase2.2/SHA256SUMS | ForEach-Object {
    $hash,$path = $_ -split '  ',2
    if ($hash -notmatch '^[a-f0-9]{64}$' -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hash) { throw $path }
}
foreach ($version in '3.12.13','3.13.14') {
    $exe = "C:\F2D0-Lab\runtime\python-$version\python.exe"
    & $exe -I -B -S -c "import sys,struct,sqlite3; c=sqlite3.connect(':memory:'); print(sys.version.split()[0],struct.calcsize('P'),sqlite3.sqlite_version,c.execute('select sqlite_source_id()').fetchone()); c.close()"
    if ($LASTEXITCODE) { throw 'runtime' }
}
```

Repeat runtime checks as each worker. Require exact respective CPython version,
8-byte pointer, SQLite 3.53.1 and source ID
`2026-05-05 10:34:17 c88b22011a54b4f6fbd149e9f8e4de77658ce58143a1af0e3785e4e6475127e9`.
Verify the approved win32 VFS and compile options against Phase 2.1. Snapshot S1.

## 2. Administrative observation preparation

Review a guest-only change ticket listing operator, approved commands, SACL masks,
SIDs, retention limit, provider versions, interval, rollback and independent validator.
System audit subcategories affect the entire guest. Scope object ACEs and consumption
to disposable resources. No host tracing. Never collect unrelated records.

```powershell
auditpol.exe /backup /file:C:\F2D0-Lab\evidence\before.csv
auditpol.exe /get /subcategory:"File System","Handle Manipulation"
wevtutil.exe gl Security
auditpol.exe /set /subcategory:"File System" /success:enable /failure:enable
auditpol.exe /set /subcategory:"Handle Manipulation" /success:enable
auditpol.exe /get /subcategory:"File System","Handle Manipulation"
```

Run individually. Check exit status and output after every command. Preserve before
and after state privately. [Audit policy backup](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/auditpol-backup).
Never clear logs. Establish approved bookmark, capacity, subscription, clock calibration
and loss monitors first. For a fresh control root and then each new test root, pause
at audit_ready. Administrator independently verifies held root ID, nonce and no
reparse points. Capture full descriptor including SACL and owner with authorized
inspection. In Advanced Security, Auditing, add success and failure entries for
both test SIDs on this folder, subfolders and files, including create, read,
write, delete, delete child, change permissions and ownership. Verify inheritance
and unchanged owner/DACL by handle. If the admin lacks access, stop without taking
ownership. Never set a SACL on LocalAppData, its ancestors or a volume root.

Root creation precedes its new SACL. Require independent prearmed coverage for
that interval. Request a separately scoped ETW review only if needed. No unfiltered
kernel trace, implicit ETW activation or fallback to polling. If the bootstrap,
creation descriptor, sharing or operation join cannot be established, stop before
SQLite. See [provider gates](Observation.md).

## 3. Broker binding and ordered execution

Use isolated interpreters with `-I -B -S`. Prepend only verified absolute release
paths tests/f2d0_lab/phase22 and tests/f2d0_lab to sys.path in the reviewed broker.
No live broker is bundled. Never supply self-asserted booleans as attestation.
The trusted host must implement the interface consumed by [guest.collect](../../../../tests/f2d0_lab/phase22/guest.py)
and [worker cases](../../../../tests/f2d0_lab/phase22/vm_cases.py).

1. Verify signed launch manifest and all GATES, versions, nonce, roles and distinct
   accounts. Use private bounded IPC and OS process handles. Start observer and peer
   independently. Fail on startup timeout or lost heartbeat. Keep them through restart.
2. Start a separate standard owner custodian in custody(). Use a fresh random 128-bit
   lowercase hex nonce. Only C:\Users\F2D0Owner\AppData\Local\F2D0-Probe-<nonce>
   is permitted. No existing directory. verify_chain must compare pinned IDs,
   owners, DACLs, reparse tags and actual peer_directory results for **every**
   component including C: and Users. Check DELETE on child and DELETE_CHILD on
   parent independently. Sibling creation at C: or Users does not establish replacement.
   Reject hostile grants, uninspectable objects or aliases. Preserve pins until drain
   of worker activity. Failed proof stops creation or the next step.
3. Verify creation-time private owner/SYSTEM/Administrators policy, peer traverse
   only at the fixture root and explicit peer read only on controls. Verify_descriptor
   must reject null, broad, mutable or unexpected grants and wrong owner, verify
   inherited ACEs on default-created DB and sidecars and compare creation evidence.
   Run allow, private and sharing controls (0, 5, 32), synthetic owner.lock, peer
   direct reads and mutation opens. Preserve actual statuses. Sharing never counts
   as ACL denial. Buffer independent control witnesses for ordered release.
4. Separate fresh snapshot trial for generation reparse. Supply pinned F2-C durable
   module text to baseline.guards. Record both positions for junction and symlink.
   Baseline acceptance is a defect observation. Missing privilege is incomplete.
   Never enable developer mode or grant a worker privilege to force a result.
5. For each minor and trial, start owner1 only after custody and controls. Use
   run_worker callbacks as barriers. Release armed and the queued controls, then
   journal, WAL/SHM, pinned reader and writer, checkpoint, reuse, truncate and close.
   Bind every peer_file to the same held identity. Preserve full per-file receipts
   behind each aggregate deny milestone. Require the original database ID throughout.
   Require deletion and fresh WAL/SHM creation epochs across close and owner2.
6. Wait for owner1 completion, then owner2 crash_armed and observed exit 73.
   Require committed 5, rejected uncommitted 99 after owner3 recovery, rows 1..5,
   quick_check ok, sidecar removal and completion. No observer restart. Run end
   controls, release custody, verify expected residual inventory and drain. A worker
   or observer failure invalidates the run even if SQLite recovers.
7. Repeat comparison as specified in [Observation](Observation.md). No runtime
   changes. Unexplained timing or semantic differences block conclusions.

## 4. Export and rollback

Seal raw guest records before sanitizing. Review an allowlist containing only run
aliases, versions, input hashes, relative times, process generations, pseudonymous
object and handle epochs, operations, masks, status, changes, control outcomes,
loss/drain counters and rollback receipts. Exclude raw SIDs, names, absolute
paths, pointer values, credentials, policy dumps and unrelated events. Hash each
export and retain a separate trusted digest. Transfer only approved sanitized
evidence through a controlled offline channel. Verify on receipt.

Stop only lab subscriptions and approved sessions. Restore the disposable SACL
from its captured descriptor under retained identity checks or revert snapshot.
Guest admin only, after separate approval and no intervening policy changes

```powershell
auditpol.exe /restore /file:C:\F2D0-Lab\evidence\before.csv
auditpol.exe /get /subcategory:"File System","Handle Manipulation"
```

Verify policy against pre-state, power off, revert to S1 for each independent trial,
and finally S0 or destroy the disposable guest. Verify no run namespace or guest
secret survives. Record rollback externally. On failure quarantine the guest,
preserve evidence and mark incomplete. Never recursively delete a supplied path.

## 5. Independent POSIX guest

On a fresh isolated Linux guest use two standard UIDs, no capabilities or ACL
overrides. Administrator separately prepares root-owned /f2d0-lab mode 0755 and
an empty owner-owned nonce subdirectory mode 0711. Verify the same release hashes.
Run the following from the release root in separate login sessions, owner first,
then peer. Supply the same fresh nonce and numeric UID pair, with role owner or peer.

```sh
umask 022
F2D0_DISPOSABLE="$nonce" python3 -I -B -S tests/f2d0_lab/phase22/posix_pair.py "$role" "$nonce" "$owner_uid" "$peer_uid"
```

Require both completion records, positive read, EACCES on private read and both
peer writes. In the existing pinned test environment run
`python -m pytest tests/f2d0_lab/posix_cases.py` as owner with TMPDIR in a separate
empty disposable private area. Preserve existing POSIX regression suite results
independently. No automatic UID switching. Revert the guest.
