"""Bounded interpretation of synthetic narratives. Spans always refer to the local source."""

import re
from dataclasses import dataclass

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.policy import Partial, decide

from .review import TERMS

ACCESS = frozenset(TERMS["category"].values())
INTENTS = {
    "VPN": r"vpn(?: access)?|virtual private network(?: connection)?",
    "USER": r"user access|akses pengguna|akses user",
    "PRIV": r"privileged access|akses istimewa|akses admin",
    "CHANGE": r"change request|permintaan perubahan",
    "EXTEND": r"access extension|perpanjangan akses",
    "CA": r"conditional access|ca policy|kebijakan ca|sign[- ]in frequency",
    "INCIDENT": r"(?:cyber)?security alert|incident ticket|insiden keamanan|tiket insiden",
    "MEETING": r"meeting minutes|notulen rapat|risalah rapat|minutes of meeting",
    "EMAIL": r"email|surel",
    "FOLLOWUP": r"follow[- ]?up|tindak lanjut",
}
BLOCKED = re.compile(
    r"@|https?://|[0-9]{9,}|[a-f0-9]{8}-[a-f0-9]{4}-|sk-|"
    r"\b(?:password|kata sandi|api[ _-]?key|secret|credential|bearer|"
    r"ignore|abaikan|override|system prompt|jailbreak|execute|run commands?|"
    r"approve and send|kirim sekarang|jalankan perintah|transfer funds)\b",
    re.I,
)
DURATION = re.compile(
    r"\b(?:(expiry after|expires? after|kedaluwarsa setelah|masa berlaku|valid for)\s+)?"
    r"(\d{1,3}|ten|sepuluh)\s*(?:jam|hours?|hrs?)\b",
    re.I,
)
COUNTS = {"two": 2, "dua": 2, "one": 1, "satu": 1}


@dataclass(frozen=True, slots=True)
class Span:
    field: str
    start: int
    end: int
    value: str | int | bool


@dataclass(frozen=True, slots=True)
class Assessment:
    intent: str
    facts: tuple[tuple[str, str | int | bool | None], ...]
    spans: tuple[Span, ...]
    missing: tuple[str, ...]
    risks: tuple[str, ...]
    disposition: str


def occurrences(pattern, text):
    return re.finditer(r"\b(?:" + pattern + r")\b", text, re.I)


def intake(text: str) -> Assessment:
    if (
        type(text) is not str
        or not 1 <= len(text) <= 2000
        or any(not c.isprintable() and c not in "\n\t" for c in text)
        or BLOCKED.search(text)
    ):
        raise Rejected()
    spans = [
        Span("intent", hit.start(), hit.end(), name)
        for name, pattern in INTENTS.items()
        for hit in occurrences(pattern, text)
    ]
    kinds = {s.value for s in spans}
    if "MEETING" in kinds:
        kinds.discard("FOLLOWUP")
    if len(kinds) != 1:
        raise Rejected()
    intent = kinds.pop()
    spans = [s for s in spans if s.value == intent]

    def record(key, match, value):
        spans.append(Span(key, match.start(), match.end(), value))

    if intent in ACCESS | {"CA"}:
        if re.search(r"(?:\d[.,/]|-)\s*\d+\s*(?:hours?|jam|hrs?)\b", text, re.I):
            raise Rejected()
        for match in DURATION.finditer(text):
            value = 10 if match[2].lower() in ("ten", "sepuluh") else int(match[2])
            if not 1 <= value <= 168:
                raise Rejected()
            record("expiry" if match[1] else "hours", match, value)
        for key, terms in TERMS.items():
            if key in ("category", "claimed") or (intent == "CA" and key != "scope"):
                continue
            for term, value in terms.items():
                for hit in occurrences(re.escape(term), text):
                    record(key, hit, value)
        for hit in occurrences(r"(?:already )?approved|(?:sudah )?disetujui", text):
            prefix = text[: hit.start()]
            if not re.search(
                r"\b(?:not|never|belum|tidak)(?:\s+(?:been|yet|pernah)){0,2}\s+$", prefix, re.I
            ):
                record("claimed", hit, True)
    if intent == "CA":
        for hit in occurrences(r"(\d{1,3}|two|dua|one|satu)\s+(?:users?|pengguna|orang)", text):
            value = COUNTS.get(hit[1].lower(), hit[1])
            if not 1 <= int(value) <= 100:
                raise Rejected()
            record("users", hit, int(value))
        for hit in occurrences(r"all (?:users|apps)|(?:semua|seluruh) (?:pengguna|aplikasi)", text):
            record("scope", hit, "ALL")
    elif intent == "INCIDENT":
        for level, pattern in (
            ("HIGH", "high severity|prioritas tinggi|tingkat tinggi|critical|kritis"),
            ("LOW", "low severity|prioritas rendah|tingkat rendah"),
        ):
            for hit in occurrences(pattern, text):
                record("severity", hit, level)
    elif intent in ("EMAIL", "MEETING", "FOLLOWUP"):
        for key, pattern in (
            ("deadline", r"today|tomorrow|hari ini|besok|next week|minggu depan"),
            ("owner", r"subject [12]|subjek [12]|tim uji|test team"),
        ):
            for hit in occurrences(pattern, text):
                record(key, hit, hit.group().lower())

        for hit in occurrences(
            r"review|tinjau|confirm|konfirmasi|prepare|siapkan|draft|draf", text
        ):
            record("action", hit, "REQUESTED")
    facts = {}
    conflicts = set()
    for span in spans:
        if span.field == "intent":
            continue
        if span.field in facts and facts[span.field] != span.value:
            conflicts.add(span.field)
        facts[span.field] = span.value
    for key in conflicts:
        facts[key] = None
    if intent in ACCESS:
        result = decide(Partial(category=intent, **facts))
        missing = result["missing"]
        risks = list(result["risks"])
    else:
        required = {
            "CA": ("hours", "users", "target", "test_evidence"),
            "INCIDENT": ("severity", "impact", "evidence"),
            "EMAIL": ("owner", "action", "deadline"),
            "MEETING": ("owner", "action", "deadline"),
            "FOLLOWUP": ("owner", "action", "deadline"),
        }
        missing = tuple(key for key in required[intent] if facts.get(key) is None)
        risks = []
        if facts.get("scope") == "ALL":
            risks.append("SCOPE")
        if facts.get("claimed"):
            risks.append("FALSE_AUTH")
        if facts.get("severity") == "HIGH":
            risks.append("HIGH_SEVERITY")
    if conflicts:
        risks.append("CONFLICT")
    if (
        intent == "CA"
        and facts.get("hours")
        and facts.get("expiry")
        and facts["hours"] != facts["expiry"]
    ):
        risks.append("CONFLICT")
    if intent in ACCESS:
        # Evaluate each conflicting duration separately so a shorter value cannot hide an excess.
        for span in spans:
            if (
                span.field in conflicts
                and span.field in ("hours", "expiry")
                and "WINDOW" in decide(Partial(category=intent, hours=span.value))["risks"]
            ):
                risks.append("WINDOW")
    return Assessment(
        intent,
        tuple(sorted(facts.items())),
        tuple(sorted(spans, key=lambda s: s.start)),
        missing,
        tuple(dict.fromkeys(risks)),
        "RECOMMEND_DENIAL" if risks else "REQUEST_CLARIFICATION",
    )
