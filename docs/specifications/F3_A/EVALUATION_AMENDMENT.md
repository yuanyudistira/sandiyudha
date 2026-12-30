# Proposed amendment to F3-A product acceptance

**Decision pending.** Requested by the Product Owner for independent review. Approval is required from both the independent reviewer and Product Owner. This proposal leaves the [approved MVP protocol](../../MVP_STRATEGY.md), [acceptance criteria](ACCEPTANCE.md), [scoring sheet](SCORING.csv) and historical evidence intact.

## Proposed decision

1. Use the [automated functional and proxy evaluation](EVALUATION.md) for F3-A's fixed synthetic workflow. Require all 36 structurally valid and correctly recommended assessments, all 39 critical findings, at least 80% Automated Recommendation Utility Proxy, 100% repeated output consistency, no unauthorized actions, data egress or runtime payload persistence within the observed boundary, and successful inherited workflows. Missing observation remains inconclusive. Report latency without a pass threshold.
2. Mark the human trial **DEFERRED**. Human usability and median human review-time reduction are **NOT MEASURED**. Preserve the 80% human utility and 50% median time-reduction targets for a later decision. A match to a fixed answer key cannot establish the effort required to read, verify or revise the advice.
3. Revisit the human protocol when F3-B can accept previously unseen, approved manual inputs under a separately authorized design. Freeze the new set and comparator before measuring outcomes. Counterbalance order, document prior exposure and report recall bias, including exposure to the earlier demonstrations. Do not use a sleep timer, model-generated duration or a guessed manual baseline.

## Effect on gates

Until approved, the original human gates remain unmet and no automated result substitutes for them. If approved, the automation decision applies only to the F3-A synthetic prototype. Human productivity remains an open product question. Rejection or revision returns the evaluation decision to the Product Owner without altering technical acceptance. This amendment grants no permission for new input, F3-B, model execution, integration, Track A work, merge or production activation.

| Decision owner | Disposition |
|---|---|
| Independent reviewer | Pending |
| Product Owner | Pending |
