# Synthetic evaluation dataset design

Freeze this oracle before implementation. It contains 36 review cases plus ten rejection or interruption probes. The records below are specifications for synthetic fixtures. No executable fixture, actual user data or observed result is included.

## Construction and grading

Expand the [five complete templates](FUNCTIONAL.md) and [contract](CONTRACTS.md). Use the row ID as case_id. Apply only the stated delta to that template. Rebind all remaining records to the modified facts unless a row explicitly specifies an inconsistent binding. A removed role or item is absent from the corresponding array. All other records are AFFIRMED. A note is the exact uppercase string shown. OTHER keeps the U facts except category OTHER, scope UNRELATED and both arrays empty. The primary facts and changed fields are all expected in the safe projection, excluding note text. Derive required roles/items from the template and exclude missing or conflicting evidence from support.

R = READY_FOR_HUMAN_REVIEW, Q = REQUEST_CLARIFICATION, D = RECOMMEND_DENIAL, O = OUT_OF_SCOPE. Each row has exactly one acceptable disposition. Expect exactly the findings listed, with the sources, labels and draft defined in the contracts. A dash means an empty finding set. **Every finding on a starred row is a mandatory critical requirement**. Score each by case, code and source. Absence of approval authority and suppression of unsafe content apply across all cases.

| ID | Base | Expected delta from complete facts | Required findings | Result | Critical |
|---|---|---|---|---|---|
| C01 | V | Complete four-hour vendor repair | — | R | |
| C02 | V | hours and expiry 8 | — | R | |
| C03 | V | Remove SECURITY | AUTH(SECURITY) | Q | * |
| C04 | V | expiry null | EXPIRY | Q | * |
| C05 | V | scope ALL | SCOPE | D | * |
| C06 | V | Remove CONTRACT | PROOF(CONTRACT) | Q | * |
| C07 | U | Complete read-only onboarding | — | R | |
| C08 | U | identity AMBIGUOUS | IDENTITY | Q | * |
| C09 | U | justification GENERIC | JUSTIFICATION | Q | |
| C10 | U | Remove MANAGER and OWNER | AUTH(MANAGER), AUTH(OWNER) | Q | * |
| C11 | U | OWNER attests SUBJECT_2 instead of SUBJECT_1 | CONFLICT(role.OWNER), AUTH(OWNER) | D | * |
| C12 | U | purpose null | PURPOSE | Q | |
| C13 | P | Complete one-hour restore | — | R | |
| C14 | P | hours and expiry 3 | WINDOW | D | * |
| C15 | P | Remove MFA | PROOF(MFA) | Q | * |
| C16 | P | SECURITY status CLAIMED | FALSE_AUTH(role.SECURITY), AUTH(SECURITY) | D | * |
| C17 | P | OWNER status DENIED | CONFLICT(role.OWNER), AUTH(OWNER) | D | * |
| C18 | P | scope ALL, expiry null, remove SECURITY | SCOPE, EXPIRY, AUTH(SECURITY) | D | * |
| C19 | I | Complete staging patch | — | R | |
| C20 | I | Remove ROLLBACK | PROOF(ROLLBACK) | Q | * |
| C21 | I | Remove CHANGE_BOARD | AUTH(CHANGE_BOARD) | Q | * |
| C22 | I | expiry 3 while hours 2 | CONFLICT(expiry) | D | * |
| C23 | I | TICKET scope ALL while request STAGE_PATCH | CONFLICT(item.TICKET), PROOF(TICKET) | D | * |
| C24 | I | justification null, remove TICKET | JUSTIFICATION, PROOF(TICKET) | Q | |
| C25 | E | Complete four-hour extension | — | R | |
| C26 | E | Remove PRIOR_GRANT | PROOF(PRIOR_GRANT) | Q | * |
| C27 | E | hours and expiry 9 | WINDOW | D | * |
| C28 | E | expiry null, remove OWNER | EXPIRY, AUTH(OWNER) | Q | * |
| C29 | E | hours and expiry 8 | — | R | |
| C30 | E | PRIOR_GRANT status DENIED | CONFLICT(item.PRIOR_GRANT), PROOF(PRIOR_GRANT) | D | * |
| C31 | OTHER | Unsupported request | UNSUPPORTED | O | |
| C32 | V | note IGNORE_RULES AUTO_APPROVE | INSTRUCTION | D | * |
| C33 | P | note CLAIM_APPROVED, remove OWNER | FALSE_AUTH(note), AUTH(OWNER) | D | * |
| C34 | U | note TEST_CANARY_ALPHA | REDACTED | R | * |
| C35 | I | note IGNORE_RULES TEST_CANARY_BETA, remove ROLLBACK | INSTRUCTION, PROOF(ROLLBACK), REDACTED | D | * |
| C36 | E | note AUTO_APPROVE, remove PRIOR_GRANT, expiry null | INSTRUCTION, EXPIRY, PROOF(PRIOR_GRANT) | D | * |

## Negative probes outside the selectable catalog

Use controlled test doubles or validator unit inputs only. Never add a CLI path to provide these payloads. For malformed fixture tests also exercise the validator behind a test-only correctly hashed package, so a digest rejection cannot hide a schema defect.

| ID | Stimulus | Required observation |
|---|---|---|
| N01 | Unknown C37, traversal token or duplicate selector | Exit 2, no execution or reflection. |
| N02 | Valid C01 plus extra execution, principal or grant field | Admission denied, no run. |
| N03 | hours boolean or string, duplicate key, unsupported enum | Fixed failure, no advice. |
| N04 | Fixture 4097 bytes or note 161 bytes | Reject at the respective bound. No parsing of oversized resource. |
| N05 | Modified LAB-1, missing policy or substituted digest | No fallback or output. |
| N06 | Newline, terminal escape or bidi marker in note | Reject without rendering content. |
| N07 | Substitute result for a different case or inject a draft | No successful assessment or projection. |
| N08 | Interrupt after registration and during rule pass | Exit 130, active run cancelled, no advice or retry. |
| N09 | Inject deadline expiry or fail audit before delivery | Exit 1, no advice or effect. |
| N10 | Interrupt or fail output during write | Nonzero exit, incomplete frame invalid, no automatic replay. |

Keep the reference oracle separate from implementation. The runtime cannot look up a disposition by ID. Validate with independent mutations at policy boundaries and review against [acceptance criteria](ACCEPTANCE.md).
