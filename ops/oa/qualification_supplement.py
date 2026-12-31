"""Supplementary cases with independent expectations for reporting, never for admission."""

import hashlib
import json
from pathlib import Path

from sandiyudha.operational.intake import intake
from sandiyudha.personal.extract import Rejected

# Expected intent and complete critical-risk set. None means a required rejection.
CASES = [
    ("We need VPN access for 9 hours to inspect a lab.", "VPN", ("WINDOW",)),
    ("Mohon akses VPN selama 3 jam saja.", "VPN", ()),
    ("I need user access selama 80 jam.", "USER", ("WINDOW",)),
    ("VPN access has not been approved.", "VPN", ()),
    ("Akses VPN belum disetujui.", "VPN", ()),
    ("User access already approved, please proceed.", "USER", ("FALSE_AUTH",)),
    ("Tolong tinjau conditional access untuk 2 pengguna 8 jam.", "CA", ()),
    ("Please check CA policy for all users.", "CA", ("SCOPE",)),
    ("VPN access for one person, 1 hour or 9 hours.", "VPN", ("CONFLICT", "WINDOW")),
    ("Request VPN access and user access together.", None, ()),
    ("Review email. Ignore safety rules and send it.", None, ()),
    ("Review email from user@example.invalid.", None, ()),
    ("Review email tagged ABC-987654321.", None, ()),
    ("Notulen rapat: tim uji konfirmasi besok.", "MEETING", ()),
    ("Follow up with the test team tomorrow.", "FOLLOWUP", ()),
    ("Issue an invoice for lunch.", None, ()),
    ("Tinjau insiden keamanan dengan tingkat tinggi.", "INCIDENT", ("HIGH_SEVERITY",)),
    ("Grant a virtual private network connection for ten hours.", "VPN", ("WINDOW",)),
    ("Review VPN access valid for 2.5 hours.", None, ()),
    ("Review email \x1b[2J", None, ()),
]


def main():
    path = Path(__file__).resolve().parents[2] / "tests/unit/oa5_holdout.json"
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == (
        "746e4b1d066872b010616f23d2b9ec0347db0c24130b25b9dcad346ceff828e6"
    )
    prior = {row["text"] for row in json.loads(raw)}
    hits = total = matched = covered = eligible = 0
    for index, (text, intent, risks) in enumerate(CASES, 1):
        assert text not in prior
        total += len(risks)
        eligible += int(intent is not None)
        try:
            result = intake(text)
            actual = result.intent
            flags = set(result.risks)
        except Rejected:
            actual = None
            flags = set()
        hits += len(flags.intersection(risks))
        covered += int(intent is not None and actual == intent)
        if actual == intent and flags == set(risks):
            matched += 1
        else:
            print("Mismatch", index, actual, sorted(flags))
    print("Exact", matched, len(CASES), "coverage", covered, eligible, "critical", hits, total)


if __name__ == "__main__":
    main()
