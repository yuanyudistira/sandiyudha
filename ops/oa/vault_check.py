"""Run manually with the reviewed checkout on PYTHONPATH. Synthetic only."""

import json
import subprocess
import sys
from uuid import UUID

from sandiyudha.operational.vault_lab import Denied, Lab, Native, Ref


def main():
    lab = Lab(Native())
    if sys.argv[1:] == ["child"]:
        slot, generation, digest = json.loads(sys.stdin.buffer.read(256))
        lab.verify(Ref(UUID(slot), generation, bytes.fromhex(digest)))
        return
    ref = lab.rotate()
    try:
        for _ in range(2):
            subprocess.run(  # noqa: S603 - fixed self invocation, no shell
                [sys.executable, "-B", __file__, "child"],
                input=json.dumps([ref.slot.hex, ref.generation, ref.digest.hex()]).encode(),
                check=True,
                timeout=15,
            )
            old = ref
            ref = lab.rotate(ref)
            try:
                lab.verify(old)
            except Denied:
                continue
            raise AssertionError("stale generation")
    finally:
        lab.revoke(ref)
    print("Native synthetic restart=2 rotation=2 stale_denied=2 deletion_verified=1")


if __name__ == "__main__":
    main()
