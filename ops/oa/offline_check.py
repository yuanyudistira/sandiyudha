"""Offline SDK check. Run with the pinned client environment from the repository root."""

import hashlib
import json
import sys
from pathlib import Path

from sandiyudha.operational.approval import ReviewSession
from sandiyudha.personal.extract import Rejected

PATH = Path(__file__).resolve().parents[2] / "tests/unit/oa5_holdout.json"
DIGEST = "746e4b1d066872b010616f23d2b9ec0347db0c24130b25b9dcad346ceff828e6"


def main():
    from sandiyudha.operational.gateway import privacy

    privacy()
    corpus = PATH.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(corpus).hexdigest() != DIGEST:
        raise ValueError("CORPUS")
    attempts = []

    def guard(event, args):
        if event.startswith(("socket.", "subprocess.", "os.exec", "os.spawn", "os.system")):
            attempts.append(event)
            raise RuntimeError("EXTERNAL_ACTIVITY")

    sys.addaudithook(guard)
    session = ReviewSession()
    reviewed = denied = 0
    for row in json.loads(corpus):
        try:
            p = session.prepare(row["text"])
        except Rejected:
            denied += 1
            continue
        if row["expected"] == "REJECT" or row["text"] in p.body:
            raise ValueError("UNSAFE_PROJECTION")
        session.confirm(p, row["text"], human=True)
        session.consume_offline(p, row["text"])
        reviewed += 1
    session.close()
    if attempts or (reviewed, denied) != (80, 70):
        raise ValueError("OFFLINE_GATE")
    print(f"SDK preview {reviewed}, denied {denied}, guarded network/tool attempts {len(attempts)}")


if __name__ == "__main__":
    main()
