# ADR-0001: Local-First Modular Monolith

## Status

Accepted

## Context

SandiYudha needs an architecture that:

1. Runs on individual laptops without cloud dependencies
2. Maintains clear ownership boundaries between components
3. Supports future extension without major restructuring
4. Keeps operational complexity low for personal use
5. Enables security boundaries through explicit interfaces

We considered several approaches:
- **Microservices:** Independent deployment, but high operational complexity
- **Plugin system:** Flexible, but security boundary challenges
- **Monolith:** Simple, but can become tangled
- **Modular monolith:** Balance of structure and simplicity

## Decision

We will build SandiYudha as a **local-first modular monolith** with seven logical pillars:

1. AI Model Gateway
2. Security & Governance
3. Agent Runtime & Orchestration
4. Integration Gateway
5. Knowledge & State
6. Observability & Evaluation
7. Experience Layer

**Key characteristics:**

- Single Python package, single process
- Clear module boundaries via Python packages
- Typed interfaces between pillars (Pydantic + Protocol)
- Dependency injection for testability
- No inter-process communication in F0

## Consequences

### Positive

- **Simple deployment:** One package to install
- **Low latency:** No network hops between components
- **Easy testing:** In-process mocking
- **Clear ownership:** Each pillar has distinct responsibility
- **Offline capable:** No external service dependencies
- **Resource efficient:** Single process footprint

### Negative

- **No true isolation:** In-process boundaries aren't security sandboxes
- **Shared fate:** One component crash affects all
- **Language lock-in:** Python throughout
- **Scaling limits:** Single machine only (by design for F0)

### Mitigations

- Policy checks provide logical security boundaries
- Error handling contains failures
- Future milestones may add process isolation for untrusted agents
- Clear interfaces enable future extraction if needed

## Related

- ADR-0002: Model and Tool Gateways
- ADR-0004: Public and Private Repository Boundaries
