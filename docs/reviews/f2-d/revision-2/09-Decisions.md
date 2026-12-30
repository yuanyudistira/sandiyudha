# 09 · Owner decision and residual risk register

**All five decisions are OPEN. Every disposition is a recommendation. No owner approval is inferred.**

| ID | Recommended disposition | Required owner action and consequence of deferral |
|---|---|---|
| D1 · Scope | Split storage, synthetic brokerage and persistent custody as in 10. Treat the local credential store objective as outstanding. | Approve or revise sequencing. No implementation until a stage receives separate authority. |
| D2 · Platform | Require independent D0 acceptance, the 02 Windows matrix and POSIX parity. No manual waiver. | Confirm supported editions, Windows test lab and API review owner. If qualification fails, do not enable D1. |
| D3 · Compatibility | Adopt distinct contract v2 and separately review appendix A. Retire outstanding legacy grant authority without rewriting history. | Decide reader fence, schedule retirement, offline snapshots, investigation authority and migration plan. No migration or broker writes pending decision. |
| D4 · Operations and performance | One concurrent use, 60-second ceiling, 5-second acquisition, 250 ms coordination wait, 2-second responsive close, quarantine unresolved cleanup. Qualify 08 thresholds experimentally. | Approve bounds after evidence, name the incident owner and define investigation closure. No automated unquarantine or replay. |
| D5 · Assurance | Obtain independent artifact bytes through authorized access. Preserve explicit exception status until verified. Keep stronger identity and production safeguards separate. | Decide whether to carry the SDK evidence gap for synthetic review only. No assertion of independent verification. |

## Residual risk and release conditions

| Exposure | Proposed accountable reviewer | Disposition |
|---|---|---|
| OS account cannot distinguish humans. Approval digest establishes content binding only. | Identity owner | Independent authentication, MFA and enterprise segregation of duties deferred. No enterprise identity claim. |
| Python and administrator access permit memory inspection. No guaranteed erasure or process isolation. | Platform security | Synthetic material only. Separate confinement and egress review before real integrations. |
| Adapter version labels cannot attest implementation bytes. Prior CI download returned HTTP 403. | Supply-chain owner | Preserve pinned SDK checks. Require independent byte comparison and a separate provenance decision. |
| Native work may outlast deadlines. TOCTOU and effects after stop remain possible. | Runtime owner | Quarantine and retain ownership until quiescent. No instantaneous cancellation claim. |
| Clock manipulation or complete database rollback may revive stale evidence. | Governance owner | Keep UTC rollback and monotonic limits. Authenticated time, anti-rollback trust and external audit anchoring deferred. |
| Receipt loss and release failure can coexist with a completed effect. | Incident owner | Investigate without replay. External exactly-once effects remain unguaranteed. Require provider-specific reconciliation before real execution. |
| History growth and repeated verification can exhaust resources. | Storage owner | Provisional scale gates. Require separate archival and retention design preserving the chain. No pruning by default. |
| Persistent secrets require OS custody, key lifecycle, backup, recovery and destruction controls. | Custody owner | D2 deferred. No production key, credential or persistent authentication storage. |
| Same-account old binaries can open independent old copies. | Deployment owner | Offline retirement procedure and version fence only protect controlled stores. Separate anti-rollback design before higher assurance. |

The reviewer should return a disposition for each AR finding, owner choices D1–D5, evidence still needed, and the exact stage, if any, authorized in a subsequent instruction. Silence leaves all gates closed.
