"""One isolated directory, one outstanding notification per controlled creation."""

import ctypes as c
import struct
from contextlib import contextmanager

from native import D, P, bind, checked, close, handle, kernel, require, w


class Overlapped(c.Structure):
    _fields_ = [("internal", P), ("high", P), ("offset", D), ("high_offset", D), ("event", P)]


create_event = bind(kernel, "CreateEventW", P, P, w.BOOL, w.BOOL, P)
read_changes = bind(kernel, "ReadDirectoryChangesW", w.BOOL, P, P, D, w.BOOL, D, P, P, P)
wait = bind(kernel, "WaitForSingleObject", D, P, D)
cancel = bind(kernel, "CancelIoEx", w.BOOL, P, P)
complete = bind(kernel, "GetOverlappedResult", w.BOOL, P, P, P, w.BOOL)


def decode(data):
    records = []
    offset = 0
    while True:
        require(offset + 12 <= len(data), "LOST_OR_TRUNCATED")
        step, action, size = struct.unpack_from("<III", data, offset)
        end = offset + 12 + size
        require(size > 0 and size % 2 == 0 and end <= len(data), "BAD_NAME")
        records.append((action, data[offset + 12 : end].decode("utf-16-le")))
        if not step:
            return records
        require(step >= 12 + size and step % 4 == 0, "BAD_OFFSET")
        offset += step


@contextmanager
def observe_add(directory, leaf):
    # LIST_DIRECTORY, overlapped + backup semantics. No subtree or global tracing.
    with handle(directory, access=1, share=3, flags=0x42000000) as h:
        event = checked(create_event(None, True, False, None))
        operation = Overlapped(event=event)
        buf = (D * 4096)()
        count = D()
        pending = False
        try:
            checked(read_changes(h, buf, c.sizeof(buf), False, 1, None, c.byref(operation), None))
            pending = True
            yield
            require(wait(event, 5000) == 0, "MISSING_COMPLETION")
            ok = complete(h, c.byref(operation), c.byref(count), False)
            pending = False
            checked(ok)
            require(0 < count.value <= c.sizeof(buf), "EVENT_LOSS")
            require(decode(bytes(buf)[: count.value]) == [(1, leaf)], "UNMATCHED_EVENT")
        finally:
            if pending:
                cancel(h, c.byref(operation))
                # Wait for cancellation or the racing completion before freeing buffers.
                complete(h, c.byref(operation), c.byref(count), True)
            checked(close(event))
