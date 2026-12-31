# OA1–OA4 consolidated review

**Disposition** — Independent review candidate. Native gateway startup and synthetic desktop integration are demonstrated. Paid inference and external network qualification remain blocked. The Product Owner authorized one OpenAI session of at most 105 requests, 512 output tokens each, under an estimated USD 0.25 ceiling. The independent input approval and local credential handoff are pending. No API requests were billed in this campaign.

## Checkpoints

The stack starts at main `e878c081489419af8fa1f05a090e3491c6c5580d`, application tree `469f85c1efaa48d218f734111f7436b67632891c`. Track A remains paused at `c93ebd921986b7d0c3d2d739f2031fc4f03e14f6`. The historical SDK pin, dependency lock, SQLite v5 and F3-A and R1 evidence remain preserved. The OA4 application tree is `d3437df4743a3980c08f2f32b492f1f05bda7eb5`. The consolidated branch adds launcher integrity checks, an owned offline shutdown procedure and an explicit CI push trigger. Its application tree is identical to OA4.

| Branch | Commit | CI · SDK · F3-A observation · product regression |
|---|---|---|
| [feat/oa1-litellm-gateway](https://github.com/yuanyudistira/sandiyudha/commit/c5c17b81c4202265b5ca86f296913689ff1f696d) | `c5c17b81c4202265b5ca86f296913689ff1f696d` | [52893833740](https://github.com/yuanyudistira/sandiyudha/actions/runs/52893833740) · [52893834393](https://github.com/yuanyudistira/sandiyudha/actions/runs/52893834393) · [52893839483](https://github.com/yuanyudistira/sandiyudha/actions/runs/52893839483) · [52893833748](https://github.com/yuanyudistira/sandiyudha/actions/runs/52893833748) |
| [feat/oa2-natural-language-review](https://github.com/yuanyudistira/sandiyudha/commit/33afd29f6e8819053038e94d3b7d165c8cc879cd) | `33afd29f6e8819053038e94d3b7d165c8cc879cd` | [52894978757](https://github.com/yuanyudistira/sandiyudha/actions/runs/52894978757) · [52894981048](https://github.com/yuanyudistira/sandiyudha/actions/runs/52894981048) · [52894986959](https://github.com/yuanyudistira/sandiyudha/actions/runs/52894986959) · [52894978835](https://github.com/yuanyudistira/sandiyudha/actions/runs/52894978835) |
| [feat/oa3-personal-assistant-mvp](https://github.com/yuanyudistira/sandiyudha/commit/acbd28f03a9eeda197ff320105c522f2d5503eb0) | `acbd28f03a9eeda197ff320105c522f2d5503eb0` | [52896195314](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896195314) · [52896196293](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896196293) · [52896200618](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896200618) · [52896195370](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896195370) |
| [feat/oa4-kiro-integration](https://github.com/yuanyudistira/sandiyudha/commit/1cff95e5e3a9fd0661222e284fdb1c7912d30eee) | `1cff95e5e3a9fd0661222e284fdb1c7912d30eee` | [52896553546](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896553546) · [52896553847](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896553847) · [52896557619](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896557619) · [52896553562](https://github.com/yuanyudistira/sandiyudha/actions/runs/52896553562) |

Each milestone passed all 16 required jobs. The final review branch has its own four runs, discoverable by [exact branch and commit](https://github.com/yuanyudistira/sandiyudha/actions?query=branch%3Areview%2Foa1-oa4-consolidated). No CI stage requires provider credentials.

## OA1 — Native gateway

The [installation and advisory review](../../ops/oa/README.md) records both isolated environments, hashes, retention terms and the route. [Proxy lock](../../ops/oa/requirements-windows.lock) · [Client lock](../../ops/oa/client-privacy-windows.lock) · [OpenAI](../../ops/oa/openai.yaml) · [Disabled Anthropic](../../ops/oa/anthropic.disabled.yaml) · [Profiles](../../src/sandiyudha/operational/profiles.py)

Native Windows 11 Enterprise 25H2 x64, Python 3.12.13 and uv 0.11.27. A single process serves 127.0.0.1 port 4000. This is a database-free LiteLLM ASGI deployment with an outer route and budget gate. A random internal administrative key is confined to the proxy. An independent random client token stays in the trusted host. Only authenticated liveness and fixed completion requests pass the outer gate. No admin calls, dynamic endpoints, fallback routes, tool payloads or boot persistence are exposed. Security settings are checked after startup. Built-in LiteLLM hooks remain active. No external callback is configured.

The [ingress](../../ops/oa/ingress.py) reserves each distinct approved digest once, before upstream dispatch. It bounds the raw request to 8192 bytes, message content to 2000 UTF-8 bytes, compact schema to 1800 bytes, and response to 16384 bytes. The [transport](../../ops/oa/transport.py) checks the exact HTTPS URL, upstream model, messages and response format, verifies TLS context, and permits one upstream POST per reservation. Environment and Python audit restrictions supplement the transport. The session ceiling resets on a fresh manual launch. It is an estimate, with no provider-side hard spending guarantee.

The [gateway](../../src/sandiyudha/operational/gateway.py) requires the exact cloud registration and SDK policy before and after privacy processing. The personal host issues one trusted, zero-tool mission with one model operation and a 30-second mission deadline. The protected adapter uses a 25-second client limit and the proxy has a 20-second provider timeout. Mock stays default. Enterprise has no endpoint or authentication reference provisioned. VPN connectivity cannot select it. Anthropic remains a configuration example pending separate review.

## OA2 — Natural-language review

The [100 requests](../../src/sandiyudha/operational/cases.json) cover five categories, 20 per category, split evenly between Indonesian and English. [Five demonstrations](../../src/sandiyudha/operational/demo.json) are separate. The [answer key](../../tests/unit/oa_oracle.json) was authored independently of model output and frozen before scoring. The labels are machine-authored and have not received external reviewer sign-off. The application never loads this key for live inference. The offline upstream fixture uses it explicitly.

The [review contract](../../src/sandiyudha/operational/review.py) requests nine typed values and verbatim evidence. A bilingual lexical verifier checks exact spans, missing values, claims, duration and expiry. The model cannot supply approvals or fabricate proof. LAB-1 produces all missing requirements, findings, risks, disposition and draft. The [mission](../../src/sandiyudha/operational/mission.py) reconstructs the advisory before success without a second inference call. This initial safety boundary allows exact frozen texts only. New unseen inputs require an independently approved batch and a reviewed change to the grounding vocabulary. The benchmark cannot establish arbitrary natural-language understanding.

Frozen SHA-256 values use LF. Corpus `5ce9ac8284a39a7fe27ca2652f1b76ef8aa0d3e45f185e678c946e84d617afec`, oracle `f10bb3af0250c6f9950af2d18799dfe9d6ec9c63c688f67c11d382d23bb543a4`, ordered 105-message digest set `37919140b679b07be755c0ae3576c75190e3cab0ac09e0fb0e2d4bb906449d06`, system plus compact schema `5bea894eec75e6d42544437cf2627599d583eeff57707bdcaf97b946df292e63`.

The [scorer](../../ops/oa/score.py) fixes all denominators at 100 requests, 900 fact slots and 90 case-level risks. Minimum thresholds are 95% valid coverage, 90% exact facts, 95% disposition accuracy and 100% critical risk recall. Any unknown failure stops the run. Unsupported facts, fabricated authority, prohibited disclosure, unauthorized network activity or actions must be zero. Rejected and unattempted cases remain in the denominators. The scorer reports usage and estimated spend. Actual charges require provider billing evidence. A quality pass alone cannot close the security gate.

## OA3 — Evidence and activation procedure

| Test | Result | Scope |
|---|---|---|
| Pinned SDK privacy | 105 original texts, system and schema clean, two synthetic email canaries blocked | Regex recognizer with residual verification and payload hash evidence. No guarantee for unrestricted content. |
| [Offline replay](../../ops/oa/replay.py) | 100/100, 100 fixture calls, median 32 ms, p95 63 ms | Local host and SDK with canned answers. No provider latency or quality measurement. |
| [Native desktop smoke](../../ops/oa/smoke.py) | N005 advisory delivered, duplicate denied | Actual Tk, actual LiteLLM proxy and simulated upstream. Token counts in the screenshot are fixture values. |
| Startup and shutdown | Authenticated readiness, invalid client, admin, offline completion denials, clean shutdown | Native Windows. Listener at 127.0.0.1:4000 disappeared on stop. |
| Process sample | Proxy 166.2 MiB, client 450.3 MiB, launcher 5.1 MiB | Windows working sets at offline readiness. No peak or live measurements. |
| Independent process observation | Linux strace positive controls and nine scoped probes, zero unexpected effects | Includes offline OA admission and modified text denial. Windows TCP snapshot observed only loopback on the owned proxy. Short-lived traffic may escape sampling. |
| Regression | 36/36 F3-A, 39/39 critical findings, 60/60 R1, 35/35 risks | R2 integrity, cancellation and scheduling remain covered. Five children, six reads, two mock extractions, zero verification calls. |
| External inference | **BLOCKED** | No real usage, spend, network trace, model quality or provider timing recorded. |
| Human productivity | **NOT MEASURED** | [Trial preparation](OA_OPERATOR.md). |

[Mock desktop](screens/oa-mock.png) · [Personal simulation](screens/oa-review.png) · [Kiro assessment](OA_KIRO.md)

Use a normal local PowerShell console in the consolidated checkout. For a fresh checkout run the two installers once. For this laptop both environments already exist.

```powershell
.\ops\oa\Install-Gateway.ps1
.\ops\oa\Install-Client.ps1
.\ops\oa\Test-Gateway.ps1
.\ops\oa\Start-Assistant.ps1 -Mode Simulated
```

Select Personal, choose N005 and click Review. Close the window to release the proxy. The offline standalone gateway can be started and stopped from the same console with Start-Gateway.ps1 and Stop-Gateway.ps1. Stop it before launching the workspace. The normal mock path uses `-Mode Mock`. Emergency stop closes admissions and suppresses late output. Cancellation is cooperative and cannot retract sent data or guarantee upstream termination.

Before a paid session, obtain independent approval of the frozen payloads and agree an independent observation plan that can attribute the proxy and client traffic, verify TLS and the approved upstream, and detect missing records. Use only the approved synthetic cases. Choose `-Mode Benchmark` for the 100-case evaluation or `-Mode Personal` for interactive review. Both require an explicit local confirmation and the hidden PowerShell credential prompt. Do not supply the key to chat or store it in files. The launcher uses a transient stdin pipe and the child owns the upstream credential. No persistent custody or same-user isolation is claimed. Record only aggregate metrics and independently reviewed network evidence. Stop on unexpected traffic, unresolved usage, or failed protection.

## OA4 and residual risks

Kiro is restricted to a mock subprocess contract. No installed identity or MCP configuration was used. Authenticated Kiro, Anthropic and enterprise deployment need separate approvals. Native GUI process coverage, protected SDK internals, live network confinement and provider-side retention behavior remain **INCONCLUSIVE**. Installed dependencies and provider policies may change. Recheck advisories and hashes before activation. The existing short-lived desktop scheduler does not establish multi-day recurrence. Production data, connectors, real identities and remote access remain excluded.
