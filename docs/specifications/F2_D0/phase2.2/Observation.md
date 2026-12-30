# Phase 2.2 observation contract

Test infrastructure only. No Windows provider was enabled. See [deployment](Runbook.md),
[results](README.md) and [adapters](../../../../tests/f2d0_lab/phase22/adapters.py).

| Source | Input and positive control | Missing evidence and stop condition |
|---|---|---|
| ReadDirectoryChangesW | Reuses Phase 2 watch.observe_add before a single creation. Require exactly one ADD with the expected bounded name. | No opener, denial, file ID or security metadata. A name alone never authorizes access. Timeout, extra entry, cancellation, zero bytes or malformed buffer invalidate the interval. Single-shot controls cannot cover rollover. |
| Scoped Security | Render Security XML with EvtRender, restrict in guest to pinned object names, process lifetimes and subject SID + logon LUID. Verify 4656 success and failure with matched allow/private requests. 4663 establishes use of a right. 4658 closes a previously bound handle. | A failed open may lack a usable handle. No assumption about disposition, share, persistent ID, or exact Win32 status. A denied request alone cannot prove ACL causality. Missing object attribution, unresolved close or absent control stops the run. |
| Optional classic kernel FileIo | Only with separate approval and isolated capture. Use TDH schema matched to guest build to normalize Create (64) and OpEnd (76) pairs. Adapter consumes one scoped stream with session ID, raw options/share, IRP and object cookie. Capture cleanup/close and name changes separately. | Kernel pointers are transient. An IRP match requires a bounded outstanding interval. Completion context may differ. No inference of account or NTFS ID from pointer. No live session or universal schema decoder included. Other providers need review. |
| Independent handles and worker witnesses | Hold no-follow ancestor handles, record volume + FILE_ID_INFO, link count, tags, descriptor and token checks. Compare actual peer opens with owner controls and source operations. | Snapshot only. Post-create descriptor inspection cannot prove create-time privacy. Monitor handle effects using paired comparison runs. |

[Microsoft 4656](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4656),
[4663](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4663),
[4658](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4658),
[FileIo Create](https://learn.microsoft.com/en-us/windows/win32/etw/fileio-create).

## Broker interface and evidence rules

The supervisor accepts a trusted context factory per role. The executable Sim factory uses
real local subprocesses with logical identities, scripted responses and a synthetic tap.
Never connect that tap to a native run. Native launch requires an independently approved
guest broker. It must hold process handles, attest creation times and tokens independently
of worker JSON, bind channels to a single launch, bound messages and waits, and kill only
its own guest children on timeout. No password, shell command or worker-selected path in IPC.

1. Allocate a fresh run nonce and separately record guest build, clock mapping and uncertainty,
   expected process generation, operation plan, accepted object classes, and pinned inputs.
   Subscribe **before** namespace creation, bookmark the Security channel and establish a
   continuous loss monitor. No machine-wide export. Retain filtered raw records separately.
   Test both success and failure in a different disposable control namespace first.
2. Track process start/end intervals including exit 73, subject SID, logon ID, PID,
   thread, operation, path class, requested mask, creation disposition, sharing, status,
   descriptor policy, parent ID, object ID and open-to-close epoch wherever applicable.
   Bind a denial with no handle using unique operation interval, held owner ID, exact
   target and peer intent. Use an operation ticket for that case. Reject ambiguous joins.
   A missing source field needs independent corroboration. Never synthesize it from intent.
3. Keep worker intents and observer receipts independent. Native barrier only releases
   a numbered checkpoint after provider correlation. Do not echo ledger values.
   Keep many raw operations per milestone. Prove every expected operation, detect extra
   objects and validate the raw interval before reducing it to a checkpoint receipt.
   Bind object class to a registry of full volume/file IDs and creation epochs, including
   names reused after unlink. Reconcile every delete, rename and implicit process close.
4. Observe channel clear, wrap, stale bookmarks, subscription errors, gaps in the
   unfiltered cursor, dropped callbacks, queue overflow, session stop, decoder errors,
   events lost, log buffers lost and real-time buffers lost. Filtered record numbers
   need not be consecutive. Zero counters still require positive controls, complete
   pairs, end markers and a witnessed final watermark beyond the last operation.
5. Stop producers, collect exit statuses, run end controls, close custody, drain to
   watermark and seal evidence independently before rollback. Any exception, timeout,
   unknown count, contradictory status, failed cleanup or unmatched record is
   INCONCLUSIVE. Retain unexpected grants as security failures even if coverage failed.
   SHA-256 detects differences against a trusted copy. A collector with write access
   to both data and digest is not an independent witness.

The CLI's comparison omits the synthetic observer and compares ordered operation/status
pairs only. In the guest repeat from identical snapshots with matched synthetic inputs,
same workload and barriers, excluding supplemental probes in the comparison arm.
Keep mandatory isolation and existing auditing. Compare SQLite rows, quick_check,
checkpoint behavior, sidecar generations, exit sequence and cleanup. Document any
observer effect. Comparison alone grants no confidentiality claim.
