# SandiYudha Development Roadmap

## Milestone Overview

| Milestone | Scope | Status | Exit Gate |
|-----------|-------|--------|-----------|
| **F0** | Foundation & Architecture | ✅ Delivered | Mock demo, tests pass |
| **F1** | Model & Privacy Integration | F1-B2 accepted for synthetic execution | Protected loopback only |
| **F2** | Runtime & Governance | F2-A and F2-B accepted for synthetic execution. F2-C accepted in principle | Recovery, scheduling and security audit |
| **F3** | First Vertical Slice | Planned | Human-reviewed output |
| **F3.5** | Secure Mobile Command | Planned | Remote access tests |
| **F4** | Experience & Distribution | Planned | Fresh laptop pilot |
| **F5+** | Integration & Collaboration | Planned | Operational acceptance |

## F0: Foundation & Architecture Bootstrap ✅

**Status:** Delivered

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

**Status:** [F1-B2 accepted](milestones/F1_B2.md) for the fixed synthetic mission. The [architecture record](architecture/F1_B2_ACCEPTANCE.md) tracks deferred production controls.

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

- [x] LiteLLM Proxy adapter for the synthetic loopback receiver
- [x] SandiRaksa SDK integration
- [x] Privacy gate with real detection on synthetic data
- [ ] Credential secure storage design
- [ ] Network egress controls

## F2: Runtime & Governance

| Package | Scope | Status |
|---|---|---|
| [F2-A](milestones/F2_A.md) | Durable Runtime and Recovery | Accepted for synthetic execution |
| [F2-B](milestones/F2_B.md) | Scheduler and Execution Coordination | Accepted for synthetic execution |
| [F2-C](milestones/F2_C.md) | Human Approval and Governance | [Architecture accepted in principle](architecture/F2_C_ACCEPTANCE.md) for synthetic execution. Formal acceptance and Product Owner merge authorization pending |
| F2-D | Credential and Session Broker | Deferred |
| F2.1 | Multi-Source Knowledge and Retrieval | Deferred |
| F2.2 | Deep Research Agent | Deferred |

Each later package requires separate authorization. F2-C must preserve the [F2-B execution and recovery guarantees](architecture/F2_B_ACCEPTANCE.md#f2-c-inheritance). A schedule never constitutes human approval.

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
