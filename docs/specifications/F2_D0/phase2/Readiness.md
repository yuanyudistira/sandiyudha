# Readiness evidence, controls and invariant traceability

**Decision: HOLD enforcement.** On 2026-12-30 the owner authorized limited native engineering. The reviewed input is [93ae3b5](https://github.com/yuanyudistira/sandiyudha/commit/93ae3b540bb55be5268a89b9ad6410826737c8ed). This packet requests independent review. No other Windows edition is covered.

## Evidence inventory

| Artifact | Origin and limits |
|---|---|
| [Prior lab report](../F2D0-Lab-Readiness.md) | Owner-supplied output summarized in the reviewed commit. Runtime hashes, two identities, private profiles, four memory SQL runs, 43 pre-create samples, 54 denials while open, zero observed successful peer opens. The original raw events were unavailable. 23.61 ms is a sampling delay. |
| [Native raw results](native-results.jsonl) | Four JSONL records from two runs each of baseline.py and controls.py. Non-elevated current shell, native Windows 11 Enterprise 25H2 x64 build family 26200. Prior recorded revision 9448. Check servicing revision at qualification. Existing uv-managed CPython 3.12.13 and 3.13.14 x64, SQLite 3.53.1. SQLite source ID in both controls rows. No subject account credentials, raw SIDs or local profile paths. |
| [Manual lab kit](../../../../tests/f2d0_lab/) and [checksums](SHA256SUMS) | Hashes cover the LF-normalized Git blobs. The PowerShell launcher pins the five worker sources. It checks module integrity, not provenance of its own file. Verify launcher hash against this commit before use. |
| Two-account event stream | Awaiting interactive execution in the approved lab. No new file-open or sidecar trace is claimed. Preserve incomplete output as diagnostic evidence. |
| On-disk SQLite lifecycle and POSIX | Prepared separately. No results yet. Full regression suite, installed SDK matrix and independent checks remain open. |

## Laboratory gates and blocker register

| Gate | Evidence and limitations | Remaining action and owner |
|---|---|---|
| LR-01 · partial | The worker checks role, nonce, profile, fixed NTFS and component reparse attributes. Exclusive CreateDirectoryW creates one new synthetic child under owner LocalAppData. All deliberate defects are inside that child. Positive grant is limited to peer read on empty fixtures. No production data, recursive removal or system ACL edits. | Operator verifies the approved parent and absence of sync before use. Keep the lab isolated. Failed checks can leave an isolated fixture. Stop and arrange separate scoped cleanup after inspecting ownership and IDs. No destructive campaigns on this laptop. |
| LR-02 · partial | Prior two non-admin identities passed provider checks. Worker requires correct SID, non-elevated token, known-folder and environment agreement. Windows cannot infer every sync product from a pathname. | Owner attests no redirection or synchronization for either test profile. Record restricted token, group, integrity and impersonation results and all ancestor rights before full qualification. |
| LR-03 · open | One overlapped ReadDirectoryChangesW request per controlled add is issued before creation. Check positive added-name record, offset bounds, timeout and buffer loss. Application-side observations supply PID, role, operation, ticks and a truncated hash of volume plus file ID. PID and identity correlation on failed opens is limited to the expected target and owner-held handle. | Reviewer must approve isolated open/close and create-time descriptor observation with independent attribution and loss accounting. Directory notifications omit opener PID, access mask, object ID, denied opens and close. There are gaps between requests. Do not use polling or a workstation-wide trace to fill these gaps. |
| LR-04 · open | AccessCheck exercised in memory. Real-worker matrix below uses actual peer token and named object opens. Prior access denials lacked matched sharing controls. | Run pair on both minors. A missing success, wrong object, unrecognized error or access mismatch is a stop. Validate other access masks individually. |
| LR-05 · partial | Pinned guards, raw results, versions, source ID, launch procedure, script hashes and decoder simulations included. Event processing fails on incomplete runs. | Reviewer reproduces the run from trusted files. Collect sanitized event JSONL, version and patch status, verify outputs and add their hashes before disposition. |

## Negative-test baseline

Both native minor versions produced identical outcomes apart from Python version. Each run checks extracted, digest-pinned F2-C definitions. The rest of the repository is not imported. These tests can show a guard admitting an unsafe input, not the behavior of the complete CLI.

| Check | Observed or expected result | Classification |
|---|---|---|
| Relative, traversal, UNC | All rejected before mkdir on both versions | Existing F2-C protection |
| Process-local synthetic LOCALAPPDATA | Resolves directly to the substituted SandiYudha path on both versions | **Reproduced F2-C gap**. No folder created. |
| Token allow/deny, parent-only versus child-only delete | Both positive and negative mask controls passed | Native API capability |
| Unexpected SYSTEM owner with readable descriptor, Everyone, Authenticated Users, Users and explicit deny masking Everyone | Real current token observed each expected result on constructed descriptors | Memory controls. Real wrong-owner file still required |
| Missing export, short volume buffer, invalid info buffer | Missing export rejected, Win32 errors 234 and 24 | Error-path evidence. Real unsupported filesystem test requires separate disposable volume. |
| Empty, truncated header, truncated name, bad next offset | Four invalid change buffers rejected per minor | Decoder simulation. No live overflow claim |
| Control transcript | One synthetic complete sequence accepted and seven invalid sequences rejected per minor | Verifier simulation only |
| Explicit lock, database or WAL read grant, inherited grant, parent DELETE_CHILD, unexpected file | F2-C _directory expected to accept. Future enforcement must deny before SQLite | Pending live run. A reported gap is a failed security requirement |
| Hard link and reparse | Existing guard expected to reject. Symlink privilege failure blocks this case | Pending live run. More tags and junction variants required |
| On-disk WAL/SHM, rollback, checkpoint, crash and restart | Memory WAL request returned memory. Gated workload prepared | **Stop before execution** pending private creation evidence |
| POSIX | Additional explicit pytest cases and inherited cases listed below | Unexecuted. No cross-platform acceptance |

## Invariant traceability and further experiments

| AR-01 requirement | Probe or integration point | Acceptance condition and outstanding risk |
|---|---|---|
| 1. Anchor | accounts.check_profile, native.file_identity, durable.default_directory | Prove every ancestor identity and integrity, reparse/ADS/alias/case rejection and same volume. Current checks sample attributes only. |
| 2. Replacement | native.controls, parent_delete_child | Check DELETE and DELETE_CHILD separately. Demonstrate rename, add, write-attribute, ownership and DACL failure under contention. Parent-only grant fixture tests guard admission only. |
| 3. Private creation | accounts.paired_controls, watch.observe_add | Atomic explicit creation and inherited child, mismatch stops, collision leaves bytes intact. Missing initial security snapshot remains blocking. |
| 4. Permissions | controls.token_cases, accounts.inspect and request_access | Exact owner, supported protected/inherited ACEs and effective rights for all permitted operations. Add nested membership, null DACL, propagation, wrong disk owner and restricted-token cases. No single-account waiver. |
| 5. Ownership | _claim before _open, hard_link, explicit_lock, unexpected | Hold validated lock through final close. Busy second owner, unsafe journal/SHM, swapped lock and duplicate IDs must fail. Temporary files and ATTACH/export restrictions need proof. |
| 6. Creation gap | lifecycle.py and isolated observer requirement | Establish inheritance and namespace protection across all opens. Independent events must span worker exit and restart. Any unmediated creation or VFS requirement triggers design review. |
| 7. Fail closed | _transaction, close, CLI shutdown | Invalidate outstanding authority, wait for quiescence and report a closed reason. Count zero unauthorized mutations, broker acquisitions and suspect-store evidence writes. |
| POSIX and F2A-001/004 | posix_cases.py, tests/integration/test_durable.py | Dedicated POSIX fixture, umask 000, private files, wrong-owner/peer access, flock contention, links, failure recovery and shutdown. Require both Python minors, SDK-free and pinned SDK jobs. |

## Review request

Assess LR-01 through LR-05 separately. Decide whether the matched controls and proposed lifecycle observation are adequate, identify any required hardware isolation, and disposition unresolved sidecar and effective-access risks. Require independent review and explicit Product Owner approval before any application enforcement change.
