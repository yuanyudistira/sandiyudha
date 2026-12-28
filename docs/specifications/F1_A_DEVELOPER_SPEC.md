# F1-A Developer Specification: Secure Local Model Gateway

**Version**: 1.0  
**Author**: SandiYudha Team  
**Reviewed baseline** 2026-12-28 (commit `7c61e19`)

This original specification is retained for historical context. The
[R1 milestone](../milestones/F1_A.md) and
[ADR-0009](../adr/0009-local-model-gateway-and-routing.md) supersede its
routing, endpoint validation, diagnostics, and verification requirements.

## 1. Overview

F1-A implements a secure local model gateway that enables inference through a local LiteLLM Proxy while maintaining strict security boundaries. The gateway supports multiple model backends through a unified adapter interface, with host-controlled authorization via a model registry.

## 2. Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Agent Request                            │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     ModelGatewayFacade                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Privacy Gate │  │ Budget Gate  │  │ Authorization Check   │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       ModelRegistry                             │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ check_access(alias, classification, capability)            │ │
│  │   → ModelRegistration with backend_type, destination       │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
        ┌──────────────────┐    ┌──────────────────────┐
        │ MockModelAdapter │    │ LiteLLMProxyAdapter  │
        │   (in-process)   │    │   (loopback HTTP)    │
        └──────────────────┘    └──────────────────────┘
                                           │
                                           ▼
                                ┌──────────────────────┐
                                │  LiteLLM Proxy       │
                                │  (127.0.0.1:4000)    │
                                └──────────────────────┘
```

## 3. Components

### 3.1 ModelAdapter Protocol

```python
@runtime_checkable
class ModelAdapter(Protocol):
    """Protocol for model adapter implementations."""

    def generate(self, request: ModelRequest) -> ModelResponse:
        """Generate a model response."""
        ...

    def is_available(self) -> bool:
        """Check if the adapter backend is available."""
        ...

    @property
    def adapter_type(self) -> str:
        """Return the adapter type identifier."""
        ...
```

All adapters must implement this protocol. The protocol ensures:
- Uniform interface for different backends
- Availability checks for health monitoring
- Type identification for routing decisions

### 3.2 LiteLLMProxyAdapter

The LiteLLM adapter communicates with a local LiteLLM Proxy using stdlib `urllib`.

**Security Constraints:**
- Loopback endpoints only (`127.0.0.1`, `localhost`, `[::1]`)
- `external_fallback` must be `False`
- Response size limits enforced
- Timeout enforcement
- No credential exposure in errors

**Error Codes:**
| Error | Code | HTTP Status |
|-------|------|-------------|
| Connection failed | `CONNECTION_FAILED` | - |
| Request timeout | `TIMEOUT` | - |
| Auth failed | `AUTH_FAILED` | 401 |
| Forbidden | `FORBIDDEN` | 403 |
| Model not found | `MODEL_NOT_FOUND` | 404 |
| Rate limited | `RATE_LIMITED` | 429 |
| Server error | `SERVER_ERROR` | 500+ |
| Invalid JSON | `INVALID_JSON` | - |
| No choices | `NO_CHOICES` | - |
| Response too large | `RESPONSE_TOO_LARGE` | - |

### 3.3 ModelRegistry

Host-controlled registry of approved model aliases.

**Authorization Flow:**
```python
def check_access(alias, classification, capability) -> ModelRegistration:
    # 1. Check alias exists
    if alias not in registry:
        raise ModelNotFoundError()

    # 2. Check alias is enabled
    if not registration.enabled:
        raise ModelDisabledError()

    # 3. Check destination is allowed
    if registration.destination == CLOUD and not allow_cloud:
        raise ModelDestinationDeniedError()

    # 4. Check classification is allowed
    if classification not in registration.allowed_classifications:
        raise ModelClassificationDeniedError()

    # 5. Check capability is supported
    if capability not in registration.capabilities:
        raise ModelCapabilityDeniedError()

    return registration
```

**Default Registrations:**
```python
_DEFAULT_REGISTRATIONS = (
    ModelRegistration(
        alias="mock",
        destination=DestinationType.MOCK,
        backend=BackendType.MOCK,
        backend_model="mock",
        allowed_classifications={"PUBLIC", "INTERNAL", "RESTRICTED", "SECRET"},
        enabled=True,
    ),
    ModelRegistration(
        alias="local-fast",
        destination=DestinationType.LOCAL,
        backend=BackendType.LITELLM,
        backend_model="ollama/llama3.2",
        allowed_classifications={"PUBLIC", "INTERNAL"},
        enabled=True,
    ),
    ModelRegistration(
        alias="local-reasoning",
        destination=DestinationType.LOCAL,
        backend=BackendType.LITELLM,
        backend_model="ollama/deepseek-r1",
        capabilities={CHAT, REASONING},
        allowed_classifications={"PUBLIC", "INTERNAL"},
        enabled=True,
    ),
    ModelRegistration(
        alias="cloud-fast",
        destination=DestinationType.CLOUD,
        backend=BackendType.LITELLM,
        backend_model="gpt-4o-mini",
        enabled=False,  # Disabled in F1-A
    ),
    # ... more registrations
)
```

### 3.4 Configuration

```python
class LiteLLMConfig(BaseModel, frozen=True):
    base_url: str = "http://127.0.0.1:4000"
    timeout_seconds: float = 30.0  # 1.0 <= x <= 300.0
    api_key: str = ""  # Empty for local proxy
    external_fallback: bool = False  # Must be False
    max_response_size: int = 1_000_000  # 1KB <= x <= 100MB
```

**TOML Configuration:**
```toml
[model]
mode = "litellm"  # "mock" | "litellm"

[model.litellm]
base_url = "http://127.0.0.1:4000"
timeout_seconds = 30.0
max_response_size = 1000000
```

## 4. Security Invariants

### 4.1 No External Model Inference (F1-A)

```python
# In LiteLLMProxyAdapter._validate_config()
if self._config.external_fallback:
    raise ValueError("EXTERNAL_FALLBACK_FORBIDDEN")
```

This prevents any configuration that could route requests externally.

### 4.2 Cloud Aliases Disabled (F1-A)

```python
# In ModelRegistry.check_access()
if reg.destination == DestinationType.CLOUD and not self._allow_cloud:
    raise ModelDestinationDeniedError()
```

Cloud aliases exist in the registry but cannot be accessed until explicitly enabled.

### 4.3 Loopback-Only Endpoints

```python
def _is_safe_endpoint(self, url: str) -> bool:
    safe_prefixes = [
        "http://127.0.0.1",
        "http://localhost",
        "http://[::1]",
    ]
    return any(url.startswith(prefix) for prefix in safe_prefixes)
```

This prevents configuration of arbitrary external endpoints.

### 4.4 No Silent Fallback

The registry never substitutes a different model when the requested one is unavailable:
- Unknown alias → `ModelNotFoundError`
- Disabled alias → `ModelDisabledError`
- Wrong classification → `ModelClassificationDeniedError`
- Wrong capability → `ModelCapabilityDeniedError`
- Cloud when disabled → `ModelDestinationDeniedError`

### 4.5 Mandatory Governance Path

All model requests must go through `ModelGatewayFacade.generate()`, which:
1. Checks run authorization (via ActiveRunRegistry)
2. Checks privacy gate (classification → destination)
3. Checks budget limits (token/request budgets)
4. Resolves alias via registry (authorization checks)
5. Routes to appropriate adapter

## 5. CLI Commands

### 5.1 List Models

```bash
$ sandiyudha models list
Available Model Aliases:
  mock           MOCK    mock (enabled)
  local-fast     LOCAL   litellm (enabled)
  local-reasoning LOCAL  litellm (enabled)

Disabled:
  cloud-fast     CLOUD   litellm (disabled)
  cloud-reasoning CLOUD  litellm (disabled)
```

### 5.2 Doctor

```bash
$ sandiyudha models doctor
Model Gateway Diagnostics:
  Mode: litellm
  Registry: 6 models (3 available)

Adapter Health:
  mock: OK (in-process)
  litellm: FAIL (connection refused)
    URL: http://127.0.0.1:4000
    Action: Start LiteLLM Proxy with `litellm --port 4000`
```

## 6. Error Handling

### 6.1 Adapter Errors

All adapter errors inherit from `AdapterError`:
```python
class AdapterError(Exception):
    def __init__(self, error_code: str, message: str = ""):
        self.error_code = error_code
        self.message = message
```

Specific error types:
- `AdapterConnectionError` - Backend unreachable
- `AdapterTimeoutError` - Request timed out
- `AdapterAuthError` - Authentication/authorization failed
- `AdapterResponseError` - Invalid response format

### 6.2 Registry Errors

All registry errors inherit from `ModelRegistryError`:
```python
class ModelRegistryError(Exception):
    def __init__(self, error_code: str):
        self.error_code = error_code
```

Specific error types:
- `ModelNotFoundError` - Alias not registered
- `ModelDisabledError` - Alias disabled
- `ModelDestinationDeniedError` - Destination not allowed
- `ModelClassificationDeniedError` - Classification not allowed
- `ModelCapabilityDeniedError` - Capability not supported

## 7. Testing Strategy

### 7.1 Unit Tests

- Mock HTTP responses using `unittest.mock.patch`
- Test all error code paths
- Verify security invariant enforcement

### 7.2 Integration Tests (Future)

- Actual LiteLLM Proxy connectivity
- End-to-end request flow
- Budget enforcement
- Concurrent request handling

## 8. Future Considerations (F1-B+)

1. **SandiRaksa SDK**: Potential abstraction layer
2. **Cloud enablement**: Gradual unlock with PO approval
3. **Model capability negotiation**: Auto-detect supported features
4. **Streaming responses**: SSE support for long generations
5. **Request batching**: Efficient batch inference
6. **Caching layer**: Response caching for deterministic requests
