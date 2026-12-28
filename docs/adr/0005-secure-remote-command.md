# ADR-0005: Secure Remote Command & Control

## Status

Proposed (F0 documents architecture; F3.5 implements)

## Context

Users need to submit missions from their mobile phones while away from their laptops. The laptop remains the execution host and system of record.

Requirements:
1. Submit missions from mobile browser
2. View status and results
3. Cancel eligible missions
4. Approve authorized actions (future)
5. All through secure private connection

Constraints:
1. No public endpoint exposure
2. No cloud-hosted SandiYudha server required
3. VPN membership alone is not authorization
4. Phone possession alone is not authorization

## Decision

### Target Topology (F3.5)

```
┌─────────────────┐
│  Mobile Phone   │
│  (Browser)      │
└────────┬────────┘
         │ HTTPS
┌────────▼────────┐
│  Private VPN    │
│  (Tailscale/    │
│   Corporate)    │
└────────┬────────┘
         │
┌────────▼────────┐
│  HTTPS Reverse  │
│  Proxy          │
└────────┬────────┘
         │
┌────────▼────────┐
│  Local API      │
│  (127.0.0.1)    │
└────────┬────────┘
         │
┌────────▼────────┐
│  Mission        │
│  Admission      │
└────────┬────────┘
         │
┌────────▼────────┐
│  Agent          │
│  Runtime        │
└─────────────────┘
```

### F0 Changes

1. **Channel-neutral admission:**
   ```python
   class InteractionChannel(str, Enum):
       CLI = "CLI"
       # Future: LOCAL_API, REMOTE_API, MOBILE
   ```

2. **Principal from host:**
   ```python
   class Principal:
       principal_id: str  # Assigned by host
       channel: InteractionChannel
       authenticated: bool
   ```

3. **Documentation:**
   - This ADR
   - Trust boundaries in ARCHITECTURE.md
   - F3.5 in DEVELOPMENT_ROADMAP.md

### F3.5 Implementation Requirements

#### Authentication

- Independent session authentication
- Not trusting VPN membership alone
- Not trusting device possession alone
- Not trusting user-supplied headers

#### Authorization

- Per-mission ownership checks
- Scope to low-risk read-only initially
- Step-up auth for high-risk actions
- One-time atomic approval consumption

#### Request Security

- Idempotency keys
- Request correlation IDs
- Expiry timestamps
- Replay protection
- CSRF protection

#### Session Security

- Secure cookie settings
- Session timeout
- Device/session revocation
- Kill switch capability

#### Data Minimization

- Return minimum necessary data
- Suppress sensitive details in notifications
- No persistent browser caching of sensitive data

### What Remote Access Is NOT

- Not A2A federation
- Not public API
- Not cloud relay
- Not 24/7 availability guarantee
- Not offline message queue

### Exit Gates (F3.5)

1. Threat model documented and reviewed
2. Unauthorized device test (must fail)
3. Spoofed header test (must fail)
4. Invalid/expired session test (must fail)
5. CSRF test (must fail)
6. Direct public access test (must fail)
7. Phone over cellular to authorized mission (must pass)
8. Device revocation (must work)

## Consequences

### Positive

- **Clear architecture:** Trust boundaries defined early
- **Channel abstraction:** CLI and remote use same admission
- **Security-first:** Authentication before authorization
- **Documented risks:** Known limitations recorded

### Negative

- **Complexity:** Authentication adds components
- **Deferred implementation:** F3.5, not F0
- **Availability limits:** Laptop must be on and reachable

### Not Implemented in F0

- HTTP listener
- VPN provisioning
- FastAPI dependency
- Remote session handling
- Mobile app
- Public endpoint
- Real credential handling

## Related

- SECURITY_ARCHITECTURE.md
- DEVELOPMENT_ROADMAP.md
- ADR-0001: Local-First Modular Monolith
