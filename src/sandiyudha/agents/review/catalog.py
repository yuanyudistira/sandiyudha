"""Only canonical, digest-bound release assets. No user paths or cross-run cache."""

import hashlib
import json
from pathlib import Path

from sandiyudha.contracts.review import PolicyBundle, Request, ReviewSelection

PINS = {
    "policy": "870a224f912810201e6e828e1dcab46bc18a955a268050b88dad4e7b931dfd05",
    "catalog": "7b57c8bd18b5907dd0989f5f100d376ca55ebc5e9e32bdc1d44c3e6877e08145",
    "fixtures": "3f5cf7aca3d10f0f25371e8a3c4f5c428c78391f570935d6efb3d171fa3a462e",
}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def decode(data, limit):
    if len(data) > limit:
        raise ValueError("SIZE")
    obj = json.loads(data.decode("ascii"))
    if canonical(obj) != data:
        raise ValueError("ENCODING")
    return obj


def resource(name, limit):
    with Path(__file__).with_name(name + ".json").open("rb") as f:
        raw = f.read(limit + 3)
    # Git checkouts may differ only in the final text line ending.
    data = raw.removesuffix(b"\n").removesuffix(b"\r")
    if raw[len(data) :] not in (b"\n", b"\r\n") or hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError("INTEGRITY")
    return decode(data, limit)


def select(case_id):
    key = ReviewSelection(case_id=case_id).case_id
    entries = resource("catalog", 143360)
    pins = resource("fixtures", 4096)
    policy = PolicyBundle.model_validate_json(canonical(resource("policy", 16384)))
    if len(entries) != 36 or len(pins) != 36:
        raise ValueError("COUNT")
    for i, entry in enumerate(entries):
        data = canonical(entry)
        if (
            entry["case_id"] != f"C{i + 1:02}"
            or len(data) > 4096
            or hashlib.sha256(data).hexdigest() != pins[i]
        ):
            raise ValueError("FIXTURE")
    return Request.model_validate(entries[int(key[1:]) - 1]), policy
