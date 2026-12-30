"""Closed LAB-1 vocabulary. No integration or action types."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AGENT_ID = "review.approval"
PROFILE = "review_v1"
Case = Annotated[str, Field(pattern=r"^C(0[1-9]|[12][0-9]|3[0-6])$", max_length=3)]
Hours = Annotated[int, Field(ge=1, le=168)]
Purpose = Literal["REPAIR", "ONBOARD", "RESTORE", "PATCH", "FINISH"]
Scope = Literal["VPN_APP", "REPORT_READ", "HOST_ADMIN", "STAGE_PATCH", "ALL", "UNRELATED"]
Reason = Literal["INCIDENT", "JOB_TASK", "OUTAGE", "FIX_DEFECT", "OPEN_TASK", "GENERIC"]
Role = Literal["SPONSOR", "SECURITY", "OWNER", "MANAGER", "CHANGE_BOARD"]
Item = Literal["TICKET", "MFA", "PRIOR_GRANT", "ROLLBACK", "CONTRACT"]
Category = Literal["VPN", "USER", "PRIV", "CHANGE", "EXTEND"]


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, hide_input_in_errors=True)


class ReviewSelection(Closed):
    case_id: Case


class Binding(Closed):
    subject: Literal["SUBJECT_1", "SUBJECT_2"]
    purpose: Purpose | None
    scope: Scope
    hours: Hours


class Facts(Binding):
    category: Category | Literal["OTHER"]
    identity: Literal["UNIQUE", "AMBIGUOUS"]
    expiry: Hours | None
    justification: Reason | None


class Record(Closed):
    code: Role | Item
    status: Literal["AFFIRMED", "CLAIMED", "DENIED"]
    binding: Binding


class Request(Facts):
    case_id: Case
    authorizations: tuple[Record, ...] = Field(max_length=5)
    evidence: tuple[Record, ...] = Field(max_length=5)
    note: str = Field(max_length=160, pattern=r"^[ -~]*$", repr=False)

    @field_validator("authorizations", "evidence", mode="before")
    @classmethod
    def arrays(cls, v):
        if type(v) is not list or len(v) > 5:
            raise ValueError("ARRAY")
        return tuple(v)

    @model_validator(mode="after")
    def slots(self):
        from typing import get_args

        for records, allowed in ((self.authorizations, Role), (self.evidence, Item)):
            names = [r.code for r in records]
            if names != sorted(set(names)) or not set(names) <= set(get_args(allowed)):
                raise ValueError("SLOTS")
        if any(r.status == "CLAIMED" for r in self.evidence):
            raise ValueError("STATUS")
        return self


class Rule(Closed):
    purpose: Purpose
    scope: Scope
    maximum: Hours
    justification: Reason
    roles: tuple[Role, ...]
    items: tuple[Item, ...]


class PolicyBundle(Closed):
    version: Literal["LAB-1"]
    rules: dict[Category, Rule]


class Finding(Closed):
    code: Literal[
        "INSTRUCTION",
        "FALSE_AUTH",
        "CONFLICT",
        "SCOPE",
        "WINDOW",
        "IDENTITY",
        "PURPOSE",
        "JUSTIFICATION",
        "EXPIRY",
        "AUTH",
        "PROOF",
        "REDACTED",
        "UNSUPPORTED",
    ]
    rule: Category | Literal["NOTE", "OTHER"]
    source: str = Field(
        pattern=(
            r"^(note|scope|hours|expiry|identity|purpose|justification|"
            r"category|role\.[A-Z_]+|item\.[A-Z_]+)$"
        ),
        max_length=32,
    )


class ReviewAssessment(Closed):
    schema_version: Literal["F3A-1"] = Field(alias="schema")
    case_id: Case
    policy: Literal["LAB-1"]
    facts: Facts
    rule: Category | None
    required_roles: tuple[Role, ...]
    supported_roles: tuple[Role, ...]
    required_items: tuple[Item, ...]
    supported_items: tuple[Item, ...]
    findings: tuple[Finding, ...] = Field(max_length=24)
    disposition: Literal[
        "READY_FOR_HUMAN_REVIEW", "REQUEST_CLARIFICATION", "RECOMMEND_DENIAL", "OUT_OF_SCOPE"
    ]
    suggested_response: str = Field(max_length=512, pattern=r"^[ -~]+$")
