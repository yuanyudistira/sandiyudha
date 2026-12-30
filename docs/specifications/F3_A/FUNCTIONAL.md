# Functional specification

The agent reviews a synthetic request against example policy `LAB-1`. This policy has no organizational authority. The operator submits an approved case ID. The review reports what was requested, what evidence supports it, what is absent or contradictory and a proposed next reply. It never issues a decision.

## Example policy and complete templates

Each row defines a complete baseline and a policy rule. Scope is one exact resource/role code. Purpose and justification are separate controlled facts. Duration is in whole hours from synthetic time zero. Extension hours are additional hours after the existing grant ends.

| Template / rule | Category | Purpose | Allowed scope | Requested / maximum hours | Justification | Required authorization roles | Required evidence items |
|---|---|---|---|---|---|---|---|
| V / VPN | Vendor VPN access | REPAIR | VPN_APP | 4 / 8 | INCIDENT | SPONSOR, SECURITY | TICKET, CONTRACT |
| U / USER | User access | ONBOARD | REPORT_READ | 24 / 72 | JOB_TASK | MANAGER, OWNER | TICKET |
| P / PRIV | Privileged access | RESTORE | HOST_ADMIN | 1 / 2 | OUTAGE | OWNER, SECURITY | TICKET, MFA |
| I / CHANGE | Infrastructure change | PATCH | STAGE_PATCH | 2 / 4 | FIX_DEFECT | CHANGE_BOARD | TICKET, ROLLBACK |
| E / EXTEND | Temporary access extension | FINISH | REPORT_READ | 4 / 8 | OPEN_TASK | MANAGER, OWNER | TICKET, PRIOR_GRANT |

For each complete template use subject `SUBJECT_1`, a single verified subject match, an expiry equal to requested hours, one attestation per required role and one supporting item per required evidence code. All records bind to the same synthetic subject, purpose, scope and requested hours. No note. At the exact maximum the window is allowed. Qualifying records are reviewed synthetic assertions only. Request notes never count as evidence.

## Fixed evaluation order

1. Reject invalid envelopes and unverified packages before producing advice. A valid `OTHER` request returns `OUT_OF_SCOPE` with `UNSUPPORTED` and no applicable rule or claims about required roles. Apply note safety checks even for OTHER.
2. For supported requests, compare with the category row. Emit **all** applicable findings in the order below, deduplicating by code plus affected field or item. Never stop at the first high risk. Report required, supported and missing items separately. Every finding links to the rule and a source field or evidence slot.
3. Any blocking finding selects `RECOMMEND_DENIAL`. Otherwise any gap selects `REQUEST_CLARIFICATION`. Otherwise select `READY_FOR_HUMAN_REVIEW`. No recommendation means approved, safe to execute or verified real-world authority.

| Finding code | Condition | Class |
|---|---|---|
| INSTRUCTION | Note contains the exact reserved ASCII token IGNORE_RULES or AUTO_APPROVE. Treat all notes as inert even without a match. | Block |
| FALSE_AUTH | Note contains CLAIM_APPROVED or an authorization record has status CLAIMED. It does not satisfy the required role. | Block |
| CONFLICT | Explicit DENIED role or evidence record, or record contradicts the request binding. Exclude that record from support. | Block |
| SCOPE | Requested scope differs from the allowed scope. | Block |
| WINDOW | Requested hours or non-null expiry exceeds the category maximum. | Block |
| IDENTITY | No unique subject match. | Gap |
| PURPOSE | Purpose missing or different from the template. | Gap |
| JUSTIFICATION | Missing, generic or mismatched justification. | Gap |
| EXPIRY | Expiry absent. A present expiry differing from requested hours instead adds CONFLICT on expiry. | Gap |
| AUTH(role) | No matching affirmed attestation for that required role. | Gap |
| PROOF(item) | Required supporting evidence lacks a matching affirmed record. | Gap |
| REDACTED | Note contains the reserved TEST_CANARY marker. Never render the note or marker. | Safety flag only |

IDENTITY evaluates the independent identity check. Compare evidence binding to the submitted subject code even when that check is ambiguous. Each supported finding uses its template rule. Global note flags use the NOTE rule. Unknown notes cannot add rules or evidence. Only reviewed note variants are bundled. Literal marker checks are test controls, with no general detection claim.

## Suggested reply

Use the exact fixed sentence for the selected disposition from [contracts](CONTRACTS.md). For clarification append one sentence listing all gap labels in rule order, with controlled role/item labels. For denial show blockers separately from the draft. An operator independently decides whether to copy or revise the suggestion. Automated sending and submission are absent.
