# SandiYudha Security Architecture

## Security Principles

### 1. Deny by Default

All authorization decisions default to denial:

```python
# Policy defaults
_ALLOWED_AGENTS: set[str] = {"demo.echo"}  # Explicit allow list
_ALLOWED_MODELS: set[str] = {"mock"}  # Explicit allow list


def is_agent_allowed(self, agent_id: str) -> bool:
    return agent_id in self._allowed_agents  # Not in list = denied
```

### 2. Fail Closed

Security failures result in rejection, not bypass:

```python
# Configuration validation
if mode != "mock":
    raise ConfigError(f"Invalid mode '{mode}' in F0")  # Reject, don't default

if not deny_by_default:
    raise ConfigError("deny_by_default must be True")  # Reject, don't allow
```

### 3. Least Privilege

Capabilities are granted by the host, not requested by agents:

```python
# Host creates context with granted capabilities
context = RunContext(
    granted_capabilities=policy.get_granted_capabilities(agent_id),  # Host decides
    # ... not agent.requested_permissions
)

# Agent checks before using
if context.has_capability("tool:char_count"):
    # Safe to use
```

### 4. Bounded Execution

All agent execution has explicit limits:

```python
limits = ExecutionLimits(
    max_steps=10,  # Maximum steps
    timeout_seconds=30.0,  # Maximum time
    deadline=None,  # Optional absolute deadline
)
```

## Trust Model

### Trust Levels

| Level | Description | Permissions |
|-------|-------------|-------------|
| BUILTIN | Shipped with SandiYudha | Full declared capabilities |
| TRUSTED | Verified external | Policy-defined subset |
| UNTRUSTED | Unknown source | None (blocked in F0) |

### Trust Assignment

Trust is assigned by the host, not declared by agents:

```python
# Agent declares (this is a request, not authority)
manifest = AgentManifest(trust_level=TrustLevel.BUILTIN)

# Host verifies and assigns
if manifest.trust_level != TrustLevel.BUILTIN:
    raise RegistrationDenied("Only BUILTIN allowed")
```

## Classification Vocabulary

| Classification | External Flow | Description |
|---------------|---------------|-------------|
| PUBLIC | Eligible | No restrictions |
| INTERNAL | Local only | Organization use |
| CONFIDENTIAL | Restricted | Need-to-know |
| RESTRICTED | Blocked | Strict controls |
| SECRET | Blocked | Maximum protection |
| UNKNOWN | Blocked | Not determined |

### Privacy Decisions

```python
class PrivacyDecision:
    allow_mock: bool  # Can flow to mock destinations
    allow_local_only: bool  # Can flow to local destinations
    allow_external_eligible: bool  # Eligible for external (not authorized)
    deny: bool  # All flow denied
```

## Audit Design

### Metadata Only

Audit events contain only metadata, never raw payloads:

```python
class AuditEvent:
    event_type: EventType  # What happened
    run_id: str  # Which run
    agent_id: str  # Which agent
    capability: str  # Which capability
    decision: str  # Allow/deny
    reason: str  # Safe reason code
    duration_ms: int  # How long
    # NO: payload, arguments, content, body, data
```

### Forbidden Fields

The following field names are prohibited in audit:
- `payload`
- `data`
- `content`
- `body`
- `arguments`
- `request_body`
- `response_body`
- `input`
- `output`
- `raw`

## Threat Model

### In Scope (F0)

| Threat | Mitigation |
|--------|------------|
| Unauthorized agent | BUILTIN-only registration |
| Unauthorized capability | Policy check before dispatch |
| External model call | Mock-only, external denied |
| Secret in logs | Metadata-only audit |
| Invalid config bypass | Fail closed on validation |
| Unbounded execution | Step and time limits |

### Out of Scope (F0)

| Threat | Future Milestone |
|--------|-----------------|
| Malicious agent code | F2+ (isolation) |
| Network exfiltration | F1+ (egress control) |
| Memory inspection | Out of scope |
| Side channels | Out of scope |
| Physical access | Out of scope |

## Security Boundaries

### Process Boundary

```
┌─────────────────────────────────────────────────────┐
│                 SandiYudha Process                   │
│                                                      │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐         │
│  │  Agent  │◄──►│ Runtime │◄──►│ Gateway │         │
│  └─────────┘    └─────────┘    └─────────┘         │
│       │              │              │               │
│       │      ┌───────▼───────┐     │               │
│       └─────►│    Policy     │◄────┘               │
│              └───────────────┘                      │
│                                                      │
│  ⚠️  In-process boundaries are NOT sandboxes        │
│                                                      │
└─────────────────────────────────────────────────────┘
```

**Important:** In-process Python module boundaries do not provide security isolation against malicious code. They provide:
- Code organization
- API contracts
- Audit points

They do NOT provide:
- Memory isolation
- Code execution sandboxing
- Network restriction

### Remote Access Boundary (Future F3.5)

```
┌─────────────────────┐
│   Mobile Device     │
│   (Untrusted)       │
└─────────┬───────────┘
          │ HTTPS over VPN
┌─────────▼───────────┐
│   Trust Boundary    │
│   - Authentication  │
│   - Authorization   │
│   - Rate Limiting   │
└─────────┬───────────┘
          │
┌─────────▼───────────┐
│   Local API         │
│   (Loopback only)   │
└─────────────────────┘
```

## F0 Limitations

### Not Implemented

| Feature | Status | Milestone |
|---------|--------|-----------|
| Real privacy detection | Mock | F1 |
| Process isolation | None | F2+ |
| Network egress control | None | F1+ |
| Tamper-evident audit | In-memory | F2+ |
| Encrypted credentials | None | F2 |
| Remote authentication | None | F3.5 |

### Assumptions

- Local single-user execution
- Trusted local environment
- No real sensitive data processed
- Mock mode only
- Network offline capable

## Security Testing

### Required Tests

1. **Unauthorized Agent Denied**
   - Unknown agent rejected at registration
   - Unknown agent denied at execution

2. **Unauthorized Capability Denied**
   - Tool denied without capability
   - Spy proves no invocation on denial

3. **External Model Denied**
   - Policy denies external alias
   - Spy proves no outbound call

4. **No Secrets in Logs**
   - Canary string not in audit
   - No payload fields exist

5. **Fail Closed**
   - Invalid config rejected
   - Unknown classification denied

## Related Documents

- [ARCHITECTURE.md](ARCHITECTURE.md) — Overall architecture
- [ADR-0005](adr/0005-secure-remote-command.md) — Remote access design

## F2-A host persistence

[Storage classification](specifications/F2_A_STORAGE.md) restricts durable records to synthetic mission metadata. The host retains all live authority in memory. [Recovery](specifications/F2_A_RECOVERY.md) never dispatches or restores. The [audit threat model](architecture/F2_A_AUDIT.md) describes the limits of local integrity verification.

## F2-B scheduler

A schedule conveys timing only. MissionService establishes current authority at execution. The [scheduler threat model](architecture/F2_B_THREAT_MODEL.md) describes the chained projections and trust boundary. The [recovery protocol](specifications/F2_B_RECOVERY.md) preserves single-owner shutdown and forbids replay of ambiguous effects.

## Local approval preview

The trusted local operator independently reviews, decides and requests execution. Scheduled work can only propose. See the [F2-C threat model](architecture/F2_C_THREAT_MODEL.md) for trust assumptions and recovery limits.
