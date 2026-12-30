# 01 · Architecture proposal, revision 2

**Conditional architecture acceptance · Review draft · Implementation prohibited**

The reviewer accepted the direction of a host-controlled, single-use synthetic broker in principle. This package asks whether the constraints below are sufficient to authorize a later design. All requirements describe proposed acceptance conditions. No milestone, target, ADR, version change or owner choice in this package has been approved.

## Decision requested

1. Treat private Windows storage as a separately verified predecessor. A synthetic fixture does not waive this gate.
2. Keep approval, credential use and effect completion distinct. A human reviews one exact action. MissionService admits a fresh attempt. A fixed local fixture requires a transient synthetic session. The host records what happened even if cleanup fails.
3. Require old runtimes to reject the whole broker store. Submit the separate version proposal in appendix A for decision before any format change. If declined, keep broker execution disabled.
4. Defer persistent custody. A memory-only exercise cannot satisfy the long-term encrypted credential store objective.

## Evidence boundary

| Baseline | Review evidence |
|---|---|
| SandiYudha | Local main 32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9, clean. Historical F2-C approval-pending wording was superseded by merge PR 7. |
| SandiRaksa | Local main f10aee6603b29a872f095dad5259c6aa8de9d824, clean. No changes proposed. |
| Storage | SQLite v5 at the reviewed source. No database opened or migrated. |
| Existing CI | [Main 8/8](https://github.com/yuanyudistira/sandiyudha/actions/runs/52678542740) and [SDK 6/6](https://github.com/yuanyudistira/sandiyudha/actions/runs/52678542890) previously verified on the merge. No new execution evidence. |
| SDK | 1.1.0.dev6 from fb141e1c8e06ad3f216135ec763acc8e86fb743a. Expected wheel SHA-256 fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b. Independent artifact byte comparison remains open after HTTP 403. |

## Architecture and dependencies

Retain the seven-pillar local modular monolith. No new execution service. The existing scheduler may propose and then release the worker. The local CLI reviews, decides and explicitly requests execution. Governance and MissionService alone admit. The Integration Gateway owns a fixed provider and fixture. Knowledge and State preserve the existing authoritative attempt and chained evidence. Host evaluation requires independent receipt and cleanup evidence. Recovery never invokes the provider to reconstruct a session.

No new dependency assumed. A native bridge, SQLite VFS change or new OS library would need separate feasibility, licensing, pinning and maintenance review. Existing synthetic proxy headers, SDK scope keys and privacy mappings remain outside this provider. No production connector, data, browser, external inference, credential import or network listener.

## Review map

| Finding | Primary document | Required evidence before later acceptance |
|---|---|---|
| AR-01 | 02 Windows master specification | Native NTFS security and POSIX regression results |
| AR-02 | 05 State matrix | Ordered race traces and blocked-operation ownership |
| AR-03 | 06 Compatibility and appendix A | Actual legacy executable rejection and unchanged history |
| AR-04 | 03 Broker master specification | Negative interface and leakage checks |
| AR-05 | 06 Recovery matrix | All crash cuts with independent counts and durable projections |
| AR-06 | 08 Verification | Raw reproducible measurements and approved thresholds |

04 records rationale, 07 maps threats to inherited controls, 09 holds pending owner decisions and 10 proposes sequencing. Source references are relative to the [immutable SandiYudha tree](https://github.com/yuanyudistira/sandiyudha/tree/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9). This revision supersedes draft 1 for review only.
