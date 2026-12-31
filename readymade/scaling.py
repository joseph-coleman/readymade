"""Sizes on high-DPI screens. Forms, controls and mouse positions are in units of 1/96 inch: a
pixel of an ordinary screen. On one set to 150%, each is 1.5 of the screen's own pixels. The
rest of readymade keeps to units, and turns them into pixels (or back) here, just where it
talks to Tk; `widget` and `root` are Tk's own, in pixels.

The scale is the screen's own, unless the environment variable READYMADE_SCALE has a number: 1
turns all this off (Windows then stretches the program's windows, as it did before), and others,
like 1.5, are for trying sizes out (Tk's fonts stay as they are).
"""

from __future__ import annotations

import math
import os
import sys
import tkinter as tk
from tkinter import ttk

factor = 1  # the screen's pixels in a unit


def before_window():
    """Before the program's first window: tell Windows not to stretch its windows."""
    if sys.platform != "win32" or not _automatic():
        return
    import ctypes

    try:
        user32 = ctypes.WinDLL("user32")
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-2))  # DPI_AWARENESS_CONTEXT_SYSTEM_AWARE
    except (AttributeError, OSError):
        pass  # (an older Windows: stretched, as before)


def after_window(root):
    """The first window is made, so Tk knows the screen: find the scale."""
    global factor
    factor = _measured(root) if _automatic() else _asked()
    fit_trees(root)


def fit_trees(root):
    """Rows as tall as they should be in the ttk theme in use (each has its own). Tk 9 fits them
    to the font; Tk 8's are 20 pixels."""
    if factor != 1 and tk.TkVersion < 8.7:
        ttk.Style(root).configure("Treeview", rowheight=px(20), indent=px(20))


def _automatic():
    return os.environ.get("READYMADE_SCALE", "").strip().lower() in ("", "auto")


def _asked():
    try:
        asked = float(os.environ.get("READYMADE_SCALE", ""))
    except ValueError:
        return 1
    return _tidy(asked) if math.isfinite(asked) else 1


def _measured(root):
    system = root.tk.call("tk", "windowingsystem")
    if system == "aqua" or (system == "x11" and tk.TkVersion < 8.7):
        return 1  # (a Mac scales everything itself; Tk 8's own fonts on Linux don't follow the screen)
    scale = root.winfo_fpixels("1i") / 96
    return _tidy(round(scale * 4) / 4 if system == "x11" else scale)  # (some X servers say 100 dpi for a usual screen)


def _tidy(scale):
    """To the nearest 5% (Tk's figure is a little off), and never smaller than life."""
    scale = max(1, round(scale * 20) / 20)
    return int(scale) if scale == int(scale) else scale


def px(units, *more):
    """Units as whole pixels: a number, or for several (like padx=px(4, 0)) a tuple of them."""
    if more:
        return tuple(px(each) for each in (units, *more))
    return units if factor == 1 else math.floor(units * factor + 0.5)


def exact(units):
    """Units as pixels, fractions and all (a Canvas's shapes can have them)."""
    return units if factor == 1 else units * factor


def line(units):
    """A line's thickness in pixels: at least one, unless it's 0."""
    return max(1, px(units)) if units else 0


def units(pixels):
    """Pixels as units, fractions and all."""
    return pixels if factor == 1 else round(pixels / factor, 6)


def whole(pixels):
    """The unit a pixel is in (where the mouse is, say)."""
    return pixels if factor == 1 else math.floor(pixels / factor)


def bare(rect):
    """box(), as (width, height) only."""
    return box(rect)[2:]


def box(rect):
    """(left, top, width, height) in whole pixels. Its edges are what's rounded, so controls
    side by side still touch, with no gap or overlap."""
    if factor == 1:
        return tuple(rect)
    left, top, width, height = rect
    x, y = px(left), px(top)
    return x, y, max(1, px(left + width) - x), max(1, px(top + height) - y)
