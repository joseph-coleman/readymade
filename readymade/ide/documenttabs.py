"""The tabs of the open documents. Each has an × that closes it; so does a middle click (not on a
Mac), and a right-click offers Close and Close Others."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from readymade.ide import options
from readymade.menus import context_clicks, later
from readymade.scaling import px

_GRAY = "#888888"  # (seen on light and dark tabs)


class DocumentTabs(ttk.Notebook):
    """on_close(frames) closes the documents of those tabs."""

    def __init__(self, master, on_close):
        super().__init__(master)
        self.on_close = on_close
        self.menu = None
        self.cross = _cross(self)
        self._pressed = None  # the tab whose × the mouse went down on
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Button-2>", self._middle)
        for sequence in context_clicks(self):  # (on a Mac button 2 can be the right one, so it's the menu there)
            self.bind(sequence, self._right)

    def add_document(self, frame, text):
        self.add(frame, text=text, image=self.cross, compound="right")

    def tab_at(self, x, y):
        """The number of the tab at a place, or None."""
        try:
            found = self.index(f"@{x},{y}")
        except tk.TclError:
            return None
        return found if isinstance(found, int) else None  # ("" for none)

    def cross_at(self, x, y):
        """The number of the tab whose × is at a place, or None."""
        tab = self.tab_at(x, y)
        if tab is None:
            return None
        reach = self.cross.width() + px(10)  # (the × and the tab's own edge)
        return tab if self.tab_at(x + reach, y) != tab else None

    def _press(self, e):
        self._pressed = self.cross_at(e.x, e.y)
        return None if self._pressed is None else "break"  # (closing a tab doesn't show it first)

    def _release(self, e):
        pressed, self._pressed = self._pressed, None
        if pressed is not None and self.cross_at(e.x, e.y) == pressed:
            self._close([pressed])

    def _middle(self, e):
        tab = self.tab_at(e.x, e.y)
        if tab is not None:
            self._close([tab])

    def _right(self, e):
        tab = self.tab_at(e.x, e.y)
        if tab is None:
            return
        self.build_menu(tab).tk_popup(e.x_root, e.y_root)

    def build_menu(self, tab):
        if self.menu is None:
            self.menu = tk.Menu(self, tearoff=False)
        self.menu.delete(0, tk.END)
        others = [i for i in range(self.index("end")) if i != tab]
        self.menu.add_command(label="Close", command=later(self, lambda: self._close([tab])))
        self.menu.add_command(label="Close Others", command=later(self, lambda: self._close(others)),
                              state="normal" if others else "disabled")
        options.color_menus(self.menu, options.theme().chrome)
        return self.menu

    def _close(self, tabs):
        frames = self.tabs()
        self.on_close([self.nametowidget(frames[tab]) for tab in tabs])


def _cross(master):
    """The ×, sized for the screen."""
    size = max(8, round(master.winfo_fpixels("6p")))
    thick = max(1, size // 8)
    image = tk.PhotoImage(master=master, width=size, height=size)
    for i in range(size):
        for x in (i, size - 1 - i):
            left = min(x, size - 1 - thick)
            image.put(_GRAY, to=(left, i, left + thick + 1, i + 1))
    return image
