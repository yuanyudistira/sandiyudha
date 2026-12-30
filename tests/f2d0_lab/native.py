"""Windows x64 lab probes only. No application import or runtime policy."""

import ctypes as c
import hashlib
import os
import struct
import uuid
from contextlib import contextmanager
from ctypes import wintypes as w
from pathlib import Path

P, D, S = c.c_void_p, w.DWORD, w.LPCWSTR
kernel = c.WinDLL("kernel32", use_last_error=True)
adv = c.WinDLL("advapi32", use_last_error=True)
shell = c.WinDLL("shell32", use_last_error=True)
ole = c.WinDLL("ole32", use_last_error=True)


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def checked(ok):
    if not ok:
        raise c.WinError(c.get_last_error())
    return ok


close = bind(kernel, "CloseHandle", w.BOOL, P)
free = bind(kernel, "LocalFree", P, P)
open_file = bind(kernel, "CreateFileW", P, S, D, D, P, D, D, P)
mkdir = bind(kernel, "CreateDirectoryW", w.BOOL, S, P)
info = bind(kernel, "GetFileInformationByHandleEx", w.BOOL, P, D, P, D)
security = bind(adv, "GetSecurityInfo", D, P, D, D, P, P, P, P, P)
parse_sd = bind(adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", w.BOOL, S, D, P, P)
format_sd = bind(adv, "ConvertSecurityDescriptorToStringSecurityDescriptorW", w.BOOL, P, D, D, P, P)
get_token = bind(adv, "OpenProcessToken", w.BOOL, P, D, P)
token_info = bind(adv, "GetTokenInformation", w.BOOL, P, D, P, D, P)
duplicate = bind(adv, "DuplicateToken", w.BOOL, P, D, P)
check_access = bind(adv, "AccessCheck", w.BOOL, P, P, D, P, P, P, P, P)
to_sid = bind(adv, "ConvertSidToStringSidW", w.BOOL, P, P)
known = bind(shell, "SHGetKnownFolderPath", c.c_long, P, D, P, P)
task_free = bind(ole, "CoTaskMemFree", None, P)
READ = 0x120089
ATTR = 0x20080
DIRECTORY = 0x02000000
NO_FOLLOW = 0x00200000


class Attributes(c.Structure):
    _fields_ = [("size", D), ("descriptor", P), ("inherit", w.BOOL)]


@contextmanager
def descriptor(text):
    ptr = P()
    checked(parse_sd(text, 1, c.byref(ptr), None))
    try:
        yield ptr
    finally:
        require(not free(ptr), "FREE_SD")


@contextmanager
def handle(path, access=ATTR, share=7, sd=None, flags=0):
    attrs = Attributes(c.sizeof(Attributes), sd, False) if sd else None
    h = open_file(
        str(path),
        access,
        share,
        c.byref(attrs) if attrs else None,
        1 if attrs else 3,
        NO_FOLLOW | flags,
        None,
    )
    if h == P(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        yield h
    finally:
        checked(close(h))


@contextmanager
def token():
    primary, copy = P(), P()
    checked(get_token(P(-1), 10, c.byref(primary)))
    try:
        checked(duplicate(primary, 2, c.byref(copy)))
        try:
            yield copy
        finally:
            checked(close(copy))
    finally:
        checked(close(primary))


def identity(t):
    buf = c.create_string_buffer(512)
    size = D()
    checked(token_info(t, 1, buf, len(buf), c.byref(size)))
    sid = P()
    checked(to_sid(P.from_buffer(buf), c.byref(sid)))
    try:
        user = c.wstring_at(sid)
    finally:
        require(not free(sid), "FREE_SID")
    elevated = D()
    checked(token_info(t, 20, c.byref(elevated), 4, c.byref(size)))
    require(elevated.value == 0, "ELEVATED")
    return user


def allowed(sd, t, mask):
    mapping = (D * 4)(READ, 0x120116, 0x1200A0, 0x1F01FF)
    privileges = c.create_string_buffer(4096)
    size, granted, status = D(len(privileges)), D(), w.BOOL()
    checked(
        check_access(
            sd, t, mask, mapping, privileges, c.byref(size), c.byref(granted), c.byref(status)
        )
    )
    return bool(status.value) and (granted.value & mask) == mask


def known_local():
    guid = uuid.UUID("F1B32785-6FBA-4FCF-9D55-7B8E7F157091").bytes_le
    ptr = P()
    try:
        require(known(c.create_string_buffer(guid), 0, None, c.byref(ptr)) == 0, "KNOWN_FOLDER")
        return Path(c.wstring_at(ptr))
    finally:
        task_free(ptr)


def file_identity(h):
    key, tag, standard = (c.create_string_buffer(24) for _ in range(3))
    for kind, buf in ((18, key), (9, tag), (1, standard)):
        checked(info(h, kind, buf, len(buf)))
    require(not struct.unpack_from("<I", tag)[0] & 0x400, "REPARSE")
    require(struct.unpack_from("<I", standard, 16)[0] == 1, "LINK_COUNT")
    return hashlib.sha256(key.raw).hexdigest()[:24]


def inspect(h, t):
    sd, text = P(), P()
    result = security(h, 1, 7, None, None, None, None, c.byref(sd))
    if result:
        raise c.WinError(result)
    try:
        checked(format_sd(sd, 1, 7, c.byref(text), None))
        try:
            return file_identity(h), c.wstring_at(text), allowed(sd, t, READ)
        finally:
            require(not free(text), "FREE_TEXT")
    finally:
        require(not free(sd), "FREE_DESCRIPTOR")


def controls():
    require(c.sizeof(P) == 8 and c.sizeof(Attributes) == 24, "ABI")
    with token() as t:
        identity(t)
        for acl, expected in (("(A;;FR;;;WD)", True), ("", False)):
            with descriptor("O:SYG:SYD:P" + acl) as sd:
                require(allowed(sd, t, READ) == expected, "ACCESS_CONTROL")
        for right in (0x40, 0x10000):
            with descriptor(f"O:SYG:SYD:P(A;;0x{right:x};;;WD)") as sd:
                require(allowed(sd, t, right), "RIGHT_MISSING")
                require(not allowed(sd, t, right ^ 0x10040), "RIGHT_CONFLATION")
    require(known_local().is_absolute(), "KNOWN_FOLDER")
    require(os.name == "nt", "PLATFORM")
