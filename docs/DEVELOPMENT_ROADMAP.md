# SandiYudha development roadmap

**Decision requested from independent review** — Can a local operator evaluate one useful approval recommendation with synthetic inputs while Windows storage qualification stays paused? The proposed next engineering milestone is [Track B, F3-A — Manual Approval Review Agent](milestones/F3_A.md). This revision authorizes documentation only.

## Why start with manual review?

An operator deciding whether a request is justified needs to see the requested action, supporting evidence, missing information and risks. A manually supplied synthetic request lets the operator evaluate that recommendation before investing in inbox access, credential custody or deployment. A successful demonstration ends when the operator can independently judge the recommendation.

The [product charter](PRODUCT_CHARTER.md) retains the longer-term vision of a local-first personal agent platform. The first product decision is whether the review helps. Connector availability and platform feature counts do not answer that question.

## What is available on main?

The accepted development starting point is [32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9), the F2-C merge. Earlier review records describe the decisions at their respective revisions. Their restrictions continue to apply.

| Milestone | Delivered scope | Boundary that carries forward |
|---|---|---|
| [F0](milestones/F0.md) | Typed contracts, seven architectural pillars, local CLI and mock demonstration | Host assigns trust and capabilities. Policy denies by default. |
| [F1 through F1-B2](architecture/F1_B2_ACCEPTANCE.md) | Model and privacy gateways, protected synthetic loopback path | Fixed mission only. No live confidential input or external inference. |
| [F2-A](architecture/F2_A_ACCEPTANCE.md) | Durable recovery and exclusive runtime ownership | Retain ownership through cleanup. Never replay uncertain effects. |
| [F2-B](architecture/F2_B_ACCEPTANCE.md) | Foreground scheduling and execution coordination | Scheduling grants no human authority. Preserve occurrence identity and fresh admission. |
| [F2-C](architecture/F2_C_ACCEPTANCE.md) | Action-bound local approval and explicit execution for the synthetic fixture | Approval alone has no effect. SQLite v5 and existing private storage prerequisites remain in force. |

## One coding agent, two tracks

The Product Owner selects one track at a time. Pause the current track, record its exact revision, open findings and review disposition, then explicitly authorize the next scope. No concurrent engineering, background lab campaign or implicit branch integration.

| Track | Current position | Next decision |
|---|---|---|
| A · Security | F2-D0 Phase 2.2 preparation accepted as a resumable checkpoint on `feat/f2d0-windows-storage-security` at [c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6). Paused, unmerged. | Follow the [risk register](security/F2_D0_RISK_REGISTER.md) and [resume checklist](security/F2_D0_RESUME_CHECKLIST.md). Native qualification and application enforcement remain on HOLD. F2-D1 is NO-GO. |
| B · Product | MVP-first roadmap under review on `docs/mvp-first-roadmap` from accepted main. | Review the [F3-A proposal](milestones/F3_A.md). Separate Product Owner authorization is required before implementation. |

Track A retains P22-01 (notification excludes the requested lock), P22-02 (lock released before SQLite) and P22-03 (18 reported versus 19 observed fault scenarios). The independent checkpoint decision covers preparation only. A Track B demonstration cannot close those findings.

## Proposed product sequence

1. **Review the scope.** Confirm who makes the decision, what counts as useful evidence, and which actions must remain impossible. Reject any plan that depends on unqualified persistent storage or new authority.
2. **F3-A, if authorized.** Demonstrate a single manually initiated, synthetic review locally. The operator compares the result with a reference assessment and may disagree. Capture the reasons for errors and omissions using synthetic examples.
3. **Decide from evidence.** Review missed risks, invented facts, inappropriate recommendations and operator feedback. Choose whether to refine the manual experience, stop, or separately propose a broader milestone. No automatic progression to a connector or pilot.
4. **Revisit security before crossing a boundary.** If a use case requires live inputs, sensitive persistence, credentials, delegated identity, external processing or operational effects, stop and seek a new decision. Schedule the necessary security work sequentially. An unresolved prerequisite blocks the affected scope.

## Security dependencies

| Proposed expansion | Prerequisites for a future decision |
|---|---|
| Windows storage enforcement | Isolated qualification VM, trusted guest broker, independent live collector, continuous observation, effective access, atomic sidecar protection, separate-UID POSIX tests, applicable LR-01 through LR-05 evidence and independent review. |
| Credential or session custody | Separate F2-D1 decision after required storage guarantees and credential threat review. No persistent secrets in the MVP. |
| Mailbox, document connector or live data | Data authorization, purpose and retention limits, scoped read access, identity, revocation, qualified storage where required and privacy review. Even read-only access is a separate capability. |
| External inference or action | Separate authorization, protected gateway path, destination and egress controls, auditable action binding, recovery and appropriate human oversight. Existing synthetic acceptance does not transfer. |
| Production or release | Explicit security and operational acceptance for the target platform, deployment, rollback and support. Merge and activation require their own decisions. |

## Longer-term backlog

These items retain their planning context without committed dates or implementation authorization.

- **F2.1 and F2.2** — Multi-source knowledge, retrieval and deep research. These labels are distinct from F2-D0 engineering phases 2.1 and 2.2.
- **Later F3** — Reconsider generic email review and an approved read-only connector after manual review evidence and the relevant security gates.
- **F3.5** — Secure mobile command subject to authenticated ingress, private transport, device revocation, lost-device tests and recovery.
- **F4** — Desktop experience and distribution subject to fresh-machine installation, upgrade, isolation and rollback checks.
- **F5+** — Integration, collaboration and authenticated cross-device workflows subject to explicit security and operational review.
- **Unscheduled** — Multi-model routing, marketplace, workflow designer, analytics, enterprise SSO, compliance reporting and automated testing agents.

[Architecture](ARCHITECTURE.md) · [Security architecture](SECURITY_ARCHITECTURE.md) · [F2-C threat model](architecture/F2_C_THREAT_MODEL.md)
