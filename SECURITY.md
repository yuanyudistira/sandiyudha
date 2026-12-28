# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | ✅ Development |

## Security Principles

SandiYudha is built with security-by-design:

### Deny by Default
- Unknown agents are denied
- Unknown capabilities are denied
- Unknown model aliases are denied
- External model routes are denied in F0

### Fail Closed
- Invalid configuration fails startup
- Missing privacy gate denies external access
- Unknown classification denies data flow
- Policy failures reject, never bypass

### Least Privilege
- Capabilities are granted by host, not requested by agent
- Agents cannot grant themselves permissions
- Trust level is assigned, not declared

### Bounded Execution
- Maximum steps enforced
- Timeout enforced
- Cooperative cancellation supported

### Audit Trail
- Metadata-only events
- No raw payloads in logs
- No secrets in error messages

## Reporting a Vulnerability

If you discover a security vulnerability:

1. **Do NOT** open a public issue
2. Email the security team (contact info to be established)
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and work with you on a fix.

## Security Architecture

See [docs/SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) for detailed security architecture documentation.

### Trust Boundaries

```
┌─────────────────────────────────────────┐
│           User Interaction              │
│  (CLI in F0, Local API in F3)           │
└────────────────┬────────────────────────┘
                 │ Trust Boundary 1
┌────────────────▼────────────────────────┐
│          Mission Admission              │
│  Policy check, context creation         │
└────────────────┬────────────────────────┘
                 │ Trust Boundary 2
┌────────────────▼────────────────────────┐
│          Agent Execution                │
│  Bounded runtime, capability checks     │
└────────────────┬────────────────────────┘
                 │ Trust Boundary 3
┌────────────────▼────────────────────────┐
│          Model/Tool Gateways            │
│  Privacy checks, policy enforcement     │
└─────────────────────────────────────────┘
```

## F0 Security Limitations

**Important:** F0 is a development foundation, not a production security certification.

### Not Yet Implemented
- Real privacy detection (mock only)
- Process isolation for agents
- Tamper-evident audit storage
- Encrypted credential storage
- Network egress enforcement
- Remote access authentication

### Assumptions
- Local single-user execution
- Trusted local environment
- No real sensitive data
- Mock mode only

## Secure Development

### Code Review
- All changes require review
- Security-sensitive changes require explicit security review
- No hardcoded credentials
- No secrets in Git history

### Dependencies
- Minimal runtime dependencies
- Pinned versions
- Regular updates
- No unnecessary privileges

### Testing
- Security tests in `tests/security/`
- Negative tests for denial cases
- Canary tests for secret leakage
- Fail-closed verification
