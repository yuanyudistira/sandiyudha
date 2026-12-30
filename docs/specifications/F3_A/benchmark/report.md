# F3-A automated evaluation · PASS

Evaluated 36 cases. 36 passed, 0 failed.
Recommendation accuracy 100.0%.
Critical finding recall 39/39 (100.0%).
Automated Recommendation Utility Proxy 100.0%.
Output consistency 100.0%.

| Fresh process | Median ms | P95 ms | Maximum ms |
|---|---:|---:|---:|
| Cold startup | 348.6751 | 358.0015 | 358.0015 |
| CLI launch through exit | 379.0592 | 392.4108 | 400.5625 |

180 measured CLI runs, 5 per case.
Three warm-ups per case excluded. Warm-up failures 0.
Failure rate 0.0%. Timeout rate 0.0%.
Latency is a process measurement with no acceptance threshold.

Security regression PASS. Focused tests PASS.
Independent observation PASS.
Missing or inconclusive evidence: none within harness scope.
Inherited CI and SDK results must be checked separately on GitHub before acceptance.
Human evaluation DEFERRED. Human usability and human time reduction NOT MEASURED.

Application baseline 8ac8cadddcf1bd5413331dfbb3a66f1c6e689395. Evaluation revision e1b70a1ccfa591534900919df0e224430ff34400.
See summary.json for configuration. No payloads or advice frames retained.
