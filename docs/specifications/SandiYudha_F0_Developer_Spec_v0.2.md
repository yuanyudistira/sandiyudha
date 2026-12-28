# SandiYudha — F0 Foundation & Architecture Bootstrap

**Version:** 0.2 (proposed implementation specification; remote command architecture added)  
**Target:** `yuanyudistira/sandiyudha` • branch `feat/f0-foundation`  
**Product:** Secure Personal Agentic AI Platform — Ready for the Mission.  
**Delivery:** working local Python package, architecture docs, contracts, offline reference mission, tests.  
**Deployment assumption:** personal laptop, Windows-first validation, portable Python core; optional authenticated mobile remote access in a later milestone.  
**License:** preserve existing Apache-2.0 LICENSE.

## 1. Objective and constraints

Build the smallest functioning foundation for a local-first, privacy-preserving, extensible agentic platform. Establish the seven logical pillars, not seven independently deployed services. F0 is offline and uses synthetic data only. Preserve the existing logo, LICENSE and useful .gitignore rules. Do not modify the other repositories, change repository visibility, push to main, or merge automatically. Do not add business-specific agents or live integrations in F0.

The repository is public: treat every tracked file, fixture, log, commit message, issue and PR as public. No internal company identifiers, actual email, telemetry, credentials, infrastructure paths, proprietary rules or copied internal documentation. Existing securityagent remains independent. Its companion code has not been cleared for public redistribution; read only for architectural concepts and implement original code. Record reuse decisions and license provenance; do not vendor any source from securityagent. SandiRaksa is MIT per its README and repository license should be checked before distribution. Consume it later through a versioned public interface, not copy-paste.

## 2. Repository structure

Use a standard `src` layout, one installable package and a modular monolith. Create the packages with __init__.py and minimal meaningful files listed below; deferred capabilities are documented, not fake implementations. Add files only where needed for the specified tests.

```text
sandiyudha/
├── README.md
├── AGENTS.md
├── LICENSE                         # preserve
├── SECURITY.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── .gitignore                      # extend, preserve useful rules
├── .env.example                    # placeholders only; no provider key in F0
├── .python-version
├── pyproject.toml
├── uv.lock                         # generate, commit if successful
├── SandiYudha Mission-Ready Emblem.png  # preserve
├── src/
│   └── sandiyudha/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── bootstrap.py           # composition root; dependency wiring
│       ├── config.py
│       ├── contracts/
│       │   ├── __init__.py
│       │   ├── agent.py           # manifest, protocol, run result
│       │   ├── mission.py         # mission, task, status, context
│       │   ├── model.py           # typed request/response, gateway protocol
│       │   ├── tool.py            # capability/tool request/result
│       │   ├── privacy.py         # classification, decision, privacy protocol
│       │   └── events.py          # metadata-only audit event
│       ├── gateway/               # P1 Model Gateway
│       │   ├── __init__.py
│       │   ├── model.py           # policy-aware facade
│       │   ├── privacy.py         # privacy gate contract adapter
│       │   └── mock.py            # deterministic fake model; no network
│       ├── governance/            # P2 Security & Governance
│       │   ├── __init__.py
│       │   ├── policy.py          # explicit allow rules, deny by default
│       │   ├── limits.py          # positive bounded steps and deadline
│       │   └── audit.py           # append-only application API, metadata only
│       ├── runtime/               # P3 Agent Runtime
│       │   ├── __init__.py
│       │   ├── registry.py        # explicit trusted built-in registration
│       │   └── runner.py          # bounded lifecycle, cancellation/errors
│       ├── integrations/          # P4 Tool Gateway
│       │   ├── __init__.py
│       │   └── tools.py           # authorized mock tool dispatcher
│       ├── knowledge/             # P5 Knowledge & State
│       │   ├── __init__.py
│       │   └── state.py           # state interface + in-memory adapter
│       ├── observability/         # P6 Observability & Evaluation
│       │   ├── __init__.py
│       │   └── evaluation.py      # hard safety invariants / quality separate
│       ├── experience/            # P7 Experience Layer
│       │   ├── __init__.py
│       │   └── status.py          # CLI-facing status projection
│       └── agents/
│           ├── __init__.py
│           └── demo/              # trusted built-in synthetic reference agent
│               ├── __init__.py
│               ├── manifest.py
│               └── agent.py
├── configs/
│   └── default.toml              # safe local mock-mode defaults
├── docs/
│   ├── PRODUCT_CHARTER.md
│   ├── ARCHITECTURE.md
│   ├── SECURITY_ARCHITECTURE.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── milestones/F0.md
│   └── adr/
│       ├── 0001-local-first-modular-monolith.md
│       ├── 0002-model-and-tool-gateways.md
│       ├── 0003-privacy-and-sandiraksa.md
│       ├── 0004-public-private-boundary.md
│       └── 0005-secure-remote-command.md
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── fixtures/                 # synthetic fixtures only
└── .github/
    └── workflows/ci.yml          # lint, test, build; no production secrets
```

Prefer fewer modules if separation does not yet pay off. Preserve seven logical ownership boundaries. Do not add placeholder folders for MCP servers, A2A transport, database migrations, frontend or container infrastructure in F0; document these as future additions.

## 3. Technology and packaging

- Proposed baseline Python 3.12 initially, with Python 3.13 compatibility check; final selection based on local environment and dependency tests. Existing securityagent uses Python >=3.13; SandiRaksa declares >=3.11 and advertises 3.11/3.12. No cross-repo import compatibility is assumed.
- uv, Hatchling, Pydantic v2, pytest, Ruff; platformdirs if needed for local paths. Keep mandatory runtime dependencies small. Use standard-library argparse for CLI unless justified otherwise.
- `pyproject.toml`: package name `sandiyudha`, version `0.1.0`, console entry `sandiyudha = sandiyudha.cli:main`, wheel includes `src/sandiyudha`; license metadata aligned with LICENSE; dev dependencies in a uv dev group.
- Config precedence: explicit CLI > approved environment overrides > user config > safe packaged defaults. No live mode in F0. Unknown or malformed security config fails closed. If using external configs, package the actual defaults or make the path explicit; never depend on repo working directory after installation.
- Runtime data belongs in OS-specific per-user application data directory; tests use temporary directories. Ignore `.env`, local databases, logs, token mappings, output artifacts, caches, local config and model files. Do not log payloads. No telemetry, no provider keys, no external calls, no model downloads on import or runtime in F0.
- SQLite, FastAPI, LiteLLM Proxy, SandiRaksa SDK, keyring and local UI are later milestones. Define extension points but do not install a heavy stack now. Document future local API bound to loopback with auth and origin/CSRF controls as applicable. Design optional mobile remote command ingress as specified in section 10; F0 must not start a listener or enable remote access.

## 4. Contracts and dependency boundaries

Use typed Pydantic contracts and Python Protocols. Prefer immutable models where appropriate, explicit enums, schema versions on external contracts, validated inputs and stable IDs. Do not create a generic dict-based security interface. Define only fields used by F0 or needed to establish an important boundary.

| Contract | Minimum semantics |
|---|---|
| AgentManifest | id, version, name, declared capabilities, trust designation managed by host; requested permissions are not granted permissions |
| Mission / Task | mission_id, task_id, goal or bounded input, status, task type, timestamps |
| RunContext | run_id, mission_id, agent_id, trusted local principal, granted capability set, policy version, limits; created by host |
| AgentResult | run_id, status, structured output, error code (safe), evidence references if applicable |
| ModelRequest / Response | model alias, typed text messages, purpose, classification from trusted context, result, usage metadata if available |
| ToolRequest / Result | capability ID, validated arguments, request ID, status; permission checked separately |
| PrivacyDecision | allow mock / local-only / external eligible / deny; safe reason code, policy version; external eligibility is not authorization |
| AuditEvent | timestamp, event type, run ID, agent ID, capability, decision/reason, duration; no raw text/arguments/secrets |

Dependency direction: contracts have no dependency on concrete services; domain agent uses injected capabilities only; runtime dispatches via policy-aware gateways; gateways call policy and approved adapters; bootstrap wires implementations. Concrete provider adapters may import their SDKs in later phases. No direct vendor LLM SDK in agent modules. No unrestricted `subprocess`, shell, eval, network, filesystem or dynamically loaded plugins in demo agents. In-process contracts are NOT a sandbox for malicious Python. Only trusted built-in agents are allowed in F0; future plugin isolation and network egress enforcement remain mandatory before admitting untrusted plugins or real external model access.

## 5. Security and privacy decisions

- Fail closed: denied capability, unknown model alias, unknown classification, unsupported payload, missing privacy engine, invalid config, privacy failure and unimplemented live adapter must not lead to external model execution.
- No cloud provider exists in F0. A request for external inference is rejected, including retries and fallback. F0's mock approval does not prove production privacy.
- Host creates run identity and capabilities; an agent's declared permission or self-reported classification is not trusted authorization. External outputs are untrusted data. Require deterministic policy for every tool dispatch and model call.
- `max_steps`, timeout and deadline are enforced by the runner on the controlled demo path; cancellation is cooperative and not process isolation. No irreversible or privileged action in F0.
- Local audit records metadata only. An in-memory or local append-only API does not prove tamper resistance. Record limitation; future durable audit is a separate milestone.
- Classification vocabulary: PUBLIC, INTERNAL, CONFIDENTIAL, RESTRICTED, SECRET, UNKNOWN. For later actual cloud mode: external only after trusted classification, minimization, detection/transformation, residual scan, explicit policy and approved provider. Secrets excluded from prompts; restricted stays local/blocked; no unrestricted cloud fallback.
- SandiRaksa future adapter: implement against a reviewed versioned interface, strict detection plus independent rescan, request/mission scoped mapping, authorized local restoration; no desktop app required. F0 privacy adapter should be explicitly mock/deny-external, not claim that real sanitization exists.
- Securityagent reference concepts: typed context/results/events, bounded loop, ROE/policy, approvals bound to action, hard safety vs quality evaluation. Reimplement generic concepts, do not copy private code or company details.
- SandiRaksa integration caveats: current `detection/shared_scan.py` can catch and skip custom-pattern errors; deny-list filters false positives (not a confidential deny list); clipboard treatment is irreversible redaction, not vault tokenization; full package includes Qt. Do not reuse these behaviors blindly in a fail-closed gateway. F1/F2 must prove strict errors, custom confidential patterns, headless dependencies and import/version compatibility.

## 6. F0 offline reference mission

Register a trusted built-in `demo.echo` (or descriptive equivalent). Input must be synthetic and non-sensitive. Flow: CLI -> create mission and host context -> registry -> runner -> policy -> mock model gateway -> validated result -> status and audit events. Optionally call one explicitly permitted pure mock tool, e.g. character count. Test an unauthorized tool, external route request and deliberate mock privacy error separately. Avoid real credentials, file reads or provider access.

Lifecycle: CREATED -> RUNNING -> SUCCEEDED / FAILED / DENIED / CANCELLED. Invalid transitions are rejected. Timeouts and max-step exhaustion terminate with a clear safe reason; never pretend that a partial result succeeded. No scheduler or persistence beyond the chosen local F0 state adapter.

Expected CLI (implement these names, or document an equivalent and justify):

```bash
uv sync --locked
uv run sandiyudha --version
uv run sandiyudha doctor
uv run sandiyudha agents list
uv run sandiyudha mission demo
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv build
```

`doctor` reports version, config, mock-mode status and deferred integrations. No outbound network probe. `mission demo` reports mission ID, status, result and `mode=mock` without sensitive logging. First-time dependency installation may require internet; runtime after install must work offline. Test a wheel in a clean environment from outside the repository.

## 7. Acceptance criteria (hard gates)

- Package builds and installs; both CLI and `python -m sandiyudha` work.
- Demo succeeds on clean install with no provider credentials or network. Test runtime with network calls forbidden/spied.
- Unknown agent or unauthorized capability denied; tool spy proves no invocation occurred. External model route denied; model provider spy proves no outbound invocation.
- Privacy error, invalid configuration, unknown classification and unsupported input reject or terminate safely, without raw fallback. Test negative cases.
- Enforced step limit, timeout, and invalid transition tests pass; errors/termination not mislabeled success.
- Test audit/error/status/log paths with synthetic secret canary; no raw canary appears in output/logs. No automatic telemetry.
- Tests assert hard safety failures cannot be offset by quality scores. Provide test outputs with actual counts, not claims alone.
- Package dependency lock and CI validate lint, formatting, unit/integration/security tests, and wheel build; no live credentials. Use reviewed/pinned CI actions and minimal permissions; do not enable untrusted workflows with secrets.
- Document architecture, trust boundaries, data flows, limitations, reusable component mapping and deferred work. Include ADR 0005 and channel-neutral mission ingress as defined in section 10; verify remote access is disabled in F0. Existing source repositories untouched, current branding/license preserved.
- Review git diff and staged files for real identifiers and secrets; no private reference material in public files. Local developer may create a commit after tests, but do not push or merge unless explicitly authorized.

F0 PASS is a development-foundation gate only; not production security certification. No real cloud model calls, PII guarantee, enterprise integrations, cross-laptop A2A or untrusted plugins are enabled.

## 8. Milestones after F0

| Milestone | Scope | Exit gate |
|---|---|---|
| F1 — Model & privacy integration | Local LiteLLM Proxy, SandiRaksa headless interface, real classification/minimization, provider credentials, network isolation | Mock upstream proves sanitized-only egress; no live confidential data; real calls disabled until approved |
| F2 — Runtime & governance | Durable state, local credential store, approval binding, agent lifecycle, capability registry | Authorization/approval/recovery negative tests |
| F3 — First vertical slice | Generic email review using synthetic data, then approved read-only connector | Human-reviewed recommendation; no automatic approval |
| F3.5 — Secure mobile command | Responsive web UI, authenticated command ingress over approved private network, durable mission submission/status/cancellation, limited approvals if authorization controls are proven | Separate remote-access threat model and negative tests, lost-device revocation, no public exposure, offline/recovery tests |
| F4 — Experience & distribution | Local UI, packaging, install/uninstall, agent catalog with trusted packages | Fresh laptop pilot; upgrade and isolation tests |
| F5+ — Integration and collaboration | Existing private agent adapters, local multi-agent workflows, future authenticated cross-device A2A | Explicit security and operational acceptance gates |

No committed dates. Prioritize working vertical slice over broad infrastructure. SOC and pentest remain unchanged until approved integration.

## 9. Handoff for Codex/local developer

1. Inspect `git status`, branch and files. Preserve local modifications; never reset/clean user work. Create `feat/f0-foundation` if available; if conflicting branch exists, inspect before proceeding.
2. Read this specification and local read-only reference repositories if available; do not fetch private data to external services or include private names in public artifacts. Record safe generic lessons, license uncertainties and ADRs.
3. Write architecture docs and scaffold, then implement only the F0 offline mission and guards. Use synthetic fixtures, test-first for denials and privacy failures.
4. Run all acceptance commands; verify a built wheel outside source tree. Inspect diff and list actual tests, failures, blockers and deviations.
5. Update docs/milestones/F0.md with status per acceptance criterion and commands actually executed. Report what is deferred; do not mark unsupported capabilities implemented. Stop after F0 for architecture review. No push, no PR, no merge unless user explicitly authorizes.

### Report template

- Branch and commit (if created locally), Python version and clean/dirty status.
- Summary and final directory tree.
- Architecture decisions, dependency list and provenance/rights uncertainties.
- Test command/output counts, build and offline smoke evidence; failures and skipped checks.
- Security controls implemented vs proposed; residual risks and next milestone.
- Files changed, no private code or data copied, no other repos changed.


## 10. Secure Remote Command & Control — architectural requirement (v0.2)

### 10.1 Product requirement

The owner must eventually be able to submit a mission, view permitted status/results, cancel eligible missions and review authorized approvals from a phone away from the laptop. The laptop remains the execution host and system of record. A mobile browser is the first client; native mobile apps, public tunnels, third-party messaging commands and cross-user/device agent federation are not F0 requirements. No cloud-hosted SandiYudha application server is required for the initial private-network deployment.

### 10.2 Target topology (future, not enabled in F0)

```text
Authorized phone/browser -> approved private VPN/overlay -> HTTPS reverse proxy
  -> authenticated local command API (loopback-bound)
  -> mission admission + authorization -> durable local mission state -> runtime
  -> existing policy-aware model/tool gateways -> local result/audit
  <- authorized, minimized status/results
```

An approved corporate VPN or Tailscale Serve (private tailnet only, not Funnel) is a candidate transport, not a mandatory dependency. Do not expose LiteLLM, SandiRaksa internals, tool services, databases or a remote shell to mobile clients. Do not trust loopback, VPN membership, user-controlled identity headers or device possession alone as application authorization. Authenticate sessions independently or validate a trusted identity proxy under an explicit, reviewed trust boundary; prevent direct-backend/proxy-header bypass. Require approved device and corporate network policy before enabling a real pilot.

### 10.3 F0 changes only

- Add `docs/adr/0005-secure-remote-command.md` (Proposed) and describe the remote trust boundary in ARCHITECTURE.md and SECURITY_ARCHITECTURE.md; add F3.5 to DEVELOPMENT_ROADMAP.md.
- Keep mission submission channel-neutral: CLI is the only F0 caller, with a host-established principal and source channel. A future HTTP adapter must call the same mission admission interface, not a second agent runner. Reuse existing contracts and runner; introduce a minimal admission service only if needed.
- Document planned request correlation, idempotency, expiry, authorization and ownership of missions/results; persistency and replay protection are later implementation gates. Avoid trusting caller-supplied identity, permissions, classification or approval. Test that unknown/remote channel is denied or unavailable in F0.
- No HTTP listener, VPN provisioning, FastAPI dependency, remote session implementation, mobile app, public endpoint, live API, or real credential handling in F0. The demo remains offline. Add actual network and authentication tests only when the relevant transport is implemented; never imply that an offline mock proves remote security.

### 10.4 Future remote acceptance gates (F3.5)

- Remote access is opt-in, off by default. Only the command UI/API is reachable over an approved private connection. Test denied clients, direct public/LAN access, spoofed identity headers, invalid/expired/revoked sessions, CSRF/origin attacks as applicable, and disabled remote mode. Use HTTPS and scoped application authorization, secure cookie/session settings, rate limits, safe audit metadata, no raw payload in logs.
- Mission submission carries an idempotency key, unique request correlation, expiry and server-assigned authenticated owner. Duplicate requests do not repeat effects; stale or unauthorized commands are denied. Durable mission state is required before admitting remote submissions; recover/reconcile interrupted tasks rather than blindly repeating effects.
- Scope v1 to approved low-risk read-only missions and status/report views. No unrestricted shell, arbitrary tool or high-risk remote pentest/privileged access changes. If remote approvals are later enabled, enforce step-up authentication, exact immutable action/parameter binding, expiration, one-time atomic consumption, policy revalidation and separate high-risk local approval requirements.
- Per-mission ownership checks apply to status, result, cancellation and approval. Return minimum necessary data; suppress sensitive details in notifications, avoid persistent browser caching of sensitive responses, and document phone screen/storage risk. Provider credentials and token vault remain on host. Privacy gateway still governs all model calls; remote user input is untrusted.
- Provide device/session revocation, remote access kill switch, explicit availability/heartbeat status when reachable, and safe restart/recovery behavior. Laptop off/asleep/unreachable means commands cannot be submitted to the host; the initial design has no offline delivery relay and makes no 24/7 availability claim. Optional phone-side drafts or a separately reviewed encrypted relay may be considered later. Do not assume wake-on-LAN works from arbitrary internet/mobile networks.
- Demonstrate a phone over cellular data accessing an authorized read-only test mission, then prove an unauthorized device cannot do so. Verify locked-screen runtime only in an approved laptop configuration; respect corporate sleep/endpoint policies. Record actual tests, limitations and approval decisions.

The remote interface is a human command channel, not A2A federation. F0 remains unchanged in implementation scope except for the architecture documentation and minimal channel-neutral boundary.
