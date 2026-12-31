"""Scrolling with the mouse wheel or a trackpad, which each system's Tk reports its own way."""

from __future__ import annotations

import sys
import tkinter as tk

from readymade.scaling import px

_OLD = tk.TkVersion < 8.7  # (Tk 8; 8.7 was Tk 9's trial version)
# Tk 8 has buttons 4 and 5 for the wheel on Linux, and Tk 9 its own event for a Mac's trackpad.
_BUTTONS = ("<Button-4>", "<Button-5>") if _OLD and sys.platform not in ("win32", "darwin") else ()
SEQUENCES = ("<MouseWheel>", *_BUTTONS, *(() if _OLD else ("<TouchpadScroll>",)))


def on_scroll(bind, scroll, notch=48):
    """Call scroll(across, down), in pixels, when the wheel turns (a notch is so many units; with
    Shift, sideways) or fingers move on a trackpad. bind(sequence, function) makes each binding.
    Nothing else gets the event."""
    def wheel(e):
        if e.num in (4, 5):
            notches = -1 if e.num == 4 else 1
        else:  # (a notch is 120, but on a Mac with Tk 8, 1 or so)
            notches = -e.delta / (1 if _OLD and sys.platform == "darwin" else 120)
        amount = notches * px(notch)
        scroll(*((amount, 0) if e.state & 0x1 else (0, amount)))
        return "break"

    def trackpad(e):
        across, down = trackpad_deltas(e.delta)
        scroll(-across, -down)
        return "break"

    for sequence in SEQUENCES:
        bind(sequence, trackpad if sequence == "<TouchpadScroll>" else wheel)


def trackpad_deltas(delta):
    """A <TouchpadScroll>'s pixels, (across, down), which it has in one number: 16 bits each."""
    down = delta & 0xFFFF
    return delta >> 16, down - 0x10000 if down & 0x8000 else down


def scroll_canvas(canvas, down):
    """Scroll a Canvas by so many pixels."""
    height = float(canvas.tk.splitlist(canvas.cget("scrollregion"))[3])
    canvas.yview_moveto(max(0, canvas.canvasy(0) + down) / height)
