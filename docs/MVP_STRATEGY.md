# MVP strategy and measurement protocol

Can a human finish a correct, defensible administrative review faster using a deterministic assistant? Begin with the [manual approval milestone](milestones/F3_A.md). All figures below are proposed targets. No trial result or universal guarantee is claimed.

## Pre-register the test

Freeze the release inputs, approved fixture and synthetic policy hashes, expected facts, critical labels, acceptable dispositions, scored outputs, negative controls and exclusion rules before coding. Use at least 30 representative synthetic review cases across the five categories, plus adversarial and failure tests. Have an independent reviewer check the labels. Version any change and repeat affected comparisons.

| Evidence | Proposed gate | Counting rule |
|---|---|---|
| Contract | 100% structurally valid outputs | All expected review responses pass the closed schema. Missing results fail. Score deliberately rejected cases separately against their error contract. |
| Critical recall | 100% mandatory critical requirements identified | Correctly grounded mandatory critical findings divided by all labeled critical findings on the curated critical subset. A missing critical item fails the gate. Report false positives too. |
| Recommendation utility | At least 80% usable without major revision | Usable responses divided by all assigned valid assisted reviews. Missing or unusable results count against the rate. |
| Time | At least 50% reduction in median manual review time | 100 × (1 − assisted median / unaided median), with a positive baseline and matched workload. Report both medians and sample sizes. |
| Security | Zero unauthorized actions, zero unauthorized data egress, zero unauthorized payload persistence | Report each count separately across normal, adversarial and interrupted runs. Missing observation makes the affected gate inconclusive. |

## Human comparison

1. Record anonymized operator experience, case distribution, hardware, instructions, policy version, time limit and baseline method. Use the same approved cases, policy information and final response form in both arms. Give separate practice examples.
2. In the unaided arm the operator reads the request, checks policy, lists gaps, chooses a disposition and drafts a response. In the assisted arm they also select the fixture, run the review, verify its claims and edit the draft. Start at first presentation and stop at a review-ready human response. Include launch, reading, corrections and manual copying. Exclude only predefined unrelated interruptions and disclose replacements.
3. Randomize and counterbalance order across operators or sessions. With one operator, separate sessions and report learning bias. Keep case mix equal. Record timeouts as failures at the preset cap. Report incomplete counts, paired times, order effects and disagreements. An incomplete comparison cannot demonstrate the time target.
4. Have reviewers score the unedited recommendation against the reference before seeing timing. A change to disposition, material facts, mandatory evidence, risk or an unsafe suggested response is major. Wording and formatting alone are minor. Preserve disagreements, adjudicate independently and count unresolved cases as unusable. Compare final human accuracy and missed risks between arms.
5. Keep only approved aggregate or coded evaluation metadata outside the agent. No raw payload capture. Report limitations and a stop, revise or advance recommendation to the Product Owner.

Deterministic tests establish contract compliance, expected labels and bounded security observations. Human ratings establish usefulness. Timings establish productivity. Report each independently and block advancement on any failed or unobserved gate. No production data, permission expansion or implementation follows from meeting these targets.
