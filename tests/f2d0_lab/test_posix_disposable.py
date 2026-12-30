"""Collect the prepared POSIX cases in a disposable Ubuntu Actions job only."""

import os

import pytest

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Linux":
    pytest.skip("manual labs use posix_cases.py explicitly", allow_module_level=True)

from posix_cases import (
    test_existing_object_denied as test_existing_object_denied,
)
from posix_cases import (
    test_private_wal_permissive_umask as test_private_wal_permissive_umask,
)
