"""Capture only the current Tk window, never the desktop. Windows dev evidence."""

import ctypes as c
import struct
from ctypes import wintypes as w
from pathlib import Path


def capture(root, path):
    root.update()
    root.after(100)
    root.update()
    user = c.WinDLL("user32", use_last_error=True)
    gdi = c.WinDLL("gdi32", use_last_error=True)
    user.GetParent.argtypes = [w.HWND]
    user.GetParent.restype = w.HWND
    hwnd = user.GetParent(root.winfo_id())
    user.GetWindowRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
    bounds = w.RECT()
    if not hwnd or not user.GetWindowRect(hwnd, c.byref(bounds)):
        raise OSError("WINDOW")
    width = bounds.right - bounds.left
    height = bounds.bottom - bounds.top
    if not 1 <= width <= 3000 or not 1 <= height <= 3000:
        raise OSError("SIZE")
    gdi.CreateCompatibleDC.argtypes = [w.HDC]
    gdi.CreateCompatibleDC.restype = w.HDC
    gdi.CreateDIBSection.argtypes = [
        w.HDC,
        c.c_void_p,
        w.UINT,
        c.POINTER(c.c_void_p),
        w.HANDLE,
        w.DWORD,
    ]
    gdi.CreateDIBSection.restype = w.HBITMAP
    gdi.SelectObject.argtypes = [w.HDC, w.HANDLE]
    gdi.SelectObject.restype = w.HANDLE
    gdi.DeleteObject.argtypes = [w.HANDLE]
    gdi.DeleteDC.argtypes = [w.HDC]
    user.PrintWindow.argtypes = [w.HWND, w.HDC, w.UINT]
    dc = gdi.CreateCompatibleDC(None)
    if not dc:
        raise OSError("DC")
    pixels = c.c_void_p()
    header = struct.pack(
        "<IiiHHIIiiII", 40, width, height, 1, 32, 0, width * height * 4, 0, 0, 0, 0
    )
    bitmap = gdi.CreateDIBSection(dc, header, 0, c.byref(pixels), None, 0)
    if not bitmap:
        gdi.DeleteDC(dc)
        raise OSError("BITMAP")
    old = gdi.SelectObject(dc, bitmap)
    try:
        if not old or not user.PrintWindow(hwnd, dc, 2):
            raise OSError("PRINT")
        data = c.string_at(pixels, width * height * 4)
        if len(set(data)) < 4:
            raise OSError("EMPTY")
        Path(path).write_bytes(
            struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54) + header + data
        )
    finally:
        if old:
            gdi.SelectObject(dc, old)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)


def main():
    import tkinter as tk

    from sandiyudha.personal.command import window as compact
    from sandiyudha.personal.desktop import window

    path = Path("docs/reviews/screens")
    path.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    try:
        view, entry, manual, _show = window(root)
        entry.insert(0, "minta vpn selama 4 jam berakhir 3")
        manual()
        capture(root, path / "manual.bmp")

        def children(widget):
            for child in widget.winfo_children():
                yield child
                yield from children(child)

        next(
            w
            for w in children(root)
            if w.winfo_class() == "TButton" and w.cget("text") == "Daily briefing"
        ).invoke()
        capture(root, path / "briefing.bmp")
        view.close()
    finally:
        root.destroy()
    root = tk.Tk()
    try:
        console = compact(root)
        capture(root, path / "command.bmp")
        console.kill()
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
