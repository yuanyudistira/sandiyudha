"""Only this closed synthetic contract may cross the approval boundary."""

import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from hashlib import sha256

AGENT = "demo.access"
CAP = "tool:synthetic_access_grant"
ACTOR = "local_cli_user"
VERSION = "F0-2024-001"


class Decision(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


@dataclass(frozen=True, slots=True)
class Grant:
    target: str = "lab-resource-01"
    recipient: str = "lab-user-01"
    minutes: int = 15

    def __post_init__(self):
        if (
            type(self.target) is not str
            or self.target != "lab-resource-01"
            or type(self.recipient) is not str
            or self.recipient != "lab-user-01"
            or type(self.minutes) is not int
            or self.minutes not in (15, 30)
        ):
            raise ValueError("INVALID_ACTION")

    @classmethod
    def parse(cls, data):
        if (
            type(data) is not dict
            or len(data) != 3
            or data.keys() != {"target", "recipient", "minutes"}
        ):
            raise ValueError("INVALID_ACTION")
        return cls(**data)


@dataclass(frozen=True, slots=True)
class Proposal:
    id: str
    parent: str
    origin: str
    occurrence: str | None
    action: Grant
    created: str
    expires: str
    principal: str = ACTOR
    agent: str = AGENT
    capability: str = CAP
    template: str = "lab.grant"
    implementation: str = "1"
    policy: str = "local.synthetic"
    version: str = VERSION
    risk: str = "HIGH"
    profile: str = "mock"
    schema: int = 1

    def canonical(self):
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), ensure_ascii=True)

    @property
    def digest(self):
        return sha256(self.canonical().encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Review:
    proposal: Proposal
    state: str = "PENDING"
    outcome: str = "NOT_ATTEMPTED"
    run: str | None = None

    @property
    def workflow(self):
        return "WAITING_FOR_APPROVAL" if self.state == "PENDING" else self.state
