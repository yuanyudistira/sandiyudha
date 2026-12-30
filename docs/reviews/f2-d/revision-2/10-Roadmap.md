# 10 · Proposed roadmap amendment

**Replacement text for consideration only. The authoritative roadmap remains unchanged.**

The existing roadmap names F2-D Credential and Session Broker as deferred. The proposed identifiers below are planning labels. The recorded closure of F2-C does not approve any successor.

| Proposed package | Scope | Entry | Exit |
|---|---|---|---|
| F2-D0 | Windows Storage Security Hardening with POSIX preservation | Independent review of 02, platform decision and explicit D0 authorization | Native storage qualification, adversarial second-account evidence, regression suite and independent acceptance |
| F2-D1 | Ephemeral Credential and Session Broker, synthetic only | D0 accepted, D1–D5 owner dispositions, separately approved version strategy, explicit D1 authority | V1–V9 evidence, no unresolved blocking control, independent synthetic acceptance |
| F2-D2 | Persistent Credential Custody | Deferred pending new architecture and explicit authorization | Undefined pending threat, OS backend, key lifecycle, recovery, identity and operational review |

## Proposed delivery order after authorization

1. Document supported platforms and establish native negative tests before the storage change. Review safe creation, replacement and sidecar evidence independently. Do not bundle a broker into D0.
2. Resolve the compatibility gate before new persisted semantics. Preserve immutable old-binary fixtures. Obtain separate permission for any migration. Without it retain v5 and leave D1 disabled.
3. Define exact operator review and rejection tests, then the single-use boundary and late-completion tests. Integrate only through MissionService and the existing gateway.
4. Verify release and receipt projections independently. Run crash, race, downgrade, leakage, scale and inherited compatibility suites. Submit results before requesting acceptance.
5. Stop at the synthetic gate. D2 has no automatic start. F2.1, F2.2, F3, browser, remote access and production connectors receive no authority from this amendment.

Dependencies remain one-way. Neither a schedule, an approval nor a synthetic credential confers independent execution authority. No roadmap edits, source changes, commits or deployment are part of this draft.
