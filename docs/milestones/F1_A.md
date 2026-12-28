# F1-A secure local model gateway

**Branch** `feat/f1-secure-model-gateway` · **Reviewed baseline** `7c61e193ea55` (2026-12-28) · **Status** R1 remediation awaiting independent architecture review

## Supported workflows

```sh
uv sync --locked --extra dev
uv run --no-sync sandiyudha doctor
uv run --no-sync sandiyudha mission demo
```

The default mission is offline. The explicit synthetic proxy demo requires a host-provided TOML configuration and a local proxy. The [reviewed LiteLLM configuration](../../configs/litellm-synthetic.yaml) defines one served alias and one OpenAI-compatible synthetic fixture on `127.0.0.1:4101/v1`. The fixture should answer chat completions with a single assistant text choice, a `stop` finish reason and consistent usage counts. The integration tests provide such a fixture.

Run LiteLLM 1.115.1 from a separate environment. Supply a fresh local test key via `LITELLM_MASTER_KEY` and use it as the client `api_key` in a private, untracked TOML file. The upstream fixture placeholder in YAML grants no external access. Use a process environment without provider secrets, with `LITELLM_LOCAL_MODEL_COST_MAP=True`, `DO_NOT_TRACK=1` and `OTEL_SDK_DISABLED=true`. Bind the proxy explicitly.

```sh
litellm --host 127.0.0.1 --port 4100 --config configs/litellm-synthetic.yaml
```

```toml
[model]
mode = "litellm"
default_alias = "local-fast"

[model.litellm]
base_url = "http://127.0.0.1:4100"
api_key = "REPLACE_WITH_LOCAL_TEST_KEY"
timeout_seconds = 5.0
external_fallback = false
```

```sh
uv run --no-sync sandiyudha models doctor --config /path/to/private-test.toml
uv run --no-sync sandiyudha mission demo --local-proxy --config /path/to/private-test.toml
```

Doctor reports registration, authorization and backend configuration without a connection attempt. Local reachability and readiness remain unverified in doctor. The adapter's separate `/health/liveliness` check uses the same transport restrictions and verifies proxy liveness only.

## Routing and trust boundary

The host composition root validates configuration before constructing the application. An explicit proxy configuration grants the dedicated built-in agent and `local-fast` alias. The mission service admits the agent, binds host identity and budget in the active-run registry, then the gateway applies current policy, privacy and registry checks before dispatch. Only the fixed public synthetic workload can reach the local route. The gateway maps `local-fast` to the served alias `sandiyudha-synthetic`. LiteLLM maps that alias to the local fixture model `sandiyudha-fixture`.

The adapter opens a single direct HTTP connection to literal `127.0.0.1` or `::1`. It declines redirects, ignores proxy discovery, validates response framing and enforces request, response and wall-clock limits. It only accepts one completed text choice. Tool call responses are rejected. Attempts, completions, failures and denials are recorded separately.

LiteLLM is an independently configured process. A loopback connection proves where SandiYudha connected. The proxy controls its own upstream, retries, fallback, credentials and telemetry. SandiYudha's `external_fallback = false` is a local application invariant. Use host-level isolation for the proxy and synthetic fixture, such as a dedicated Linux network namespace with loopback enabled and no egress interface or route. This Cloud guest denied creation of a network namespace. The actual test used the reviewed loopback-only routing configuration and observed connects with `strace`. This is evidence from a specific run, rather than a confinement guarantee.

## Remaining gates

Independent architecture clearance and CI on the published corrective commit are pending. F0 approval remains limited to mock development. Real inference, organizational data, production credential handling, durable audit and production privacy remain outside the authorized scope. See the [R1 remediation report](../reviews/F1_A_R1_REMEDIATION_REPORT.md) and [SandiRaksa feasibility assessment](../research/SANDIRAKSA_SDK_FEASIBILITY.md).

ADR assignments remain reserved for ADR-0006 Pluggable Execution Backend, ADR-0007 Credential & Session Broker and ADR-0008 Secure Browser Gateway & Human Takeover. [ADR-0009](../adr/0009-local-model-gateway-and-routing.md) covers Local Model Gateway and Routing.
