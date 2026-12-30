# Threat model

## Assets and boundaries

Protect the operator's decision, integrity of the example policy and evidence, absence of side effects and confidentiality of nonprojected content. The trusted base is a reviewed release, local OS account, interpreter, composition root and host policy. Local CLI authentication is the existing host assumption. It does not prove who is at the console. A privileged attacker replacing the package, process inspection and hostile interpreter hooks are outside this assurance claim.

| Crossing | Attacker or fault | Boundary response |
|---|---|---|
| Terminal to host | Mistyped or malicious options, pasted sensitive text, forged identity or inherited state settings | Exact selector grammar, no input reflection, no config, no stdin request and no fallback. Shell history is outside the program. |
| Release to host | Stale catalog, changed evidence, wrong policy or malformed records | Verify release provenance and canonical hashes, strict bounds and role bindings. Notes stay untrusted even when their fixture is authenticated. |
| Host to agent | Misregistered agent, broad grants, hidden mutable state or budget overrun | Explicit built-in registry, zero grants, fixed work, per-command process and service limits. Python interfaces are cooperative. |
| Result to human | Fabricated authorization, omitted blockers, terminal escapes, advice mistaken for execution | Reconstruct expected safe content, verify provenance, label as synthetic advice, no executable tokens, require complete frame. |
| Runtime to environment | Model, network, filesystem, diagnostics or audit leak, accidental durability | No effect-bearing dependencies. Monitor independent sinks and stop on missing evidence. No raw exception, note, record or canary output. |
| Product work to earlier features | A general exception to governance or a shared default could enable another route | Changes limited to the exact agent/profile pair, preserve all previous guards and regression suites. |

## Abuse cases and failure posture

An embedded instruction is inert regardless of whether a marker is recognized. The matcher only tests the specified synthetic vocabulary. Authorization claims cannot manufacture evidence. Even an affirmed matching record reports only a fixture assertion. A recommendation never carries a human identity, signed grant, approval binding, credential or dispatchable command.

A malicious or broken result must fail before success attribution. The host's repeated pure calculation detects a substituted result but shares algorithm defects. The independent oracle is essential. Missing observation prevents a security verdict. Interrupted output cannot be retracted. A run ending before a complete frame requires fresh manual selection with no replay.

[Control-to-test matrix](INVARIANTS.md) · [Residual risks](RISKS.md)
