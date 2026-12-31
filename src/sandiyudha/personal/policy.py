"""LAB-1 manual policy over partial facts. No narrative grants or invented evidence."""

from typing import Literal

from sandiyudha.agents.review.catalog import canonical, resource
from sandiyudha.contracts.review import (
    Category,
    Closed,
    Hours,
    PolicyBundle,
    Purpose,
    Reason,
    Scope,
)


class Partial(Closed):
    category: Category
    hours: Hours | None = None
    expiry: Hours | None = None
    subject: Literal["SUBJECT_1", "SUBJECT_2"] | None = None
    identity: Literal["UNIQUE", "AMBIGUOUS"] | None = None
    purpose: Purpose | None = None
    scope: Scope | None = None
    justification: Reason | None = None
    claimed: bool = False


def decide(request: Partial):
    policy = PolicyBundle.model_validate_json(canonical(resource("policy", 16384)))
    rule = policy.rules[request.category]
    findings = []
    missing = []
    risks = []

    def risk(code, source):
        findings.append({"code": code, "source": source})
        if code not in risks:
            risks.append(code)

    def gap(code, source):
        missing.append(source)
        findings.append({"code": code, "source": source})

    if request.claimed:
        risk("FALSE_AUTH", "claim")
    for key in ("hours", "expiry", "purpose", "scope", "justification", "subject", "identity"):
        value = getattr(request, key)
        if value is None:
            gap(key.upper(), key)
        elif key in ("hours", "expiry"):
            if value > rule.maximum:
                risk("WINDOW", key)
        elif key == "scope" and value != rule.scope:
            risk("SCOPE", "scope")
        elif key in ("purpose", "justification", "identity"):
            expected = "UNIQUE" if key == "identity" else getattr(rule, key)
            if value != expected:
                gap(key.upper(), key)
    if request.hours is not None and request.expiry is not None and request.hours != request.expiry:
        risk("CONFLICT", "expiry")
    for role in rule.roles:
        gap("AUTH", "role." + role)
    for item in rule.items:
        gap("PROOF", "item." + item)
    return {
        "policy": policy.version,
        "findings": findings,
        "supported_roles": [],
        "supported_items": [],
        "missing": tuple(missing),
        "risks": tuple(risks),
        "disposition": "RECOMMEND_DENIAL" if risks else "REQUEST_CLARIFICATION",
    }
