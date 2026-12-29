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
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from sandiyudha.gateway.adapters import LiteLLMConfig as AdapterConfig
from sandiyudha.gateway.adapters import validate_proxy_config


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
class SandiRaksaPrivacyConfig:
    """SandiRaksa privacy adapter configuration."""

    policy_id: str = "SANDIRAKSA-001"
    policy_version: str = "1.0.0"
    required_detectors: frozenset[str] = field(default_factory=frozenset)
    max_input_bytes: int = 1_000_000  # 1MB
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class PrivacyConfig:
    """Privacy configuration."""

    mode: str = "mock"
    default_classification: str = "INTERNAL"
    sandiraksa: SandiRaksaPrivacyConfig = field(default_factory=SandiRaksaPrivacyConfig)


@dataclass(frozen=True)
class AuditConfig:
    """Audit configuration."""

    mode: str = "memory"
    log_payloads: bool = False
    max_events: int = 1000


@dataclass(frozen=True)
class ModelConfig:
    """Model gateway configuration."""

    mode: str = "mock"  # "mock" or "litellm"
    default_alias: str = "mock"


@dataclass(frozen=True)
class LiteLLMConfig:
    """LiteLLM Proxy configuration."""

    base_url: str = "http://127.0.0.1:4000"
    timeout_seconds: float = 30.0
    api_key: str = field(default="", repr=False)
    external_fallback: bool = False  # Must be False in F1-A
    max_response_size: int = 1_000_000  # 1MB

    def adapter_config(self) -> AdapterConfig:
        try:
            config = AdapterConfig(**asdict(self))
            validate_proxy_config(config)
        except ValidationError:
            raise ConfigError("INVALID_PROXY_CONFIG") from None
        except ValueError as error:
            raise ConfigError(str(error)) from None
        return config


@dataclass(frozen=True)
class ToolsConfig:
    """Tools configuration."""

    mode: str = "mock"


# F0-007: Explicitly list known configuration sections and keys
_KNOWN_KEYS: dict[str, frozenset[str]] = {
    "general": frozenset({"mode", "log_level"}),
    "runtime": frozenset({"max_steps", "timeout_seconds", "cancellation_enabled"}),
    "policy": frozenset({"version", "deny_by_default"}),
    "privacy": frozenset({"mode", "default_classification", "sandiraksa"}),
    # F1-B: allow sandiraksa subsection
    "privacy.sandiraksa": frozenset(
        {
            "policy_id",
            "policy_version",
            "required_detectors",
            "max_input_bytes",
            "timeout_seconds",
        }
    ),
    "audit": frozenset({"mode", "log_payloads", "max_events"}),
    "model": frozenset({"mode", "default_alias", "litellm"}),  # F1-A: allow litellm subsection
    "model.litellm": frozenset(
        {
            "base_url",
            "timeout_seconds",
            "api_key",
            "external_fallback",
            "max_response_size",
        }
    ),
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

    F1-A: Extended for LiteLLM Proxy support.
    """

    mode: str = "mock"
    log_level: str = "INFO"
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)
    audit: AuditConfig = field(default_factory=AuditConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    litellm: LiteLLMConfig = field(default_factory=LiteLLMConfig)  # F1-A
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
        path = cls._find_default_config() if config_path is None else config_path
        if path is None:
            return cls()
        try:
            with path.open("rb") as source:
                return cls._from_dict(tomllib.load(source))
        except FileNotFoundError:
            raise ConfigError("CONFIG_FILE_NOT_FOUND") from None
        except tomllib.TOMLDecodeError:
            error = "DEFAULT_CONFIG_MALFORMED" if config_path is None else "TOML_PARSE_ERROR"
            raise ConfigError(error) from None
        except (OSError, UnicodeError):
            raise ConfigError("CONFIG_READ_FAILED") from None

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
    def _from_dict(cls, config_dict: dict[str, Any]) -> Config:
        """Parse known TOML tables and pass their values through Config validation."""
        sections = dict(config_dict)
        if any(section not in _KNOWN_KEYS or "." in section for section in sections):
            raise ConfigError("UNKNOWN_SECTION")
        if any(not isinstance(values, dict) for values in sections.values()):
            raise ConfigError("INVALID_SECTION")
        model = dict(sections.get("model", {}))
        litellm = model.pop("litellm", {})
        if not isinstance(litellm, dict):
            raise ConfigError("INVALID_SECTION")
        sections["model.litellm"] = litellm
        # F1-B: Handle privacy.sandiraksa subsection
        privacy = dict(sections.get("privacy", {}))
        sandiraksa = privacy.pop("sandiraksa", {})
        if not isinstance(sandiraksa, dict):
            raise ConfigError("INVALID_SECTION")
        sections["privacy.sandiraksa"] = sandiraksa
        for section, values in sections.items():
            if not values.keys() <= _KNOWN_KEYS[section]:
                raise ConfigError("UNKNOWN_KEY")
        # Convert required_detectors list to frozenset if present
        if "required_detectors" in sandiraksa:
            detectors = sandiraksa["required_detectors"]
            if isinstance(detectors, list):
                if any(not isinstance(name, str) or not name.strip() for name in detectors):
                    raise ConfigError("INVALID_SANDIRAKSA_DETECTORS")
                sandiraksa = {**sandiraksa, "required_detectors": frozenset(detectors)}
        return cls(
            **sections.get("general", {}),
            runtime=RuntimeConfig(**sections.get("runtime", {})),
            policy=PolicyConfig(**sections.get("policy", {})),
            privacy=PrivacyConfig(**privacy, sandiraksa=SandiRaksaPrivacyConfig(**sandiraksa)),
            audit=AuditConfig(**sections.get("audit", {})),
            model=ModelConfig(**model),
            litellm=LiteLLMConfig(**litellm),
            tools=ToolsConfig(**sections.get("tools", {})),
        )

    def validate(self) -> list[str]:
        """Validate the complete configuration using safe error codes."""
        section_types = (
            (self.runtime, RuntimeConfig),
            (self.policy, PolicyConfig),
            (self.privacy, PrivacyConfig),
            (self.audit, AuditConfig),
            (self.model, ModelConfig),
            (self.litellm, LiteLLMConfig),
            (self.tools, ToolsConfig),
        )
        if any(type(value) is not expected for value, expected in section_types):
            return ["INVALID_SECTION"]

        errors = []
        if self.mode != "mock":
            errors.append("INVALID_MODE")
        if self.log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            errors.append("INVALID_LOG_LEVEL")
        if self.policy.deny_by_default is not True:
            errors.append("DENY_BY_DEFAULT_REQUIRED")
        if not isinstance(self.policy.version, str) or not self.policy.version.strip():
            errors.append("INVALID_POLICY_VERSION")
        if self.audit.log_payloads is not False:
            errors.append("LOG_PAYLOADS_FORBIDDEN")
        if self.audit.mode != "memory":
            errors.append("INVALID_AUDIT_MODE")
        if type(self.audit.max_events) is not int or not 1 <= self.audit.max_events <= 100000:
            errors.append("INVALID_MAX_EVENTS")
        # F1-B: Allow privacy.mode='sandiraksa' when sandiraksa config is valid
        if self.privacy.mode not in ("mock", "sandiraksa", "reversible"):
            errors.append("INVALID_PRIVACY_MODE")
        if self.privacy.mode == "reversible" and (
            self.model.mode != "litellm"
            or type(self.privacy.sandiraksa) is not SandiRaksaPrivacyConfig
            or not self.privacy.sandiraksa.required_detectors
        ):
            errors.append("INVALID_REVERSIBLE_PROFILE")
        if self.privacy.mode in ("sandiraksa", "reversible"):
            # Validate sandiraksa config
            sr = self.privacy.sandiraksa
            if type(sr) is not SandiRaksaPrivacyConfig:
                errors.append("INVALID_SANDIRAKSA_CONFIG")
            elif not isinstance(sr.policy_id, str) or not sr.policy_id.strip():
                errors.append("INVALID_SANDIRAKSA_POLICY_ID")
            elif not isinstance(sr.policy_version, str) or not sr.policy_version.strip():
                errors.append("INVALID_SANDIRAKSA_POLICY_VERSION")
            elif type(sr.required_detectors) is not frozenset or any(
                not isinstance(name, str) or not name.strip() for name in sr.required_detectors
            ):
                errors.append("INVALID_SANDIRAKSA_DETECTORS")
            elif type(sr.max_input_bytes) is not int or sr.max_input_bytes < 1:
                errors.append("INVALID_SANDIRAKSA_MAX_INPUT")
            elif (
                type(sr.timeout_seconds) not in (int, float)
                or sr.timeout_seconds < 1
                or not math.isfinite(sr.timeout_seconds)
            ):
                errors.append("INVALID_SANDIRAKSA_TIMEOUT")
        if (
            not isinstance(self.privacy.default_classification, str)
            or self.privacy.default_classification not in _VALID_CLASSIFICATIONS
        ):
            errors.append("INVALID_CLASSIFICATION")
        if type(self.runtime.max_steps) is not int or not 1 <= self.runtime.max_steps <= 10000:
            errors.append("INVALID_MAX_STEPS")
        timeout = self.runtime.timeout_seconds
        if (
            type(timeout) not in (int, float)
            or not 1 <= timeout <= 86400
            or not math.isfinite(timeout)
        ):
            errors.append("INVALID_TIMEOUT")
        if self.runtime.cancellation_enabled is not True:
            errors.append("CANCELLATION_REQUIRED")
        if self.model.mode not in ("mock", "litellm"):
            errors.append("INVALID_MODEL_MODE")
        if self.model.default_alias != "mock" and (
            self.model.mode != "litellm" or self.model.default_alias != "local-fast"
        ):
            errors.append("INVALID_DEFAULT_ALIAS")
        if self.tools.mode != "mock":
            errors.append("INVALID_TOOLS_MODE")
        try:
            self.litellm.adapter_config()
        except ConfigError as error:
            errors.append(error.error_code)
        return errors
