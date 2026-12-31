"""Static gateway profiles. The operator never supplies arbitrary URLs or models."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class Mode(StrEnum):
    MOCK = "mock"
    PERSONAL = "personal"
    ENTERPRISE = "enterprise"


@dataclass(frozen=True, slots=True)
class Profile:
    mode: Mode
    alias: str
    endpoint: str
    provider: str
    upstream_model: str
    destination: str
    credential_ref: str
    tls: bool
    privacy: str
    classification: str
    enabled: bool = False
    max_requests: int = 0
    max_output: int = 0
    timeout: int = 0


MOCK: Final = Profile(
    Mode.MOCK,
    "mock",
    "",
    "builtin",
    "mock",
    "in-process",
    "",
    False,
    "closed-vocabulary",
    "PUBLIC",
    True,
)
PERSONAL: Final = Profile(
    Mode.PERSONAL,
    "personal-review-openai",
    "http://127.0.0.1:4000",
    "OpenAI",
    "gpt-4o-mini-2024-07-18",
    "api.openai.com",
    "session-client",
    True,
    "sandiraksa-original",
    "PUBLIC",
    True,
    105,
    512,
    25,
)
CLAUDE: Final = Profile(
    Mode.PERSONAL,
    "personal-review-claude",
    "http://127.0.0.1:4000",
    "Anthropic",
    "claude-haiku-4-5-20251001",
    "api.anthropic.com",
    "session-client",
    True,
    "sandiraksa-original",
    "PUBLIC",
)
ENTERPRISE: Final = Profile(
    Mode.ENTERPRISE,
    "enterprise-review",
    "",
    "enterprise",
    "",
    "unconfigured",
    "unprovisioned",
    True,
    "unapproved",
    "PUBLIC",
)


def authorize(profile):
    if profile is not PERSONAL:
        raise ValueError("GATEWAY_DISABLED")
    return profile
