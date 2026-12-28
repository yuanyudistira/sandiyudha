# F1-B2 Draft Specification: Reversible Tokenization

## Status

**Draft** — Research and design phase

## Overview

F1-B2 extends F1-B1's irreversible redaction with reversible tokenization, enabling authorized restoration of original values from privacy tokens.

## Scope

### In Scope

- Token-to-original mapping storage
- Request/session-scoped token binding
- Time-limited token validity (expiry)
- Cryptographic integrity (tamper detection)
- Authorization for restoration operations

### Out of Scope (Future)

- Cross-session token sharing
- Token migration between environments
- Multi-party authorization
- Hardware security module integration

## Token Design

### Token Format

```
[TYPE_TOKEN_ID]

Examples:
[NIK_a7f3c2d9]
[EMAIL_b8e4f1a2]
[PHONE_c9d5e3f4]
```

Requirements:
- Deterministic per-entity-instance (same input → same token within scope)
- Non-reversible without mapping lookup
- Collision-resistant (8+ character suffix)
- Parseable for restoration

### Token Mapping

```python
@dataclass(frozen=True)
class TokenMapping:
    token: str                    # e.g., "[NIK_a7f3c2d9]"
    entity_type: str              # e.g., "NIK"
    original_value: str           # Encrypted original
    scope_id: str                 # Request/session binding
    created_at: datetime
    expires_at: datetime
    integrity_hash: str           # HMAC of token + original + scope
```

## Security Requirements

### 1. Binding

Tokens are bound to their creation scope:

```python
# Token created in request A
token = tokenizer.tokenize("test@example.com", scope_id="req-A")

# Cannot restore in different scope
result = tokenizer.restore(token, scope_id="req-B")
# → RestoreDenied(reason="SCOPE_MISMATCH")
```

**Threat:** Attacker captures token, attempts restoration in different context.  
**Mitigation:** Scope ID verified before restoration lookup.

### 2. Tamper Detection

Token integrity verified on restoration:

```python
# Original token
token = "[EMAIL_b8e4f1a2]"

# Tampered token
tampered = "[EMAIL_b8e4f1a3]"  # Last character changed

result = tokenizer.restore(tampered, scope_id)
# → RestoreDenied(reason="INTEGRITY_FAILED")
```

**Threat:** Attacker modifies token to restore different value.  
**Mitigation:** HMAC verification of token + original + scope.

### 3. Expiry

Tokens expire after configured duration:

```python
# Token created with 1-hour expiry
token = tokenizer.tokenize(value, scope_id, expires_in_seconds=3600)

# After expiry
time.sleep(3601)
result = tokenizer.restore(token, scope_id)
# → RestoreDenied(reason="TOKEN_EXPIRED")
```

**Threat:** Old tokens used for unauthorized restoration.  
**Mitigation:** Timestamp check before restoration.

### 4. Authorization

Restoration requires explicit authorization:

```python
# User without RESTORE capability
context = RunContext(granted_capabilities={"tool:char_count"})
result = tokenizer.restore(token, scope_id, context)
# → RestoreDenied(reason="RESTORE_NOT_AUTHORIZED")

# User with RESTORE capability
context = RunContext(granted_capabilities={"privacy:restore"})
result = tokenizer.restore(token, scope_id, context)
# → RestoreResult(original_value="test@example.com")
```

**Threat:** Unauthorized party restores sensitive values.  
**Mitigation:** Capability check before restoration.

## Open Questions

### Storage Backend

| Option | Pros | Cons |
|--------|------|------|
| In-memory | Fast, simple | Lost on restart, memory bound |
| SQLite | Persistent, portable | File locking, single writer |
| Redis | Fast, distributed | External dependency |
| Encrypted file | Portable, auditable | Slower, manual key management |

**Recommendation:** Start with in-memory for F1-B2, add persistence option in F1-B3.

### Key Management

- Where are encryption keys stored?
- How are keys rotated?
- What happens to tokens when keys rotate?

**Initial approach:** Environment variable for encryption key, no rotation in F1-B2.

### Token Collision

- What if two different values produce the same token suffix?
- Probability: ~1 in 4 billion with 32-bit suffix

**Mitigation:** Store entity_type + original_hash in mapping, verify on restore.

### Multi-Entity Text

- Text may contain multiple entities of same type
- Each needs unique token

**Approach:** Incrementing suffix per occurrence within scope.
```
"Contact john@a.com or jane@b.com"
→ "Contact [EMAIL_001] or [EMAIL_002]"
```

### Performance

- Detection + tokenization latency budget?
- Maximum concurrent token mappings?

**Initial targets:**
- < 100ms for typical message
- < 10,000 active tokens per scope

## Proposed Interface

### Tokenizer Protocol

```python
class PrivacyTokenizer(Protocol):
    def tokenize(
        self,
        text: str,
        scope_id: str,
        expires_in_seconds: int = 3600,
    ) -> TokenizeResult | TokenizeBlocked:
        """Replace sensitive values with tokens."""
        ...

    def restore(
        self,
        text: str,
        scope_id: str,
        context: RunContext,
    ) -> RestoreResult | RestoreDenied:
        """Restore original values from tokens."""
        ...

    def invalidate(
        self,
        scope_id: str,
    ) -> int:
        """Invalidate all tokens for a scope. Returns count invalidated."""
        ...
```

### Result Types

```python
@dataclass(frozen=True)
class TokenizeResult:
    tokenized_text: str
    token_count: int
    entity_counts: dict[str, int]
    scope_id: str
    expires_at: datetime

@dataclass(frozen=True)
class TokenizeBlocked:
    reason_code: str

@dataclass(frozen=True)
class RestoreResult:
    restored_text: str
    tokens_restored: int

@dataclass(frozen=True)
class RestoreDenied:
    reason_code: str
```

## Integration with F1-B1

F1-B2 builds on F1-B1's privacy adapter:

```python
class TokenizingPrivacyAdapter:
    """Extends PrivacyAdapter with reversible tokenization."""
    
    def __init__(
        self,
        detector: PrivacyAdapter,  # F1-B1 adapter for detection
        tokenizer: PrivacyTokenizer,  # F1-B2 tokenizer
    ):
        self._detector = detector
        self._tokenizer = tokenizer

    def protect(self, text: str, scope_id: str) -> PrivacyResult | PrivacyBlocked:
        # Use F1-B1 detection
        detection = self._detector.protect(text)
        if isinstance(detection, PrivacyBlocked):
            return detection
        
        # Use F1-B2 tokenization instead of redaction
        return self._tokenizer.tokenize(text, scope_id)
```

## Testing Strategy

### Unit Tests

- Token format validation
- Scope binding enforcement
- Expiry enforcement
- Tamper detection

### Security Tests

- Cross-scope restoration denied
- Expired token restoration denied
- Tampered token restoration denied
- Unauthorized restoration denied

### Integration Tests

- Full flow: detect → tokenize → model → restore
- Multi-entity text handling
- Concurrent scope operations

## Timeline (Estimated)

| Phase | Duration | Deliverables |
|-------|----------|--------------|
| Design | 1 week | Finalized spec, interface signatures |
| Core | 2 weeks | TokenMapping, in-memory storage, basic tokenizer |
| Security | 1 week | Binding, expiry, tamper detection |
| Integration | 1 week | Model gateway integration, tests |
| Documentation | 1 week | Developer spec, migration guide |

## Related Documents

- [ADR-0003: Privacy and SandiRaksa](../adr/0003-privacy-and-sandiraksa.md)
- [F1_B1.md](../milestones/F1_B1.md) — Current milestone
- [F1_B1_DEVELOPER_SPEC.md](F1_B1_DEVELOPER_SPEC.md) — Current interface
