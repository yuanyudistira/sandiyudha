# ADR-0010: Privacy SDK Integration

## Status

Accepted

## Context

SandiYudha requires privacy protection for text before it reaches model backends. The SandiRaksa project provides detection and treatment capabilities. We need to decide how to integrate SandiRaksa's privacy functionality into SandiYudha.

### Options Considered

1. **External SDK Dependency** — Import SandiRaksa as a package dependency
2. **Embedded Copy** — Copy relevant SandiRaksa source files into SandiYudha
3. **Inline Implementation** — Reimplement detection/treatment within SandiYudha

### Requirements

- Headless operation (no Qt/GUI dependencies)
- Fail-closed error handling
- Clear versioning and audit trail
- Testable with mock fallback
- Independent update cycle for privacy patterns

## Decision

We use **External SDK Dependency** for SandiRaksa integration.

### Implementation

```toml
# pyproject.toml (when sandiraksa mode enabled)
[project.optional-dependencies]
privacy = ["sandiraksa>=1.0.0"]
```

```python
# bootstrap.py
if config.privacy.mode == "sandiraksa":
    try:
        from sandiyudha.gateway.privacy_adapter import SandiRaksaTextPrivacyAdapter

        privacy_adapter = SandiRaksaTextPrivacyAdapter(...)
    except PrivacyAdapterConfigError as e:
        raise ConfigError(e.error_code)
else:
    privacy_adapter = MockPrivacyAdapter()
```

### Adapter Protocol

```python
class PrivacyAdapter(Protocol):
    def protect(self, text: str) -> PrivacyResult | PrivacyBlocked: ...
```

This allows:
- MockPrivacyAdapter for development/testing
- SandiRaksaTextPrivacyAdapter for production
- Future alternative implementations

## Rationale

### Why External SDK

| Factor | External SDK | Embedded Copy | Inline |
|--------|-------------|---------------|--------|
| Update independence | ✅ pip upgrade | ❌ Manual sync | ❌ Rewrite |
| Version tracking | ✅ requirements.txt | ⚠️ Manual | ❌ None |
| Qt dependency isolation | ✅ Import specific modules | ⚠️ Manual pruning | ✅ Full control |
| Maintenance burden | Low | High | Very High |
| Pattern updates | ✅ SDK releases | ❌ Manual merge | ❌ Reimplementation |

### Why Not Embedded Copy

Embedding SandiRaksa source creates:
- **Version drift** — No clear path for updates
- **Merge conflicts** — Two teams modifying shared code
- **License complexity** — Code attribution across repositories
- **Testing burden** — Duplicate test suites

### Why Not Inline Implementation

Reimplementing detection/treatment in SandiYudha:
- **Duplicates effort** — SandiRaksa already has tested patterns
- **Loses expertise** — SandiRaksa team has domain knowledge
- **Maintenance burden** — Two implementations to maintain
- **Pattern drift** — Inconsistent detection between products

## Consequences

### Positive

- **Clear boundary** — SandiRaksa is a dependency, not merged code
- **Independent updates** — Privacy patterns update via pip
- **Audit trail** — Version pinning in requirements
- **Fallback** — MockPrivacyAdapter works without SandiRaksa
- **Testing** — Protocol enables test doubles

### Negative

- **Installation requirement** — SandiRaksa must be installed for production
- **Version compatibility** — Major SandiRaksa changes may require adapter updates
- **Network dependency** — pip install requires network (once)

### Mitigations

| Risk | Mitigation |
|------|------------|
| Import failure | ConfigError with clear message |
| API changes | Pin to specific version range |
| Qt dependencies | Import only headless modules |
| Missing patterns | Required detectors config |

## Implementation Notes

### Headless Module Imports

The SandiRaksaTextPrivacyAdapter imports only headless modules:

```python
from sandiraksa.detection.shared_scan import build_engine, build_context, detect
from sandiraksa.clipboard.treatment import protect_text
from sandiraksa.protection.rescan import create_rescan_engine
```

These modules do not require Qt or GUI initialization.

### Error Handling

```python
try:
    from sandiraksa.detection.shared_scan import detect
except ImportError as e:
    raise PrivacyAdapterConfigError("SANDIRAKSA_NOT_AVAILABLE") from e
```

### Version Compatibility

The adapter should work with SandiRaksa 1.x. Breaking changes in 2.x will require a new adapter version.

## Related

- ADR-0003: Privacy and SandiRaksa (original design)
- F1_B1_DEVELOPER_SPEC.md (integration guide)
- gateway/privacy_adapter.py (implementation)
