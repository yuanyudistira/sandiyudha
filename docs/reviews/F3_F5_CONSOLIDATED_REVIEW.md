# F3–F5 consolidated review

**PENDING INDEPENDENT ACCEPTANCE.** The synthetic assistant offers bounded manual review, local commands, five simulated sources and a foreground briefing. The operator retains every decision. The implementation runs in a single local process and uses synthetic labels. Model inference, provider access, remote transport and production installation remain BLOCKED. Human productivity is NOT MEASURED.

## Milestones and dependency chain

Each implementation checkpoint is the direct parent of the next. The evidence record identifies the exact revision, command and test runs for each milestone. Each branch carries all previous changes. The consolidated report is a documentation commit on top of F5.

| Milestone | Implementation and evidence | Scope |
|---|---|---|
| F3-B1 | [f65f972f39c2614e101cd19445d8b5e82d9e8d94](https://github.com/yuanyudistira/sandiyudha/commit/f65f972f39c2614e101cd19445d8b5e82d9e8d94) | Mock extraction with optional protected SDK profile. SIMULATED inference. |
| F3-B2 | [4fcfc75854fd109bb8c8c75ecb09c220047158dc](https://github.com/yuanyudistira/sandiyudha/commit/4fcfc75854fd109bb8c8c75ecb09c220047158dc) | Bilingual bounded text and advisory workflow. Eight-case holdout. |
| F3-C | [4546741440c9c8c1bd931f38df2e052b2e9fede1](https://github.com/yuanyudistira/sandiyudha/commit/4546741440c9c8c1bd931f38df2e052b2e9fede1) | Five SIMULATED read-only sources. Eleven records. |
| F3-D | [362bc8cb46cb2abdf239e6976a19ab932bc63eb7](https://github.com/yuanyudistira/sandiyudha/commit/362bc8cb46cb2abdf239e6976a19ab932bc63eb7) | Foreground daily schedule, pause and cancellation. In-memory only. |
| F3.5 | [e94a1b3c1599a85a1eacf0fe06da9b565a79d40f](https://github.com/yuanyudistira/sandiyudha/commit/e94a1b3c1599a85a1eacf0fe06da9b565a79d40f) | Local command interface and SIMULATED identities. |
| F4 | [a5acf87221579683416bb579410c0a209b30423a](https://github.com/yuanyudistira/sandiyudha/commit/a5acf87221579683416bb579410c0a209b30423a) | Tk desktop, packaging procedure and captures. |
| F5 | [fec320308b31ba7eae403a536c512bc675474b3a](https://github.com/yuanyudistira/sandiyudha/commit/fec320308b31ba7eae403a536c512bc675474b3a) | Supervisor, five delegated read missions and a consolidated briefing. |

All rows are IMPLEMENTED and TESTED within the scope indicated. The [campaign ledger](../F3_F5_PROGRESS.md) records the branch names, test results, measured performance and workflow links. The parent of B1 is [accepted main](https://github.com/yuanyudistira/sandiyudha/commit/762881a7429bd524868f7686bb845c73b39457a9). Each subsequent parent is the previous row. The pinned F3-A application is [8ac8cad](https://github.com/yuanyudistira/sandiyudha/commit/8ac8cadddcf1bd5413331dfbb3a66f1c6e689395). The historical evaluation is [7d2a629](https://github.com/yuanyudistira/sandiyudha/commit/7d2a629da04516e0f5ff3cfd868aca8b00d98698). Its benchmark tree is `a14a927dff952195e7256f8c5032502537712d68`. The lock tree entry is `b4dde5bed527f3aa062f0383e31acc9c8a8f3054`. SQLite v5 and the SandiRaksa 1.1.0.dev6 pin are preserved. The SDK workflow includes a new protected extraction test. The hosted runner reported Node.js 20 deprecation for existing pinned actions and ran them with Node.js 24. Review action upgrades separately.

## Acceptance measurements

Each milestone ran eight CI jobs, six SDK jobs, one independent observation and one forward regression. Regular suites conditionally skip 24 SDK cases per Python version. The SDK matrix runs those cases on Linux and Windows with Python 3.12 and 3.13. The inherited F3-A gate passed all 36 cases, 39/39 critical findings and 180 fresh CLI runs per checkpoint. The 100% consistency, recommendation and proxy measurements concern the fixed F3-A set.

The F5 implementation revision ran 662 passing tests per regular suite and 85 focused campaign tests. The guarded workload had median 78.99 ms, P95 79.88 ms, maximum 81.81 ms and peak traced allocation 101,035 bytes. The F3-A forward CLI median was 339.55 ms and P95 was 347.07 ms. The F5 workload validates five extraction examples and eight manual requests. All eight dispositions and all five critical risk labels matched. The eight categories, seven durations and four expiry values matched their source positions, with absent values represented explicitly. The guarded workload used 20 batches with zero failed batches and zero unauthorized operation attempts in the monitored classes. Reported peak memory is Python allocation only. Elapsed time includes repeated evaluations and the guard. Each milestone changes the workload, so the measurements are unsuitable as a speed comparison.

## Reproduction

Use a trusted checkout with the preprovisioned, locked dev environment. Run `uv run --no-sync pytest`, `uv run --no-sync python -B scripts/forward_review.py` and `uv run --no-sync python -B scripts/personal_check.py`. The first forward command requires the non-editable build and a clean Git checkout with baseline history. Run SDK Integration and F3-A observation by workflow dispatch on the exact revision. The scoped observer uses the original Linux workload.

Start `uv run --no-sync python -m sandiyudha.personal.desktop`. Enter `minta vpn selama 4 jam berakhir 3` and inspect the conflict. Submit and run Email Review. Choose Daily briefing to exercise the supervisor. Check E1 for a pending request, A1 for missing requirements, A2 for an excessive requested window, M1 for follow-up and S1 for priority triage. Confirm all 11 rows including notices. Pause the schedule or stop the workspace. Use the compact interface via `uv run --no-sync python -m sandiyudha.personal.command`.

### Windows UI evidence

- [Manual review](screens/manual.bmp)
- [Daily briefing](screens/briefing.bmp)
- [Compact command interface](screens/command.bmp)

## Security and architecture

The seven pillars retain their roles. The contract layer bounds values and message types. MissionService and the built-in registry own execution. ModelGatewayFacade selects the sole mock route and applies privacy controls. The tool dispatcher mediates scoped retrieval. Policy, limits and active runs enforce host grants. Knowledge is limited to ephemeral synthetic data. Evaluation and the local interfaces project only advisory results.

| Invariants | New evidence |
|---|---|
| S01–S05 | Bilingual finite grammar, source positions, pinned rules, duplicate and invalid field rejection, unsupported claim tests |
| S06–S10 | Per-source policy, read-only tool routing, mock-only model registry, protected SDK profile, payload-free diagnostics, scoped operation checks and inherited regressions |
| S11–S13 | No approval authority, cancellation and replay guards, session isolation, bounded parent and child runs, correlation and source validation |

## Residual risks and review decisions

The mock is a deterministic extractor. Input is a finite bilingual grammar. Generalization to free text is INCONCLUSIVE. The holdout is authored separately from examples within this campaign and requires independent reviewer validation. Only the protected profile exercises SandiRaksa. The mock profile depends on token allowlisting. Human judgment and productivity require a separately approved unseen-input trial. Synthetic labels have no organizational authority.

All sources are SIMULATED. Provider access requires per-connector trust, permissions, revocation, credential custody and privacy qualification. The ephemeral daily clock is foreground-only and loses its cursor across restarts. Sessions are synthetic process-local identities. An authenticated transport requires separate review. The desktop depends on a trusted OS and terminal. Clean-device deployment and update provenance remain open. Supervisor coordination is local and sequential. F2.1 and F2.2 are deferred. Track A remains paused.

The Linux observer covers the inherited installed F3-A CLI. The F5 run reported 38 independent traces, two fault traces, positive controls for file writes, sockets and process execution, and zero unexpected attempts or effects. A separate no-HOME import diagnostic recorded two failed local name-service cache connections. Python audit hooks additionally guard the synthetic campaign workload after imports and warmup. Native operations outside these hooks, full platform confinement and independent evidence on new paths remain INCONCLUSIVE. Measurements are instrumented Python allocations and batch latency, with no claim about inference speed or human performance.

## Recommended integration sequence

Review B1 privacy, model boundaries and the forward benchmark first. Review B2 with an independent bilingual corpus. Then review C and D for source isolation and scheduling. Evaluate F3.5 and F4 together for session safety and operator workflow. Review F5 delegation and failure handling last. Require a separate controlled integration decision and exact revision checks before any merge.
