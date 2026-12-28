"""
Configuration management for SandiYudha.

Loads configuration with safe defaults. Fails closed on invalid config.

F0-007 remediation: Validate complete configuration before constructing components.
- Reject malformed/unknown settings
- Validate programmatically created Config objects
- Reject non-finite numeric values
- Fail closed on all validation errors
"""

from __future__ import annotations

import math

# Use tomllib in Python 3.11+
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    """Raised when configuration is invalid."""

    def __init__(self, error_code: str):
        # F0-005: Use safe error code only
        super().__init__(error_code)
        self.error_code = error_code


@dataclass(frozen=True)
class RuntimeConfig:
    """Runtime execution configuration."""

    max_steps: int = 10
    timeout_seconds: float = 30.0
    cancellation_enabled: bool = True


@dataclass(frozen=True)
class PolicyConfig:
    """Policy configuration."""

    version: str = "F0-2024-001"
    deny_by_default: bool = True


@dataclass(frozen=True)
class PrivacyConfig:
    """Privacy configuration."""

    mode: str = "mock"
    default_classification: str = "INTERNAL"


@dataclass(frozen=True)
class AuditConfig:
    """Audit configuration."""

    mode: str = "memory"
    log_payloads: bool = False
    max_events: int = 1000


@dataclass(frozen=True)
class ModelConfig:
    """Model gateway configuration."""

    mode: str = "mock"
    default_alias: str = "mock"


@dataclass(frozen=True)
class ToolsConfig:
    """Tools configuration."""

    mode: str = "mock"


# F0-007: Explicitly list known configuration sections and keys
_KNOWN_SECTIONS: frozenset[str] = frozenset(
    {
        "general",
        "runtime",
        "policy",
        "privacy",
        "audit",
        "model",
        "tools",
    }
)

_KNOWN_KEYS: dict[str, frozenset[str]] = {
    "general": frozenset({"mode", "log_level"}),
    "runtime": frozenset({"max_steps", "timeout_seconds", "cancellation_enabled"}),
    "policy": frozenset({"version", "deny_by_default"}),
    "privacy": frozenset({"mode", "default_classification"}),
    "audit": frozenset({"mode", "log_payloads", "max_events"}),
    "model": frozenset({"mode", "default_alias"}),
    "tools": frozenset({"mode"}),
}

# F0-007: Valid classification values
_VALID_CLASSIFICATIONS: frozenset[str] = frozenset({"PUBLIC", "INTERNAL", "RESTRICTED", "SECRET"})


@dataclass
class Config:
    """
    SandiYudha configuration.

    Loads from TOML with safe defaults. Fails closed on invalid config.

    F0-007: Complete validation before component construction.
    - Unknown sections and keys are rejected
    - Programmatically created Config objects are validated
    - Non-finite numeric values are rejected
    """

    mode: str = "mock"
    log_level: str = "INFO"
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)
    audit: AuditConfig = field(default_factory=AuditConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    tools: ToolsConfig = field(default_factory=ToolsConfig)

    def __post_init__(self) -> None:
        """
        Validate configuration on creation.

        F0-007: Validate programmatically created Config objects.
        """
        errors = self.validate()
        if errors:
            raise ConfigError(errors[0])

    @classmethod
    def load(cls, config_path: Path | None = None) -> Config:
        """
        Load configuration from TOML file.

        F0-007: Fails closed on malformed or unknown configuration.

        Args:
            config_path: Path to config file. If None, uses defaults.

        Returns:
            Loaded configuration.

        Raises:
            ConfigError: If configuration is invalid.
        """
        # Start with defaults
        config_dict: dict[str, Any] = {}

        # Try to load from file
        if config_path is not None:
            if not config_path.exists():
                raise ConfigError("CONFIG_FILE_NOT_FOUND")

            try:
                with open(config_path, "rb") as f:
                    config_dict = tomllib.load(f)
            except tomllib.TOMLDecodeError as err:
                # F0-007: Fail closed on malformed TOML
                raise ConfigError("TOML_PARSE_ERROR") from err

        # Also try to load package default if no path specified
        if config_path is None:
            default_path = cls._find_default_config()
            if default_path and default_path.exists():
                try:
                    with open(default_path, "rb") as f:
                        config_dict = tomllib.load(f)
                except tomllib.TOMLDecodeError as err:
                    # F0-007: Fail closed on malformed default config
                    raise ConfigError("DEFAULT_CONFIG_MALFORMED") from err

        # F0-007: Validate config has no unknown sections/keys
        cls._validate_known_keys(config_dict)

        return cls._from_dict(config_dict)

    @classmethod
    def _find_default_config(cls) -> Path | None:
        """Find the default configuration file."""
        # Try relative to package
        package_dir = Path(__file__).parent.parent.parent
        config_path = package_dir / "configs" / "default.toml"
        if config_path.exists():
            return config_path

        # F0-007: Do NOT use CWD config to avoid implicit trust
        return None

    @classmethod
    def _validate_known_keys(cls, config_dict: dict[str, Any]) -> None:
        """
        Validate all keys are known.

        F0-007: Reject unknown sections and keys.

        Raises:
            ConfigError: If unknown section or key found.
        """
        for section in config_dict:
            if section not in _KNOWN_SECTIONS:
                # F0-005: Do not echo the unknown section name
                raise ConfigError("UNKNOWN_SECTION")

            if isinstance(config_dict[section], dict):
                known_keys = _KNOWN_KEYS.get(section, frozenset())
                for key in config_dict[section]:
                    if key not in known_keys:
                        # F0-005: Do not echo the unknown key name
                        raise ConfigError("UNKNOWN_KEY")

    @classmethod
    def _from_dict(cls, config_dict: dict[str, Any]) -> Config:
        """
        Create configuration from dictionary.

        F0-007: Validates and fails closed on invalid values.
        Uses the same validation as __post_init__.
        """
        general = config_dict.get("general", {})
        runtime = config_dict.get("runtime", {})
        policy = config_dict.get("policy", {})
        privacy = config_dict.get("privacy", {})
        audit = config_dict.get("audit", {})
        model = config_dict.get("model", {})
        tools = config_dict.get("tools", {})

        # Validate mode (F0 must be mock)
        mode = general.get("mode", "mock")
        if mode != "mock":
            raise ConfigError("INVALID_MODE")

        # Validate policy - deny_by_default must be True
        deny_by_default = policy.get("deny_by_default", True)
        if not deny_by_default:
            raise ConfigError("DENY_BY_DEFAULT_REQUIRED")

        # Validate audit - log_payloads must be False
        log_payloads = audit.get("log_payloads", False)
        if log_payloads:
            raise ConfigError("LOG_PAYLOADS_FORBIDDEN")

        # F0-007: Validate privacy mode (only "mock" supported)
        privacy_mode = privacy.get("mode", "mock")
        if privacy_mode != "mock":
            raise ConfigError("INVALID_PRIVACY_MODE")

        # F0-007: Validate default_classification
        default_classification = privacy.get("default_classification", "INTERNAL")
        if default_classification not in _VALID_CLASSIFICATIONS:
            raise ConfigError("INVALID_CLASSIFICATION")

        # F0-007: Validate runtime limits with strict type and range checks
        max_steps = runtime.get("max_steps", 10)
        timeout_seconds = runtime.get("timeout_seconds", 30.0)

        if not isinstance(max_steps, int) or max_steps < 1 or max_steps > 10000:
            raise ConfigError("INVALID_MAX_STEPS")
        if not isinstance(timeout_seconds, (int, float)):
            raise ConfigError("INVALID_TIMEOUT")
        if not math.isfinite(timeout_seconds) or timeout_seconds < 1.0 or timeout_seconds > 86400:
            raise ConfigError("INVALID_TIMEOUT")

        # F0-007: Validate audit max_events
        max_events = audit.get("max_events", 1000)
        if not isinstance(max_events, int) or max_events < 1 or max_events > 100000:
            raise ConfigError("INVALID_MAX_EVENTS")

        # Validate log_level
        log_level = general.get("log_level", "INFO")
        valid_log_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if log_level not in valid_log_levels:
            raise ConfigError("INVALID_LOG_LEVEL")

        # F0-007: Validate model mode
        model_mode = model.get("mode", "mock")
        if model_mode != "mock":
            raise ConfigError("INVALID_MODEL_MODE")

        # F0-007: Validate tools mode
        tools_mode = tools.get("mode", "mock")
        if tools_mode != "mock":
            raise ConfigError("INVALID_TOOLS_MODE")

        # F0-007: Create config using normal constructor which runs __post_init__
        # This ensures one authoritative validation path
        return cls(
            mode=mode,
            log_level=log_level,
            runtime=RuntimeConfig(
                max_steps=max_steps,
                timeout_seconds=float(timeout_seconds),
                cancellation_enabled=runtime.get("cancellation_enabled", True),
            ),
            policy=PolicyConfig(
                version=policy.get("version", "F0-2024-001"),
                deny_by_default=True,  # Always true
            ),
            privacy=PrivacyConfig(
                mode=privacy_mode,
                default_classification=default_classification,
            ),
            audit=AuditConfig(
                mode=audit.get("mode", "memory"),
                log_payloads=False,  # Always false
                max_events=max_events,
            ),
            model=ModelConfig(
                mode=model_mode,
                default_alias=model.get("default_alias", "mock"),
            ),
            tools=ToolsConfig(
                mode=tools_mode,
            ),
        )

    def validate(self) -> list[str]:
        """
        Validate configuration.

        F0-007: Returns all validation errors.

        Returns:
            List of validation error codes (empty if valid).
        """
        errors: list[str] = []

        # Check mode
        if self.mode != "mock":
            errors.append("INVALID_MODE")

        # Check deny_by_default
        if not self.policy.deny_by_default:
            errors.append("DENY_BY_DEFAULT_REQUIRED")

        # Check log_payloads
        if self.audit.log_payloads:
            errors.append("LOG_PAYLOADS_FORBIDDEN")

        # F0-007: Check privacy mode
        if self.privacy.mode != "mock":
            errors.append("INVALID_PRIVACY_MODE")

        # F0-007: Check classification
        if self.privacy.default_classification not in _VALID_CLASSIFICATIONS:
            errors.append("INVALID_CLASSIFICATION")

        # F0-007: Check runtime limits with finite check
        if not isinstance(self.runtime.max_steps, int) or self.runtime.max_steps < 1:
            errors.append("INVALID_MAX_STEPS")
        if (
            not isinstance(self.runtime.timeout_seconds, (int, float))
            or not math.isfinite(self.runtime.timeout_seconds)
            or self.runtime.timeout_seconds < 1.0
        ):
            errors.append("INVALID_TIMEOUT")

        # F0-007: Check model mode
        if self.model.mode != "mock":
            errors.append("INVALID_MODEL_MODE")

        # F0-007: Check tools mode
        if self.tools.mode != "mock":
            errors.append("INVALID_TOOLS_MODE")

        return errors
