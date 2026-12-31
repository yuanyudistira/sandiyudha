# OA5 · Offline evaluation and review request

The [decision and threat model](../architecture/OA5.md) and [150 labels](../../tests/unit/oa5_holdout.json) were committed before coding at `1fab2e4361276089488e83dc31acf5b98b96cad5`. The labels were derived from the synthetic scenarios and LAB-1 separately from the recognizer. They are author-specified, pending independent reviewer confirmation. The suite includes 110 supported and 40 rejection cases. Each row has an expected intent, decision, critical risk set and selected facts. These are finite scenarios with repeated structures. They cannot demonstrate general language understanding.

| Gate | Local Python 3.12.13 result |
| --- | --- |
| Exact selected facts, intent, disposition and risks or expected refusal | 150/150 |
| Supported intake coverage | 110/110 |
| Expected refusals | 40/40 |
| Critical labels | 58/58 |
| SDK projection and offline single-use checks | 80/150 |
| Blocked before preview | 70/150 |
| Python network and subprocess audit attempts in SDK check | 0 |
| New targeted checks | 18 passed |

The first run exposed an overbroad action conflict and an incorrect expected denominator in the test. The frozen cases stayed unchanged. Conflicting facts and unverified claims can be reviewed locally but cannot receive a preview. The SDK run checked both original and minimized content and repeated inspection on offline consumption. The audit hook covers Python events only. No paid request occurred. Real model task acceptance is 0/150 attempted, with all 150 unattempted. Model quality, independent network confinement and actual disclosure rates remain unqualified.

Run `python -B -m pytest -q -s tests/unit/test_oa5.py` and, with the pinned SDK client and repository source on PYTHONPATH, `python -B ops/oa/offline_check.py`. The latter simulates explicit confirmation in memory. The former uses test doubles for inspection failure injection. The existing approved admission remains exact-case only. The model contract accepts a small set of grounded clarification sentences as a safety constraint. It provides no open-ended model drafting or external authority.

Review focus includes mixed intent, unsupported paraphrases, narrowing of facts before disclosure, SDK limits, expiration and replay. Require separate corpus, policy, budget and destination approval before connecting this path to any live gateway.
