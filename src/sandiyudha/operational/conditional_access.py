"""One isolated, fictional Conditional Access exercise. No tenant identifiers or actions."""

import re
from dataclasses import dataclass
from threading import Event

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.manual import review

CASE = (
    "Kasus fiktif. Tim keamanan mengusulkan Conditional Access untuk satu aplikasi uji "
    "dan dua pengguna yang ditugaskan. Sign-in frequency 8 jam. Sesi disimpan terenkripsi. "
    "Tujuannya mengurangi risiko kebocoran refresh token. Belum ada hasil uji."
)
INSTRUCTION = (
    "Tulis draf balasan WhatsApp profesional dalam bahasa Indonesia untuk ditinjau manusia. "
    "Jangan buat nama, ID, tautan, bukti atau persetujuan aktivasi. "
    "Isi users dan hours sebagai angka dan decision sebagai REPORT_ONLY. "
    "Susun draft sebagai satu paragraf, tanpa markdown. Gunakan lima kalimat dengan pola ini. "
    "1. Siang Pak, saya setujui uji Report-only untuk satu aplikasi dan "
    "dua pengguna yang ditugaskan. "
    "2. Mohon konfirmasi target resource di Entra dan kirim hasil evaluasi policy di sign-in logs. "
    "3. Sebelum aktivasi, mohon uji autentikasi ulang setelah 8 jam dan penanganan sesi "
    "jika refresh token gagal. "
    "4. Mohon sertakan mekanisme pencabutan sesi. "
    "Akhiri dengan: Setelah hasilnya tersedia, saya akan review untuk aktivasi. "
    "Boleh gunakan 'tolong' untuk 'mohon', 'verifikasi' untuk 'konfirmasi', "
    "'tinjau' untuk 'review' dan '2' untuk 'dua'. Jangan menjamin token kedaluwarsa setelah 8 jam."
)


def local_review(text, *, cancel: Event):
    """Review synthetic examples in memory, with no gateway or provider credential."""
    if type(text) is not str or not 1 <= len(text) <= 2000 or cancel.is_set():
        raise Rejected()
    if re.search(r"@|https?://|\b[0-9a-f]{8}-[0-9a-f]{4}-|\bsk-|\b\d{9,}", text, re.I):
        raise Rejected()
    if not re.search(r"\b(?:conditional access|sign[- ]in frequency|ca policy)\b", text, re.I):
        result = review(text.strip(), cancel=cancel)
        return f"{result.disposition} · {result.facts.category}\n\n{result.draft}"

    hours = set(re.findall(r"\b(\d{1,3})\s*(?:jam|hours?)\b", text, re.I))
    users = set(
        re.findall(r"\b(\d{1,3}|dua|two|satu|one)\s*(?:pengguna|orang|users?)\b", text, re.I)
    )
    users = {{"dua": "2", "two": "2", "satu": "1", "one": "1"}.get(u.lower(), u) for u in users}
    if cancel.is_set():
        raise Rejected()
    if len(hours) != 1 or len(users) != 1:
        return (
            "Perlu klarifikasi\n\nMohon konfirmasi jumlah pengguna dan interval autentikasi "
            "ulang dalam jam. Sertakan target aplikasi dan bukti pengujian sebelum aktivasi."
        )
    interval, count = int(hours.pop()), int(users.pop())
    if not 1 <= interval <= 168 or not 1 <= count <= 100:
        raise Rejected()
    if re.search(r"\b(?:semua|seluruh|all)\s+(?:aplikasi|pengguna|users|apps)\b", text, re.I):
        return "Tunda aktivasi\n\nMohon batasi target aplikasi dan pengguna sebelum pengujian."
    return (
        f"Siang Pak, saya setujui uji Report-only untuk aplikasi uji dan {count} pengguna "
        "yang ditugaskan. Mohon konfirmasi target resource di Entra dan kirim hasil evaluasi "
        "policy di sign-in logs. Sebelum aktivasi, mohon uji autentikasi ulang setelah "
        f"{interval} jam dan penanganan sesi jika refresh token gagal. Mohon sertakan mekanisme "
        "pencabutan sesi. Setelah hasilnya tersedia, saya akan review untuk aktivasi."
    )


def schema():
    fields = {
        "users": {"type": "integer"},
        "hours": {"type": "integer"},
        "decision": {"type": "string", "enum": ["REPORT_ONLY"]},
        "draft": {"type": "string"},
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "conditional_access_review",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": fields,
                "required": list(fields),
                "additionalProperties": False,
            },
        },
    }


@dataclass(frozen=True, slots=True)
class Advice:
    disposition: str
    risks: tuple[str, ...]
    draft: str


# Accept only checked advisory wording. Free text never becomes an action or policy grant.
DRAFT = re.compile(
    r"Siang Pak, saya (?:setujui|menyetujui) uji Report-only untuk satu aplikasi "
    r"dan (?:dua|2) pengguna yang ditugaskan\. "
    r"(?:Mohon|Tolong) (?:konfirmasi|verifikasi) target resource di Entra "
    r"dan kirim hasil evaluasi policy di sign-in logs\. "
    r"Sebelum aktivasi, (?:mohon|tolong) uji autentikasi ulang setelah 8 jam "
    r"dan penanganan sesi jika refresh token gagal\. "
    r"(?:Mohon|Tolong) sertakan mekanisme pencabutan sesi\. "
    r"Setelah hasilnya tersedia, saya akan (?:review|tinjau) untuk aktivasi\.",
    re.IGNORECASE | re.ASCII,
)


def validate(data):
    if (
        type(data) is not dict
        or set(data) != {"users", "hours", "decision", "draft"}
        or type(data["users"]) is not int
        or data["users"] != 2
        or type(data["hours"]) is not int
        or data["hours"] != 8
        or data["decision"] != "REPORT_ONLY"
        or type(data["draft"]) is not str
        or not DRAFT.fullmatch(data["draft"])
    ):
        raise Rejected()
    return Advice(
        "REPORT_ONLY", ("REAUTH_UNVERIFIED", "SESSION_REVOCATION_UNVERIFIED"), data["draft"]
    )
