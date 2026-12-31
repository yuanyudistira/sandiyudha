"""Emit a dependency inventory for an installed clean wheel and checksum the CI bundle."""

import hashlib
import json
import re
import sys
import tomllib
from importlib.metadata import distributions
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(revision, target):
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("REVISION")
    lock = Path("uv.lock")
    packages = tomllib.loads(lock.read_text(encoding="utf8"))["package"]
    pins = {(item["name"], item["version"]) for item in packages}
    components = []
    for dist in distributions():
        name = dist.name.lower().replace("_", "-")
        if (name, dist.version) not in pins:
            raise ValueError("UNPINNED")
        components.append(
            {
                "type": "application" if name == "sandiyudha" else "library",
                "name": name,
                "version": dist.version,
                "purl": f"pkg:pypi/{name}@{dist.version}",
            }
        )
    if not any(c["name"] == "sandiyudha" for c in components):
        raise ValueError("MISSING_APPLICATION")
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "components": sorted(components, key=lambda c: c["name"]),
    }
    (target / "sbom.cdx.json").write_text(json.dumps(document, indent=2), encoding="utf8")
    provenance = {
        "source": revision,
        "python": sys.version.split()[0],
        "lock_sha256": sha(lock),
        "sdk_manifest_sha256": sha(Path("DEPENDENCY_MANIFEST.md")),
        "terminal_lock_sha256": sha(Path("ops/oa/terminal.lock")),
    }
    (target / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf8")
    files = sorted(
        p for p in target.iterdir() if p.is_file() and p.name not in {"SHA256SUMS", ".gitignore"}
    )
    if not any(p.suffix == ".whl" for p in files):
        raise ValueError("MISSING_WHEEL")
    (target / "SHA256SUMS").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in files), encoding="ascii", newline="\n"
    )


if __name__ == "__main__":
    run(sys.argv[1], Path("dist"))
