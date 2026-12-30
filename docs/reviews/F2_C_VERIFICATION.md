# F2-C verification and merge readiness

**Architecture accepted for restricted synthetic execution.** Product Owner merge authorization remains pending. The [decision record](../architecture/F2_C_ACCEPTANCE.md) preserves the inherited controls and residual risks.

## Evidence provenance

The reviewer independently confirmed the following GitHub results for `5813aaf3cb4b26b4a3256e22fd76fc190a3dc059` on `feat/f2c-human-approval-governance`. All 14 mandatory implementation jobs passed.

| Workflow | Result | Coverage |
| --- | --- | --- |
| [Main CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52676123343) | 8/8 passed | Lint, build, tests and SDK-free durable matrix |
| [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52676123427) | 6/6 passed | SDK build, four integration jobs and summary |

Both matrices covered Linux and Windows with Python 3.12 and 3.13. The implementation report recorded 646 local installed-SDK tests with zero skips and 125 SDK-free durable tests. See the [acceptance matrix](../milestones/F2_C.md) for the relevant regressions.

| Boundary | Reported observation |
| --- | --- |
| Operator decision | Pending execution and direct tool requests produced zero grant calls. Approval alone produced no effect. |
| Fresh execution | One approved execution produced one synthetic effect. Contention and restart did not duplicate it. |
| Live authority | Pre-consumption invalidation prevented admission. Post-start expiry or adapter replacement prevented invocation. |
| Recovery | Eight process-exit points covered proposal through terminal persistence. Missing receipts after possible effects remained uncertain. |
| History | Migration preserved existing mission and schedule metadata. Direct changes to approval evidence failed verification. |

## Dependency and repository checks

SandiRaksa SDK `1.1.0.dev6` remains pinned to `fb141e1c8e06ad3f216135ec763acc8e86fb743a`. The local wheel and CI checks matched SHA-256 `fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b`. HTTP 403 prevented a separate download of the CI artifact. Independent byte verification of that artifact remains incomplete.

The reviewer confirmed unchanged main branches at review time.

| Repository | Main commit |
| --- | --- |
| SandiYudha | `9c202d9bcf94d91e7372a18b90e52d62aecfbe07` |
| SandiRaksa | `f10aee6603b29a872f095dad5259c6aa8de9d824` |

## Final documentation review

The reviewer independently verified [Main CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52677469082) for documentation commit `fd6dd2621a4b79eadf79d65b8bc21accd2c5c342`. All eight jobs passed. The five-file diff covered this report, the decision record, milestone, ADR 0013 and roadmap. Implementation, tests, dependencies and SQLite schema v5 remained unchanged. The final review found no new blocking documentation issues.
