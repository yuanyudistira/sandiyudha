import pytest

from sandiyudha.operational.desk import Desk
from sandiyudha.operational.microsoft import FixtureGraph, OfflineHTTP
from sandiyudha.operational.services import Binding
from sandiyudha.personal.extract import Rejected


def test_local_read_and_revoke():
    desk = Desk()
    binding = Binding("office", "lab-a", "test-a")
    desk.configure(binding)
    graph = FixtureGraph(desk, binding)
    assert "email" in graph.read("mail")
    for action in ("send", "draft", "calendar", "reports", "policy", "https://example.invalid"):
        with pytest.raises(Rejected):
            graph.read(action)
    desk.configure(binding, disconnect=True)
    with pytest.raises(Rejected):
        graph.read("mail")


def test_roles_and_tenants():
    desk = Desk()
    with pytest.raises(Rejected):
        FixtureGraph(desk, Binding("office", "lab-b", "test-a"))
    admin = Binding("admin", "lab-a", "test-b")
    desk.configure(admin)
    with pytest.raises(Rejected):
        FixtureGraph(desk, admin).read("mail")
    with pytest.raises(Rejected):
        OfflineHTTP().get("https://example.invalid")
