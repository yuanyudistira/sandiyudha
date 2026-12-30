# SandiYudha Architecture

## Overview

SandiYudha is a **local-first modular monolith** designed for secure personal AI agent execution. The architecture establishes seven logical pillars that provide clear ownership boundaries while running as a single process.

## Architecture Diagram

```mermaid
graph TB
    subgraph "Experience Layer (P7)"
        CLI[CLI Interface]
        Status[Status Projector]
    end

    subgraph "Agent Runtime (P3)"
        Registry[Agent Registry]
        Runner[MissionService]
        Scheduler[Foreground Scheduler]
    end

    subgraph "AI Model Gateway (P1)"
        ModelFacade[Model Gateway Facade]
        MockModel[Mock Model Adapter]
    end

    subgraph "Integration Gateway (P4)"
        Tools[Tool Dispatcher]
    end

    subgraph "Security & Governance (P2)"
        Policy[Policy Engine]
        Limits[Limit Enforcer]
        Audit[Audit Log]
    end

    subgraph "Knowledge & State (P5)"
        State[State Store]
    end

    subgraph "Observability (P6)"
        Eval[Evaluator]
    end

    subgraph "Privacy Gateway"
        Privacy[Privacy Gate]
    end

    CLI --> Scheduler
    Scheduler --> Runner
    Scheduler --> State
    CLI --> Runner
    Runner --> Registry
    Runner --> Policy
    Runner --> Limits
    Runner --> ModelFacade
    Runner --> Tools
    Runner --> Audit

    ModelFacade --> Policy
    ModelFacade --> Privacy
    ModelFacade --> MockModel

    Tools --> Policy
    Tools --> Audit

    Runner --> State
    Audit --> State
    Status --> State
```

## Seven Pillars

### Pillar 1: AI Model Gateway

**Responsibility:** Policy-aware model access

**Components:**
- `ModelGatewayFacade` — Enforces policy and privacy for all model requests
- `MockModelAdapter` — Deterministic fake responses (F0)
- Future: LiteLLM Proxy adapter (F1+)

**Security:**
- All model access goes through the facade
- Policy check before routing
- Privacy check before data flow
- External models denied in F0

### Pillar 2: Security & Governance

**Responsibility:** Policy enforcement, limits, and audit

**Components:**
- `Policy` — Deny-by-default authorization
- `LimitEnforcer` — Bounded execution (steps, timeout)
- `AuditLog` — Metadata-only event logging

**Security:**
- Deny by default for all decisions
- Cannot disable deny_by_default
- No raw payloads in audit
- Fail closed on invalid config

### Pillar 3: Agent Runtime & Orchestration

**Responsibility:** Agent registration and bounded execution

**Components:**
- `AgentRegistry` — Explicit registration of trusted agents
- `MissionService` — Authoritative execution, authorization and lifecycle with limits
- `Scheduler` — Bounded foreground coordination of durable synthetic occurrences under [ADR 0012](adr/0012-foreground-scheduler.md)

**Security:**
- Only BUILTIN trust level in F0
- Context created by host, not agent
- Capabilities granted, not requested
- Error handling without secrets

### Pillar 4: Integration Gateway

**Responsibility:** Authorized tool invocation

**Components:**
- `MockToolDispatcher` — Policy-checked tool execution

**Security:**
- Capability check before dispatch
- Only registered tools available
- No arbitrary code execution

### Pillar 5: Knowledge & State

**Responsibility:** State management

**Components:**
- `InMemoryStateStore` — Run-scoped state (F0)
- MissionRepository with transient or durable SQLite metadata, recovery and event integrity under [ADR 0011](adr/0011-durable-state-and-recovery.md)

**Security:**
- State scoped by run_id
- No cross-run data leakage

### Pillar 6: Observability & Evaluation

**Responsibility:** Quality and safety evaluation

**Components:**
- `Evaluator` — Separates safety from quality

**Security:**
- Safety failures cannot be offset by quality scores
- Hard invariants vs soft metrics

### Pillar 7: Experience Layer

**Responsibility:** User interaction

**Components:**
- `CLI` — Command-line interface
- `StatusProjector` — Output formatting

**Security:**
- No secrets in display
- Truncated sensitive values

## Trust Boundaries

```mermaid
graph TB
    subgraph "Untrusted Zone"
        User[User Input]
        External[External Data]
    end

    subgraph "Trust Boundary 1"
        Admission[Mission Admission]
    end

    subgraph "Controlled Zone"
        subgraph "Trust Boundary 2"
            Agent[Agent Execution]
        end

        subgraph "Trust Boundary 3"
            Gateway[Model/Tool Gateways]
        end

        Policy[Policy Engine]
    end

    User --> Admission
    External --> Admission
    Admission -->|Validated| Agent
    Agent -->|Authorized| Gateway
    Policy -.->|Checks| Admission
    Policy -.->|Checks| Agent
    Policy -.->|Checks| Gateway
```

### Boundary 1: Mission Admission
- Input validation
- Policy authorization
- Context creation

### Boundary 2: Agent Execution
- Capability enforcement
- Limit enforcement
- Error containment

### Boundary 3: Gateway Access
- Privacy checks
- Route authorization
- Audit logging

## Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI
    participant R as Runner
    participant P as Policy
    participant A as Agent
    participant M as Model Gateway
    participant T as Tool Dispatcher

    U->>C: mission demo
    C->>R: create_context()
    R->>P: check_agent()
    P-->>R: allowed
    R->>A: execute()
    A->>M: generate()
    M->>P: check_model()
    P-->>M: allowed
    M-->>A: response
    A->>T: invoke()
    T->>P: check_capability()
    P-->>T: allowed
    T-->>A: result
    A-->>R: AgentResult
    R-->>C: status
    C-->>U: output
```

## Configuration

### Precedence
1. CLI arguments
2. Environment variables
3. User config file
4. Package defaults

### Validation
- Mode must be "mock" in F0
- deny_by_default must be true
- log_payloads must be false

## Extension Points

### Future Adapters
- Model: LiteLLM Proxy (F1)
- Privacy: SandiRaksa SDK (F1)
- State: SQLite (F2)
- Tools: MCP servers (F3+)

### Future Channels
- Local HTTP API (F3)
- Mobile remote (F3.5)
- Desktop UI (F4)

## Related Documents

- [SECURITY_ARCHITECTURE.md](SECURITY_ARCHITECTURE.md) — Security details
- [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) — Milestone planning
- [ADR-0001](adr/0001-local-first-modular-monolith.md) — Architecture decision

## F2-C synthetic approval preview

[ADR 0013](adr/0013-action-bound-approval.md) keeps waiting in SQLite v5. Governance binds the operator decision to one synthetic proposal. MissionService admits a fresh attempt and the Integration Gateway validates consumption before dispatch. See the [developer contract](specifications/F2_C_DEVELOPER_SPEC.md).
