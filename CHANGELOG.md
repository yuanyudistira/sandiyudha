# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2024-XX-XX

### Added

**F0 Foundation & Architecture Bootstrap**

#### Architecture
- Seven logical architectural pillars established
- Modular monolith with clean dependency boundaries
- Typed Pydantic v2 contracts throughout
- Python Protocol-based interfaces

#### Contracts
- Classification enum (PUBLIC, INTERNAL, CONFIDENTIAL, RESTRICTED, SECRET, UNKNOWN)
- PrivacyDecision model with policy version tracking
- AgentManifest with trust levels and capabilities
- Mission/Task lifecycle with validated transitions
- RunContext created by host with granted capabilities
- AuditEvent metadata-only design
- ModelRequest/Response with classification
- ToolRequest/Result with authorization

#### Governance (Pillar 2)
- Deny-by-default Policy engine
- Explicit allow rules for agents, capabilities, models
- Execution limits (max_steps, timeout, deadline)
- LimitEnforcer with cooperative cancellation
- Metadata-only AuditLog

#### Gateway (Pillar 1)
- MockPrivacyGate for F0 (denies external)
- MockModelAdapter (deterministic, no network)
- ModelGatewayFacade with policy and privacy checks
- External model route denial

#### Runtime (Pillar 3)
- AgentRegistry (BUILTIN only in F0)
- AgentRunner with bounded execution
- Context creation with capability grants

#### Integrations (Pillar 4)
- MockToolDispatcher with authorization
- char_count tool implementation

#### Knowledge (Pillar 5)
- InMemoryStateStore for F0

#### Observability (Pillar 6)
- Evaluator with safety/quality separation
- Safety failures cannot be offset by quality

#### Experience (Pillar 7)
- StatusProjector for CLI output
- No sensitive data in display

#### Demo Agent
- demo.echo reference agent
- Uses mock model and char_count tool
- Synthetic input only

#### CLI
- `sandiyudha --version`
- `sandiyudha doctor`
- `sandiyudha agents list`
- `sandiyudha mission demo`

#### Documentation
- README.md with quick start
- AGENTS.md agent development guide
- SECURITY.md security policy
- CONTRIBUTING.md development workflow
- Architecture documentation
- Security architecture
- Development roadmap
- ADR-0001 through ADR-0005

#### Testing
- Unit tests for contracts, governance, gateway, runtime
- Integration tests for CLI and demo mission
- Security tests for unauthorized denial, secret leakage, fail-closed

#### CI/CD
- GitHub Actions workflow
- Lint, test, build pipeline
- No production secrets

### Security
- Deny by default enforced
- Fail closed on invalid config
- No external model calls in F0
- Metadata-only audit logging
- Trust level assigned by host

### Known Limitations
- Mock mode only
- No real privacy detection
- In-memory state only
- Cooperative limits (not isolation)
- Single-user local execution

[Unreleased]: https://github.com/yuanyudistira/sandiyudha/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yuanyudistira/sandiyudha/releases/tag/v0.1.0
