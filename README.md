# SandiYudha

**Secure Personal Agentic AI Platform — Ready for the Mission.**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://python.org)

SandiYudha is a local-first, privacy-preserving, extensible personal agentic AI platform that enables professionals to operate their own digital workforce.

## Vision

Build a secure, local-first, privacy-preserving, extensible personal agentic AI platform with an evolutionary path toward enterprise automation.

**Engineering Principles:**
- Think Enterprise
- Build Personal
- Secure by Design
- Scale When Needed

## Current Status: F0 Foundation

**Version:** 0.1.0 (Development Foundation)

This is the F0 milestone — establishing the architectural foundation. The system operates in **mock mode only** without external model calls or production integrations.

### What's Implemented

- ✅ Seven logical architectural pillars
- ✅ Typed Pydantic contracts
- ✅ Policy-aware model and tool gateways
- ✅ Bounded agent execution runtime
- ✅ Metadata-only audit logging
- ✅ Mock model and privacy gates
- ✅ Demo reference agent
- ✅ Working CLI

### What's Deferred

- ⏳ LiteLLM Proxy integration (F1)
- ⏳ SandiRaksa Privacy SDK (F1)
- ⏳ Durable state storage (F2)
- ⏳ Local credential store (F2)
- ⏳ Local HTTP API (F3)
- ⏳ Mobile remote access (F3.5)
- ⏳ Desktop UI (F4)

## Quick Start

### Prerequisites

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/yuanyudistira/sandiyudha.git
cd sandiyudha

# Install dependencies
uv sync --locked

# Verify installation
uv run sandiyudha --version
```

### Basic Usage

```bash
# Check system status
uv run sandiyudha doctor

# List registered agents
uv run sandiyudha agents list

# Run demo mission (mock mode)
uv run sandiyudha mission demo
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test categories
uv run pytest tests/unit/
uv run pytest tests/integration/
uv run pytest tests/security/
```

### Code Quality

```bash
# Check code style
uv run ruff check .

# Check formatting
uv run ruff format --check .

# Build package
uv build
```

## Architecture

SandiYudha is built as a **modular monolith** with seven logical pillars:

1. **AI Model Gateway** — Policy-aware model access
2. **Security & Governance** — Policy, limits, audit
3. **Agent Runtime** — Bounded execution, registry
4. **Integration Gateway** — Authorized tool dispatch
5. **Knowledge & State** — State management
6. **Observability** — Evaluation and metrics
7. **Experience Layer** — CLI and status projection

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed documentation.

## Security

SandiYudha is designed with security-by-default principles:

- **Deny by default** — Unknown agents, capabilities, and models are denied
- **Fail closed** — Security failures reject rather than bypass
- **Least privilege** — Capabilities granted by host, not requested by agent
- **Metadata-only audit** — No raw payloads in logs
- **No external calls in F0** — Mock mode only

See [SECURITY.md](SECURITY.md) for security policy and architecture.

## Project Structure

```
sandiyudha/
├── src/sandiyudha/        # Main package
│   ├── contracts/         # Typed Pydantic contracts
│   ├── gateway/           # Model and privacy gateways
│   ├── governance/        # Policy, limits, audit
│   ├── runtime/           # Agent registry and runner
│   ├── integrations/      # Tool dispatcher
│   ├── knowledge/         # State management
│   ├── observability/     # Evaluation
│   ├── experience/        # CLI status projection
│   └── agents/demo/       # Demo reference agent
├── tests/                 # Test suites
├── docs/                  # Documentation
├── configs/               # Configuration files
└── .github/workflows/     # CI configuration
```

## Development Roadmap

| Milestone | Scope | Status |
|-----------|-------|--------|
| F0 | Foundation & Architecture | ✅ Current |
| F1 | Model & Privacy Integration | Planned |
| F2 | Runtime & Governance | Planned |
| F3 | First Vertical Slice | Planned |
| F3.5 | Secure Mobile Command | Planned |
| F4 | Experience & Distribution | Planned |

See [docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md) for details.

## Contributing

We welcome contributions! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the Apache License 2.0 — see [LICENSE](LICENSE) for details.

## Acknowledgments

- Architecture patterns inspired by security-focused agent frameworks
- Privacy architecture designed for future SandiRaksa integration
