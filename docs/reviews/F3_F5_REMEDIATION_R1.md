# F3–F5 consolidated remediation R1

**Pending consolidated independent review.** The implementation is a restricted synthetic prototype. Main integration is HOLD. This work package starts from [ce08e90](https://github.com/yuanyudistira/sandiyudha/commit/ce08e90312181a075a4036c14dbb3d103e039b33) and keeps the [seven checkpoints](F3_F5_CONSOLIDATED_REVIEW.md), [campaign ledger](../F3_F5_PROGRESS.md) and [historical benchmark](../specifications/F3_A/benchmark/report.md). The implementation SHA is [b17737cef17d8620cd7ca051dc6acd76aeaaf663](https://github.com/yuanyudistira/sandiyudha/commit/b17737cef17d8620cd7ca051dc6acd76aeaaf663). Its source tree is `e5af0a6ad8d826802a38e9e5187b2c3345d009ab`. The reporting commit adds documentation only. [Residual risks](F3_F5_R1_RISKS.md) and [status](../DEVELOPMENT_STATUS.md).

## Remediation matrix

| Finding | Implementation | Evidence and limits |
|---|---|---|
| CR-01 | The personal profile enters the existing MissionService through single-use host admission. Trusted registration, fixed identities, deadlines, privacy policy, provisional completion, cancellation and release are host checked. | Invalid ticket, untrusted registration, expired, cancelled, malformed and foreign-context requests stop before the adapter. A post-audit fault retracts success. An interrupt after commitment preserves the terminal decision. |
| CR-02 | The supervisor proposes a fixed sequence. The host binds each fresh child to one parent mission and run, a single source grant, the shared deadline and an aggregate budget. Immutable evidence is checked without invoking tools or models. | Five children, six read operations and two model calls. Parent calls and verification calls each total zero. Denied direct helper invocations, reordered proposals, stale context, altered correlation and fabricated advice. |
| CR-03 | The shared Tk worker runs one operation at a time. The Tk thread handles cancellation, revocation, draining, shutdown and delivery. | Actual delayed reads, callbacks on both interfaces, safe close and suppression of late output. Cooperative termination only. |
| CR-04 | Separate installed-process Linux observation, isolated HOME, positive controls, provenance and guarded reads. | Eight paths passed within the traced classes. GUI, native internals and SDK process observation are INCONCLUSIVE. |
| CR-05 | One deterministic decision function consumes typed partial facts and the pinned LAB-1 bundle. | Unknown fields, unsupported claims, missing role and evidence slots, duration limits, scope and conflicting expiry are checked together. F3-A retains its fixed contract. |
| CR-06 | Foreground Tk checks eligibility every 250 ms after explicit enablement. It uses the existing daily schedule, span and eligibility rules. | One automatic briefing, repeated ticks suppressed, pause and resume, cancellation, busy and rollback tests. No restart continuity. |
| CR-07 | Product regression runs on feature and remediation branches, consolidated review, main pushes, main-targeting pull requests and dispatch. | Exact checkout, installed provenance, pinned oracle and full forward CLI replay. Existing pinned actions and read-only permissions. |
| CR-08 | A reserved 60-case expected-results file is separate from development examples. | 40 complete comparisons and 20 rejection cases. Five bilingual equivalence pairs, case normalization and combined boundary tests. Independent validation pending. |
| CR-09 | The UI shows the privacy profile, mock model, blocked inference, known and unknown facts, source positions, risks, missing requirements and advisory status. | Selecting SandiRaksa requires the adapter and verified protection evidence. The SDK receives only minimized category and numeric tokens. Failure denies the operation. |

## Trust and delegation

```mermaid
flowchart TD
    Operator[Local synthetic operator] --> UI[Desktop or compact Tk]
    UI --> Worker[Single cooperative worker]
    Worker --> Host[Trusted host composition]
    Host --> Admission[Personal profile in MissionService]
    Admission --> Register[Built-in registration and active run]
    Register --> Projection[Bounded vocabulary and source positions]
    Projection --> Privacy[Selected privacy policy]
    Privacy --> Gateway[ModelGatewayFacade and mock-only registry]
    Gateway --> Facts[Validated source offsets]
    Facts --> Decision[Typed partial facts and LAB-1]
    Decision --> Check[Pure verification and terminal audit]
    Check --> UI
```

```mermaid
flowchart TD
    Root[Supervisor with zero grants] --> Proposal[Fixed ordered task proposal]
    Proposal --> Host[Host checks live parent, order, deadline and budget]
    Host --> Email[Email read x2]
    Host --> Security[Security read x1]
    Host --> Approval[Approval read x1 and mock extraction x2]
    Host --> Calendar[Calendar read x1]
    Host --> Message[Message Center read x1]
    Email --> Verify[Correlated immutable evidence]
    Security --> Verify
    Approval --> Verify
    Calendar --> Verify
    Message --> Verify
    Verify --> Review[Advisory briefing for human review]
```

The host derives expected projections before invoking the registered agent. The gateway accepts the exact authorized tokens for the current run. The approval specialist performs both extractions under its own child budget. No additional extraction mission is created. The host reserves eight operations across the fixed graph. Each child has at most five seconds inside the shared ten-second parent deadline. The host rejects direct nested admission and binds the completed child records to the message sequence. Messages convey findings and metadata only. Object identity is a control inside the trusted process.

The [host](../../src/sandiyudha/personal/host.py), [mission service](../../src/sandiyudha/runtime/mission_service.py), [policy](../../src/sandiyudha/personal/policy.py), [feed verification](../../src/sandiyudha/personal/feeds.py) and [supervisor](../../src/sandiyudha/personal/supervisor.py) implement these boundaries. The [operation counter test](../../tests/unit/test_personal_host.py) instruments the adapter and read boundary before repeating verification. [Lifecycle tests](../../tests/unit/test_personal_lifecycle.py) exercise cancellation and terminal faults.

## Evaluation

The [reserved answer key](../../tests/unit/personal_r1_cases.json) contains expected facts, source positions, claim state, complete missing slots, findings, risks and disposition. Rejected inputs are tested with an adapter tripwire. The corpus covers five categories and two languages. All 35 distinct case-risk entries were recovered. The 40 accepted inputs matched every expected field and repeated consistently. The 20 invalid inputs were rejected. Among these cases the unsupported fact rate was zero. These measurements apply only to the finite grammar. The independent reviewer should validate the authored expectations.

The F3-A historical source pin remains in its original evaluator. [Forward regression](../../scripts/forward_review.py) checks the inherited oracle and resources against accepted main, then exercises the evolving installation in fresh PTYs. The protected SDK tests run separately. The dependency lock, SDK 1.1.0.dev6 and SQLite v5 remain intact.

### Implementation evidence

The implementation revision passed [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52869040506) with eight jobs, [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52869040525) with six, [F3-A observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52869045484) with one and [product regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52869040651) with one. Each regular suite passed 747 tests with 24 SDK-conditional skips. The SDK matrix includes those cases. The focused suite passed 170 tests. The documentation-only head is identified by the [review branch history](https://github.com/yuanyudistira/sandiyudha/commits/feat/f3-f5-consolidated-remediation-r1/) and its [workflow runs](https://github.com/yuanyudistira/sandiyudha/actions?query=branch%3Afeat%2Ff3-f5-consolidated-remediation-r1). Compare the workflow head SHA to the report commit.

| Measurement | Result |
|---|---|
| F3-A forward | 36/36, 39/39 critical, 100% recommendations, consistency and proxy, zero failures or timeouts across 180 measured launches |
| F3-A CLI | Median 285.90 ms, P95 304.55 ms, max 322.54 ms |
| Personal workload | 20 instrumented batches, median 180.70 ms, P95 201.00 ms, max 204.08 ms, peak Python allocation 610,305 bytes, zero guarded attempts |
| Linux trace counts | Manual 1,414, extraction 1,407, feeds 1,420, scheduled 1,437, supervisor 1,437, command 1,412, cancellation 1,422, failure 1,407. Zero unexpected attempts and effects in the observed classes. |

Batch timings include repeated comparisons and audit overhead. The peak is from tracemalloc. It excludes native memory. These are process measurements and carry no productivity claim.

## Windows demonstration

[Manual review](r1/manual.bmp) · [Protected selection](r1/protected.bmp) · [Automatic briefing](r1/briefing.bmp) · [Draining](r1/draining.bmp) · [Compact commands](r1/command.bmp)

The [Tk demonstration](../../scripts/personal_ui.py) held a synthetic read behind a release event. Tk dispatched a separate event and then Cancel or Emergency stop while the worker was alive. The desktop handled these callbacks in 6.73 and 10.77 ms. The compact interface handled them in 7.97 and 9.92 ms. All four attempts suppressed late results. The worker exited after release. The cooperative close test drained the worker. These are single callback samples, excluding worker termination.

The demo enabled the schedule without pressing Daily briefing. The first eligible occurrence produced 11 records. Subsequent polls did not duplicate it. The display showed the next UTC occurrence and last outcome. Closing the process discards the schedule.

## Independent observation

The [Linux observer](../../tests/observe_personal.py) checks installed Python and JSON bytes against the checkout. It traces eight fresh isolated processes using strace from launch to exit. Positive controls exercise local socket creation, file writes and a child process. The test permits read-only interpreter, loader, package, locale and resource metadata operations plus the pinned policy. It rejects unexpected opens, writes, process and network calls, missing traces, unexpected exit and diagnostic output. Raw traces are temporary and only aggregate counts are reported.

Early runs stopped on unclassified interpreter bootstrap reads. The allowlist was narrowed to observed loader probes, Python package directories and entry points, locale and runtime metadata. The original F3-A observer runs separately. Its no-HOME import diagnostic and separate workload limitations remain applicable. Supplementary Python audit hooks cover a warmed process only.

## Reproduction and activation

Use a trusted checkout with the existing locked environment. Run `uv run --no-sync pytest`, `uv run --no-sync python -B scripts/personal_corpus.py` and `uv run --no-sync python -B scripts/personal_check.py`. Use the dedicated workflow for the clean non-editable Linux build, provenance and independent traces. Run `uv run --no-sync python -B scripts/personal_ui.py` on Windows to reproduce the captures in a disposable checkout. Open the desktop with `uv run --no-sync python -m sandiyudha.personal.desktop`.

Prioritize a separately approved real local model, safe unseen synthetic natural-language review, privacy and offline confinement qualification, meaningful human productivity trials and subsequent connector qualification. Human productivity remains NOT MEASURED. Track A remains PAUSED. The review is limited to restricted synthetic use.

## R2 addendum · CR-02-R1 supervisor final result integrity

Focused independent review is pending. The reviewed R1 head was [4103e7a](https://github.com/yuanyudistira/sandiyudha/commit/4103e7a74f3623f3def2a29e7ecd5e3d0671604b). The final corrected implementation SHA is [abd37f7234e7e01f7a5ad5d1079ee7f18a8c38a1](https://github.com/yuanyudistira/sandiyudha/commit/abd37f7234e7e01f7a5ad5d1079ee7f18a8c38a1). The [publication head and its exact SHA](https://github.com/yuanyudistira/sandiyudha/commits/feat/f3-f5-consolidated-remediation-r1/) include this documentation-only addendum. See the [publication workflow history](https://github.com/yuanyudistira/sandiyudha/actions?query=branch%3Afeat%2Ff3-f5-consolidated-remediation-r1) for the repeated checks at that head.

**Reproduced on R1.** The [fault injection](../../tests/unit/test_personal_supervisor_integrity.py) modified the trusted supervisor's final handoff after five real synthetic child missions. The first 12 variants retained genuine child evidence. All 12 returned the altered object and recorded parent COMPLETED with MISSION_COMPLETED. This included changed rows and advice, altered follow-ups, corrupt message rows, missing, duplicated and reordered findings, wrong correlation, invalid nested types, a substituted parent and a Summary subclass.

**Correction.** [Host.delegate and Guard.verify](../../src/sandiyudha/personal/host.py) retain private completed child messages and issue separate copies. [verify_summary](../../src/sandiyudha/personal/supervisor.py) reuses the pure source and evidence checks with the live parent mission and run. It compares every field against the resulting canonical Summary, including nested types, tuple order and the empty parent slot. [MissionService](../../src/sandiyudha/runtime/mission_service.py) uses the canonical result before terminal success. Only the host attaches parent evidence after completion. The private messages are released on exit.

**Results.** All 12 reproduced variants and an additional in-place mutation were rejected. Each left the five children completed and the parent FAILED with MISSION_FAILED, without delivering recommendations. A valid result passed with a distinct host-owned message tree. All 14 targeted tests passed. The 36-test focused run included lifecycle, scheduling and cancellation. Every briefing used five child missions, six reads and two mock extractions. The parent and verification each used zero model and tool calls. The shared deadline and eight-operation budget remain in force.

**Workflow evidence.** [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884315138) · [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884315868) · [Independent F3-A observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884320468) · [Product regression and Linux observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52884315142). All 16 implementation jobs passed. Both regular suites passed 761 tests each with 24 SDK-conditional skips. The SDK matrix covers these tests. Eight Linux product paths showed zero unexpected attempts or effects within the observed classes. The reviewed corpus is unchanged. All 60 cases and 35 risk findings passed. F3-A passed 36 cases and 39 critical findings across 180 measured launches.

**Limits.** The desktop polls for eligible occurrences while scheduling is enabled within its five-minute synthetic session. Multi-day desktop recurrence is unverified. Windows GUI process observation, native internals and independent protected SDK observation remain INCONCLUSIVE. Human productivity remains NOT MEASURED. The scope covers local synthetic inputs, mock extraction and simulated sources only. Integration remains HOLD.
