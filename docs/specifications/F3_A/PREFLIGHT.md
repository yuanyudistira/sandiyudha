# Implementation preflight

Roadmap Revision 2 accepted. Independent architecture review gave a conditional GO for restricted synthetic implementation only. Track B uses `feat/f3a-manual-approval-review` from e2644149d3364b01b43c82b5daacdab8e04ca6e7, after f8cab1ec925ed8e7e653a3128e68317a45580a58. Verified the documentation-only ancestry from 32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9 and the unchanged Track A checkpoint c93ebd921986b7d0c3d2d739f2031fc4f03e14f6. All eleven reviewed specification files matched.

| Condition | Resolution within existing design |
|---|---|
| FA-01 | Reserve both ID and profile. Require both, sealed host composition, fixed goal and selector, no grants, caller limits or alternate execution. |
| FA-02 | Compare exact primitive shape, types, bounds, run identity and complete expected projection before success. Rebuild a clean result. No caller serialization hooks. |
| FA-03 | Preserve shared MissionService. Require observed terminal audit before successful review transition. Fail closed on silent drops, errors or interrupts. Remove review registrations on every exit. Keep delivery separate from mission outcome. |
| FA-04 | Freeze sorted resource bytes, independent test-only oracle and hashes before rule implementation. Use independently chosen mutations. No disposition data in runtime catalog. |
| FA-05 | For OTHER, inspect the note first. Return OUT_OF_SCOPE with UNSUPPORTED followed by INSTRUCTION, FALSE_AUTH and REDACTED when applicable, in that order. Unknown instructions are inert, unrecognized text has no authority, no evidence is credited, and the fixed routing response is unchanged. These flags never select denial for OTHER. |

No architectural expansion. Closed inputs, memory only and local advice remain mandatory. No new credentials, dependencies, migration, remote inference or activation.
