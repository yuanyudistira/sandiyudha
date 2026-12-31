"""Bilingual, bounded synthetic text. All facts derive from a closed grammar."""

import sys
from dataclasses import dataclass

from sandiyudha.agents.review.rules import DRAFTS
from sandiyudha.personal.extract import CATEGORIES, Facts, Rejected, evaluate, invoke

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
    claimed: bool
    findings: tuple[tuple[str, str], ...]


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


def review(text, *, protected=False, cancel=None):
    from .host import MANUAL, Host

    return Host(cancel, protected=protected).execute(MANUAL, text)


def projection(text):
    category, values, _, _ = parse(text)
    tokens = [category]
    if "hours" in values:
        tokens.append(values["hours"])
        if "expiry" in values:
            tokens.append(values["expiry"])
    return " ".join(tokens)


def assess_text(text, facade, context):
    facts = invoke(projection(text), facade, context)
    return render(text, facts)


def render(text, facts):
    category, values, claimed, offsets = parse(text)
    if facts.category != category:
        raise Rejected()
    if "hours" not in values and "expiry" in values:
        facts = Facts(category, None, int(values["expiry"]), (("category", 0),))
    details = {key: values[key] for key in VALUES if key in values}
    result = evaluate(facts, claimed=claimed, **details)
    missing = result["missing"]
    risks = result["risks"]
    disposition = result["disposition"]
    draft = draft_for(disposition, missing)
    return Advice(
        facts,
        offsets,
        tuple(details.items()),
        missing,
        risks,
        disposition,
        draft,
        claimed,
        tuple((f["code"], f["source"]) for f in result["findings"]),
    )


def verify_advice(text, advice):
    from .extract import admit, ground

    words = admit(projection(text))
    expected = ground(words)
    if type(advice) is not Advice or advice != render(text, expected):
        raise Rejected()


def draft_for(disposition, missing):
    draft = DRAFTS[disposition]
    if disposition == "REQUEST_CLARIFICATION":
        draft += " " + ", ".join(missing) + "."
    return draft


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
            "Mock model. Real inference blocked. Privacy",
            "SandiRaksa on projection" if sys.argv[1:] else "closed vocabulary",
        )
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
