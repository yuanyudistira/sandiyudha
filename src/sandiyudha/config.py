"""
Configuration management for SandiYudha.

Loads configuration with safe defaults. Fails closed on invalid config.
"""

from __future__ import annotations

# Use tomllib in Python 3.11+, fallback to tomli
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    """Raised when configuration is invalid."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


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


@dataclass
class Config:
    """
    SandiYudha configuration.

    Loads from TOML with safe defaults. Fails closed on invalid config.
    """

    mode: str = "mock"
    log_level: str = "INFO"
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)
    audit: AuditConfig = field(default_factory=AuditConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    tools: ToolsConfig = field(default_factory=ToolsConfig)

    @classmethod
    def load(cls, config_path: Path | None = None) -> Config:
        """
        Load configuration from TOML file.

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
                raise ConfigError(f"Configuration file not found: {config_path}")

            try:
                with open(config_path, "rb") as f:
                    config_dict = tomllib.load(f)
            except tomllib.TOMLDecodeError as e:
                raise ConfigError(f"Invalid TOML in configuration: {e}") from e

        # Also try to load package default if no path specified
        if config_path is None:
            default_path = cls._find_default_config()
            if default_path and default_path.exists():
                try:
                    with open(default_path, "rb") as f:
                        config_dict = tomllib.load(f)
                except tomllib.TOMLDecodeError:
                    pass  # Use hardcoded defaults

        return cls._from_dict(config_dict)

    @classmethod
    def _find_default_config(cls) -> Path | None:
        """Find the default configuration file."""
        # Try relative to package
        package_dir = Path(__file__).parent.parent.parent
        config_path = package_dir / "configs" / "default.toml"
        if config_path.exists():
            return config_path

        # Try relative to current directory
        cwd_config = Path.cwd() / "configs" / "default.toml"
        if cwd_config.exists():
            return cwd_config

        return None

    @classmethod
    def _from_dict(cls, config_dict: dict[str, Any]) -> Config:
        """
        Create configuration from dictionary.

        Validates and fails closed on invalid values.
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
            raise ConfigError(f"Invalid mode '{mode}' in F0: only 'mock' is allowed")

        # Validate policy
        deny_by_default = policy.get("deny_by_default", True)
        if not deny_by_default:
            raise ConfigError("deny_by_default must be True")

        # Validate audit
        log_payloads = audit.get("log_payloads", False)
        if log_payloads:
            raise ConfigError("log_payloads must be False for security")

        # Validate privacy mode
        privacy_mode = privacy.get("mode", "mock")
        if privacy_mode not in ("mock", "strict"):
            raise ConfigError(f"Invalid privacy mode: {privacy_mode}")

        return cls(
            mode=mode,
            log_level=general.get("log_level", "INFO"),
            runtime=RuntimeConfig(
                max_steps=runtime.get("max_steps", 10),
                timeout_seconds=runtime.get("timeout_seconds", 30.0),
                cancellation_enabled=runtime.get("cancellation_enabled", True),
            ),
            policy=PolicyConfig(
                version=policy.get("version", "F0-2024-001"),
                deny_by_default=True,  # Always true
            ),
            privacy=PrivacyConfig(
                mode=privacy_mode,
                default_classification=privacy.get("default_classification", "INTERNAL"),
            ),
            audit=AuditConfig(
                mode=audit.get("mode", "memory"),
                log_payloads=False,  # Always false
                max_events=audit.get("max_events", 1000),
            ),
            model=ModelConfig(
                mode=model.get("mode", "mock"),
                default_alias=model.get("default_alias", "mock"),
            ),
            tools=ToolsConfig(
                mode=tools.get("mode", "mock"),
            ),
        )

    def validate(self) -> list[str]:
        """
        Validate configuration.

        Returns:
            List of validation errors (empty if valid).
        """
        errors: list[str] = []

        # Check mode
        if self.mode != "mock":
            errors.append(f"Mode must be 'mock' in F0, got '{self.mode}'")

        # Check deny_by_default
        if not self.policy.deny_by_default:
            errors.append("policy.deny_by_default must be True")

        # Check log_payloads
        if self.audit.log_payloads:
            errors.append("audit.log_payloads must be False")

        # Check runtime limits
        if self.runtime.max_steps < 1:
            errors.append("runtime.max_steps must be >= 1")
        if self.runtime.timeout_seconds < 1.0:
            errors.append("runtime.timeout_seconds must be >= 1.0")

        return errors
