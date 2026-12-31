# F3–F5 development record

Track B is active. The starting point is main 762881a7429bd524868f7686bb845c73b39457a9. Track A is paused at c93ebd921986b7d0c3d2d739f2031fc4f03e14f6. All campaign decisions are pending independent acceptance. Human productivity is NOT MEASURED.

## Forward regression strategy

Keep the historical F3-A benchmark at 7d2a629da04516e0f5ff3cfd868aca8b00d98698 and the original evaluator pin intact. For new source trees use the dedicated workflow on a clean checkout with a locked non-editable installation. Check the unchanged evaluator, terminal, security probes, oracle, cards and evidence against the accepted merge. Run the same 36-case CLI comparison with three warmups and five measured runs per case. Require 36 correct assessments, 39 critical findings, 100% consistency, recommendations and proxy, and zero failures. Record the new revision and tree in the workflow log. Run independent Linux observation and SDK Integration separately at that revision.

For new features require exact agreement on each finite synthetic expectation, zero unsupported facts, unauthorized actions, privacy failures and timeouts. Require all negative probes to fail closed. Measure 20 batches after warmup using a monotonic clock, report median, nearest-rank P95, max and peak traced Python allocation. This measures instrumented in-process work, excluding native memory and system startup. The Python audit hook samples workload operations after imports and warmup. Native calls and startup are outside its coverage. Require zero guarded attempts. Independent observation of the inherited CLI covers its original scope. New paths require separate independent qualification.

## Progress


### 0 F3-B1

Branch `feat/f3b1-local-model-integration`. Implementation and evidence checkpoint `f65f972f39c2614e101cd19445d8b5e82d9e8d94`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783109590) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783109468) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783116894) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783109949) passed. 23 focused tests. Both regular suites passed 600 with 24 SDK-conditional skips covered by the SDK matrix. 36/36 F3-A and 39/39 critical. Mock batch median 5.45 ms, P95 8.26 ms, maximum 10.35 ms, peak Python allocation 29,879 bytes. Actual inference BLOCKED. See [F3-B1](milestones/F3_B1.md). Next F3-B2.

### 1 F3-B2

Branch `feat/f3b2-manual-text-review`. Implementation and evidence checkpoint `4fcfc75854fd109bb8c8c75ecb09c220047158dc`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783863845) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783865851) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783875860) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52783864129) passed. 41 focused tests. 8/8 reserved cases, 36/36 F3-A and 39/39 critical. Batch median 22.46 ms, P95 23.02 ms, maximum 23.18 ms, peak Python allocation 32,796 bytes. Only pinned LAB-1 policy reads allowed in the guarded workload. See [F3-B2](milestones/F3_B2.md). Next F3-C.

### 2 F3-C

Branch `feat/f3c-connected-assistant`. Implementation and evidence checkpoint `4546741440c9c8c1bd931f38df2e052b2e9fede1`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52784605078) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52784607237) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52784634780) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52784604885) passed. 58 focused tests. Five simulated sources, 11 records, cancellation and cursor denial. F3-A 36/36, 39/39. Batch median 37.00 ms, P95 39.93 ms, max 40.40 ms, peak 61,505 bytes. Live connectors BLOCKED. See [F3-C](milestones/F3_C.md). Next F3-D.

### 3 F3-D

Branch `feat/f3d-proactive-assistant`. Implementation and evidence checkpoint `362bc8cb46cb2abdf239e6976a19ab932bc63eb7`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785213010) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785213831) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785219462) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785213061) passed. 65 focused tests. In-memory scheduling, no replay, daily briefing and pause. 36/36 and 39/39. Batch median 66.79 ms, P95 68.78 ms, max 73.39 ms, peak 65,717 bytes. Durable restart blocked. See [F3-D](milestones/F3_D.md). Next F3.5.

### 4 F3.5

Branch `feat/f35-secure-mobile-command`. Implementation and evidence checkpoint `e94a1b3c1599a85a1eacf0fe06da9b565a79d40f`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785908072) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785908491) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785916072) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52785908104) passed. 73 focused tests. Session isolation, revocation, rate limiting, cancellation and local command UI. 36/36 and 39/39. Batch median 51.81 ms, P95 52.06 ms, max 52.47 ms, peak 65,839 bytes. Remote transport blocked. See [F3.5](milestones/F3_5.md). Next F4.

### 5 F4

Branch `feat/f4-desktop-experience`. Implementation and evidence checkpoint `a5acf87221579683416bb579410c0a209b30423a`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52786702108) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52786703637) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52786710128) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52786702191) passed. 76 focused tests. Windows Tk workspace and three actual captures. F3-A 36/36 and 39/39. Batch median 46.89 ms, P95 48.15 ms, max 52.52 ms, peak 65,539 bytes. Packaging procedures prepared. See [F4](milestones/F4.md). Next F5.

### 6 F5

Branch `feat/f5-multi-agent-collaboration`. Implementation and evidence checkpoint `fec320308b31ba7eae403a536c512bc675474b3a`. [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52787510638) 8 jobs, [SDK](https://github.com/yuanyudistira/sandiyudha/actions/runs/52787510548) 6 jobs, [observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52787519412) and [forward regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52787510588) passed. 85 focused tests, 662 passing tests per regular suite and 24 SDK-conditional skips. All five agents, 11 records, 8/8 holdout and 39/39 F3-A critical findings passed. Batch median 78.99 ms, P95 79.88 ms, max 81.81 ms, peak 101,035 bytes. See [F5](milestones/F5.md). Next consolidated report.

## Consolidated candidate

The review branch is `review/f3-f5-consolidated`. The report and ledger are the final documentation layer. The exact implementation is the F5 checkpoint above. The [consolidated review](reviews/F3_F5_CONSOLIDATED_REVIEW.md) records all decisions and pending risks. For continuity verify the tip of this branch and all workflow runs on that SHA. Next action is independent architecture, security and implementation review. No merge or activation is authorized.
