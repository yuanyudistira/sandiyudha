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
- Deliver measurable user value early, without weakening security boundaries.

## Current development status

The [inherited F2-C baseline](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9) covers restricted synthetic execution. The CLI demo uses mocks. The protected synthetic model path and local governance fixture have separate, limited acceptance scopes.

- **Track A** is paused at the [F2-D0 Phase 2.2 security checkpoint](docs/security/F2_D0_RISK_REGISTER.md). Windows native qualification and application enforcement are on HOLD. F2-D1 is NO-GO.
- **Track B** has an accepted [Manual Approval Review Agent](docs/milestones/F3_A.md) prototype for 36 synthetic cases. It provides advice only. Run `uv run sandiyudha review list` and `uv run sandiyudha review run C03` in an approved interactive terminal. Only fixed synthetic examples are accepted. See the [quick start](docs/specifications/F3_A/OPERATOR.md) and [verification evidence](docs/specifications/F3_A/VERIFICATION.md). The [acceptance record](docs/architecture/F3_A_ACCEPTANCE.md) covers automated evaluation. Human evaluation is deferred. Usability and time savings remain unmeasured.

There is no production activation, live connector or permission to process real data.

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
- **Restricted execution** — Only accepted synthetic paths within their specific boundaries. No external inference or production access.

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

Start with [development status](docs/DEVELOPMENT_STATUS.md) for the current authorization and [product roadmap](docs/PRODUCT_ROADMAP.md) for the progression from manual assistance to a digital workforce. See [MVP evaluation](docs/MVP_STRATEGY.md), [engineering roadmap](docs/DEVELOPMENT_ROADMAP.md) and [developer workflow](docs/DEVELOPER_WORKFLOW.md).

## Contributing

We welcome contributions! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the Apache License 2.0 — see [LICENSE](LICENSE) for details.

## Acknowledgments

- Architecture patterns inspired by security-focused agent frameworks
- Privacy architecture designed for future SandiRaksa integration
