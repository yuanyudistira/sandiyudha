# 07 · Threat model and security invariant matrix

**Scope.** Assets are action authority, transient synthetic material, private local state, audit integrity, effect truth and exclusive runtime ownership. Trust the OS, reviewed built-ins and local account within the synthetic model. Treat recommendations, claims, copied IDs, persisted inputs before verification, stale references, wall time changes and provider failures as potentially unsafe. An ordinary second account is in the storage threat model. A malicious equivalent-privilege process, kernel, administrator, or complete coordinated rewrite of state and chain exceeds the assurance boundary.

| ID and source | Threat | Invariant and enforcement | Verification |
|---|---|---|---|
| I01 · F0, ADR 0001–0004 | Tool forgery, private data in public artifacts | Host-established principal, built-ins, deny unknowns, gateway-only effects, closed public synthetic schema. | V2, V5 |
| I02 · F1-A, ADR 0009 | Endpoint or provider substitution | Existing local destination checks remain mandatory. Broker has no network operation or proxy fallback. | V2, V8 |
| I03 · F1-B1/B2, ADR 0010 | Original data or mapping leakage | Strict initial and residual detection, independent original-value checks, token provenance, rollback, active-run restoration, trusted recipient and terminal scope cleanup. No SDK key reuse. | V5, V8 |
| I04 · F2-A, ADR 0011 | Unsafe storage, link substitution, forged chronology | D0 gate, exclusive OS ownership, metadata only, transactional evidence, chained timestamps and recovery before work. | V1, V4, V6 |
| I05 · F2-B, ADR 0012 | Schedule becomes approval, stale reservation or replay | One foreground worker, stable occurrence identity and idempotency, atomic linkage, admission-time clock and revision validation, bounded missed policy, stop propagation. Proposal only. | V2, V3, V8 |
| I06 · F2-C, ADR 0013 | Transferred digest, role spoofing, stale grant | Exact review, explicit decision and separate execution. Live policy, active registry, current agent, capability and atomic single consumption. No run while waiting. | V2, V3, V7 |
| I07 · AR-02 | Stale callback, double use, takeover | Generation-bound slot, guarded spend, sticky invalidation, bounded caller wait and actual drain. | V3, V4 |
| I08 · AR-03 | Downgrade or legacy fallback | Canonical v2 binding, proposed reader fence, historical prefix verification and retirement of open legacy authority. | V7 |
| I09 · AR-04 | Export through exception, diagnostic, observer or cache | Operation-only provider, narrow borrow, sanitized results and release on all paths. | V5 |
| I10 · AR-05 | False success after loss of receipt or cleanup | Independent outcome, cleanup and mission projections. Uncertainty never automatically replays. | V4, V6 |
| I11 · AR-06 | Denial of service through accumulated history | Bound active state and measure history cost. No reduced verification, silent truncation or fail-open mode. | V9 |
| I12 · Supply chain | Replaced SDK or implementation | Immutable dependencies and verified consumer checks. Keep artifact evidence gap visible. | V8 |

Residual risks remain explicit in 09. A successful synthetic test does not prove resistance to a hostile host, real identity loss or an external provider failure.
