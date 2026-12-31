"""Real disposable child, never Kiro. No authentication, config copying or model."""

import subprocess
import sys
from threading import Event

import pytest

from sandiyudha.operational.delegation import Delegation, Proposal
from sandiyudha.personal.extract import Rejected

CHILD = r"""
import os,sys,time
assert os.getcwd()==os.environ['HOME']
assert 'OA9_TEST_CANARY' not in os.environ
line=sys.stdin.buffer.read()
assert line==b'Return a synthetic advisory contract check. No tools or external actions.\n'
if sys.argv[1]=='stop':
    time.sleep(8)
elif sys.argv[1]=='excess':
    sys.stdout.buffer.write(b'x'*9000)
elif sys.argv[1]=='command':
    sys.stdout.buffer.write(b'{"run":"unexpected"}')
else:
    sys.stdout.buffer.write(b'{"kind":"fixture","advisory":true}\n')
"""


@pytest.mark.parametrize("case", ["ok", "excess", "command", "stop"])
def test_child(monkeypatch, case):
    monkeypatch.setenv("OA9_TEST_CANARY", "forbidden")
    host = Delegation()
    stop = Event()
    children = []

    def spawn(argv, **kw):
        assert not kw["shell"] and "--workspace-trust=untrusted" in argv
        assert set(kw["env"]) == {"HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"}
        p = subprocess.Popen(  # noqa: S603 - fixed Python fixture
            [sys.executable, "-I", "-B", "-S", "-c", CHILD, case], **kw
        )
        children.append((p, kw["cwd"]))
        if case == "stop":
            stop.set()
        return p

    ticket = host.approve(Proposal("review-contract", "synthetic-fixture"), human=True)
    if case == "ok":
        assert host.simulate(ticket, stop, spawn=spawn)
    else:
        with pytest.raises(Rejected):
            host.simulate(ticket, stop, spawn=spawn)
    with pytest.raises(Rejected):
        host.simulate(ticket, stop, spawn=spawn)
    assert len(children) == 1
    process, root = children[0]
    assert process.poll() is not None and not root.exists()
    assert host.audit[-1].outcome == ("ADVISORY" if case == "ok" else "FAILED")
