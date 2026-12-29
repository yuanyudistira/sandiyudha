# F1-B1 Architecture Acceptance Record

## Acceptance Status

**Status:** ACCEPTED  
**Date:** 2026-12-29  
**Scope:** Restricted synthetic execution

## Accepted Commit

```
def34a9e75a0a022bcce1969c1bd243124a40d45
```

**Message:** fix(privacy): enforce host-bound SDK evidence and reproducible CI

## Verified Components

### Privacy Gateway Integration

- Host execution profile determination (not class-name-based)
- Limit enforcement between messages
- SDK evidence validation with policy binding
- Protected profile detection via adapter instance check
- Mandatory SDK Integration CI workflow

### SDK Dependency

- SandiRaksa SDK v1.1.0.dev3
- Source commit verification (not wheel SHA)
- Immutable source dependency reference

### CI Verification

All 18 GitHub Actions jobs passed across three mandatory workflows:
- Unit tests
- Integration tests
- Security tests
- SDK Integration (mandatory)
- Lint and format checks

## Scope Restrictions

This acceptance is valid only within the following boundaries:

- Synthetic workloads only
- No real organizational data processing
- No external inference enabled
- No production credentials
- Mock adapters for testing

## Authorization Chain

1. Independent architecture review
2. Product Owner approval
3. Merge authorization granted

## Next Phase

F1-B2: Reversible tokenization and authorized restoration

---

*This record is immutable. Any changes require a new acceptance review.*
