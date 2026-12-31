# Development status

## Track B · OA5–OA7 accepted for offline synthetic use

Main reached a2db703 after the authorized merges of #11 and #13. [OA8](reviews/OA8_READINESS.md) is under independent review. External admission, persistent secrets, enterprise connectivity, Kiro execution and human acceptance remain gated.

## Historical status · OA1–OA4 accepted

The [acceptance](architecture/OA_ACCEPTANCE.md) and [authorization](architecture/OA_AUTHORIZATION.md) govern PR #10. The [OA milestone](milestones/OA1_OA4.md) records remaining risks. OA5–OA7 offline development starts after exact merge verification. Track A is paused. Human productivity remains unmeasured.

## Historical status · F3–F5 R2 accepted

The independent reviewer closed CR-01 through CR-09 within the restricted synthetic scope. The Product Owner accepted the [R2 implementation](https://github.com/yuanyudistira/sandiyudha/commit/abd37f7234e7e01f7a5ad5d1079ee7f18a8c38a1) and [evidence](https://github.com/yuanyudistira/sandiyudha/commit/5e6db6af8df25daffc3a27e77ae1274e23e8cf02). The [acceptance decision](architecture/F3_F5_ACCEPTANCE.md) authorizes a controlled PR merge subject to verification. The [residual risks](reviews/F3_F5_R1_RISKS.md) and deferred human trial remain open. Human productivity is NOT MEASURED. Track A remains PAUSED.

The next proposed package requires separate authorization for a real local model, unseen synthetic natural-language requests, privacy and offline confinement testing, human trials and later connector qualification.

## Historical decisions

### Track B · F3–F5 remediation R1

The integrated synthetic prototype received conditional acceptance at [ce08e90](https://github.com/yuanyudistira/sandiyudha/commit/ce08e90312181a075a4036c14dbb3d103e039b33). The [R1 report](reviews/F3_F5_REMEDIATION_R1.md) and [residual risks](reviews/F3_F5_R1_RISKS.md) are submitted for one consolidated independent review. Main integration is **HOLD**. The seven milestone branches and the accepted main baseline at [762881a](https://github.com/yuanyudistira/sandiyudha/commit/762881a7429bd524868f7686bb845c73b39457a9) retain their recorded scope. Human productivity evaluation is DEFERRED and human time savings are NOT MEASURED.

The next activation package requires a separate decision. Prioritize a verified local model, safe review of previously unseen synthetic natural-language requests, privacy and offline confinement qualification, measured operator productivity and only then connector qualification.

### Track B · F3-A

**Track B · F3-A accepted as a restricted synthetic prototype.** [F3-A-R1](https://github.com/yuanyudistira/sandiyudha/commit/8ac8cadddcf1bd5413331dfbb3a66f1c6e689395) received independent technical acceptance for the restricted synthetic prototype. Roadmap Revision 2 accepted at [f8cab1ec925ed8e7e653a3128e68317a45580a58](https://github.com/yuanyudistira/sandiyudha/commit/f8cab1ec925ed8e7e653a3128e68317a45580a58). The Product Owner authorized F3-A implementation only after the conditional architecture review at [e2644149d3364b01b43c82b5daacdab8e04ca6e7](https://github.com/yuanyudistira/sandiyudha/commit/e2644149d3364b01b43c82b5daacdab8e04ca6e7).

[Architecture and product acceptance](architecture/F3_A_ACCEPTANCE.md) covers [7d2a629](https://github.com/yuanyudistira/sandiyudha/commit/7d2a629da04516e0f5ff3cfd868aca8b00d98698) on `feat/f3a-manual-approval-review`. The independent reviewer and Product Owner accepted the [amendment](specifications/F3_A/EVALUATION_AMENDMENT.md). [Implementation evidence](specifications/F3_A/VERIFICATION.md) and [automated evaluation](specifications/F3_A/EVALUATION.md) apply only to the fixed examples. Human evaluation is DEFERRED. Human usability and time savings are NOT MEASURED. Only controlled F3-A integration via PR is authorized. F3-B architecture remains a recommendation.

| Reference | Recorded disposition |
|---|---|
| [Prior main baseline · 32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9) | Accepted through F2-C for restricted synthetic execution. |
| [docs/mvp-first-roadmap · 3e71a8efd1b694944d52e32bf9d9cfbd49171ab7](https://github.com/yuanyudistira/sandiyudha/commit/3e71a8efd1b694944d52e32bf9d9cfbd49171ab7) | Reviewed Revision 1 parent. Part A covers strategy, Part B covers the [F3-A milestone](milestones/F3_A.md). Review each commit separately. |
| [feat/f2d0-windows-storage-security · c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6) | Track A paused. Engineering preparation only. Native qualification and enforcement HOLD. Merge unauthorized. F2-D1 NO-GO. |

[P22-01 through P22-03 and LR-01 through LR-05](security/F2_D0_RISK_REGISTER.md) remain open under the unchanged [resume checklist](security/F2_D0_RESUME_CHECKLIST.md). No Track A work is running. Track A merge, release and production use remain unauthorized.

## Deferred security milestones

| Decision | Status |
|---|---|
| F2-D0 Windows Storage Security | Paused at the exact checkpoint above. |
| SQLite v6 compatibility barrier | Separate deferred compatibility decision. SQLite v5 remains unchanged. |
| F2-D1 Ephemeral Credential and Session Broker | NO-GO. No credentials in F3-A. |
| F2-D2 Persistent Credential Custody | Separate deferred milestone. No persistent secrets. |

## Original roadmap findings

Definitive independent review mapping supplied with F3-A-R1. Revision 2 remains accepted. The FA findings refer separately to implementation.

| ID | Original finding | Reference |
|---|---|---|
| RM-01 | Product maturity levels | [Product roadmap](PRODUCT_ROADMAP.md) |
| RM-02 | F3-B, F3-C and F3-D definitions | [Proposed milestones](PRODUCT_ROADMAP.md#proposed-milestones) |
| RM-03 | Quantitative MVP criteria | [Measurement protocol](MVP_STRATEGY.md) |
| RM-04 | Security dependency matrix | [Dependencies](architecture/MILESTONE_DEPENDENCIES.md) |
| RM-05 | Implementation-ready F3-A architecture | [Architecture](specifications/F3_A/ARCHITECTURE.md) |
| RM-06 | Preservation of technical backlog | [Engineering roadmap](DEVELOPMENT_ROADMAP.md) |
