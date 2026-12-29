# Local audit integrity threat model

Only the trusted host writes durable evidence. Model request evidence must commit before dispatch. The audit bridge selects closed event kinds and registered run IDs, excluding diagnostic strings and model content. Admission denials and storage failures can be unbound. Event sequence defines order even if the wall clock changes.

Each SHA-256 link covers compact ASCII JSON with commas and no spaces, in this exact array order.

```text
[1, sequence, run-or-null, kind, UTC-ISO-time, previous-hex, binding-or-null]
binding = [mission, agent, principal, policy, profile, idempotency-key, started]
```

The first predecessor is 64 zero characters. Startup and audit verify recompute contiguous links and compare the singleton head, ordered transition states, mission and attempt projections, terminal timestamp presence and delivery state. Fail closed on disagreement. Verification scans the history and grows with local usage.

This detects accidental corruption and edits that leave inconsistent evidence. It does not authenticate the writer, cover every auxiliary timestamp, prevent database rollback or detect a privileged attacker recomputing the chain and head. Trusted anchoring, custody, independent retention and production confinement are deferred.
