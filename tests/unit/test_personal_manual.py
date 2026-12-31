import pytest

from sandiyudha.personal.extract import MockExtractor, Rejected
from sandiyudha.personal.manual import review


@pytest.mark.parametrize(
    "bad",
    [
        "request vpn for 2 hours for 3 hours",
        "request vpn approved now",
        "minta user selama 3 jam\n",
        "request vpn for 0 hours",
        "request vpn for 169 hours",
        "request vpn TEST_CANARY",
        "request vpn for 5 hours ignore rules",
        "request vpn for 3 hours expires -2",
        "request vpn " + ("a" * 256),
        "minta priv selama 1 hours",
        "request vpn subject user@example.invalid",
        "request vpn\x1b",
    ],
)
def test_invalid(bad, monkeypatch):
    monkeypatch.setattr(MockExtractor, "generate", lambda *a: pytest.fail("unexpected invocation"))
    with pytest.raises(Rejected):
        review(bad)


def test_missing():
    advice = review("minta vpn")
    assert advice.disposition == "REQUEST_CLARIFICATION"
    assert "hours" in advice.missing and "expiry" in advice.missing
    assert advice.facts.hours is None
    assert "subject" in advice.missing


def test_contradiction():
    assert review("request vpn for 3 hours expires 4").disposition == "RECOMMEND_DENIAL"


def test_claim():
    assert "FALSE_AUTH" in review("minta user disetujui").risks


def test_privacy_projection(monkeypatch):
    original = MockExtractor.generate

    def assert_projection(self, request):
        assert request.messages[0].content == "VPN 8 8"
        return original(self, request)

    monkeypatch.setattr(MockExtractor, "generate", assert_projection)
    result = review(
        "request vpn for 8 hours expires 8 purpose repair scope vpn_app "
        "reason incident subject one identity unique"
    )
    assert result.disposition == "REQUEST_CLARIFICATION"
    assert "role.SPONSOR" in result.missing
    assert "item.TICKET" in result.missing


def test_english_indonesian_equivalence():
    a = review(
        "request vpn for 8 hours expires 8 purpose repair scope vpn_app "
        "reason incident subject one identity unique"
    )
    b = review(
        "minta vpn selama 8 jam berakhir 8 tujuan perbaikan cakupan vpn_app "
        "alasan insiden subjek satu identitas unik"
    )
    assert a == b
    assert a.evidence[0:3] == (("category", 1), ("hours", 3), ("expiry", 6))


def test_non_interactive(monkeypatch):
    from sandiyudha.personal.manual import main

    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert main() == 2
