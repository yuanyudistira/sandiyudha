# SandiYudha OA1–OA4 — Architecture review and merge approval request

**Decision requested** — Approve integration into `main` as a restricted synthetic Personal Review Assistant, or identify the changes required before approval. This request covers the current implementation. A broader input policy, production activation and operational automation require separate decisions.

## OA-R1 review update

The independent review of `cd224b697829ea2563d0a2a5c98461a421742f29` requested changes. [OA-R1](OA_R1.md) documents the remediation, operating limits, test scope, remaining risks and OA5 proposal. The earlier evidence below remains tied to its original revision. Integration approval is pending.

## Review scope

| Reference | Revision |
|---|---|
| Accepted main | `e878c081489419af8fa1f05a090e3491c6c5580d` |
| Previous consolidated OA candidate | `f879445bf8191112aaa2f7ecdf175c5294db9462` |
| Previous architecture handoff | `6c8950a6d89f1344b75e192486113e62542f2110` |
| Connectivity and one-call diagnostics | `2f901ed` |
| Conditional Access exercise | `288432c` |
| Workspace implementation | `5b154bdc5e232a0dd4d412179eb296d41e771174` |
| Application tree | `00759878c9566c1b4cdacc39132b1f926490d64e` |
| Paused Track A | `c93ebd921986b7d0c3d2d739f2031fc4f03e14f6` |

The proposed branch is `feat/oa-ca-review-draft`. The document commit follows the implementation. Check the actual pull-request head and the associated workflow runs before deciding. The application lock, SDK pin, SQLite v5, F3-A oracles and R1 corpus remain unchanged. The [earlier report](OA1_OA4_CONSOLIDATED_REVIEW.md) preserves original evidence, including the earlier blocked status for paid inference. The [architecture handoff](OA_ARCHITECT_HANDOFF.md) records the unresolved decisions.

## Evidence from the Windows lab

| Exercise | Observed result | Evidence boundary |
|---|---|---|
| N005 simulation | LAB-1 returned `WINDOW` and `CONFLICT`. The original Windows UI displayed advisory denial. | The offline upstream used fixture answers. Tokens and charges displayed there were synthetic. |
| N005 personal session | The initial request failed. An offline reproduction identified a DNS filter rejecting the byte hostname passed by AnyIO. The repair accepted the exact approved hostname on port 443 and rejected other hosts and ports. | The subsequent paid N005 result is unconfirmed. No additional success or billing claim is made. |
| CA-01 live exercise | The owner authorized one synthetic call. The monitored launcher reached the draft window after validation and proxy shutdown. The owner reported seeing the answer. A later click on Review replaced it with a gateway error. | One successful application delivery was observed. The exact answer, provider billing and complete network record were not retained. The test covers one constrained Indonesian draft. |
| Long-running workspace | The owner entered the key once. The proxy was observed listening on loopback and the new Tk window opened. A pasted request outside the allowlist was blocked before transmission. | The running workspace and its denial boundary were observed. A successful paid review in this particular workspace was not independently established. |
| Local tests on the implementation | 69 selected tests passed, including 40 OA tests and 29 desktop, host and supervisor tests. Ruff lint and format checks passed. | Local Tk testing used a stub transport to check custom input, an approved review, duplicate display and shutdown. |

The earlier [OA regression evidence](OA1_OA4_CONSOLIDATED_REVIEW.md) includes 36/36 F3-A cases, 39/39 critical findings, 60/60 R1 cases and 35/35 risks. The 100-case replay used canned upstream responses. It provides no measurement of real model accuracy. Human productivity remains **NOT MEASURED**.

## Architecture and trust boundaries

1. [PowerShell launcher](../../ops/oa/Start-Assistant.ps1) accepts the provider key through a hidden session prompt. The host passes it to the isolated proxy through stdin. The host uses a separate random session token. The administrative key stays inside the database-free proxy. No persistent credential custody or same-user isolation is claimed.
2. [Workspace](../../src/sandiyudha/operational/workspace.py) offers separate local and OpenAI buttons. The current cloud set is CA-01, N001–N100 and D1–D4. Newly typed text must match an approved string exactly to use OpenAI. The [local path](../../src/sandiyudha/operational/conditional_access.py) handles limited Conditional Access phrasing and the existing synthetic grammar. Its rules reject identifiers and unsupported inputs. The drop-down label can remain selected after editing, so reviewers should verify the actual text.
3. [Host and mission](../../src/sandiyudha/operational/mission.py) use the existing MissionService lifecycle, a single model operation, zero tool grants and SandiRaksa checks. [CA-01](../../src/sandiyudha/operational/conditional_access.py) uses a fixed case and tightly constrained wording. Its validator enforces two users, eight hours, Report-only and a human decision before activation. No policy action is performed.
4. [Ingress](../../ops/oa/ingress.py) checks the authenticated request and digest, binds the schema and reserves each distinct attempt once. [Transport](../../ops/oa/transport.py) restricts outbound POSTs to the pinned OpenAI endpoint and model, checks TLS and rejects unsupported data. A completed draft is cached in memory for that window. Repeating a successful case returns the cached answer.
5. The long-running workspace has no five-minute expiry. Close or Emergency stop revokes the session, clears cached drafts and closes the proxy control pipe. A cancellation cannot retract an already transmitted request. [Observation](../../ops/oa/Observe-N005.ps1) samples owned TCP connections after readiness. It can miss short connections and does not cover the entire startup interval.

The owner authorized a single bounded workspace session with up to 105 requests, 512 output tokens each and an estimated USD 0.25 ceiling. Reservations of USD 0.002 per attempt total USD 0.21 at the request limit. The counter resets on restart. Provider charges require separate billing evidence.

## Decisions required before merge

| ID | Review question | Requested acceptance evidence |
|---|---|---|
| OA-M1 | Is the synthetic-only boundary sufficient for integration? | Confirm the selected corpus, CA-01 payload and schema. Confirm no arbitrary or organizational text reaches OpenAI. The request for testing new free-form text through OpenAI remains open. |
| OA-M2 | Is the current workspace lifecycle acceptable? | Reproduce success, duplicate selection, failed delivery, cancellation, emergency stop, window close and proxy shutdown. Check that the prior draft survives a rejected input and that a failure never appears as a completed review. |
| OA-M3 | Are identity, spend and network controls sufficient for the claimed lab scope? | Review the key handoff, explicit session limits, TLS and endpoint checks. Evaluate sampling gaps and handling of observer loss. Require a separate plan for complete external qualification. |
| OA-M4 | Does CA-01 demonstrate the required product value? | Check the approval boundary and evidence requirements. The prompt supplies a narrow sentence pattern. Evaluate natural-language generalization separately using blinded, independently labelled synthetic cases. |
| OA-M5 | Are the integration checks complete? | Verify the exact head, PR merge candidate, all 16 mandatory jobs, inherited regression and unchanged historical pins. Require a separate owner decision for any merge. |

**Residual limitations.** Network confinement over the full external session, native GUI process observation and protected SDK internals remain inconclusive. The adaptive review of new text needs a separately reviewed privacy and admission design. A useful next test is local extraction of permitted facts, explicit preview of the synthetic projection and independent approval of the outgoing payload before a paid call.

The requested merge scope excludes production data, live connectors, authenticated Kiro, Anthropic activation, office gateways, persistent secrets and Track A. No external messages or actions are delegated to the model. The [operator protocol](OA_OPERATOR.md) and [Kiro assessment](OA_KIRO.md) remain available for follow-up.

**Reviewer response requested** — Record the reviewed SHA, disposition (approve restricted merge, request changes or hold), required evidence and scope exclusions in the pull request.
