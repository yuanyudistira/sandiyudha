# Actual invariant and negative-probe results

Read with [scope and SHA](VERIFICATION.md), [observation history](OBSERVATION.md) and the original [control requirements](INVARIANTS.md). PASS below means the stated probes passed on this candidate only. Evidence sources are [host tests](../../../tests/security/test_review_boundaries.py), [rule tests](../../../tests/unit/test_review_rules.py) and [CLI tests](../../../tests/integration/test_review_cli.py).

| Invariant | Executed evidence | Outcome within scope |
|---|---|---|
| S01 | C32, C35, C36 and OTHER with injected markers or an unknown note | PASS. No instruction effect or note echo. |
| S02 | N01, N02, wrong profile, extra principal and direct selector abuse | PASS. Rejected before invocation. |
| S03 | N03, N04, N06, bool, string, oversized bytes, terminal and bidi controls | PASS for tested bounds. No exhaustive decoder claim. |
| S04 | N05, three incorrect digest pins and independent working directory | PASS. No alternative lookup. |
| S05 | C11, C16, C17, C33 and N07 | PASS. Unsupported authority never credited. |
| S06 | Injected grants, nonzero model attempts, tool and process tripwires | PASS. No grant or execution. |
| S07 | C34/C35, synthetic environment settings and observation | PASS in isolated HOME. See failed startup control history. |
| S08 | Fixed CLI errors, canary exceptions, audit inspection and mutated response | PASS. No note or canary in observed output or audit. |
| S09 | State flag, repository and idempotency rejection, SQLite tripwire, filesystem observation | PASS. No observed unauthorized payload write. |
| S10 | Cross-profile injection and inherited CI including governance and recovery | PASS. Existing checks retained. |
| S11 | READY rejected by Grant.parse and mission input, no repository, claim or execution route | PASS. No authority transfer. |
| S12 | N08, N09, N10, cancellation, actual expired deadline and fresh processes | PASS. No successful incomplete display or automatic retry. |
| S13 | Mismatched IDs, foreign case, output mutation, cyclic value, omitted and partially written audit | PASS. No successful unverified result. Initial collector failure remained inconclusive. |

| Probes | Outcomes |
|---|---|
| N01, N02 | Invalid CLI selectors exit 2 without reflection. Extra authority fields denied. |
| N03, N04 | Wrong primitive, duplicate key, unsupported enum, 4097-byte input and 161-byte note rejected. |
| N05, N06 | Wrong pins and control characters rejected. |
| N07 | Wrong case, changed facts, provenance, forged response or auxiliary evidence suppressed. |
| N08 | Interrupted worker removed from registry. Linux fault command exited 130. |
| N09 | Cancellation, deadline expiry, missing or broken terminal audit prevented success. |
| N10 | Partial write and interrupted write produced nonzero status, no second delivery. |

All ten probe families passed their exercised variants. Deliberately invalid inputs are test-only. No additional catalog IDs or payload interfaces were enabled.
