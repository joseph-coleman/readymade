"""The IDE's own icon, in its title bars, the taskbar and a Mac's Dock, in place of Tk's
feather. (The pictures are made by tools/make_ide_icon.py. A program made with readymade has
its own: see readymade.form.set_app_icon.)"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

ICONS = Path(__file__).resolve().parent / "icons"
SIZES = (256, 128, 64, 48, 40, 32, 24, 20, 16)


def before_window():
    """Before the first window is made: Windows' taskbar shows a program by its own icon, not
    Python's, once it has a name of its own."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("readymade.ide")
    except (AttributeError, OSError):
        pass  # (it's only the icon)


def show(root):
    """Give root, and every window of the IDE after it, the icon."""
    # A Mac uses the first picture only (in the Dock); elsewhere the system picks by size.
    names = ["readymade-mac"] if sys.platform == "darwin" else [f"readymade-{size}" for size in SIZES]
    try:
        root.app_icon = [tk.PhotoImage(master=root, file=ICONS / f"{name}.png") for name in names]
        root.iconphoto(True, *root.app_icon)  # (kept in app_icon: Tk forgets pictures nothing refers to)
    except tk.TclError:
        return
    if sys.platform == "win32":
        root.after_idle(_sharpen, root)


def _sharpen(root):
    """On a high-DPI Windows screen, a taskbar icon with pixels enough: Tk gives Windows one of
    32 pixels, which it would stretch."""
    try:
        root.update_idletasks()  # (so it has its window)
        window = int(root.wm_frame(), 16)
        for which, icon in enumerate(_windows_icons()):  # (WM_SETICON's 0 is the small one, 1 the big)
            if icon:
                _user32().SendMessageW(window, 0x0080, which, icon)
    except (AttributeError, OSError, ValueError, tk.TclError):
        pass  # (Tk's does)


def _user32():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadImageW.argtypes = (wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                                  wintypes.UINT)
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32.GetDC.restype, user32.GetDC.argtypes = wintypes.HDC, (wintypes.HWND,)
    user32.ReleaseDC.argtypes = (wintypes.HWND, wintypes.HDC)
    return user32


def _windows_icons(scale=None):
    """The small and the big icon (handles), as big as the screen shows them."""
    user32 = _user32()
    scale = scale or _hidden_scale(user32)
    return [user32.LoadImageW(None, str(ICONS / "readymade.ico"), 1, size, size, 0x0010)  # (an icon, from a file)
            for size in (round(user32.GetSystemMetrics(metric) * scale) for metric in (49, 11))]


def _hidden_scale(user32):
    """How much Windows stretches this program's windows (1.5 at 150%), which it hides from a
    program that hasn't said it knows of high-DPI screens, as Python hasn't."""
    import ctypes
    from ctypes import wintypes

    gdi32 = ctypes.WinDLL("gdi32")
    gdi32.GetDeviceCaps.argtypes = (wintypes.HDC, ctypes.c_int)
    screen = user32.GetDC(None)
    try:
        return max(gdi32.GetDeviceCaps(screen, 118) / gdi32.GetDeviceCaps(screen, 8), 1)  # (real width / as told)
    finally:
        user32.ReleaseDC(None, screen)
