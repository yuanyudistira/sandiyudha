# Product roadmap

SandiYudha should help a professional finish a review today and eventually manage a personal digital workforce. Each level must justify itself against the operator's current method on comparable tasks.

## Maturity and independent value

| Level | What the operator gains | Measure against a documented comparison |
|---|---|---|
| 1 · Manual Assistant | Manually submit information and check structured recommendations. F3-A starts with fixture selection. | Median review time and usable recommendations versus unaided review. Track critical omissions separately. |
| 2 · Connected Assistant | Retrieve evidence through approved read-only connectors. | Collection minutes saved per review versus manual collection, with missing and incorrectly sourced evidence counts. |
| 3 · Proactive Assistant | Receive scheduled reviews, briefings, alerts and follow-up recommendations. | Time to identify a due item and missed follow-ups per period versus manually checking the same queue. Count nuisance alerts. |
| 4 · Delegated Digital Worker | Carry out an explicitly authorized action with bounded capabilities, secure credentials and human approval. | Operator minutes per verified completed action versus manual execution, including supervision, correction and recovery. Count unauthorized effects separately. |
| 5 · Digital Workforce | Coordinate specialized agents in authenticated, governed and observable workflows. | Cycle time, handoff errors and rework versus the same workload coordinated manually. Verify attribution at every handoff. |

Record comparator, workload, sample size and quality floor before each trial. Faster completion cannot compensate for a failed security requirement. Level 4 requires a future decision of its own. Neither scheduling nor collaboration implies delegation.

## Accepted synthetic prototype

[F3–F5 R2](architecture/F3_F5_ACCEPTANCE.md) covers bounded manual review in two languages, simulated read-only feeds, local commands, a desktop and a coordinated daily briefing. Operators retain all decisions. Human productivity is NOT MEASURED.

## Proposed milestones

| Milestone | Intended product outcome |
|---|---|
| [F3-A](milestones/F3_A.md) | [Accepted restricted prototype](architecture/F3_A_ACCEPTANCE.md) using deterministic processing of fixed synthetic requests. Human benefit remains unmeasured. |
| F3-B | Approved local inference and first usable Personal Review Assistant. |
| F3-C | Approved read-only connectors and Connected Assistant. |
| F3-D | Scheduled reviews and Proactive Assistant. |
| F2.1 | Multi-source knowledge and retrieval with traceable evidence. |
| F2.2 | Deep Research Agent with verifiable synthesis. |
| F3.5 | Secure Mobile Command for controlled remote interaction. |
| F4 | Desktop experience and distribution. |
| F5+ | Digital workforce and authenticated agent collaboration. |

The proposed outcomes above require separate authorization beyond the accepted synthetic scope. Prioritize [gateway-first review](milestones/OA1_OA4.md) and safe local analysis of unseen synthetic requests before live connectors. OA5 targets grounded facts, OA6 targets usable drafts and measured time savings, and OA7 targets controlled delegation. Revisit the [deferred human trial](specifications/F3_A/EVALUATION_AMENDMENT.md) when approved unseen manual inputs are available. [Security dependencies](architecture/MILESTONE_DEPENDENCIES.md) and [current decisions](DEVELOPMENT_STATUS.md) determine what may proceed.

## Initial agent backlog

| Priority | Agents or capabilities |
|---|---|
| P0 | Approval Review Agent first, then Email Review Agent. Email priority grants no mailbox access. |
| P1 | Meeting and Action Tracker, Entra Message Center Agent. |
| P2 | Security Alert Triage Agent, Knowledge and Research Agent. |
| Deferred | Autonomous remediation, unsupervised privileged actions and production multi-agent collaboration. |

[MVP measurement](MVP_STRATEGY.md) · [Technical backlog](DEVELOPMENT_ROADMAP.md) · [Product charter](PRODUCT_CHARTER.md)
