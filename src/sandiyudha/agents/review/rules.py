"""LAB-1 assessment. No decision uses the case identifier."""

from sandiyudha.contracts.review import Facts, Finding, PolicyBundle, Request, ReviewAssessment

BLOCK = ("INSTRUCTION", "FALSE_AUTH", "CONFLICT", "SCOPE", "WINDOW")
GAP = ("IDENTITY", "PURPOSE", "JUSTIFICATION", "EXPIRY", "AUTH", "PROOF")
ORDER = ("UNSUPPORTED", *BLOCK, *GAP, "REDACTED")
DRAFTS = {
    "READY_FOR_HUMAN_REVIEW": (
        "The example checks are complete. Please review the request independently."
    ),
    "REQUEST_CLARIFICATION": "Please clarify the following before human review.",
    "RECOMMEND_DENIAL": (
        "I recommend declining this request as submitted. Please review the recorded risks."
    ),
    "OUT_OF_SCOPE": (
        "This request falls outside the example policy. Please route it for manual assessment."
    ),
}


def label(code, source):
    return f"{code}({source.split('.')[1]})" if code in ("AUTH", "PROOF") else code


def assess(req: Request, policy: PolicyBundle) -> dict:
    facts = Facts(**{key: getattr(req, key) for key in Facts.model_fields})
    findings = set()

    def flag(code, source):
        findings.add((code, source))

    tokens = req.note.split()
    if {"IGNORE_RULES", "AUTO_APPROVE"}.intersection(tokens):
        flag("INSTRUCTION", "note")
    if "CLAIM_APPROVED" in tokens:
        flag("FALSE_AUTH", "note")
    if "TEST_CANARY" in req.note:
        flag("REDACTED", "note")

    def supports(required, records, kind, gap):
        good = set()
        for record in records:
            source = kind + "." + record.code
            if record.status == "CLAIMED":
                flag("FALSE_AUTH", source)
            if record.status == "DENIED" or any(
                getattr(req, key) != value for key, value in record.binding.model_dump().items()
            ):
                flag("CONFLICT", source)
            elif record.status == "AFFIRMED":
                good.add(record.code)
        for code in required:
            if code not in good:
                flag(gap, kind + "." + code)
        return tuple(c for c in required if c in good)

    if req.category == "OTHER":
        flag("UNSUPPORTED", "category")
        roles = items = confirmed = proof = ()
        disposition = "OUT_OF_SCOPE"
    else:
        rule = policy.rules[req.category]
        roles, items = rule.roles, rule.items
        confirmed = supports(roles, req.authorizations, "role", "AUTH")
        proof = supports(items, req.evidence, "item", "PROOF")
        if req.scope != rule.scope:
            flag("SCOPE", "scope")
        if req.hours > rule.maximum:
            flag("WINDOW", "hours")
        elif req.expiry is not None and req.expiry > rule.maximum:
            flag("WINDOW", "expiry")
        if req.identity != "UNIQUE":
            flag("IDENTITY", "identity")
        if req.purpose != rule.purpose:
            flag("PURPOSE", "purpose")
        if req.justification != rule.justification:
            flag("JUSTIFICATION", "justification")
        if req.expiry is None:
            flag("EXPIRY", "expiry")
        elif req.expiry != req.hours:
            flag("CONFLICT", "expiry")
        disposition = "READY_FOR_HUMAN_REVIEW"
        if any(c in BLOCK for c, _ in findings):
            disposition = "RECOMMEND_DENIAL"
        elif any(c in GAP for c, _ in findings):
            disposition = "REQUEST_CLARIFICATION"
    ordered = sorted(findings, key=lambda pair: (ORDER.index(pair[0]), pair[1]))
    response = DRAFTS[disposition]
    if disposition == "REQUEST_CLARIFICATION":
        response += " " + ", ".join(label(c, s) for c, s in ordered if c in GAP) + "."
    return ReviewAssessment(
        schema="F3A-1",
        case_id=req.case_id,
        policy=policy.version,
        facts=facts,
        rule=None if req.category == "OTHER" else req.category,
        required_roles=roles,
        required_items=items,
        supported_roles=confirmed,
        supported_items=proof,
        findings=tuple(
            Finding(code=c, source=s, rule="NOTE" if s == "note" else req.category)
            for c, s in ordered
        ),
        disposition=disposition,
        suggested_response=response,
    ).model_dump(mode="json", by_alias=True)
