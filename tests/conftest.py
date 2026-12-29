"""SDK modules are selected explicitly by the mandatory integration job."""

from importlib.util import find_spec

if find_spec("sandiraksa") is None:
    collect_ignore = [
        "integration/test_reversible_mission.py",
        "security/test_reversible_privacy_gateway.py",
        "unit/test_privacy_scope.py",
        "unit/test_restoration_gate.py",
    ]
