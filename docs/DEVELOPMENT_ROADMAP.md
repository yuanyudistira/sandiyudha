# SandiYudha Development Roadmap

## Milestone Overview

| Milestone | Scope | Status | Exit Gate |
|-----------|-------|--------|-----------|
| **F0** | Foundation & Architecture | ✅ Current | Mock demo, tests pass |
| **F1** | Model & Privacy Integration | Planned | Sanitized-only egress |
| **F2** | Runtime & Governance | Planned | Auth/approval tests |
| **F3** | First Vertical Slice | Planned | Human-reviewed output |
| **F3.5** | Secure Mobile Command | Planned | Remote access tests |
| **F4** | Experience & Distribution | Planned | Fresh laptop pilot |
| **F5+** | Integration & Collaboration | Planned | Operational acceptance |

## F0: Foundation & Architecture Bootstrap ✅

**Status:** Current milestone

### Delivered

- [x] Installable Python package
- [x] Seven logical pillars
- [x] Typed Pydantic contracts
- [x] Policy engine (deny by default)
- [x] Mock model gateway
- [x] Mock privacy gate
- [x] Agent registry (BUILTIN only)
- [x] Bounded runner (limits)
- [x] Metadata-only audit
- [x] Demo agent (demo.echo)
- [x] Working CLI
- [x] Architecture documentation
- [x] ADR-0001 through ADR-0005
- [x] Unit/integration/security tests
- [x] GitHub Actions CI

### Limitations

- Mock mode only
- No real privacy detection
- In-memory state only
- Cooperative limits (not isolation)

## F1: Model & Privacy Integration

**Status:** Planned

### Scope

- Local LiteLLM Proxy integration
- SandiRaksa headless interface
- Real classification/minimization
- Provider credential handling
- Network isolation testing

### Exit Gate

- Mock upstream proves sanitized-only egress
- No live confidential data
- Real calls disabled until approved

### Key Work

- [ ] LiteLLM Proxy adapter
- [ ] SandiRaksa SDK integration
- [ ] Privacy gate with real detection
- [ ] Credential secure storage design
- [ ] Network egress controls

## F2: Runtime & Governance

**Status:** Planned

### Scope

- Durable state (SQLite)
- Local credential store
- Approval binding
- Agent lifecycle management
- Capability registry

### Exit Gate

- Authorization/approval/recovery negative tests
- State persistence verified
- Credential isolation proven

### Key Work

- [ ] SQLite state adapter
- [ ] Encrypted credential storage
- [ ] Approval flow implementation
- [ ] State recovery handling
- [ ] Enhanced audit storage

## F3: First Vertical Slice

**Status:** Planned

### Scope

- Generic email review using synthetic data
- Approved read-only connector
- End-to-end agent workflow

### Exit Gate

- Human-reviewed recommendation
- No automatic approval
- Synthetic data only initially

### Key Work

- [ ] Email review agent
- [ ] Read-only email connector
- [ ] Review workflow
- [ ] Human approval integration

## F3.5: Secure Mobile Command

**Status:** Planned

### Scope

- Responsive web UI
- Authenticated command ingress
- Private network access (Tailscale Serve)
- Mission submission/status/cancellation
- Limited remote approvals

### Exit Gate

- Remote access threat model complete
- Negative tests for unauthorized access
- Lost-device revocation
- No public endpoint exposure
- Offline/recovery tests

### Key Work

- [ ] Local HTTP API (loopback)
- [ ] Authentication system
- [ ] Session management
- [ ] Responsive web UI
- [ ] VPN integration documentation
- [ ] Remote access tests

### Security Requirements

- Opt-in, off by default
- HTTPS with valid certificates
- Session-based auth
- Rate limiting
- Safe audit (no payloads)
- Device/session revocation
- Kill switch

## F4: Experience & Distribution

**Status:** Planned

### Scope

- Local desktop UI
- Packaging (installer)
- Install/uninstall workflow
- Agent catalog with trusted packages

### Exit Gate

- Fresh laptop pilot succeeds
- Upgrade path works
- Isolation between versions

### Key Work

- [ ] Desktop UI framework
- [ ] Package installer
- [ ] Agent catalog
- [ ] Update mechanism

## F5+: Integration & Collaboration

**Status:** Planned

### Scope

- Existing private agent adapters
- Local multi-agent workflows
- Cross-device A2A (authenticated)

### Exit Gate

- Explicit security acceptance
- Operational readiness

## Non-Goals for F0

The following are explicitly NOT in scope for F0:

- Production LLM calls
- Real sensitive data
- Multi-user support
- Cloud deployment
- Public API
- Mobile application
- Container orchestration
- Database migrations
- MCP servers
- A2A transport
- Frontend frameworks

## Deferred Backlog

Features recognized but not scheduled:

- Multi-model routing
- Agent marketplace
- Workflow designer
- Advanced analytics
- Enterprise SSO
- Compliance reporting
- Automated testing agents

## Principles

1. **Working vertical slices over broad infrastructure**
2. **Security gates at each milestone**
3. **No committed dates**
4. **Explicit approval for production data**
5. **Architecture review before F1**
