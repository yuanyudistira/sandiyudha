from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from sandiyudha.operational.vault_lab import Denied, Lab


class Memory:
    data = None

    def put(self, slot, data):
        self.data = data

    def get(self, slot):
        return self.data

    def remove(self, slot):
        self.data = None


def test_binding_rotation_and_expiry():
    t = [0]
    store = Memory()
    lab = Lab(store, lambda: t[0])
    ref = lab.rotate()
    for key in ("account", "profile", "purpose", "tenant"):
        with pytest.raises(Denied):
            lab.verify(replace(ref, **{key: "other"}))
    token = lab.lease(ref)
    t[0] = 30
    with pytest.raises(Denied):
        lab.consume(token)
    first = store.data
    token = lab.lease(ref)
    new = lab.rotate(ref)
    with pytest.raises(Denied):
        lab.consume(token)
    second = store.data
    for bad in (first, second[:-1], None):
        store.data = bad
        with pytest.raises(Denied):
            lab.verify(new)
    store.data = second
    lab.revoke(new)
    assert store.data is None


def test_race():
    lab = Lab(Memory())
    ref = lab.rotate()
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(lab.rotate, ref) for _ in range(2)]
    assert sum(isinstance(j.exception(), Denied) for j in jobs) == 1
