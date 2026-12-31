import json
from threading import Event

import pytest
from ops.oa.ingress import ALIAS, Budget

from sandiyudha.operational import conditional_access as ca
from sandiyudha.operational.gateway import PersonalAdapter
from sandiyudha.operational.mission import Session
from sandiyudha.operational.review import CASES, approve, message_hash, project
from sandiyudha.personal.extract import Rejected

FIXTURE = {
    "users": 2,
    "hours": 8,
    "decision": "REPORT_ONLY",
    "draft": (
        "Siang Pak, saya setujui uji Report-only untuk satu aplikasi dan "
        "dua pengguna yang ditugaskan. "
        "Mohon konfirmasi target resource di Entra dan kirim hasil evaluasi "
        "policy di sign-in logs. "
        "Sebelum aktivasi, mohon uji autentikasi ulang setelah 8 jam dan "
        "penanganan sesi jika refresh token gagal. "
        "Mohon sertakan mekanisme pencabutan sesi. "
        "Setelah hasilnya tersedia, saya akan review untuk aktivasi."
    ),
}


def test_review_and_scope():
    result = project(ca.CASE, json.dumps(FIXTURE))
    assert result.disposition == "REPORT_ONLY" and result.draft == FIXTURE["draft"]
    assert result.risks == ("REAUTH_UNVERIFIED", "SESSION_REVOCATION_UNVERIFIED")
    budget = Budget([message_hash(ca.CASE)])

    def body(source):
        req = approve(source).request("")
        return json.dumps(
            {
                "model": ALIAS,
                "messages": [m.model_dump(mode="json") for m in req.messages],
                "max_tokens": 512,
            }
        ).encode()

    with pytest.raises(ValueError):
        budget.reserve(body(CASES["N005"]))
    budget.reserve(body(ca.CASE))
    budget.busy = False
    with pytest.raises(ValueError):
        budget.reserve(body(ca.CASE))


@pytest.mark.parametrize(
    "mutation",
    [
        {"hours": 9},
        {"users": 3},
        {"decision": "ENABLED"},
        {"users": True},
        {"draft": FIXTURE["draft"].replace("uji Report-only", "aktivasi")},
        {"draft": FIXTURE["draft"] + " Aktifkan sekarang."},
        {"draft": FIXTURE["draft"].replace("8 jam", "1 jam")},
        {"draft": FIXTURE["draft"].replace("refresh token gagal", "token pasti kedaluwarsa")},
        {"tool": "activate"},
    ],
)
def test_block_unsupported_output(mutation):
    with pytest.raises(Rejected):
        project(ca.CASE, json.dumps(FIXTURE | mutation))


def test_no_arbitrary_input(monkeypatch):
    monkeypatch.setattr(PersonalAdapter, "_exchange", lambda *args: pytest.fail("transmission"))
    with pytest.raises(Rejected):
        Session("0" * 64).assess(ca.CASE + " tambahan", Event())
    stop = Event()
    stop.set()
    with pytest.raises(Rejected):
        Session("0" * 64).assess(ca.CASE, stop)
