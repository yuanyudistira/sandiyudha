# SandiYudha development roadmap

[F3–F5 R2](architecture/F3_F5_ACCEPTANCE.md) is accepted within its restricted synthetic boundary. The [gateway-first decision](architecture/OA_ACCEPTANCE.md) supersedes the earlier local inference priority. Review the [current authorization](DEVELOPMENT_STATUS.md) before work. The [product roadmap](PRODUCT_ROADMAP.md) owns outcomes and priorities. This document records engineering sequence and inherited commitments.

## Accepted engineering scope

The accepted development starting point is [32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9), the F2-C merge. Earlier review records describe the decisions at their respective revisions. Their restrictions continue to apply.

| Milestone | Delivered scope | Boundary that carries forward |
|---|---|---|
| [F0](milestones/F0.md) | Typed contracts, seven architectural pillars, local CLI and mock demonstration | Host assigns trust and capabilities. Policy denies by default. |
| [F1 through F1-B2](architecture/F1_B2_ACCEPTANCE.md) | Model and privacy gateways, protected synthetic loopback path | Fixed mission only. No live confidential input or external inference. |
| [F2-A](architecture/F2_A_ACCEPTANCE.md) | Durable recovery and exclusive runtime ownership | Retain ownership through cleanup. Never replay uncertain effects. |
| [F2-B](architecture/F2_B_ACCEPTANCE.md) | Foreground scheduling and execution coordination | Scheduling grants no human authority. Preserve occurrence identity and fresh admission. |
| [F2-C](architecture/F2_C_ACCEPTANCE.md) | Action-bound local approval and explicit execution for the synthetic fixture | Approval alone has no effect. SQLite v5 and existing private storage prerequisites remain in force. |
| [F3-A](architecture/F3_A_ACCEPTANCE.md) | Deterministic review of 36 synthetic cases and automated comparison with the independent oracle | Advisory output only. Human evaluation deferred. A new source tree requires a separately reviewed benchmark strategy. |
| [F3–F5 R2](architecture/F3_F5_ACCEPTANCE.md) | Bilingual manual review, simulated sources, local commands, desktop and coordinated daily briefing | Mock only. Closed vocabulary, advisory output, cooperative cancellation and an ephemeral five-minute session. |

## OA8 sequence

Review shared session services and startup first, then terminal and identity fixtures, followed by build evidence. Each increment requires separate acceptance and authorization before integration. Prioritize measured workflow quality, qualified secure storage and independent network evidence. See the [assessment](reviews/OA8_READINESS.md).

## Historical engineering sequence

1. **Accepted F3-A.** Preserve the frozen benchmark, negative controls and independent observation. Keep the [human protocol](MVP_STRATEGY.md) for later use.
2. **Accepted F3–F5.** Retain the 60-case corpus, scoped observation, supervisor integrity tests and [residual risks](reviews/F3_F5_R1_RISKS.md).
3. **OA5–OA7.** After PR #10 verification, build local extraction and reviewed payload previews, then session-based desktop workflows and finally hybrid routing and governed Kiro contracts. Each milestone requires independent acceptance. External expansion requires separate approval.
4. **Connected and proactive use, by separate decisions.** Place connector authorization before retrieval and eligibility, cancellation and recovery tests before scheduling. Revisit [security dependencies](architecture/MILESTONE_DEPENDENCIES.md) whenever the data, identity, storage, network or effect boundary changes.
5. **Switch tracks explicitly.** Use the [single-agent handoff](DEVELOPER_WORKFLOW.md). Never fold paused infrastructure into a product change.

## Technical backlog preserved across roadmap revisions

This reconciles the [original roadmap](https://github.com/yuanyudistira/sandiyudha/blob/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9/docs/DEVELOPMENT_ROADMAP.md) with [Revision 1](https://github.com/yuanyudistira/sandiyudha/blob/3e71a8efd1b694944d52e32bf9d9cfbd49171ab7/docs/DEVELOPMENT_ROADMAP.md). Milestone records retain historical deliverables, exclusions and review decisions. Deferred work has no committed date.

| Area | Retained work and decision |
|---|---|
| Foundation and privacy | Keep [F0](milestones/F0.md) contracts, tests, ADRs and mock demo. Preserve protected loopback, privacy minimization, restoration, cleanup and sanitized-only egress tests. Credential storage design, network isolation tests and egress enforcement remain open. |
| F2 | Preserve recovery, exclusive ownership, scheduling, idempotency, human approval controls and security audits. F2-D0 and the credential/session broker remain distinct. See [checkpoint](security/F2_D0_RISK_REGISTER.md). |
| F3 | Manual approval review comes first. Retain synthetic generic email review, human review workflow, future approval integration with explicit authority separation and an independently approved read-only email connector. No automatic approval. |
| Knowledge | Retain multi-source retrieval and deep research. F2.1 and F2.2 are distinct from the F2-D0 engineering phases. |
| F3.5 | Keep responsive web UI, loopback HTTP API, authenticated ingress, private VPN documentation (Tailscale Serve candidate), submission, status, cancellation and separately gated limited remote approvals. Retain all [remote controls](architecture/MILESTONE_DEPENDENCIES.md). |
| F4 | Desktop UI framework, packaging, installer, uninstall, trusted agent catalog, update mechanism, fresh-laptop pilot, version isolation and upgrade/rollback. |
| F5+ | Private agent adapters, local multi-agent workflows and authenticated cross-device agent transport require operational and security acceptance. |
| Unscheduled | Multi-model routing, agent marketplace, workflow designer, advanced analytics, enterprise SSO, compliance reporting and automated testing agents. |

Working vertical slices, milestone security reviews and explicit production-data approval remain mandatory. The historical F0 exclusions do not grant later permissions.

[Architecture](ARCHITECTURE.md) · [Security architecture](SECURITY_ARCHITECTURE.md) · [F2-C threat model](architecture/F2_C_THREAT_MODEL.md)
