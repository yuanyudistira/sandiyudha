import sys

import pytest

from sandiyudha.cli import main


@pytest.mark.parametrize(
    "args",
    [
        ["review", "run", "C37"],
        ["review", "run", "../TEST_CANARY"],
        ["review", "run", "C01", "C02"],
        ["review", "run", "A" * 5000],
        ["--state-dir", "TEST_CANARY", "review", "run", "C01"],
        ["review", "run", "C01", "--config", "TEST_CANARY"],
        ["review", "run", "C01", "--durable"],
    ],
)
def test_cli_reject(monkeypatch, capsys, args):
    monkeypatch.setattr(sys, "argv", ["sandiyudha", *args])
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code == 2
    assert capsys.readouterr() == ("", "INVALID_REVIEW_ARGUMENTS\n")


@pytest.mark.parametrize("mode", ["redirect", "partial", "break", "ok"])
def test_delivery(monkeypatch, mode, capsys):
    monkeypatch.setattr(sys, "argv", ["sandiyudha", "review", "run", "C35"])
    monkeypatch.setattr(sys.stdout, "isatty", lambda: mode != "redirect")
    writes = []
    write = sys.stdout.write

    def emit(s):
        writes.append(1)
        if mode == "break":
            raise KeyboardInterrupt
        return write(s[:20] if mode == "partial" else s)

    monkeypatch.setattr(sys.stdout, "write", emit)
    with pytest.raises(SystemExit) as exc:
        main()
    out, err = capsys.readouterr()
    assert exc.value.code == {"redirect": 1, "partial": 1, "break": 130, "ok": 0}[mode]
    assert ("END OF ADVICE" in out) == (mode == "ok")
    assert len(writes) <= 1 and "CANARY" not in out + err
