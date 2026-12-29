# SandiYudha Dependency Manifest

This document records the exact versions and checksums of dependencies for reproducible builds, with particular focus on the SandiRaksa privacy SDK integration.

## SandiRaksa SDK Dependency

| Field | Value |
|-------|-------|
| Package Name | `sandiraksa` |
| Version | `1.1.0.dev3` |
| Source Commit | `f6c051b3d37e541717b855e70597177713a1d517` |
| Wheel SHA-256 | `25e922c1a513a13e1b55a2382ada31ca22386b51b9b646ebb11e61a87da15eb9` |
| Installation Script | `scripts/install-sdk.ps1` |

### Verified installation

Download the wheel from the successful SDK Integration workflow or build it
from the pinned SandiRaksa commit with the same build tools and source timestamp.

```bash
# Run in the SandiRaksa checkout
git checkout f6c051b3d37e541717b855e70597177713a1d517
python -m pip install build==1.3.0 hatchling==1.27.0
export SOURCE_DATE_EPOCH="$(git show -s --format=%ct f6c051b3d37e541717b855e70597177713a1d517)"
python -m build --wheel --no-isolation
sha256sum dist/sandiraksa-1.1.0.dev3-py3-none-any.whl
```

Compare the wheel hash against the manifest above. In the SandiYudha
checkout, sync the base environment before installing the verified SDK wheel
and exact NLP model. Use `--no-sync` for subsequent runs to retain the SDK.

```bash
uv sync --locked --extra dev
uv pip install /path/to/sandiraksa-1.1.0.dev3-py3-none-any.whl 'spacy==3.8.21' \
  'https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl#sha256=1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85'
uv run --no-sync pytest tests/integration/test_protected_http_mission.py -v
```

## NLP model artifact

| Field | Value |
| --- | --- |
| Model wheel | `en_core_web_sm-3.8.0-py3-none-any.whl` |
| Model SHA-256 | `1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85` |
| spaCy | `3.8.21` |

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
| sandiraksa | `==1.1.0.dev3` | MIT |
| presidio-analyzer | `>=2.2.0` | MIT |
| presidio-anonymizer | `>=2.2.0` | MIT |
| spacy | `==3.8.21` | MIT |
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
| 2026-12-29 | 1.1.0.dev3 | Strict residual processing and payload-bound evidence |
