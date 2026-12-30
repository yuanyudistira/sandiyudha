# F3-A architecture and product acceptance

**Accepted as a restricted synthetic prototype.** The Product Owner's final integration directive records independent review and Product Owner acceptance. It authorizes a history-preserving PR merge conditional on the specified checks. The PR timeline records the integration SHA and checks. No production capability is approved.

## Decision and provenance

| Decision | Immutable reference |
|---|---|
| Inherited F2-C governance and SQLite v5 | `32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9` |
| Reviewed roadmap and F3-A design | `e2644149d3364b01b43c82b5daacdab8e04ca6e7` |
| Accepted R1 application including FA-R01 through FA-R03 | `8ac8cadddcf1bd5413331dfbb3a66f1c6e689395` |
| Application Git tree at src | `f33f273e36225b40b223722160684d5d7b86e5c5` |
| Historical benchmark harness | `e1b70a1ccfa591534900919df0e224430ff34400` |
| [Accepted evaluation candidate](https://github.com/yuanyudistira/sandiyudha/commit/7d2a629da04516e0f5ff3cfd868aca8b00d98698) | `7d2a629da04516e0f5ff3cfd868aca8b00d98698` |

The [architecture](../specifications/F3_A/ARCHITECTURE.md) reuses host admission, mission limits and ephemeral evidence for a built-in agent with zero grants. An operator selects one packaged case in an interactive terminal. Deterministic rules produce a structured assessment and a suggested response. The operator retains every decision. A completed computation and delivery of the full output frame are separate events. A partial frame is unusable. See [R1 evidence](../specifications/F3_A/VERIFICATION.md) and [invariant outcomes](../specifications/F3_A/OUTCOMES.md).

Keep review state ephemeral. No approval, tool execution, model call, credential, connector, free text, operational data or durable review payload is in scope. Preserve the F2-C execution boundary, SandiRaksa 1.1.0.dev6 and the existing dependency lock.

## Evidence accepted

The reviewer accepted the implementation and remediation, automated functional results, Automated Recommendation Utility Proxy, scoped security observation and human deferral. The Product Owner accepted the [amendment](../specifications/F3_A/EVALUATION_AMENDMENT.md). The [candidate evaluation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773556860) passed 36/36 cases and recommendations, 39/39 critical findings, 100% proxy and 100% consistency. All 180 measured CLI launches succeeded without timeouts. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773556669), [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773560620) and [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52773556708) passed.

Preserve the [original benchmark](../specifications/F3_A/benchmark/report.md), its four files (Git tree `a14a927dff952195e7256f8c5032502537712d68`), source pin, cards and oracle. Keep new timings separate. Any future application source change requires a separately reviewed benchmark strategy. Do not move the pin to obtain a pass. Process timings have no acceptance threshold.

## Deferred evidence and limits

- Human evaluation is **DEFERRED** until an authorized F3-B capability supports previously unseen approved manual inputs. Human usability and time savings are **NOT MEASURED**. Preserve the [original protocol](../MVP_STRATEGY.md), [criteria](../specifications/F3_A/ACCEPTANCE.md) and [scoring sheet](../specifications/F3_A/SCORING.csv). The 80% human utility and 50% median time reduction targets remain untested.
- Fixed examples allow memorization. Prior demonstrations can bias operators. The proxy measures agreement with the reviewed answer key. It cannot establish judgment on unseen requests or authority to approve them.
- [Independent observation](../specifications/F3_A/OBSERVATION.md) covers selected Linux operations on separate runs. No unexpected effects appeared in that workload. Retain the separate no-HOME diagnostic, trusted terminal assumptions and [residual risks](../specifications/F3_A/RISKS.md).
- Track A remains **PAUSED** at `c93ebd921986b7d0c3d2d739f2031fc4f03e14f6`. [Windows qualification and enforcement](../security/F2_D0_RISK_REGISTER.md) remain on hold. F2-D1 remains NO-GO.

## Recommended F3-B architecture package

Propose a bounded manual input contract for unseen approved synthetic requests, validation and rejection rules, trust boundaries, ephemeral data handling and adversarial cases. Specify the independent holdout and deterministic comparator, a counterbalanced human study with exposure tracking, and a separate isolation and egress review before any inference proposal. Require independent review and Product Owner authorization before proceeding. This decision starts no F3-B work.
