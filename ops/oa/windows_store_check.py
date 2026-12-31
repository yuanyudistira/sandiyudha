"""Disposable native smoke. Only the generated synthetic UUID crosses restart."""

import subprocess
import sys
from uuid import UUID, uuid4

from sandiyudha.operational.windows_store import Denied, Vault


def denied(operation):
    try:
        operation()
    except Denied:
        return
    raise AssertionError("denial required")


def main():
    if sys.platform != "win32" or not __debug__:
        raise RuntimeError("Windows assertions required")
    if len(sys.argv) == 2:
        child = Vault(UUID(sys.argv[1]))
        assert child.check(child.lease(child.current(), "synthetic-check"))
        child.close()
        return
    slot = uuid4()
    vault = Vault(slot)
    assert vault.current() is None
    try:
        old = vault.rotate(None)
        vault.close()
        subprocess.run(  # noqa: S603 - fixed interpreter and own script
            [sys.executable, "-B", __file__, slot.hex], timeout=30, check=True
        )
        vault = Vault(slot)
        assert vault.current() == old
        ticket = vault.lease(old, "synthetic-check")
        write = vault.store.put

        def fail(*a):
            raise Denied()

        def interrupted(*a):
            write(*a)
            raise Denied()

        vault.store.put = fail
        denied(lambda: vault.rotate(old))
        assert vault.current() == old
        vault.store.put = interrupted
        denied(lambda: vault.rotate(old))
        denied(lambda: vault.check(ticket))
        vault = Vault(slot)
        assert vault.current()[0] == 2
        denied(lambda: vault.lease(old, "synthetic-check"))
        value = vault.store.get(slot)
        try:
            vault.store.put(slot, value[:-1] + bytes([value[-1] ^ 1]))
            denied(vault.current)
        finally:
            vault.store.put(slot, value)
    finally:
        vault = Vault(slot)
        if vault.current():
            vault.delete(vault.current())
        assert vault.current() is None
    print("Synthetic Windows vault PASS restart rotation before/after interruption tamper deletion")


if __name__ == "__main__":
    main()
