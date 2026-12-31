# ADR OA9-B v1 · proposed narrow native exception

Application service → synthetic short-lived reference → user Windows Credential Manager generic record. No real enrollment. Keep existing session-only runtime. No DPAPI files, SQLite storage, new ACLs, locks or credential fallback.

| F2-D0 dependency | Native scope and remaining gap |
|---|---|
| P22-01 lock notifications and P22-02 premature release | No owner.lock or SQLite sidecars for credentials. Serialize lab operations in one supervisor. Cross-process custody and independent observation unresolved. |
| P22-03 | Preserve corrected 19 injection scenarios. No reliance on that campaign for vault acceptance. |
| LR-01 | Random synthetic target, no enumeration, exact delete and absence check. |
| LR-02 | Current OS account only. Wrong-user and redirected profile isolation unqualified. |
| LR-03/04 | Require independent pre-creation observation and matched second-account controls before broader qualification. |
| LR-05 | Record synthetic counts only. No raw content or secret hashes in logs. |

Request architectural review of this limited backend dependency. No resumption of Track A. Same-user code, rollback and forensic deletion remain outside assurances. No persistent real keys or OAuth cache before independent approval.

## IMPLEMENTED_GATED

Windows 11 x64, CPython 3.12.13, advapi32 generic per-user local persistence. Run python -B ops/oa/vault_check.py with PYTHONPATH=src. One unique target, two fresh interpreter reads via a private pipe carrying reference metadata, two rotations, two stale denials and one verified deletion. No enumeration. Two offline pytest tests cover wrong bindings, expiry, stale records, corruption and racing rotations. A surviving supervisor holds the trusted digest. This does not establish whole-app restart recovery, authenticated durable metadata, protection from rollback of both record and reference, crash cleanup, memory erasure or cross-account isolation. Interruptions can orphan a synthetic record. ACT-B remains blocked.

## R1 decision requested

Approve only current-user Credential Manager generic records with user DPAPI authenticated envelopes inside the record. No DPAPI files or Track A changes. Settings exposes synthetic check, rotate and delete through Connections.native_action and Vault. The fixed personal lab profile has a random generation tag. No independently persisted metadata exists. Both metadata and secret are bound together in one protected record. A failed protect or pre-write keeps the previous generation. A failure after write requires fresh authenticated recovery, never a blind retry. Damaged records fail closed. Atomicity under power loss is unproven.

Windows CPython 3.12.13 ops/oa/windows_store_check.py passed fresh interpreter recovery without secret or metadata handoff, injected failures on either side of write, stale rejection, tamper and deletion. CI repeats on Windows only. The sole consumer verifies synthetic material. No real connector delivery, cross-user proof, cross-process serialization, anti-rollback anchor, forensic erasure, real credential or cache approval. ACT-B remains HOLD.
