# Dependency and residual-risk register

The [milestone matrix](../../architecture/MILESTONE_DEPENDENCIES.md) governs expansion. F3-A depends on the accepted F2-C host and its restricted local assumptions. It requires no persistent request state, live model, credentials, network access or Track A completion. Track A remains paused under its [unchanged risk register](../../security/F2_D0_RISK_REGISTER.md).

| ID | Residual risk or dependency | Required decision or evidence |
|---|---|---|
| A01 | Example access rules and thresholds have no organizational authority. A user could misread READY as approval. | Product Owner reviews category rules, evidence roles, advice warning and drafts. Test operator understanding. Never connect output to approval APIs. |
| A02 | Hash pinning depends on trusted distribution. Synthetic fixtures can give a misleading impression of policy coverage. | Reviewer verifies release provenance, exact data and oracle before coding. Limit claims to that set. |
| A03 | Pure-rule recomputation shares errors with the agent. Literal markers do not recognize arbitrary attacks. | Independent expected labels and mutation tests. Any broader input needs new admission, privacy and threat review. |
| A04 | Local Python code is trusted, cooperative and interruptible. The local principal is not independent human authentication. | Accept only reviewed built-ins, fixed work and single-user operation. Require separate isolation and identity review for other actors. |
| A05 | Terminal scrollback, shell history, manual copying, OS paging and privileged capture exceed application control. Python cannot guarantee memory erasure. | Confirm synthetic-only terminal use. Prohibit arbitrary input and automatic copying. Disclose observer gaps and stop on unbounded persistence. |
| A06 | Audit projections omit some identity fields. A hard process kill may prevent final evidence or truncate display. | Verify host IDs, completion and cleanup. Suppress unverified advice. No resumption. Reopen design if durable evidence is required. |
| A07 | Limited operators, rehearsal and curated examples can bias quality and timing. | Product Owner approves the comparison protocol, reviewers and treatment of invalid trials. Report uncertainty and avoid extrapolation. |
| A08 | Security evidence may require observation beyond available permissions. | Approve a separate contained test plan or leave the gate inconclusive. No implicit privileged collector, security branch resumption or endpoint changes. |

## Implementation disposition and open decisions

The [preflight](PREFLIGHT.md) records conditional authorization. The [implementation evidence](VERIFICATION.md) narrows A02, A03, A06 and A08 for the tested candidate. Independent review remains required. The reference and runtime share a base vocabulary. Missing HOME can trigger local name-service socket attempts at import. Do not generalize observed results to arbitrary environments, untrusted interpreters or Windows storage qualification.

A01, A04, A05 and A07 still require operator understanding, a trusted local environment, terminal hygiene and human evidence. The actual benefit, judgment quality and review time remain unmeasured. The [automated proxy](EVALUATION.md) is sensitive to presentation changes and can reward memorization of the finite examples. Repetition detects instability, not generalization. Process latency depends on interpreter startup, caches and runner load. Human evaluation is DEFERRED pending the [proposed governance change](EVALUATION_AMENDMENT.md). Independent observation samples separate runs and does not prove all possible credential or native access paths. The [original RM mapping](../../DEVELOPMENT_STATUS.md#original-roadmap-findings) is recorded. Prior exposure to demonstrated cases can bias both arms of the operator trial. No permission for arbitrary text, external services, credentials, F3-B, merge or production use.
