"""One isolated, fictional Conditional Access exercise. No tenant identifiers or actions."""

import re
from dataclasses import dataclass

from sandiyudha.personal.extract import Rejected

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
