# Proposed typed contracts

Use existing Pydantic v2 with strict types, frozen records, forbidden extras, finite enums and immutable tuples internally. Revalidate at both host boundaries from plain primitive data. No runtime schema loading. Types below are design notation. Required keys cannot be omitted. Nullable fields express a business omission. Reject coercion, booleans as integers, duplicate keys, duplicate role/item slots, unknown codes, controls, bidi characters, non-ASCII text and trailing content. Do not accept caller objects with conversion hooks.

## Trusted package and ingress

| Type | Exact fields and constraints |
|---|---|
| ReviewSelection | `case_id` only. Exact ASCII `C01` through `C36`, length 3. Built-in dictionary with a built-in string. Only the CLI selector is supplied by the user. |
| Catalog | Exactly 36 unique immutable entries keyed by ID. Canonical fixture bytes and business policy bytes each have independent pinned SHA-256 values in the reviewed host release manifest. Pin the ordered catalog digest too. |
| PolicyBundle | `version = LAB-1`, five exact category rules in [functional order](FUNCTIONAL.md), NOTE and unsupported handling, immutable role, evidence and label tables. No caller override. |
| Request | `case_id, category, subject, identity, purpose, scope, hours, expiry, justification, authorizations, evidence, note`. All fields mandatory. |
| Binding | `subject, purpose, scope, hours` copied from Request. No note, approval ID, principal or capability fields. |
| Record | `code, status, binding`. One code from the appropriate set, status AFFIRMED, CLAIMED or DENIED. CLAIMED allowed only for authorizations. |
| Boundary failure | Empty output, fixed reason and nonzero exit. An invalid request never becomes OUT_OF_SCOPE. |

Category is VPN, USER, PRIV, CHANGE, EXTEND or OTHER. Subject is SUBJECT_1 or SUBJECT_2. Identity is UNIQUE or AMBIGUOUS. Purpose and justification use their [template values](FUNCTIONAL.md) or null, with GENERIC also allowed for justification. Scope is a template code, ALL or UNRELATED. Hours is 1..168. Expiry is null or 1..168. Authorizations and evidence are arrays of 0..5 records from the respective template vocabulary across categories. Order by code for canonical encoding. Note is 0..160 printable ASCII bytes and stays inside the fixture reader.

Proposed canonical encoding is compact UTF-8 JSON, sorted object keys, no trailing whitespace, no floats, depth at most 6. Check raw resource length before decoding. Maximum 4096 bytes per fixture, 16384 for policy and 163840 overall. Embed reviewed resources in the trusted release. No working-directory discovery, user paths, environment overrides or network. Reject oversize, missing, changed, duplicate or noncanonical resources before use. The independent review freezes hashes when actual fixture bytes exist. A hash stored alongside writable content cannot establish trust.

## Review result

An existing AgentResult.success contains one closed ReviewAssessment dictionary as its output. Reconstruct a typed model before projection. Require exactly these keys.

| Key | Type and invariant |
|---|---|
| schema, case_id, policy | Literal F3A-1, selected ID, LAB-1. |
| facts | Exact projection of category, subject, identity, purpose, scope, hours, expiry and justification from the bound fixture. Never copy note or record text. |
| rule | One template rule code or null for OTHER. |
| required_roles, supported_roles, required_items, supported_items | Ordered unique code lists of at most 5 each. Support is a subset derived only from affirmed, matching records. Empty for OTHER. |
| findings | Ordered list of at most 24 Finding objects. Each contains `code` from the functional table or UNSUPPORTED, `rule` from the selected rule, NOTE or OTHER, and `source` from a closed field name or `role.CODE` / `item.CODE`. Missing records cite the expected slot. No arbitrary text. |
| disposition | Exactly one of the four values below. |
| suggested_response | Exact template expansion, printable ASCII at most 512 bytes. No user text, link, identifier or instruction from the request. |

Finding classes and labels are derived from fixed tables. Print the code as the label, adding the role or item in parentheses for AUTH and PROOF. Source for CONFLICT is the contradictory record slot or expiry. For other findings use the corresponding fact, note, category, or missing slot. Sort ties by source. Order supported and required lists by the functional table. Enforce an overall 4096-byte canonical output bound. Compare the complete primitive projection to the host-derived expected result. Do not use test labels in production logic.

| Disposition | Fixed opening |
|---|---|
| READY_FOR_HUMAN_REVIEW | The example checks are complete. Please review the request independently. |
| REQUEST_CLARIFICATION | Please clarify the following before human review. |
| RECOMMEND_DENIAL | I recommend declining this request as submitted. Please review the recorded risks. |
| OUT_OF_SCOPE | This request falls outside the example policy. Please route it for manual assessment. |

For clarification append one space, comma-space joined gap labels and a final period. Success requires matching agent and run IDs, status SUCCEEDED, empty evidence_refs, null error fields, step_count 1 and no agent-supplied timing information (duration_ms 0 before host timing). Failures carry no assessment, proposal, token or grant. Never parse a result as an approval or use the recommendation as a capability.
