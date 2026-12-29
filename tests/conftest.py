"""SDK modules are selected explicitly by the mandatory integration job."""

from importlib.util import find_spec

if find_spec("sandiraksa") is None:
    collect_ignore = [
        "integration/test_reversible_mission.py",
        "integration/test_durable_sdk.py",
        "security/test_reversible_privacy_gateway.py",
        "unit/test_privacy_scope.py",
        "unit/test_restoration_gate.py",
    ]


def pytest_runtest_logreport(report):
    """Make failed case names available without reading private logs."""
    import os
    import re

    if os.getenv("GITHUB_ACTIONS") and report.failed:
        name = report.nodeid.split("::")[-1].split("[")[0]
        if re.fullmatch(r"test_[A-Za-z0-9_]+", name):
            print(f"\n::error::Failed regression {name} during {report.when}")
