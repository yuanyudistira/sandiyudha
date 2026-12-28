# Contributing to SandiYudha

Thank you for your interest in contributing to SandiYudha!

## Development Setup

### Prerequisites

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) package manager
- Git

### Getting Started

```bash
# Clone the repository
git clone https://github.com/yuanyudistira/sandiyudha.git
cd sandiyudha

# Install dependencies (including dev dependencies)
uv sync

# Verify installation
uv run sandiyudha --version
uv run pytest -q
```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feat/your-feature
# or
git checkout -b fix/your-fix
```

### 2. Make Changes

- Write code following the project style
- Add tests for new functionality
- Update documentation as needed

### 3. Run Quality Checks

```bash
# Run tests
uv run pytest

# Check code style
uv run ruff check .

# Check formatting
uv run ruff format --check .

# Fix formatting issues
uv run ruff format .
```

### 4. Commit Changes

```bash
git add .
git commit -m "feat: add your feature description"
```

Use conventional commit messages:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `test:` Tests
- `refactor:` Code refactoring
- `chore:` Maintenance

### 5. Submit Pull Request

- Push your branch
- Open a pull request against `main`
- Describe your changes
- Link related issues

## Code Style

### Python Style

- Follow PEP 8
- Use type hints
- Write docstrings for public APIs
- Keep functions focused and small

### Ruff Configuration

The project uses Ruff for linting and formatting. See `pyproject.toml` for configuration.

### Security Requirements

- Never hardcode credentials
- Never log raw payloads
- Always validate input
- Use typed contracts
- Fail closed on errors

## Testing

### Test Categories

- `tests/unit/` — Unit tests for individual components
- `tests/integration/` — Integration tests for workflows
- `tests/security/` — Security-focused tests
- `tests/fixtures/` — Test fixtures and synthetic data

### Writing Tests

```python
import pytest
from sandiyudha.governance.policy import Policy


class TestMyFeature:
    """Tests for my feature."""

    def test_happy_path(self):
        """Test normal operation."""
        # Arrange
        policy = Policy()

        # Act
        result = policy.is_agent_allowed("demo.echo")

        # Assert
        assert result is True

    def test_error_case(self):
        """Test error handling."""
        policy = Policy()

        with pytest.raises(PolicyDenied):
            policy.check_agent("unknown.agent")
```

### Security Tests

Security tests must verify:
- Unauthorized access is denied
- Secrets don't leak to logs
- Fail-closed behavior works
- Trust boundaries are enforced

## Documentation

### Code Documentation

- Write docstrings for all public APIs
- Include type hints
- Document security implications

### Markdown Documentation

- Keep documentation in `docs/`
- Update relevant docs with code changes
- Use Mermaid for diagrams

## Architecture Decisions

For significant changes, consider:

1. Does this need an ADR?
2. Does this affect security boundaries?
3. Does this change the trust model?

Create ADRs in `docs/adr/` following the existing format.

## Questions?

- Open an issue for questions
- Check existing documentation
- Review related code and tests
