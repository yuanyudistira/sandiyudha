# F3–F5 architecture and product acceptance

**Accepted as an integrated restricted synthetic prototype.** The independent reviewer closed CR-01 through CR-09, including CR-02-R1, within the documented architecture and technical scope. The Product Owner accepted R2 and authorized integration through one pull request after the required checks and approvals. Preserve the accepted history with a merge commit. The PR records the exact integration SHA and workflow results. This decision grants advisory use with synthetic examples only.

## Accepted revisions

| Record | Immutable reference |
|---|---|
| Prior main and F3-A baseline | [762881a7429bd524868f7686bb845c73b39457a9](https://github.com/yuanyudistira/sandiyudha/commit/762881a7429bd524868f7686bb845c73b39457a9) |
| Seven linked milestones and consolidated evidence | [Campaign ledger](../F3_F5_PROGRESS.md) and [consolidated review](../reviews/F3_F5_CONSOLIDATED_REVIEW.md) |
| R1 review checkpoint | [4103e7a74f3623f3def2a29e7ecd5e3d0671604b](https://github.com/yuanyudistira/sandiyudha/commit/4103e7a74f3623f3def2a29e7ecd5e3d0671604b) |
| Accepted R2 implementation | [abd37f7234e7e01f7a5ad5d1079ee7f18a8c38a1](https://github.com/yuanyudistira/sandiyudha/commit/abd37f7234e7e01f7a5ad5d1079ee7f18a8c38a1) |
| Accepted R2 evidence | [5e6db6af8df25daffc3a27e77ae1274e23e8cf02](https://github.com/yuanyudistira/sandiyudha/commit/5e6db6af8df25daffc3a27e77ae1274e23e8cf02) |
| Application tree at src | `469f85c1efaa48d218f734111f7436b67632891c` |
| Reserved R1 corpus blob | `0ec2fc40390f200dfc374f8784ec3efecc4b8c6b` |
| Paused Track A | [c93ebd921986b7d0c3d2d739f2031fc4f03e14f6](https://github.com/yuanyudistira/sandiyudha/commit/c93ebd921986b7d0c3d2d739f2031fc4f03e14f6) |

The [remediation report and R2 addendum](../reviews/F3_F5_REMEDIATION_R1.md) preserve the original findings, tests and diagrams. The accepted candidate passed [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884742486), [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884743513), [F3-A observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884748631) and [product regression and Linux observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884742505). The reviewer validated the 40 accepted examples, all 35 risk findings and the 20 grammar rejections. The inherited F3-A comparison covered 36 cases and 39 critical findings. Preserve its original [benchmark](../specifications/F3_A/benchmark/report.md) and the separate forward regression.

## Closure within scope

| Finding | Accepted control |
|---|---|
| CR-01 | Host admission through MissionService, trusted built-ins, bounded execution, privacy checks, terminal audit and cleanup. |
| CR-02 and CR-02-R1 | Host-authorized delegation with fixed source grants, shared deadline, eight-operation budget and canonical supervisor output. |
| CR-03 | One cooperative worker per local UI, cancellation, emergency stop, draining and suppression of late results. |
| CR-04 | Independent Linux launch-to-exit observation of eight synthetic paths, with positive controls and installed resource checks. |
| CR-05 | One deterministic LAB-1 decision path for typed partial facts, claims, contradictions and evidence gaps. |
| CR-06 | Explicit foreground scheduling with occurrence checks, pause, resume and cancellation inside a single session. |
| CR-07 | Regression on feature branches, main-targeted pull requests, main pushes and approved dispatch. |
| CR-08 | Reserved bilingual examples with complete expected outputs and rejection tests. |
| CR-09 | Visible privacy and model modes, source positions, unknown values and human-reviewed advice. |

On R1, twelve altered supervisor results reached the caller with successful terminal evidence despite genuine child records. R2 retains the completed messages privately, validates source and run bindings and reconstructs the canonical summary before parent success. It checks every nested field and reserves parent evidence for the host. All twelve corruptions and one additional in-place mutation were rejected with MISSION_FAILED. A valid briefing uses five children, six reads and two mock extractions. The supervisor and verification each perform zero tool or model calls. See the [integrity tests](../../tests/unit/test_personal_supervisor_integrity.py).

## Boundaries and residual risks

- The [risk register](../reviews/F3_F5_R1_RISKS.md) carries forward R1-1 through R1-7. The trusted Python process, local OS, display and input environment are part of the boundary. Untrusted code and plugins require separate isolation.
- Only a closed synthetic vocabulary, mock inference, simulated identities and read-only synthetic connectors are accepted. Advice carries no execution authority. The optional SandiRaksa profile checks the minimized projection and fails closed. Preserve [SDK 1.1.0.dev6 and its checksum](../../DEPENDENCY_MANIFEST.md), the dependency lock and SQLite v5.
- The interfaces are local. Cancellation is cooperative. A worker can outlive window closure. Scheduling exists only in memory during the five-minute session. Closing discards the schedule. Multi-day desktop recurrence remains unverified.
- Windows GUI process observation, native internals and independent protected SDK observation remain **INCONCLUSIVE**. The Linux traces cover selected syscall classes and isolated synthetic processes. Preserve the [F3-A observation limitations](../specifications/F3_A/OBSERVATION.md).
- The closed grammar limits generalization. Prior examples can bias operator trials. Human evaluation remains **DEFERRED**. Usability, productivity and time savings are **NOT MEASURED**. Retain the [human protocol](../MVP_STRATEGY.md) and [evaluation amendment](../specifications/F3_A/EVALUATION_AMENDMENT.md).
- Track A remains **PAUSED**. Native Windows qualification and storage enforcement remain on hold. F2-D1 remains NO-GO. Live models, corporate data, credentials, live providers, remote transport and production activation require separate decisions.

## Next proposed activation package

Seek separate authorization for a verified local model and runtime, bounded review of previously unseen synthetic natural-language requests and privacy and offline confinement qualification. Require provenance, resource ceilings, cancellation and termination evidence, adversarial input tests, an independent holdout and a deterministic comparator. Follow with measured operator trials before considering connector qualification. The current decision covers integration of R2 only.
