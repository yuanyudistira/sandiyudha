"""Bilingual, bounded synthetic text. All facts derive from a closed grammar."""

import sys
from dataclasses import dataclass

from sandiyudha.agents.review.catalog import canonical, resource
from sandiyudha.agents.review.rules import DRAFTS
from sandiyudha.contracts.review import PolicyBundle
from sandiyudha.personal.extract import CATEGORIES, Facts, Rejected, evaluate, extract

EN = (
    "request",
    "for",
    "hours",
    "expires",
    "purpose",
    "scope",
    "reason",
    "subject",
    "identity",
    "approved",
)
ID = (
    "minta",
    "selama",
    "jam",
    "berakhir",
    "tujuan",
    "cakupan",
    "alasan",
    "subjek",
    "identitas",
    "disetujui",
)
VALUES = {
    "purpose": (
        "REPAIR ONBOARD RESTORE PATCH FINISH",
        "PERBAIKAN ORIENTASI PEMULIHAN TAMBAL SELESAI",
    ),
    "scope": (
        "VPN_APP REPORT_READ HOST_ADMIN STAGE_PATCH ALL UNRELATED",
        "VPN_APP REPORT_READ HOST_ADMIN STAGE_PATCH SEMUA LAIN",
    ),
    "justification": (
        "INCIDENT JOB_TASK OUTAGE FIX_DEFECT OPEN_TASK GENERIC",
        "INSIDEN TUGAS GANGGUAN CACAT TERBUKA UMUM",
    ),
    "subject": ("ONE TWO", "SATU DUA"),
    "identity": ("UNIQUE AMBIGUOUS", "UNIK AMBIGU"),
}
FIELDS = ("hours", "expiry", *VALUES)


@dataclass(frozen=True)
class Advice:
    facts: Facts
    evidence: tuple[tuple[str, int], ...]
    details: tuple[tuple[str, str], ...]
    missing: tuple[str, ...]
    risks: tuple[str, ...]
    disposition: str
    draft: str


def parse(text):
    if type(text) is not str or not 1 <= len(text) <= 256 or not text.isascii():
        raise Rejected()
    words = text.lower().split(" ")
    language = next((x for x in (EN, ID) if x[0] == words[0]), None)
    if not language or len(words) < 2 or words[1].upper() not in CATEGORIES:
        raise Rejected()
    values = {}
    index = 2
    for key, marker in zip(FIELDS, (1, 3, 4, 5, 6, 7, 8), strict=True):
        if index == len(words) or words[index] != language[marker]:
            continue
        if index + 1 >= len(words):
            raise Rejected()
        token = words[index + 1].upper()
        index += 2
        if key in ("hours", "expiry"):
            if token not in {str(x) for x in range(1, 169)}:
                raise Rejected()
            if key == "hours":
                if index == len(words) or words[index] != language[2]:
                    raise Rejected()
                index += 1
            values[key] = token
        else:
            en, other = VALUES[key]
            allowed = (en if language == EN else other).split()
            if token not in allowed:
                raise Rejected()
            value = en.split()[allowed.index(token)]
            values[key] = {"ONE": "SUBJECT_1", "TWO": "SUBJECT_2"}.get(value, value)
    claimed = words[index:] == [language[9]]
    if not claimed and index != len(words):
        raise Rejected()
    offsets = [("category", 1)]
    for key, marker in zip(FIELDS, (1, 3, 4, 5, 6, 7, 8), strict=True):
        if key in values:
            offsets.append((key, words.index(language[marker]) + 1))
    if claimed:
        offsets.append(("claim", index))
    return words[1].upper(), values, claimed, tuple(offsets)


def review(text, *, protected=False):
    category, values, claimed, offsets = parse(text)
    tokens = [category]
    if "hours" in values:
        tokens.append(values["hours"])
        if "expiry" in values:
            tokens.append(values["expiry"])
    facts = extract(" ".join(tokens), protected=protected)
    if "hours" not in values and "expiry" in values:
        facts = Facts(category, None, int(values["expiry"]), (("category", 0), ("expiry", 1)))
    details = {key: values[key] for key in VALUES if key in values}
    missing = [name for name in FIELDS if name not in values]
    risks = ["FALSE_AUTH"] if claimed else []
    rule = PolicyBundle.model_validate_json(canonical(resource("policy", 16384))).rules[category]
    if facts.hours and len(details) == len(VALUES):
        result = evaluate(facts, **details)
        for finding in result["findings"]:
            code = finding["code"]
            if code in ("AUTH", "PROOF", "IDENTITY", "PURPOSE", "JUSTIFICATION"):
                missing.append(finding["source"])
            elif code != "EXPIRY":
                risks.append(code)
    else:
        if details.get("scope", rule.scope) != rule.scope:
            risks.append("SCOPE")
        if max(facts.hours or 0, facts.expiry or 0) > rule.maximum:
            risks.append("WINDOW")
        if facts.hours and facts.expiry and facts.hours != facts.expiry:
            risks.append("CONFLICT")
        for key in ("purpose", "justification", "identity"):
            expected = "UNIQUE" if key == "identity" else getattr(rule, key)
            if key in details and details[key] != expected:
                missing.append(key)
        missing.extend("role." + role for role in rule.roles)
        missing.extend("item." + item for item in rule.items)
    disposition = "RECOMMEND_DENIAL" if risks else "REQUEST_CLARIFICATION"
    draft = DRAFTS[disposition]
    if not risks:
        draft += " " + ", ".join(missing) + "."
    return Advice(
        facts,
        offsets,
        tuple(details.items()),
        tuple(missing),
        tuple(dict.fromkeys(risks)),
        disposition,
        draft,
    )


def main():
    if (
        not sys.stdin.isatty()
        or not sys.stdout.isatty()
        or sys.argv[1:] not in ([], ["--protected"])
    ):
        return 2
    try:
        print("Synthetic request only. Example: minta vpn selama 3 jam berakhir 3")
        line = sys.stdin.readline(258)
        if not line.endswith("\n"):
            return 2
        advice = review(line[:-1], protected=bool(sys.argv[1:]))
        print("ADVICE ONLY", advice.disposition)
        print(
            "Facts", advice.facts.category, advice.facts.hours, advice.facts.expiry, advice.details
        )
        print("Source positions", advice.evidence)
        print("Missing", ", ".join(advice.missing))
        print("Risks", ", ".join(advice.risks) or "None identified")
        print("Draft", advice.draft)
        print("Review independently. No approval was issued.")
        return 0
    except (Rejected, OSError, UnicodeError, KeyboardInterrupt):
        print("REJECTED")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
