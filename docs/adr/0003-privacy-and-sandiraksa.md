# ADR-0003: Privacy Architecture and SandiRaksa

## Status

Accepted

## Context

SandiYudha must protect sensitive data from flowing to external systems without proper authorization and transformation. The SandiRaksa project provides privacy detection and protection capabilities.

Requirements:
1. Classify data by sensitivity
2. Detect sensitive content (PII, secrets)
3. Transform data before external transmission
4. Provide restoration capability for authorized users
5. Fail closed on detection/transformation errors

SandiRaksa capabilities (from reference analysis):
- Detection engine with recognizers
- Tokenization for reversible transformation
- Vault for encrypted storage
- Context-aware scanning

SandiRaksa concerns:
- Full package includes Qt GUI dependencies
- `shared_scan.py` catches and skips custom-pattern errors
- Deny-list filters false positives (not strict detection)
- Clipboard treatment is irreversible redaction

## Decision

### F0: Mock Privacy Gate

For F0, we implement a **mock privacy gate** that:
- Allows mock/local destinations
- Denies all external destinations
- Denies UNKNOWN and SECRET classifications
- Provides explicit policy version tracking

```python
class MockPrivacyGate:
    def evaluate(self, classification, purpose, destination) -> PrivacyDecision:
        if classification == Classification.UNKNOWN:
            return PrivacyDecision.deny_all(...)
        
        if destination == "mock":
            return PrivacyDecision.allow_mock_only(...)
        
        return PrivacyDecision.deny_external(...)
```

### F1+: SandiRaksa Integration

Future integration requirements:
1. **Headless SDK:** Use without Qt/GUI/system tray
2. **Strict detection:** Errors fail closed, not skipped
3. **Custom patterns:** Support confidential pattern definitions
4. **Request-scoped mapping:** Tokens scoped to mission/request
5. **Independent rescan:** Verify no residual sensitive data
6. **Authorized restoration:** Only authorized callers can restore

### Integration Contract

```python
class PrivacyGate(Protocol):
    def evaluate(
        self,
        classification: Classification,
        purpose: str,
        destination: str,
    ) -> PrivacyDecision: ...
    
    @property
    def policy_version(self) -> str: ...
```

## Consequences

### Positive

- **Clear interface:** Future integration has defined contract
- **Fail closed:** F0 denies all external by design
- **No dependencies:** F0 doesn't require SandiRaksa
- **Documented requirements:** Integration needs are recorded

### Negative

- **No real detection in F0:** Mock only
- **Future work required:** F1 must implement real integration
- **Compatibility unknown:** SandiRaksa Qt dependencies untested

### Integration Risks

| Risk | Mitigation |
|------|------------|
| Qt dependency bloat | Extract headless core or mock |
| Error skipping | Wrap with strict error handling |
| Import compatibility | Test Python 3.12 imports early |
| Version drift | Pin to specific SandiRaksa version |

## Related

- ADR-0002: Model and Tool Gateways
- SandiRaksa `detection/shared_scan.py`
- SandiRaksa `protection/tokenizer.py`
