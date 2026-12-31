"""Single-record Windows binding. Synthetic only until independent vault acceptance."""

import ctypes as c
import secrets
import struct
from threading import RLock
from time import monotonic
from uuid import UUID

from .vault_lab import Denied, Native

# Public namespace identifier. No credential ARN, account name or API material.
SLOT = UUID("c2648d30-51e5-45f5-9bc4-d17d8e56947f")
BINDING = b"v1|personal|lab-a|test-a|pilot|openai|synthetic|"


class Blob(c.Structure):
    _fields_ = [("size", c.c_uint32), ("data", c.c_void_p)]


def protect(data, *, open_record=False):
    api = c.WinDLL("crypt32.dll", use_last_error=True)
    free = c.WinDLL("kernel32.dll").LocalFree
    free.argtypes = [c.c_void_p]
    free.restype = c.c_void_p
    fn = api.CryptUnprotectData if open_record else api.CryptProtectData
    fn.argtypes = [
        c.POINTER(Blob),
        c.c_void_p,
        c.c_void_p,
        c.c_void_p,
        c.c_void_p,
        c.c_uint32,
        c.POINTER(Blob),
    ]
    source = c.create_string_buffer(data)
    raw = Blob(len(data), c.addressof(source))
    out = Blob()
    try:
        if (
            not fn(c.byref(raw), None, None, None, None, 1, c.byref(out))
            or not 1 <= out.size <= 2048
        ):
            raise Denied()
        return c.string_at(out.data, out.size)
    finally:
        c.memset(source, 0, len(source))
        if out.data:
            c.memset(out.data, 0, out.size)
            free(out.data)


class Vault:
    def __init__(self, slot=SLOT):
        self.slot = slot
        self.store = Native()
        self.lock = RLock()
        self.leases = {}
        self.closed = False

    def _record(self):
        if self.closed:
            raise Denied()
        payload = self.store.get(self.slot)
        if payload is None:
            return None
        plain = protect(payload, open_record=True)
        prefix = BINDING + self.slot.bytes
        if not plain.startswith(prefix) or len(plain) != len(prefix) + 56:
            raise Denied()
        return struct.unpack(">Q16s32s", plain[len(prefix) :])

    def current(self):
        with self.lock:
            result = self._record()
            return result[:2] if result else None

    def rotate(self, expected):
        with self.lock:
            if self.current() != expected:
                raise Denied()
            self.leases.clear()
            new = ((expected[0] if expected else 0) + 1, secrets.token_bytes(16))
            payload = protect(
                BINDING + self.slot.bytes + struct.pack(">Q16s32s", *new, secrets.token_bytes(32))
            )
            self.store.put(self.slot, payload)
            if self.current() != new:
                raise Denied()
            return new

    def lease(self, ref, purpose):
        with self.lock:
            if not ref or purpose != "synthetic-check" or self.current() != ref:
                raise Denied()
            ticket = object()
            self.leases.clear()
            self.leases[ticket] = (ref, monotonic() + 30)
            return ticket

    def check(self, ticket):
        with self.lock:
            item = self.leases.pop(ticket, None)
            record = self._record()
            if not item or not record or item[0] != record[:2] or monotonic() >= item[1]:
                raise Denied()
            # Only the fixed offline connector can consume this generation.
            return len(record[2]) == 32

    def delete(self, ref):
        with self.lock:
            if not ref or self.current() != ref:
                raise Denied()
            self.leases.clear()
            self.store.remove(self.slot)
            if self.current() is not None:
                raise Denied()

    def close(self):
        with self.lock:
            self.closed = True
            self.leases.clear()
