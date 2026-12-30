# Development status

**Track B · F3-A conditionally accepted as a functional synthetic prototype.** [F3-A-R1](https://github.com/yuanyudistira/sandiyudha/commit/8ac8cadddcf1bd5413331dfbb3a66f1c6e689395) received independent technical acceptance for the restricted synthetic prototype. Roadmap Revision 2 accepted at [f8cab1ec925ed8e7e653a3128e68317a45580a58](https://github.com/yuanyudistira/sandiyudha/commit/f8cab1ec925ed8e7e653a3128e68317a45580a58). The Product Owner authorized F3-A implementation only after the conditional architecture review at [e2644149d3364b01b43c82b5daacdab8e04ca6e7](https://github.com/yuanyudistira/sandiyudha/commit/e2644149d3364b01b43c82b5daacdab8e04ca6e7).

Implementation branch `feat/f3a-manual-approval-review`. [Code and automated evidence](specifications/F3_A/VERIFICATION.md) are available for independent review. [Automated evaluation](specifications/F3_A/EVALUATION.md) is submitted for independent review. Human evaluation is DEFERRED. Human usability and review-time reduction are NOT MEASURED. The [acceptance amendment](specifications/F3_A/EVALUATION_AMENDMENT.md) awaits independent reviewer and Product Owner approval. Existing human criteria remain open. No merge, F3-B or production activation.

| Reference | Recorded disposition |
|---|---|
| [main · 32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9) | Accepted through F2-C for restricted synthetic execution. |
| [docs/mvp-first-roadmap · 3e71a8efd1b694944d52e32bf9d9cfbd49171ab7](https://github.com/yuanyudistira/sandiyudha/commit/3e71a8efd1b694944d52e32bf9d9cfbd49171ab7) | Reviewed Revision 1 parent. Part A covers strategy, Part B covers the [F3-A milestone](milestones/F3_A.md). Review each commit separately. |
| [feat/f2d0-windows-storage-security · c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6) | Track A paused. Engineering preparation only. Native qualification and enforcement HOLD. Merge unauthorized. F2-D1 NO-GO. |

[P22-01 through P22-03 and LR-01 through LR-05](security/F2_D0_RISK_REGISTER.md) remain open under the unchanged [resume checklist](security/F2_D0_RESUME_CHECKLIST.md). No Track A work is running. No release, merge or production use is authorized.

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
