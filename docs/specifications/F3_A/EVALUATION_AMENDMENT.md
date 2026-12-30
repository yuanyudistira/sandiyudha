# Accepted amendment to F3-A product acceptance

**Accepted for the restricted synthetic prototype.** The Product Owner confirmed both decisions in the final acceptance and controlled integration directive for [7d2a629](https://github.com/yuanyudistira/sandiyudha/commit/7d2a629da04516e0f5ff3cfd868aca8b00d98698). The [original proposal](https://github.com/yuanyudistira/sandiyudha/blob/7d2a629da04516e0f5ff3cfd868aca8b00d98698/docs/specifications/F3_A/EVALUATION_AMENDMENT.md) remains available. This decision leaves the [approved MVP protocol](../../MVP_STRATEGY.md), [acceptance criteria](ACCEPTANCE.md), [scoring sheet](SCORING.csv) and historical evidence intact.

## Accepted decision

1. Use the [automated functional and proxy evaluation](EVALUATION.md) for F3-A's fixed synthetic workflow. Require all 36 structurally valid and correctly recommended assessments, all 39 critical findings, at least 80% Automated Recommendation Utility Proxy, 100% repeated output consistency, no unauthorized actions, data egress or runtime payload persistence within the observed boundary, and successful inherited workflows. Missing observation remains inconclusive. Report latency without a pass threshold.
2. Mark the human trial **DEFERRED**. Human usability and median human review-time reduction are **NOT MEASURED**. Preserve the 80% human utility and 50% median time-reduction targets for a later decision. A match to a fixed answer key cannot establish the effort required to read, verify or revise the advice.
3. Revisit the human protocol when F3-B can accept previously unseen, approved manual inputs under a separately authorized design. Freeze the new set and comparator before measuring outcomes. Counterbalance order, document prior exposure and report recall bias, including exposure to the earlier demonstrations. Do not use a sleep timer, model-generated duration or a guessed manual baseline.

## Effect on gates

Automated evidence satisfies the amended product gate only for the fixed F3-A prototype. Human criteria remain open for a later trial. The [acceptance record](../../architecture/F3_A_ACCEPTANCE.md) separates this decision from the controlled PR integration authorization. Neither decision authorizes new input, F3-B, model execution, Track A work or production activation.

| Decision owner | Disposition |
|---|---|
| Independent reviewer | Accepted the technical scope, automated evaluation, proxy, scoped observation and human deferral |
| Product Owner | Accepted the amendment and authorized controlled PR integration subject to verification |
