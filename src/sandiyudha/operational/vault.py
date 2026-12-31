"""Windows current-user DPAPI self-test. No files or persistent credential records."""

import ctypes
import secrets
import sys
from ctypes import wintypes


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def self_test():
    if sys.platform != "win32":
        return "UNAVAILABLE"
    crypt = ctypes.WinDLL("crypt32", use_last_error=True, winmode=0x800)
    free = ctypes.WinDLL("kernel32", use_last_error=True, winmode=0x800).LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p

    def transform(function, data):
        function.argtypes = [
            ctypes.POINTER(Blob),
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(Blob),
        ]
        function.restype = wintypes.BOOL
        buffer = ctypes.create_string_buffer(data)
        source = Blob(len(data), ctypes.addressof(buffer))
        result = Blob()
        try:
            if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
                raise OSError("DPAPI failure")
            return ctypes.string_at(result.data, result.size)
        finally:
            ctypes.memset(source.data, 0, source.size)
            if result.data:
                ctypes.memset(result.data, 0, result.size)
                free(result.data)

    synthetic = secrets.token_bytes(32)
    protected = transform(crypt.CryptProtectData, synthetic)
    if protected == synthetic or transform(crypt.CryptUnprotectData, protected) != synthetic:
        raise ValueError("DPAPI round trip")
    try:
        transform(crypt.CryptUnprotectData, protected[:-1] + bytes([protected[-1] ^ 1]))
    except OSError:
        return "SYNTHETIC_ROUND_TRIP_AND_TAMPER_DENIAL"
    raise ValueError("DPAPI tamper")
