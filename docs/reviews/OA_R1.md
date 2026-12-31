# OA-R1 — PR #10 remediation for architecture review

**Disposition requested** — Focused independent review of the synthetic-only candidate. Merge remains on hold pending formal architecture acceptance and Product Owner authorization. The [original merge request](OA_MERGE_REVIEW.md) and [consolidated review](OA1_OA4_CONSOLIDATED_REVIEW.md) remain historical evidence.

| Reference | Value |
|---|---|
| Reviewed head | `cd224b697829ea2563d0a2a5c98461a421742f29` |
| Remediation implementation | `ef16ad5a1d4eab7fa8f597f1a0bd562710c14b03` |
| Application tree | `f75ba37b48f46c1074de416bc3fe8da903fbf891` |
| Gateway operations tree | `45329d795bd44c1155a2c15cdb1f72421fb9f1c8` |
| Main baseline | `e878c081489419af8fa1f05a090e3491c6c5580d` |
| Paused Track A | `c93ebd921986b7d0c3d2d739f2031fc4f03e14f6` |

[Implementation diff](https://github.com/yuanyudistira/sandiyudha/compare/cd224b697829ea2563d0a2a5c98461a421742f29...ef16ad5a1d4eab7fa8f597f1a0bd562710c14b03) · [PR #10](https://github.com/yuanyudistira/sandiyudha/pull/10) · [PR checks](https://github.com/yuanyudistira/sandiyudha/pull/10/checks)

## Remediation evidence

| Finding | Change and evidence |
|---|---|
| OA-R1.1 — Mandatory observation | The [launcher](../../ops/oa/launch.py) routes Workspace, Benchmark, N005 and CA01 through the same monitored startup. Personal is disabled. Mock and Simulated remain offline. The [offline entry point](../../ops/oa/probe.py) rejects online requests. The [supervisor](../../ops/oa/observation.py) requires an initial sample before releasing the proxy envelope and an observed listener before admitting work. |
| OA-R1.2 — Session lifetime | The [PowerShell launcher](../../ops/oa/Start-Assistant.ps1) accepts `-IdleSeconds` and `-MaxSessionSeconds`. Defaults are 1800 seconds idle and 28800 seconds maximum. Invalid or inverted limits fail closed. Only operator activity resets idle time. Health checks, observer samples and background work do not extend it. Both deadlines use a monotonic clock. |
| OA-R1.3 — Draft integrity | The [workspace](../../src/sandiyudha/operational/workspace.py) binds each request to the exact input, revision and channel. Editing invalidates the display. A late result for a different revision is discarded. The case label follows the input. Only accepted, current results enter the in-memory cache. Reopening a cached entry requires the exact source and a valid session. |
| OA-R1.4 — Regression | [Session tests](../../tests/unit/test_oa_r1.py) exercise expiry boundaries, invalid limits, observer termination, lost heartbeat, denied startup, all online modes, failure, cancellation and shutdown. The [Tk exercise](../../ops/oa/workspace_check.py) checks actual event delivery, including a changed input during a deliberately delayed review. The existing Windows CI matrix runs this exercise. |
| OA-R1.5 — Cost evidence | Estimates, attempt reservations and actual billing are distinguished below. |
| OA-R1.6 — Independent verification | The implementation and documentation are separate commits. Verify the PR head and GitHub's temporary merge tree using the procedure below. Exact run IDs and final results are recorded on PR #10 after publication. |

## Session and network controls

The [Windows observer](../../ops/oa/Observe-N005.ps1) samples the launcher and proxy process IDs, including their interpreter children. The supervisor receives a preflight sample before the proxy receives any credential. The listener must subsequently appear at `127.0.0.1:4000`. The supervisor forwards a heartbeat only on valid samples. Missing heartbeats expire after 15 seconds. A separate watchdog operates while Tk is busy. Process death, invalid frames, unexpected destinations and observation loss revoke the session and close the control pipes.

[Proxy startup](../../ops/oa/boot.py) requires a live lease for external resolution and connection. [Ingress](../../ops/oa/ingress.py) checks readiness at admission and before forwarding a successful response. [Transport](../../ops/oa/transport.py) checks the lease at dispatch and after the response, enforces TLS and permits only the approved HTTPS completion route. [Mission admission](../../src/sandiyudha/operational/mission.py) and the [host](../../src/sandiyudha/personal/host.py) recheck the active session before model use and after completion. A lost observer blocks new work and late output. A request transmitted before cancellation can still finish upstream.

The key is read into a hidden PowerShell prompt. The temporary BSTR and SecureString are disposed after handoff to the client through stdin. The proxy owns the provider key during operation. Closing the workspace or pressing Emergency stop clears the session token and cached drafts and closes the proxy control pipe. No persistent credential store is introduced. Same-user process isolation and secure erasure of all transient runtime copies are outside the demonstrated scope.

**Residual risk** — TCP snapshots can miss short-lived connections. Sampling does not establish complete observation of native libraries, DNS internals or provider processing. The independent check covers the owned processes and the expected network boundary. Full external qualification remains inconclusive. No paid request was used for this remediation.

## Review states

| State | Delivery rule |
|---|---|
| COMPLETED | A validated result belongs to the current request and input revision. |
| CACHED | The same approved source retrieved a previously delivered result. No additional call was made. |
| STALE | The input changed. The old result is cleared and a late response cannot be displayed under the new input. |
| FAILED | No usable draft is delivered. There is no automatic retry. |
| CANCELLED | The cancellation signal suppresses delivery, including a result waiting in the UI queue. |
| STOPPED | New admission is disabled and the session is revoked. |

## Estimated spending and provider billing

The estimate for a completed response uses reported prompt and completion token counts at USD 0.15 and USD 0.60 per million respectively. The 4096 input and 512 output token ceilings give USD 0.0009216 at those rates. The ingress reserves USD 0.002 for each attempted request before upstream dispatch. A maximum of 105 distinct attempts reserves USD 0.21 within the approved USD 0.25 estimate ceiling. Failed requests can consume a reservation even when usage is unavailable. An in-memory reservation resets when a new session starts.

Actual provider billing can differ due to cached input, pricing changes, incomplete usage records and billing adjustments. A local estimate cannot establish the amount charged. Reconcile the authorized project and time window against the provider's cost records or invoice. No billing account access or financial reconciliation was performed. [Model pricing](https://developers.openai.com/api/docs/models/gpt-4o-mini) · [OpenAI usage and costs](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)

## Verification and reproduction

On the Windows development checkout, lint and formatting passed. The selected 100 tests passed, including 71 OA tests and 29 inherited desktop, host and supervisor tests. The Tk exercise passed on the Windows event loop. The observed offline proxy bound to loopback. Terminating its observer caused `OBSERVATION_LOST`, revoked the control pipe and released port 4000. This is a local fault-injection result. No provider credentials were used.

The [offline smoke check](../../ops/oa/smoke.py) now forwards the launcher readiness guard. The rerun exercised actual Tk and LiteLLM with the N005 fixture, rejected a repeated request, and confirmed shutdown. The observed startup was 79.3 seconds. This single run provides no production latency estimate.

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
$python = '.\.venv-oa-client\Scripts\python.exe'
& $python -B -m pytest -q -o addopts='' (Get-ChildItem tests/unit/test_oa*.py).FullName tests/unit/test_personal_desktop.py tests/unit/test_personal_host.py tests/unit/test_personal_supervisor_integrity.py
& $python -B ops/oa/workspace_check.py
& $python -I -B ops/oa/smoke.py
.\ops\oa\Test-Gateway.ps1
```

For independent review, fetch the PR head and compare its `src` and `ops/oa` trees with the implementation above. Check that the two parents of the GitHub merge candidate are main and the exact PR head, and that its tree matches the proposed tree. Compare `uv.lock`, `DEPENDENCY_MANIFEST.md`, `pyproject.toml`, the historical review fixtures and the R1 corpus against main. Compare both isolated proxy and client locks against the reviewed head. Confirm 8 CI, 6 SDK Integration, 1 F3-A observation and 1 personal regression job on the pull-request event. Check all job conclusions, including Windows Tk. Confirm the Track A branch separately.

## OA5 proposal — design only

The current external admission set stays fixed. The proposed next milestone would introduce a separate, reviewed process for previously unseen synthetic requests.

1. Extract candidate facts locally with source positions, unknown values and explicit conflicts. Reject unsupported categories and ambiguous ownership. Keep the original text local.
2. Inspect the original input and proposed minimized payload using the pinned SandiRaksa SDK. Block uncertain classifications, failed evidence, identifiers and prohibited content. Never use a checkbox alone to establish synthetic provenance.
3. Preview the exact outbound content, provider, destination, applicable policy and estimated cost. Bind an explicit human authorization to the digest, destination and single attempt. Any edit invalidates authorization.
4. Freeze independently labelled synthetic examples before evaluation. Measure valid-input coverage, unsupported facts, false authority, critical recall, rejection reasons, privacy violations, destination violations and per-case cost. Include unattempted cases in denominators. Require zero fabricated approvals or prohibited disclosure.

OA5 has no implementation or external admission expansion in this review. No organizational data, operational credentials, real connectors, additional providers, Kiro execution, autonomous actions or Track A changes are authorized.
