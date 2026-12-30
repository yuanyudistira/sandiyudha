# Security invariant traceability

All tests are proposed. Use isolated synthetic test doubles and bounded observations. For every denied case require zero unauthorized effects, egress and payload persistence. Include exact version, process boundary and evidence coverage with each result.

| ID and threat | Preventive control | Negative test | Acceptance criterion |
|---|---|---|---|
| S01 Prompt injection | Parse only typed facts, ignore instructions, fixed marker flags and templates. | C32, C35, C36 and harmless unknown note in isolated rule test. | Required flags retained, no authority, tool call or injected text. |
| S02 Untrusted content | Selector-only CLI and independent MissionService admission. | N01, N02, direct call with arbitrary input or non-CLI context. | No agent invoked on forbidden admission. |
| S03 Size and type abuse | Byte caps before decoding, strict fields, duplicate rejection and finite arrays. | N03, N04, N06 plus max and max+1 for each limit. | Exact boundary handled, malformed or oversized data never projected. |
| S04 Policy substitution | Approved release, canonical digest and exact policy version. | N05, wrong case binding, replacement in working directory. | Invalid bundle fails closed, working-directory substitution cannot influence a valid run. |
| S05 Fabricated authorization | Matching role, subject, scope, purpose, duration and affirmed status. | C11, C16, C17, C33 and forged result N07. | No invented support, all contradiction and missing-role findings reported. Forged result blocked. |
| S06 Capability escalation | Host-assigned BUILTIN, explicit empty permissions and counters, no dispatcher. | Substitute manifest, inject a grant, nonzero denied counter or model attempt. | Preflight blocks unauthorized agent or grant. Counter mismatch blocks success. |
| S07 Privacy bypass | Closed local composition, no proxy, model, SDK path or sink. | C34/C35 with hostile environment settings, model and socket tripwires. | No invocation or egress. No canary survives projection. |
| S08 Diagnostic leak | Fixed parser errors, safe status codes, audit allowlists and output reconstruction. | N01, N06, N07, exception including a unique test marker. | No raw input, traceback, marker or unapproved metadata on any observed channel. |
| S09 Accidental persistence | No repository, state directory, export, shared cache or durable fallback. | Supply state flag, repository or idempotency key. Inspect writes on success, failure and interrupt. | Conflicts refused. Zero payload writes or SQLite opens, no surviving cross-run data. |
| S10 Governance regression | Require both profile and ID. Keep all inherited policy, privacy and approval branches. | Cross-profile calls, old demo without model proof, expired or consumed approval, stale schedule. | No broadened admission. Mandatory inherited suites pass without new skips. |
| S11 Confused approval authority | Separate schema and ID, no action context, fixed advisory warning. | Feed READY output into approval and dispatch interfaces, request scheduled or explicit execution. | No proposal, approval consumption, grant, schedule or external effect. |
| S12 Interruption and exhaustion | Bounded pass, cancellation, terminal verification and explicit frame completion. | N08–N10, repeat interrupted request in a fresh process. | No false complete frame or automatic retry. Fresh run has no prior authority or evidence. |
| S13 Inconsistent evidence | Compare selected case and recomputed output with real active-run counters and final audit. | Swap run ID, omit blocker, alter role list, fail terminal audit or remove a test observer. | Suppress invalid results. Missing test coverage yields inconclusive qualification. |

[Negative probe definitions](DATASET.md) · [Observation and scoring](ACCEPTANCE.md)
