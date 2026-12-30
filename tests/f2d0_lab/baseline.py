"""Run exact F2-C path guard code in isolation. Never load application dependencies."""

import ast
import hashlib
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path

SOURCE_HASH = "c5cefd56ce28a78de694e58d438462b78fbbd89822557cc7e5e279302d654e72"


def guards(source):
    if hashlib.sha256(source.encode()).hexdigest() != SOURCE_HASH:
        raise ValueError("BASELINE_CHANGED")
    tree = ast.parse(source)
    names = {"StorageError", "_directory", "_claim", "default_directory"}
    tree.body = [node for node in tree.body if getattr(node, "name", "") in names]
    namespace = {"Path": Path, "os": os, "stat": stat}
    # Only the reviewed module digest and four selected definitions are accepted.
    exec(compile(tree, "F2C", "exec"), namespace)  # noqa: S102
    return namespace


def path_result(guard, path):
    try:
        guard["_directory"](path)
    except guard["StorageError"] as error:
        if str(error) != "STORAGE_PATH":
            raise
        return "rejected"
    return "accepted"


def safe_controls(source):
    guard = guards(source)

    # All inputs must fail before mkdir. Intercept any unexpected write.
    def no_writes(event, args):
        if event in {"os.mkdir", "os.remove", "os.rename", "os.chmod"}:
            raise RuntimeError("UNEXPECTED_WRITE")

    sys.addaudithook(no_writes)
    cases = {
        "relative": "relative",
        "traversal": r"C:\F2D0-Lab\..\invalid",
        "unc": r"\\invalid\invalid\state",
    }
    result = {name: path_result(guard, path) for name, path in cases.items()}
    if set(result.values()) != {"rejected"}:
        raise RuntimeError("PATH_REGRESSION")
    if os.name == "nt":
        from native import controls, info, require

        controls()
        result["access_check_and_delete_rights"] = "pass"
        import ctypes

        ctypes.set_last_error(0)
        require(not info(None, 18, None, 0), "UNEXPECTED_SUCCESS")
        result["invalid_buffer_error"] = ctypes.get_last_error()
        require(result["invalid_buffer_error"] != 0, "LAST_ERROR")
        # Environment change is process-local and does not point to real user data.
        os.environ["LOCALAPPDATA"] = r"C:\F2D0-Lab\synthetic"
        result["unverified_env_root"] = (
            "expected_gap"
            if guard["default_directory"]() == Path(os.environ["LOCALAPPDATA"]) / "SandiYudha"
            else "changed"
        )
    print(
        json.dumps(
            {
                "python": sys.version.split()[0],
                "sqlite": sqlite3.sqlite_version,
                "platform": sys.platform,
                "build": sys.getwindowsversion().build if os.name == "nt" else None,
                "source_sha256": SOURCE_HASH,
                "scope": "memory_only",
                "results": result,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    safe_controls(Path(sys.argv[1]).read_text(encoding="utf-8"))
