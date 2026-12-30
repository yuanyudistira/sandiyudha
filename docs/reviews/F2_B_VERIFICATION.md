# F2-B implementation verification

The worktree began at SandiYudha c80046458809c53673f1ac0abac0d405b55fc594 containing accepted F2-A abd0abba1e161d47db406c0bed38887ff304a17d. SandiRaksa main was f10aee6603b29a872f095dad5259c6aa8de9d824. No dependency changes. The installed 1.1.0.dev6 SDK wheel from fb141e1c8e06ad3f216135ec763acc8e86fb743a matched SHA-256 fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b.

## Before corrections

The original CLI rejected scheduler tick. Initial tests encountered the absent clock parameter and the installed SDK worker reported no scheduler on Application. These establish missing interfaces only. Behavioral probes during implementation found the following failures before correction.

| Probe | Observed failure | Verified outcome |
|---|---|---|
| A pending occurrence followed by two hours offline | Two invocations under COALESCE_ONE | One execution representing the latest instant |
| Policy revoked during registration | Mission persisted and returned FAILED | DENIED before mission admission, zero dispatches |
| Manual execution during scheduled generation | Second submission accepted | WORKER_BUSY and one invocation |
| Invalid CLI argument | Parser echoed the rejected marker | Safe error without the marker |
| Disable during execution | Blocked operation later succeeded | Cooperative cancellation with ownership retained |
| Changed profile | Tick reported IDLE despite denial | DENIED and no fallback mission |
| Binary mutation of schedule | Serialization exception | STORAGE_INTEGRITY before dispatch |

## Observed local results

Python 3.12 passed the full installed-SDK run and the SDK-free durable and scheduler run. Both JUnit reports contained zero skips. Lint, formatting and the CLI create, tick, repeated tick, show, disable and audit verification checks passed. The repeat tick was IDLE and the independent audit command returned Audit OK.

The installed SDK demonstration advanced from one second before a recurring instant to the instant itself. The loopback receiver observed one request with three protected messages and returned an issued token. The trusted sink observed the exact synthetic result once. A fresh interpreter at the same instant caused no additional effect. At the next interval the totals became two requests, two authorized effects and two distinct mission links. Another restart left the totals unchanged.

Admission, protection and mandatory request-audit failures produced zero requests. A crash inside tokenization produced no HTTP. Loss of a receipt, callback uncertainty and death after delivery did not cause a second callback. A process exiting immediately after durable terminal recording left SUCCEEDED and COMPLETED. Live database, WAL and SHM scans and diagnostic checks found none of the tested private markers. Captured key, ciphertext and token identifier bytes were compared inside disposable workers. This does not certify absence from process memory, swap or other encodings.

Separate subprocesses died before reservation commit, after reservation, during admission before linkage, during execution and after terminal commit. Only the rolled-back pending case proceeded on a subsequent explicit tick. Other cases produced review-required, interrupted or completed evidence without replay. See the [matrix](../milestones/F2_B_ACCEPTANCE.md) for coverage.

Verify the published SHA in [CI](https://github.com/yuanyudistira/sandiyudha/actions/workflows/ci.yml?query=branch%3Afeat%2Ff2b-execution-scheduler) and [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/workflows/sdk-integration.yml?query=branch%3Afeat%2Ff2b-execution-scheduler). The branch is for independent review only.

## R1 corrective verification

Behavioral baseline f4f9f8c0e442ee8127f4f9bd965607bac775fdfb produced one persisted mission, one protected HTTP request and one local effect in each of four ineligible cases. The trusted clock had moved one second before due, 31 seconds past due under SKIP, 86401 seconds past due under COALESCE_ONE with a two-day interval, or exactly to the next 60-second occurrence under COALESCE_ONE. Two SIGINTs in a blocked foreground operation left the registered limit enforcer reporting false for cancellation.

After correction, the four time cases produced zero missions, requests and deliveries and preserved the original occurrence as DENIED. Disablement and replacement preserved CANCELLED. A 30-second delay succeeded. Each case reopened without replay and executed its next eligible instant once using the installed SDK and loopback receiver. A separate faulty clock probe observed an active SQLite transaction and a committed denial.

The foreground regression observed cancellation before operation release, verified OWNER_BUSY from a second interpreter and observed CANCELLED after release. Reopening at the same instant produced no execution. The [acceptance matrix](../milestones/F2_B_ACCEPTANCE.md#r1-acceptance-cases) covers stop isolation and clock faults. No schema or SDK changes were required.
