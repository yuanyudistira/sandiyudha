# F1-B1 Developer Specification: Privacy SDK Integration

## Overview

This specification documents the privacy adapter interface, integration guide, failure modes, and security invariants for F1-B1.

## SDK Interface

### PrivacyAdapter Protocol

```python
from typing import Protocol, runtime_checkable
from dataclasses import dataclass

@dataclass(frozen=True)
class PrivacyResult:
    """Successful privacy protection result."""
    protected_text: str          # Text with sensitive data redacted
    status: str                  # "mock", "protected", "clean"
    policy_id: str               # Policy version for audit
    entity_counts: dict[str, int] = field(default_factory=dict)
    residual_verified: bool = False

@dataclass(frozen=True)
class PrivacyBlocked:
    """Privacy protection blocked the request."""
    reason_code: str             # Safe error code for logging

@runtime_checkable
class PrivacyAdapter(Protocol):
    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked:
        """Protect text by detecting and redacting sensitive data."""
        ...
```

### Available Implementations

#### MockPrivacyAdapter

Default adapter for development and testing. Passes text through unchanged.

```python
from sandiyudha.gateway.privacy_adapter import MockPrivacyAdapter

adapter = MockPrivacyAdapter(policy_id="MOCK-001")
result = adapter.protect("any text")
# result.protected_text == "any text"
# result.status == "mock"
```

#### SandiRaksaTextPrivacyAdapter

Production adapter using SandiRaksa SDK for detection and treatment.

```python
from sandiyudha.gateway.privacy_adapter import SandiRaksaTextPrivacyAdapter

adapter = SandiRaksaTextPrivacyAdapter(
    policy_id="F1-B-001",
    required_detectors=frozenset({"PERSON_NAME", "NIK", "EMAIL"}),
    max_input_bytes=1_000_000,
    timeout_seconds=30.0,
)
result = adapter.protect("Contact: john@example.com")
# result.protected_text == "Contact: [EMAIL_REDACTED]"
# result.status == "protected"
# result.entity_counts == {"EMAIL": 1}
```

## Integration Guide

### Configuration

Add to `sandiyudha.toml`:

```toml
[privacy]
mode = "mock"  # Default: mock mode (passthrough)

# For production with SandiRaksa:
# mode = "sandiraksa"
# 
# [privacy.sandiraksa]
# policy_id = "F1-B-001"
# required_detectors = ["NIK", "EMAIL", "PHONE"]
# max_input_bytes = 1000000
# timeout_seconds = 30.0
```

### Using compose()

The standard `compose()` function wires the privacy adapter automatically:

```python
from sandiyudha.bootstrap import compose
from sandiyudha.config import Config

# Load config (uses privacy.mode from sandiyudha.toml)
config = Config.load()
app = compose(config)

# Model gateway now applies privacy protection
response = app.model_gateway.generate(request, run_id)
```

### Custom Adapter

For testing or custom privacy logic:

```python
from sandiyudha.gateway.privacy_adapter import PrivacyAdapter, PrivacyResult

class CustomPrivacyAdapter:
    def protect(self, text: str) -> PrivacyResult:
        # Custom detection/treatment logic
        protected = text.replace("secret", "[REDACTED]")
        return PrivacyResult(
            protected_text=protected,
            status="protected",
            policy_id="CUSTOM-001",
        )

# Inject via ModelGatewayFacade constructor
gateway = ModelGatewayFacade(
    policy=policy,
    privacy_gate=privacy_gate,
    mock_adapter=mock_adapter,
    privacy_adapter=CustomPrivacyAdapter(),
)
```

## Failure Modes

### PrivacyBlocked Reasons

| Reason Code | Cause | Resolution |
|-------------|-------|------------|
| `RESIDUAL_LEAKAGE_DETECTED` | Rescan found unredacted sensitive data | Improve detection patterns |
| `INPUT_TOO_LARGE` | Text exceeds `max_input_bytes` | Chunk input or increase limit |
| `REQUIRED_DETECTOR_MISSING` | Required detector not loaded | Check SandiRaksa installation |
| `DETECTION_TIMEOUT` | Detection exceeded timeout | Increase timeout or simplify input |

### Exception Handling

Privacy adapter exceptions are caught by the gateway and converted to `ModelDenied`:

```python
try:
    response = gateway.generate(request, run_id)
except ModelDenied as e:
    if "PRIVACY" in e.reason_code or "RESIDUAL" in e.reason_code:
        # Privacy-related denial
        log.warning(f"Privacy blocked: {e.reason_code}")
    else:
        # Other denial (policy, limits, etc.)
        raise
```

### Zero HTTP Guarantee

When privacy protection fails, **no HTTP calls are made**:

```python
# Verification in tests
initial_count = gateway.adapter_invocation_count
try:
    gateway.generate(request_with_pii, run_id)
except ModelDenied:
    pass
assert gateway.adapter_invocation_count == initial_count  # Zero additional calls
assert gateway.adapter_was_invoked is False
```

## Security Invariants

### 1. Privacy Before Adapter

Privacy protection is applied **before** any model adapter invocation:

```
Request → Privacy Adapter → Protected Request → Model Adapter
                ↓
           PrivacyBlocked → ModelDenied (no adapter call)
```

### 2. No Sensitive Data in Logs

Error messages use safe reason codes, not raw text:

```python
# Wrong: exposes sensitive data
raise ModelDenied(f"Cannot process: {text}")

# Correct: safe error code
raise ModelDenied("PRIVACY_BLOCKED")
```

### 3. Fail Closed

Any privacy adapter exception results in denial:

```python
# In ModelGatewayFacade.generate():
try:
    result = self._privacy_adapter.protect(message.content)
    if isinstance(result, PrivacyBlocked):
        raise ModelDenied(result.reason_code)
    protected_messages.append(message.model_copy(update={"content": result.protected_text}))
except Exception:
    raise ModelDenied("ADAPTER_ERROR")  # Fail closed
```

### 4. Audit Trail

Privacy decisions are recorded in audit events:

- `policy_version` from privacy adapter
- Denial reason codes (never raw text)
- Entity counts for successful protection

## Testing

### Unit Tests

```python
def test_privacy_adapter_redacts_email():
    adapter = SandiRaksaTextPrivacyAdapter(policy_id="TEST")
    result = adapter.protect("Contact: test@example.com")
    
    assert isinstance(result, PrivacyResult)
    assert "test@example.com" not in result.protected_text
    assert result.entity_counts.get("EMAIL", 0) == 1
```

### Security Tests

See `tests/security/test_privacy_gateway.py`:

```python
def test_zero_http_on_privacy_block():
    adapter = FailingPrivacyAdapter(failure_mode="blocked")
    gateway, run_registry = _create_gateway_with_adapter(adapter)
    _create_active_run(run_registry)
    
    initial_count = gateway.adapter_invocation_count
    with pytest.raises(ModelDenied):
        gateway.generate(request, "test-run")
    
    assert gateway.adapter_invocation_count == initial_count
```

### Canary Tests

Verify sensitive test values never leak:

```python
CANARY_NIK = "CANARY_NIK_1234567890123456"

def test_canary_not_in_error():
    request = ModelRequest(messages=[Message(content=f"NIK: {CANARY_NIK}")])
    with pytest.raises(ModelDenied) as exc:
        gateway.generate(request, run_id)
    assert CANARY_NIK not in str(exc.value)
```

## Migration Guide

### From F0 (Mock-Only)

No changes required. Default `privacy.mode = "mock"` maintains existing behavior.

### To F1-B1 (SandiRaksa)

1. Install SandiRaksa SDK: `pip install sandiraksa`
2. Update config:
   ```toml
   [privacy]
   mode = "sandiraksa"
   
   [privacy.sandiraksa]
   policy_id = "PROD-001"
   ```
3. Test with synthetic data before production use
4. Monitor `RESIDUAL_LEAKAGE_DETECTED` errors during rollout

## Limitations

- **F1-B1 is irreversible redaction only** — No token-to-original restoration
- **Text only** — Binary/structured data not supported
- **Single-pass** — No streaming detection
- **SandiRaksa required** — sandiraksa mode requires SDK installation
