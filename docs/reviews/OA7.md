# OA7 · Qualification and operations

## Readiness

**Restricted offline prototype ready for independent review.** The [OA5 evaluation](OA5.md) and [OA6 operator guide](OA6.md) describe the supported synthetic workflows. The [OA7 architecture](../architecture/OA7.md) describes the boundary between local inspection, human consent and execution. The historical [gateway acceptance](../architecture/OA_ACCEPTANCE.md) still governs online admission. Track A remains paused. No enterprise, new provider, Kiro execution, organizational data, durable memory or production activation is included.

| Path | Selection and enforcement | Result |
| --- | --- | --- |
| Offline | Local bounded intake, manual text, no transport | Available in the client |
| Personal Cloud | Existing observed LiteLLM at loopback port 4000, exact approved inputs, OpenAI GPT-4o mini, verified upstream TLS | Existing restricted scope only |
| Enterprise Private | Explicit host configuration, reviewed endpoint, identity and classification, approved network, TLS, authentication and fresh capability evidence | Preflight fixtures only, execution blocked |
| Anthropic | Disabled provider definition | Rejected, no automatic fallback |
| Kiro | Single-use mock ticket and fixed subprocess contract | Synthetic test doubles only |

The profile definitions are in [profiles.py](../../src/sandiyudha/operational/profiles.py). The [preflight](../../src/sandiyudha/operational/routing.py) checks supplied evidence, not a live network. A positive result cannot dispatch a request. The personal route still needs the existing host mission, privacy check, observation, admission set and budget. Enterprise always returns a blocked decision even with matching evidence. Offline does not attempt detection or automatic switching.

## Local installation and demonstration

Use a clean checkout of the review branch and an existing uv-managed Python 3.12 on Windows with Tk. The [client installer](../../ops/oa/Install-Client.ps1) verifies the lock and pinned SandiRaksa wheel. It creates a dedicated environment only when absent. Use the existing environment if present. No proxy, local weights or keys are necessary for Offline. The separate [gateway lab instructions](../../ops/oa/README.md) govern the historical approved cases.

```powershell
# First installation only
.\ops\oa\Install-Client.ps1
# Start a local synthetic session
.\ops\oa\Start-Assistant.ps1 -Mode Offline -IdleSeconds 1800 -MaxSessionSeconds 28800
```

Choose **Akses**, enter `Mohon akses VPN untuk subjek 1 selama 12 jam.` and select **Tinjau**. Check the source offsets, WINDOW risk, missing evidence and advisory denial. Edit the draft, view the proposed payload and confirm the offline rehearsal. Change the request and check that the previous preview is revoked. Select **Notulen** for the next turn. Use **Emergency stop** to clear the session. See [operator guide](OA6.md) for all six workflows.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
$py = '.\.venv-oa-client\Scripts\python.exe'
& $py -B -m pytest -q tests
& $py -B ops/oa/offline_check.py
& $py -B ops/oa/desk_check.py
& $py -B ops/oa/workspace_check.py
.\ops\oa\Inspect-Kiro.ps1
```

## Kiro inventory and interoperability

Windows inventory verified Kiro CLI 3.14.0 at `%LOCALAPPDATA%\Kiro-Cli\kiro-cli.exe` using only version and help. The installed help exposes model and agent selection, noninteractive execution, trust controls, workspace trust and structured output. The [prior assessment](OA_KIRO.md) documents identity choices and configuration risks. The help does not establish custom LiteLLM support or isolation from inherited MCP servers, configuration, authenticated sessions or child processes.

The [delegation contract](../../src/sandiyudha/operational/delegation.py) accepts only the static synthetic review capability. The host confirms one proposal and issues a 30-second ticket with an opaque operation ID. The existing [mock adapter](../../src/sandiyudha/operational/kiro.py) constrains the test double to a fresh temporary directory, fixed arguments, empty tool trust, restricted environment, three seconds and 8192 bytes. It accepts only the exact advisory fixture. No real executable is invoked by the adapter. The host retains bounded operation metadata. No user text, secrets or tool grants pass to the adapter.

Future MCP and A2A adapters may translate a versioned, untrusted task proposal into the local proposal type after validating its origin and scope. No remote input can construct a trusted approval or transfer credentials, executable arguments, tools or tickets. External task execution requires a separate disposable profile, verified child containment, approved network confinement and a review of the supported command surface.

## Enterprise qualification runbook

The following example uses a reserved fictional domain and is a test fixture only. It contains no credential or usable deployment target.

```text
mode=enterprise
enabled=false
endpoint=https://gateway.example.invalid/v1
gateway_identity=test-gateway
principal=synthetic-principal
model=test-model
classification=PUBLIC
network=approved_vpn
credential_ref=unprovisioned
tls=true
required_capabilities=structured_output,advisory_review
```

1. Obtain separate approval for the exact service, identity, approved model, data class, policy, spending limits and network boundary. Establish a scoped, transient credential provisioned outside the assistant.
2. Verify deployed endpoint allowlist and enterprise identity with a trusted health producer. Require hostname and certificate-chain validation, authenticated principal, authorized network context, independently observed traffic and compatible capabilities. Reject redirects, unknown endpoints and evidence older than 15 seconds.
3. In an approved isolated lab, test disconnect, revoked access, TLS failure, mismatched model and VPN-only access. Require zero fallback and zero unauthorized traffic. Validate privacy, provider terms, evidence retention and audit boundaries before any synthetic inference.
4. Submit the deployment and evidence for independent review. This branch has no enterprise transport or activation flag. Keep blocked until a separately reviewed integration is authorized.

## Security controls and residual risks

| Threat | Control and evidence | Remaining gate |
| --- | --- | --- |
| Prompt injection and false authorization | Bounded intake, LAB-1 and explicit evidence checks | Unsupported paraphrases, negation and nuanced claims can be misinterpreted |
| Sensitive content and context leakage | Local originals, closed projection, SDK evidence and session expiry | SDK cleanliness cannot prove provenance or prevent inference from projected facts |
| Replay and stale results | Session-bound digest, single-use approval, revision checks, cooperative stop | Upstream processing may continue after cancellation |
| Incorrect destination | Exact profile, allowlist and health comparisons, no fallback | No independent enterprise probe or live VPN verification |
| Untrusted delegation | Fixed capability, sanitized fixture, bounded output and metadata audit | Same-user process isolation and real child containment are unqualified |
| Network activity | Python audit tripwires and inherited Linux process observation | New GUI, protected SDK, native internals and actual enterprise network remain inconclusive |
| Decision quality | Frozen offline labels, human review and no execution rights | Real-model performance and human productivity remain unmeasured |

The offline SDK harness observed zero guarded Python network or subprocess attempts across 150 inputs. It admitted 80 previews and blocked 70. This is scoped evidence. It cannot characterize native libraries or provider behavior. Windows client checks passed 130 OA tests and both Tk smoke scripts. The 25 OA7 tests include endpoint, certificate-evidence, authentication, model, network, expiry, replay, cancellation and forged-ticket cases. No paid inference or real Kiro operation was attempted. Independent review is requested for each stacked PR. No merge of OA5–OA7 is authorized.
