# F2-D0 Phase 2.1 · Restricted engineering handoff

**HOLD for enforcement and on-disk Windows experiments.** Request independent disposition of the [observation proposal](Observation.md) and explicit Product Owner authorization before proceeding. The [previous reviewed commit](https://github.com/yuanyudistira/sandiyudha/commit/da4b6871c6cee82536fe8b487b42b6385a0f2e91) establishes the accepted scope for the matched read controls. This review preserves F2-C `32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9`, AR-01 `117adbc53ccc2f20fcce51910504e5c7c27602b2` and [amendment 001](../AMENDMENT-001-SERVICING.md).

## LR disposition · 30 December 2026

| Gate | Result | Evidence and remaining issue |
|---|---|---|
| LR-01 | Scope defined, destructive work held | Approved resources are the two isolated Python copies in C:\F2D0-Lab, their admin-only manifests and fresh synthetic owner fixtures under the verified LocalAppData. Disposable Linux CI uses pytest temporary storage. Operational state, existing profile permissions, drive root and system policy are outside scope. No new Windows storage fixture was created in Phase 2.1. Require verified unsynchronized containment before staging. |
| LR-02 | Partial | [Owner-supplied records](profiles.jsonl) confirm two standard tokens, known folder resolution and selected path rights. The administrator explicitly reported that absence of synchronization/redirection was unverified. Profile agreement alone cannot close that requirement. Per-account effective rights on all descendants and all relevant principals remain open. |
| LR-03 | Blocked | No scoped, continuous first-open, access and close collector was available. Current token cannot establish audit configuration. [Observation decision](Observation.md) documents the required separate environment. |
| LR-04 | Accepted for prior matched reads | Replayed all 47 records with strengthened checks on both interpreters. Preserved the expected open, sharing conflict, private denial and inherited denial sequence. No new live matched-read campaign. Write, replacement and metadata operation controls remain outside that acceptance. |
| LR-05 | Partial | Pinned script hashes, preflight runtime comparison, raw replay outputs, sanitized role evidence, Ubuntu results and [SHA256SUMS](SHA256SUMS) supplied. Verification of the published file and rerunning the offline decoder do not independently reproduce live system events. Retain the original administrator manifests for independent comparison. |

## Native environment and trust record

Initial target only, physical Windows 11 Enterprise 25H2 x64, build **26200.9448** read from the registry. Microsoft listed 26200.10253 for 25H2 on December 11. The host revision trails that published level. Applicability or pending deployment status of individual packages is unknown. Amendment 001 permits the recorded build for this exercise. [Servicing history](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information)

The two [worker records](profiles.jsonl) are transcribed from the operator's pasted JSON with wrapping and whitespace normalized. They are unsigned. The [launcher](../../../../tests/f2d0_lab/phase21/Test-LabProfile.ps1) verifies the exact native and profile module hashes before each run. The launcher and module copies were compared with the repository after execution. Verify the launcher against this commit before any independent execution. No claim of prior third-party code signing is made.

Each worker checked both portable interpreter trees before executing the 3.12.13 profile probe. The approved uv source reference was rehashed locally. The comparison digest is SHA-256 of ordinal-sorted lines consisting of uppercase file SHA-256, one space and relative Windows path, UTF-8 joined by LF without a final newline. An unexpected tree digest prevents execution. These pins establish content equality to the measured sources. The original administrator-only manifests were inaccessible under the standard token.

| Version | Source tree digest |
|---|---|
| 3.12.13 | `3564AD3CF0DEA178FADBB0717D17E5A6AB23C0D6794CDC6DB01D9D35796B6D20` |
| 3.13.14 | `C8D8A2AC55D7B8FE61085EDBEE3565B1234A09A56D244EDF37E5A789488E782E` |

Both workers observed integrity RID 8192 (Medium), elevation type 1, no thread token on the sampled thread, no restricted SID status or TokenHasRestrictions, and 12 token group entries. Users and Authenticated Users had attributes 7. Administrators, Backup Operators, Power Users and Account Operators were absent. The probe intentionally omits unrelated group names and SIDs. Additional group expansion and logon policy review are outstanding. [Token information classes](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ne-winnt-token_information_class)

The owner reported five directory identities in order from the volume root through Users, the owner profile, AppData and Local. On the first two levels, identifiers agreed between workers. Both could request add-directory on the volume root. Both were denied DELETE and DELETE_CHILD there and on Users. The owner obtained all seven sampled rights on the final three levels. The peer was denied identity and all seven rights at the owner profile (error 5). The peer then stopped. There is no direct result for AppData or Local from that token. A denied parent query cannot establish descendant denial because traversal checks can differ. These were handle requests without disposition changes. Handles were released between probes. No proof of continuous ancestor pinning or global replacement safety is implied.

## Findings and required remediation

| ID | Finding | Required closure |
|---|---|---|
| F-01 | The digest-pinned F2-C default_directory accepts a process-local LOCALAPPDATA substitution. Reproduced twice in [Phase 2](../phase2/native-results.jsonl). | Use verified known-folder identity, genuine profile and pinned components. Deny an inconsistent environment and custom Windows roots before any write. Cover inspection, CLI and injected repositories. |
| F-02 | Explicit peer grants on lock, DB and WAL were admitted by _directory. | Require supported private descriptors, actual owner, file identity and effective checks before opening SQLite or acquiring an unsafe lock. |
| F-03 | Inherited grants and parent-only DELETE_CHILD were admitted. | Verify propagation and parent/child rights independently across all ancestors, including owner, group and replacement rights. |
| F-04 | Unexpected files were admitted. Hard links were rejected by the guard. | Deny unknown names, alternate streams, aliases and duplicate identities. Recheck under exclusive ownership. |
| F-05 | Reparse coverage incomplete. | The two earlier symlink creation attempts stopped for missing privilege. The [fixture module](../../../../tests/f2d0_lab/phase21/reparse_cases.py) prepares leaf and ancestor variants of junctions and directory symlinks. All four new cases are **unexecuted** because containment is open. Keep the owner non-elevated. Any administrator-created fixture requires separate approval. Verify tags and same synthetic target, retain target sentinel and reject each path before writes. |
| F-06 | Directory lifecycle evidence cannot bind every SQLite create/open/close to an identity. | Require supervisor review, complete attribution, loss counters and matched uninstrumented runs before storage changes. |

These are guard-level observations and lab limitations. No complete application exposure or production confidentiality claim was demonstrated.

## POSIX and reproducibility

[Ubuntu CI run 52716739078](https://github.com/yuanyudistira/sandiyudha/actions/runs/52716739078) at commit `0a34b57d7092372abd1ca9f244cec4cdab81c4ec` ran all ten prepared cases on each minor. [Python 3.12](https://github.com/yuanyudistira/sandiyudha/actions/runs/52716739078/job/163152204871) and [Python 3.13](https://github.com/yuanyudistira/sandiyudha/actions/runs/52716739078/job/163152204638) each reported 491 passed and 24 skipped overall. The [selected log lines](posix.txt) confirm zero skips among the ten targeted cases in each job. They cover permissive umask with live sidecars and nine existing-object variants. Separate-UID POSIX testing is still outstanding.

From the reviewed root run the following commands under each approved interpreter. The first validates the prior controls, the second performs mutation and continuity simulations, and the third inspects only the default VFS. The [raw results](native.jsonl) distinguish simulation from native evidence.

```text
python -I -B -S tests/f2d0_lab/verify_events.py docs/specifications/F2_D0/phase2/two-account.jsonl
python -I -B -S tests/f2d0_lab/protocol_cases.py
python -I -B -S tests/f2d0_lab/phase21/vfs_probe.py
```

## Proposed next decision

1. Obtain a documented sync/redirection disposition and select a separately isolated observer environment. Preserve policy and privilege boundaries. Request review of the supervisor, role isolation and loss tests before lab setup.
2. Independently reproduce trusted hashes and preflight, validate every pinned ancestor, then run non-elevated leaf/ancestor fixtures. Any unknown rights, missed observations or unsafe inheritance stop the run.
3. Only with separate authorization demonstrate the synthetic SQLite lifecycle, including restart and exclusive lock through close. If mediation requires a new VFS, native bridge, driver or dependency, stop for architecture review.
4. After separate approval, an implementation could gate repository admission, lock ownership, SQLite creation and safe shutdown across the [existing integration points](../phase2/Feasibility.md). Preserve POSIX controls, SQLite v5, SDK source and checksum, denial on ambiguity and zero broker acquisition. No application change, merge or activation is part of this packet.
