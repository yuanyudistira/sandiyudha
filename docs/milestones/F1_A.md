# F1-A Milestone: Secure Local Model Gateway

**Status**: Implementation Complete  
**Branch**: `feat/f1-secure-model-gateway`  
**Date**: 2025-01-20  

## Objective

Implement secure local LiteLLM model gateway with mock compatibility, no external inference, no cloud routing, and mandatory governance path.

## Security Invariants (Non-Negotiable)

| Invariant | Implementation | Verification |
|-----------|---------------|--------------|
| No external model inference | `external_fallback=False` enforced at adapter init | `test_no_external_model_inference` |
| Cloud aliases disabled | `allow_cloud=False` default in ModelRegistry | `test_cloud_aliases_disabled` |
| Loopback-only endpoints | `_is_safe_endpoint()` rejects non-loopback URLs | `test_loopback_only_endpoints` |
| No silent fallback | ModelNotFoundError/ModelDisabledError on unknown/disabled | `test_no_silent_fallback` |
| Mandatory governance path | `check_access()` enforces classification/capability | `test_governance_path_required` |

## Implementation Summary

### New Components

1. **`gateway/adapters.py`** - Model adapter protocol and LiteLLM implementation
   - `ModelAdapter` - Protocol for all model backends
   - `LiteLLMProxyAdapter` - Local LiteLLM Proxy connectivity
   - `LiteLLMConfig` - Validated configuration with security constraints
   - Typed adapter errors: `AdapterConnectionError`, `AdapterTimeoutError`, `AdapterAuthError`, `AdapterResponseError`

2. **`gateway/model_registry.py`** - Host-controlled model alias registry
   - `ModelRegistry` - Authorized alias lookup with fail-closed semantics
   - `ModelRegistration` - Immutable registration entries
   - `DestinationType` - MOCK | LOCAL | CLOUD destination classification
   - `BackendType` - MOCK | LITELLM backend selection

### Modified Components

1. **`config.py`** - Extended with LiteLLM configuration section
   - `model.mode` now supports "mock" | "litellm"
   - `model.litellm` section with proxy URL, timeout, response limits

2. **`bootstrap.py`** - Extended DI container
   - `model_registry()` provider
   - `litellm_adapter()` provider (optional, only when mode=litellm)

3. **`gateway/model.py`** - Multi-adapter routing
   - Integrates with registry for alias resolution
   - Routes to mock or LiteLLM based on backend type

4. **`cli.py`** - New CLI commands
   - `sandiyudha models list` - List available model aliases
   - `sandiyudha models doctor` - Diagnose model gateway connectivity

## Test Coverage

| Category | Tests | Pass |
|----------|-------|------|
| Baseline (F0) | 186 | ✅ |
| F1-A Adapters | 52 | ✅ |
| **Total** | **238** | ✅ |

### F1-A Test Categories

- **LiteLLM Config** (7 tests): Loopback validation, timeout bounds, external_fallback rejection
- **LiteLLM Adapter** (16 tests): Connection, timeout, auth, response parsing, error codes
- **Model Registry** (18 tests): Alias lookup, authorization, classification, capability checks
- **No Fallback** (3 tests): Explicit error on unknown/disabled/wrong-classification
- **Registration** (2 tests): Immutability, defaults
- **Security Invariants** (6 tests): F1-A constraints verification

## Default Model Aliases

| Alias | Destination | Backend | Status |
|-------|-------------|---------|--------|
| `mock` | MOCK | mock | ✅ Enabled |
| `local-fast` | LOCAL | litellm | ✅ Enabled |
| `local-reasoning` | LOCAL | litellm | ✅ Enabled |
| `cloud-fast` | CLOUD | litellm | ❌ Disabled (F1-A) |
| `cloud-reasoning` | CLOUD | litellm | ❌ Disabled (F1-A) |
| `embedding-local` | LOCAL | litellm | ❌ Disabled (future) |

## Configuration Example

```toml
[model]
mode = "litellm"  # or "mock" for testing

[model.litellm]
base_url = "http://127.0.0.1:4000"  # loopback only
timeout_seconds = 30.0
# external_fallback = false  # immutable, cannot be set to true
```

## CLI Usage

```bash
# List available models
sandiyudha models list

# Check gateway connectivity
sandiyudha models doctor
```

## Acceptance Criteria

- [x] LiteLLM adapter uses stdlib `urllib` (no httpx/requests)
- [x] Model registry with aliases: mock, local-fast, local-reasoning
- [x] Cloud aliases disabled during F1-A
- [x] external_fallback must always be False
- [x] Loopback-only endpoints by default
- [x] No silent fallback between adapters
- [x] Baseline 186 tests preserved
- [x] F1-A specific tests added (52 tests)

## Blocking Issues

None.

## Next Steps (F1-B)

1. SandiRaksa SDK feasibility assessment
2. ADR-0006: LiteLLM Proxy Integration
3. ADR-0007: Model Registry Design
4. ADR-0008: Adapter Error Taxonomy
5. ADR-0009: Response Size Limits
6. Integration testing with actual LiteLLM Proxy
