import pytest

from sandiyudha.personal.feeds import FEEDS, Feed, Rejected, run_feed


def test_cursor_and_revocation():
    source = Feed("email")
    first = source.page({"offset": 0})
    assert len(first["rows"]) == 2
    with pytest.raises(Rejected):
        source.page({"offset": 0})
    source.revoke()
    with pytest.raises(Rejected):
        source.page({"offset": 2})


@pytest.mark.parametrize("bad", [-1, False, 1, 3, 100, "0", None])
def test_invalid_cursor(bad):
    with pytest.raises(Rejected):
        Feed("email").page({"offset": bad})


def test_no_write():
    with pytest.raises(Rejected):
        Feed("email").page({"offset": 0, "write": True})


def test_wrong_capability():
    with pytest.raises(Rejected):
        run_feed("email", grants=frozenset({"tool:calendar.read"}))


def test_unrecognized():
    with pytest.raises(Rejected):
        run_feed("external")


def test_untrusted_second_page(monkeypatch):
    old = Feed.page

    def tamper(self, arguments):
        page = old(self, arguments)
        if arguments["offset"]:
            page["rows"] = (("E3", "TEST_CANARY"),)
        return page

    monkeypatch.setattr(Feed, "page", tamper)
    with pytest.raises(Rejected, match=r"^REJECTED$"):
        run_feed("email")


def test_pagination_cap(monkeypatch):
    monkeypatch.setitem(FEEDS, "email", (("E1", "pending"),) * 5)
    with pytest.raises(Rejected):
        run_feed("email")


def test_failed_read(monkeypatch):
    calls = []

    def fail(*args):
        calls.append(1)
        raise OSError("TEST_CANARY")

    monkeypatch.setattr(Feed, "page", fail)
    with pytest.raises(Rejected, match=r"^REJECTED$"):
        run_feed("calendar")
    assert calls == [1]


def test_cancel_between_pages(monkeypatch):
    from threading import Event

    stop = Event()
    old = Feed.page

    def cancel(self, arguments):
        page = old(self, arguments)
        stop.set()
        return page

    monkeypatch.setattr(Feed, "page", cancel)
    with pytest.raises(Rejected):
        run_feed("email", cancel=stop)


def test_sources():
    for key in FEEDS:
        rows = run_feed(key)
        assert all(x.source == key for x in rows)
    assert run_feed("approval")[1].advisory == "RECOMMEND_DENIAL"


def test_policy_does_not_expand_authority():
    from sandiyudha.contracts.approval import Decision
    from sandiyudha.personal.feeds import ReadPolicy

    policy = ReadPolicy(
        config={
            "allowed_agents": ["personal.email"],
            "allowed_capabilities": {
                "personal.email": ["tool:email.read", "tool:approval.read", "tool:char_count"]
            },
        }
    )
    assert policy.decide_tool("personal.email", "tool:email.read") == Decision.ALLOW
    assert policy.decide_tool("personal.email", "tool:approval.read") == Decision.DENY
    assert policy.decide_tool("personal.email", "tool:char_count") == Decision.DENY
