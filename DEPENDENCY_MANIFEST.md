# SandiYudha Dependency Manifest

This document records the exact versions and checksums of dependencies for reproducible builds, with particular focus on the SandiRaksa privacy SDK integration.

## SandiRaksa SDK Dependency

| Field | Value |
|-------|-------|
| Package Name | `sandiraksa` |
| Version | `1.1.0.dev2` |
| Source Commit | (to be filled after SDK build) |
| Wheel SHA-256 | (to be filled after SDK build) |
| Installation Script | `scripts/install-sdk.ps1` |

### Installation Procedure

```bash
# Option 1: Use installation script (recommended)
./scripts/install-sdk.ps1 -WheelPath /path/to/sandiraksa-1.1.0.dev2-py3-none-any.whl

# Option 2: Manual installation
# 1. Build SDK wheel from SandiRaksa repo
cd ../sandiraksa
git checkout <commit-sha-from-this-manifest>
pip install build
python -m build

# 2. Verify SHA-256
sha256sum dist/sandiraksa-1.1.0.dev2-py3-none-any.whl
# Must match: <wheel-sha256-from-this-manifest>

# 3. Install without auto-resolving dependencies
pip install dist/sandiraksa-1.1.0.dev2-py3-none-any.whl --no-deps

# 4. Download NLP model
python -m spacy download en_core_web_sm
```

## NLP Model Artifact

| Field | Value |
|-------|-------|
| Model Name | `en_core_web_sm` |
| Provider | spaCy |
| Version | `3.7.x` (matches spacy version) |
| Download Command | `python -m spacy download en_core_web_sm` |

## Core Dependencies

These are the base dependencies for SandiYudha:

| Package | Version Constraint | License |
|---------|-------------------|---------|
| pydantic | `>=2.0,<3.0` | MIT |

## Dev Dependencies

| Package | Version Constraint | License |
|---------|-------------------|---------|
| pytest | `>=8.0.0` | MIT |
| pytest-cov | `>=4.1.0` | MIT |
| ruff | `>=0.4.0` | MIT |

## SDK Dependencies (when privacy adapter enabled)

These are installed when using the SandiRaksa privacy adapter:

| Package | Version Constraint | License |
|---------|-------------------|---------|
| sandiraksa | `>=1.1.0.dev2` | MIT |
| presidio-analyzer | `>=2.2.0` | MIT |
| presidio-anonymizer | `>=2.2.0` | MIT |
| spacy | `>=3.7.0` | MIT |
| cryptography | `>=42.0.0` | Apache-2.0/BSD |

## Build Information

| Field | Value |
|-------|-------|
| Build Tool | `uv` with hatchling backend |
| Python Requirement | `>=3.12` |
| Lock File | `uv.lock` |

## Verification

After installation, verify SDK integration:

```python
# Check base installation
from sandiyudha.bootstrap import compose

app = compose()
print(f"Policy version: {app.policy.version}")

# Check SDK availability (optional dependency)
try:
    from sandiraksa.sdk import TextPrivacyEngine

    print("SandiRaksa SDK: installed")
except ImportError:
    print("SandiRaksa SDK: not installed (mock mode only)")
```

## Untested Platforms

The following platforms are not yet tested in CI:

- macOS (all versions)
- Linux ARM64
- Windows ARM64
- Python 3.14+ (future)

Manual verification is required for production deployment on these platforms.

## Security Considerations

- The SDK wheel is NOT published to PyPI and must be installed from verified source
- Always verify wheel SHA-256 against this manifest before installation
- The base SandiYudha installation remains mock-only without heavyweight NLP dependencies
- Do not commit SDK wheel files to version control
- NLP model should be pre-downloaded in air-gapped or offline environments

## Changelog

| Date | SDK Version | Notes |
|------|-------------|-------|
| TBD | 1.1.0.dev2 | Initial F1B1 privacy gateway integration |
