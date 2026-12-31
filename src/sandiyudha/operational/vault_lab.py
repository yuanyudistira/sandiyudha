"""Synthetic Windows credential qualification only. No arbitrary target or key input."""

import ctypes as c
import hashlib
import secrets
import sys
from dataclasses import dataclass, field
from threading import RLock
from time import monotonic
from uuid import UUID, uuid4


class Denied(Exception):
    pass


class Credential(c.Structure):
    _fields_ = [
        ("flags", c.c_uint32),
        ("kind", c.c_uint32),
        ("target", c.c_wchar_p),
        ("comment", c.c_void_p),
        ("written", c.c_uint32 * 2),
        ("size", c.c_uint32),
        ("blob", c.c_void_p),
        ("persist", c.c_uint32),
        ("count", c.c_uint32),
        ("attributes", c.c_void_p),
        ("alias", c.c_void_p),
        ("user", c.c_wchar_p),
    ]


@dataclass(frozen=True, repr=False)
class Ref:
    slot: UUID
    generation: int
    digest: bytes = field(repr=False)
    profile: str = "synthetic-personal"
    purpose: str = "pilot"
    account: str = "lab"
    tenant: str = "none"

    def prefix(self):
        return (
            f"v1|{self.slot}|{self.generation}|{self.profile}|"
            f"{self.purpose}|{self.account}|{self.tenant}|"
        ).encode()


class Native:
    def __init__(self):
        if sys.platform != "win32":
            raise Denied()
        api = c.WinDLL("advapi32.dll", use_last_error=True)
        ptr = c.POINTER(Credential)
        self.read = api.CredReadW
        self.read.argtypes = [c.c_wchar_p, c.c_uint32, c.c_uint32, c.POINTER(ptr)]
        self.write = api.CredWriteW
        self.write.argtypes = [ptr, c.c_uint32]
        self.delete = api.CredDeleteW
        self.delete.argtypes = [c.c_wchar_p, c.c_uint32, c.c_uint32]
        self.free = api.CredFree
        self.free.argtypes = [c.c_void_p]
        self.free.restype = None

    @staticmethod
    def target(slot):
        if type(slot) is not UUID or slot.version != 4:
            raise Denied()
        return "SandiYudha/OA9/Synthetic/" + slot.hex

    def get(self, slot):
        out = c.POINTER(Credential)()
        target = self.target(slot)
        if not self.read(target, 1, 0, c.byref(out)):
            if c.get_last_error() == 1168:
                return None
            raise Denied()
        try:
            record = out.contents
            if (
                record.kind != 1
                or record.persist != 2
                or record.target != target
                or record.user != "synthetic"
                or not record.blob
                or not 32 <= record.size <= 2048
            ):
                raise Denied()
            return c.string_at(record.blob, record.size)
        finally:
            self.free(out)

    def put(self, slot, data):
        buf = c.create_string_buffer(data)
        record = Credential(
            kind=1,
            target=self.target(slot),
            size=len(data),
            blob=c.addressof(buf),
            persist=2,
            user="synthetic",
        )
        try:
            if not self.write(c.byref(record), 0):
                raise Denied()
        finally:
            c.memset(buf, 0, len(buf))

    def remove(self, slot):
        if not self.delete(self.target(slot), 1, 0):
            raise Denied()


class Lab:
    def __init__(self, store, clock=monotonic):
        self.store = store
        self.lock = RLock()
        self.clock = clock
        self.leases = {}

    def verify(self, ref):
        with self.lock:
            value = self.store.get(ref.slot)
            if (
                not value
                or not secrets.compare_digest(hashlib.sha256(value).digest(), ref.digest)
                or not value.startswith(ref.prefix())
            ):
                raise Denied()

    def rotate(self, old=None):
        with self.lock:
            if old:
                self.verify(old)
            slot = old.slot if old else uuid4()
            if not old and self.store.get(slot) is not None:
                raise Denied()
            gen = old.generation + 1 if old else 1
            data = Ref(slot, gen, b"").prefix() + secrets.token_bytes(32)
            ref = Ref(slot, gen, hashlib.sha256(data).digest())
            self.leases.clear()
            self.store.put(slot, data)
            self.verify(ref)
            return ref

    def lease(self, ref):
        with self.lock:
            self.verify(ref)
            token = uuid4()
            self.leases[token] = (ref, self.clock() + 30)
            return token

    def consume(self, token):
        with self.lock:
            entry = self.leases.pop(token, None)
            if not entry or self.clock() >= entry[1]:
                raise Denied()
            self.verify(entry[0])

    def revoke(self, ref):
        with self.lock:
            self.verify(ref)
            self.leases.clear()
            self.store.remove(ref.slot)
            if self.store.get(ref.slot) is not None:
                raise Denied()
