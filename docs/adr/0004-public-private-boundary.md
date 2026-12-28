# ADR-0004: Public and Private Repository Boundaries

## Status

Accepted

## Context

SandiYudha is a **public repository**. This creates constraints:

1. **All tracked files are public:** Code, configs, fixtures, docs
2. **Git history is public:** Commits, branches, messages
3. **Issues and PRs are public:** Discussions, reviews

We must ensure no private/internal information is exposed.

Related repositories:
- **securityagent:** Private reference, not cleared for redistribution
- **SandiRaksa:** MIT licensed, public

## Decision

### Public Repository Rules

**MUST NOT include:**
- Internal company identifiers
- Actual email addresses
- Production credentials or tokens
- Infrastructure paths
- Proprietary business rules
- Copied internal documentation
- Real PII or sensitive data

**MUST use:**
- Synthetic test data only
- Generic placeholder values
- Descriptive variable names (not internal codes)
- Safe example configurations

### Reference Repository Usage

#### securityagent (Private)

- **Read only:** Study patterns and concepts
- **Do not copy:** No source code copying
- **Document reuse:** Record architectural lessons in ADRs
- **Original implementation:** Implement concepts from scratch

Reusable concepts:
- Agent execution lifecycle
- Typed execution context
- Model abstraction patterns
- Policy enforcement patterns
- Safety-as-invariant evaluation

#### SandiRaksa (MIT)

- **Check license:** Verify MIT before redistribution
- **Future dependency:** Consume via versioned interface (F1+)
- **No copy-paste:** Use as library, not vendor
- **Document integration:** Record compatibility issues

### Verification Checklist

Before commit:
- [ ] No internal identifiers in code
- [ ] No real email addresses
- [ ] No production paths or URLs
- [ ] No copied proprietary code
- [ ] Fixtures use synthetic data
- [ ] Error messages are generic
- [ ] Comments don't reveal internals

## Consequences

### Positive

- **Clean public image:** No accidental disclosures
- **Clear guidelines:** Developers know what's allowed
- **Legal safety:** No license violations
- **Security:** No credential exposure

### Negative

- **Extra diligence:** Must review all additions
- **Can't share everything:** Some patterns can't be shown
- **Synthetic limitations:** Test data may miss edge cases

### Automation

Future work:
- Pre-commit hooks for pattern detection
- CI checks for forbidden patterns
- Automated secret scanning

## Examples

### Wrong ❌

```python
# Connect to internal server
url = "https://internal.company.com/api"
email = "john.doe@company.com"
db_path = "/mnt/company/production/data.db"
```

### Correct ✅

```python
# Connect to configured server
url = config.api_url
email = "user@example.com"  # Synthetic
db_path = get_data_path() / "data.db"
```

## Related

- SECURITY.md
- CONTRIBUTING.md
