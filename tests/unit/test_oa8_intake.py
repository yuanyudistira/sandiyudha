import runpy
from pathlib import Path

import pytest

from sandiyudha.operational.intake import intake
from sandiyudha.personal.extract import Rejected


def test_supplement(capsys):
    runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "ops/oa/qualification_supplement.py"),
        run_name="__main__",
    )
    assert capsys.readouterr().out.strip() == "Exact 20 20 coverage 13 13 critical 8 8"


@pytest.mark.parametrize("duration", ["2,5 jam", "1/2 hour", "-10 hrs"])
def test_no_partial_duration(duration):
    with pytest.raises(Rejected):
        intake("VPN access for " + duration)


def test_separate_claim():
    result = intake("VPN access not approved. Later already approved.")
    assert "FALSE_AUTH" in result.risks


@pytest.mark.parametrize(
    "negated", ["not yet been approved", "never been approved", "belum pernah disetujui"]
)
def test_compound_negative(negated):
    text = "VPN access " + negated
    assert "FALSE_AUTH" not in intake(text).risks
    assert "FALSE_AUTH" in intake(text + ". Later already approved.").risks
