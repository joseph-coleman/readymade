"""The dark look: of the IDE (Tools > Options), and of programs whose project asks for it
(Project > Program Theme).

Tk's own colors stay light on Windows and Linux whatever the system is set to, so there the dark
look is made here: a ttk theme, and usual colors for Tk's other widgets. ttk's look is then drawn
from its clam theme, as Windows' own ignores colors. A Mac has a dark look itself.
"""

from __future__ import annotations

import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from readymade import appearance, scaling, systemtheme
from readymade.scaling import px


@dataclass(frozen=True)
class Chrome:
    """The colors of a dark window: the IDE around its code, or a program."""

    window: str  # panels and dialogs
    text: str
    field: str  # entries, lists, trees
    button: str
    button_active: str
    border: str
    tab: str  # the tabs not showing
    trough: str  # behind scrollbars
    note: str  # quieter text, like a status line
    disabled: str
    selection: str
    workspace: str  # the designer's background, around the form


COLORS = Chrome(window="#252526", text="#cccccc", field="#1e1e1e", button="#3c3c3c", button_active="#505050",
                border="#454545", tab="#2d2d2d", trough="#1e1e1e", note="#9d9d9d", disabled="#6e6e6e",
                selection="#04395e", workspace="#1b1b1b")
ACCENT = "#2f6fd0"  # a chosen day, the table's cell cursor, a progress bar
DARK_TTK = "readymade-dark"  # the ttk theme's name
CHOICES = ("system", "dark")  # a project's theme setting (without one, programs look as they usually do)

active: Chrome | None = None  # the program's colors when it's dark (never set in the IDE)
designed: Chrome | None = None  # the same for the forms in the IDE's designer (see readymade.ide.formlook)
_mac_appearance = ""  # on a Mac: how the program's windows look, from its start ("light" or "dark")


def start(root, choice):
    """Give a program the look its project chose, before any of its forms load. Without a choice
    (None) it's the usual one, which a Mac makes dark by itself while it's set so: then the
    colors here have to suit that."""
    global active, _mac_appearance
    dark = choice == "dark" or (choice == "system" and systemtheme.is_dark(root)) or (
        choice is None and sys.platform == "darwin" and systemtheme.mac_shows_dark(root))
    active = COLORS if dark else None
    if sys.platform == "darwin":  # (each window is told: see window_made)
        _mac_appearance = "dark" if dark else "light"
    elif dark:
        use_clam(root)
        style = ttk.Style(root)
        create(style, COLORS, "clam")
        style.theme_use(DARK_TTK)
        _usual_colors(root, COLORS)


def stop():
    """The program's windows are gone: the next start looks as usual."""
    global active, _mac_appearance
    active, _mac_appearance = None, ""


def window_made(window):
    """A program's window has been made: its title bar (and on a Mac, all of it) goes with the look."""
    if _mac_appearance:
        window.update_idletasks()  # (it has to exist for macOS too: before that, Tk 8.6 and 9.0 ignore this)
        try:
            if tk.TkVersion >= 9.1:
                window.tk.call("wm", "attributes", window, "-appearance", _mac_appearance)
            else:
                name = {"dark": "darkaqua", "light": "aqua"}[_mac_appearance]
                window.tk.call("::tk::unsupported::MacWindowStyle", "appearance", window, name)
        except tk.TclError:
            pass  # (an older macOS, with no dark look)
    elif active is not None and sys.platform == "win32":
        # (Once it's on the screen: Windows' own window, with the title bar, isn't made before.)
        window.bind("<Map>", lambda e: e.widget is window and title_bar(window, True), add="+")


def _usual_colors(root, c):
    """What Tk's own widgets start with. Of two that fit a widget, Tk takes the later."""
    for name, color in usual_colors(c).items():
        root.option_add(f"*{name}", color)


def usual_colors(c):
    """{option: color}, or {"Widget.option": color} for a kind of widget that differs."""
    return {
        "background": c.window, "foreground": c.text, "activeBackground": c.button_active, "activeForeground": c.text,
        "disabledForeground": c.disabled, "highlightBackground": c.window, "highlightColor": c.note,
        "insertBackground": c.text, "selectBackground": c.selection, "selectForeground": c.text,
        "selectColor": c.field, "troughColor": c.trough, "readonlyBackground": c.window, "disabledBackground": c.window,
        "Button.background": c.button, "Scrollbar.background": c.button, "Menu.activeBackground": c.selection,
        "Menu.selectColor": c.text, "Entry.background": c.field, "Spinbox.background": c.field,
        "Text.background": c.field, "Listbox.background": c.field,
    }


def is_light(color):
    """Whether a "#rrggbb" color is light, so black text reads better on it than white."""
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return red * 0.299 + green * 0.587 + blue * 0.114 > 140


def text_on(color):
    """Black or white: whichever can be read on a "#rrggbb" color."""
    return "#000000" if is_light(color) else "#ffffff"


def pressed_shade(color):
    """A "#rrggbb" color a step darker, or a dark one lighter: for a button that's pressed or on."""
    if not is_light(color):
        return appearance.lighter(color)
    return "#" + "".join(f"{round(int(color[i:i + 2], 16) * 0.85):02x}" for i in (1, 3, 5))


# ----- the ttk theme -----

# clam's own sizes in Tk 8, where they're pixels (Tk 9's are in points, so they follow the screen).
_CLAM_SIZES = {
    "TButton": {"padding": (5,)}, "TMenubutton": {"padding": (5,)}, "Toolbutton": {"padding": (2,)},
    "TCheckbutton": {"padding": (2,), "indicatorsize": (10,), "indicatormargin": (1, 1, 4, 1)},
    "TRadiobutton": {"padding": (2,), "indicatorsize": (10,), "indicatormargin": (1, 1, 4, 1)},
    "TCombobox": {"arrowsize": (14,)}, "TSpinbox": {"padding": (2, 0, 10, 0), "arrowsize": (10,)},
    "TScrollbar": {"arrowsize": (14,)}, "TScale": {"arrowsize": (14,), "sliderlength": (30,)},
    "TLabelframe": {"labelmargins": (0, 0, 0, 4)}, "TNotebook.Tab": {"padding": (6, 2, 6, 2)},
    "Sash": {"sashthickness": (6,)}, "Heading": {"padding": (3,)},
    "Item": {"indicatorsize": (12,), "indicatormargins": (2, 2, 4, 2)},
}


def use_clam(root):
    """Use ttk's clam theme, with its sizes to suit the screen. (Dark is made from it.)"""
    style = ttk.Style(root)
    style.theme_use("clam")
    scaling.fit_trees(root)
    if scaling.factor != 1 and tk.TkVersion < 8.7:
        for name, sizes in _CLAM_SIZES.items():
            style.configure(name, **{option: [scaling.px(size) for size in each] for option, each in sizes.items()})


# ttk's standard styles. A new theme takes its parent's drawing but not these styles' settings
# (like the tabs' padding), so the dark theme starts from copies of them.
_STANDARD_STYLES = (
    ".", "TButton", "Toolbutton", "TCheckbutton", "TRadiobutton", "TCombobox", "TEntry", "TSpinbox", "TFrame",
    "TLabel", "TLabelframe", "TLabelframe.Label", "TMenubutton", "TNotebook", "TNotebook.Tab", "TPanedwindow",
    "Sash", "TProgressbar", "TScale", "TScrollbar", "TSeparator", "TSizegrip", "Treeview", "Treeview.Heading",
    "Heading", "Item", "Cell",
)


def create(style, c, light):
    """Make the dark ttk theme, from the one in use (named light)."""
    copied = {name: {"configure": style.configure(name) or {}, "map": style.map(name) or {}}
              for name in _STANDARD_STYLES}
    style.theme_create(DARK_TTK, parent=light, settings=copied)
    pressed = {"lightcolor": [("pressed", c.button_active)], "darkcolor": [("pressed", c.button_active)]}
    indicator = {"configure": {"indicatorbackground": c.field, "indicatorforeground": c.text},
                 "map": {"background": [("active", c.window)],
                         "indicatorbackground": [("pressed", c.button), ("disabled", c.window)]}}
    style.theme_settings(DARK_TTK, {
        ".": {
            "configure": {"background": c.window, "foreground": c.text, "fieldbackground": c.field,
                          "bordercolor": c.border, "lightcolor": c.button, "darkcolor": c.window,
                          "troughcolor": c.trough, "selectbackground": c.selection, "selectforeground": c.text,
                          "insertcolor": c.text, "arrowcolor": c.text, "focuscolor": c.border},
            "map": {"foreground": [("disabled", c.disabled)], "fieldbackground": [("disabled", c.window)],
                    "background": [("disabled", c.window), ("active", c.button_active)],
                    "selectbackground": [("!focus", c.button)], "selectforeground": [("!focus", c.text)]},
        },
        "TButton": {"configure": {"background": c.button},
                    "map": {**pressed, "background": [("disabled", c.window), ("pressed", c.button_active),
                                              ("active", c.button_active)]}},
        "TEntry": {"configure": {"fieldbackground": c.field}, "map": {"fieldbackground": [("disabled", c.window)]}},
        "TCombobox": {"configure": {"fieldbackground": c.field, "background": c.button},
                      "map": {"fieldbackground": [("disabled", c.window), ("readonly", c.field)], "foreground": [("disabled", c.disabled), ("readonly", c.text)],
                              "background": [("active", c.button_active)], "arrowcolor": [("disabled", c.disabled)]}},
        "Treeview": {"configure": {"background": c.field, "fieldbackground": c.field, "foreground": c.text},
                     "map": {"background": [("disabled", c.window), ("selected", c.selection)],
                             "foreground": [("disabled", c.disabled), ("selected", c.text)]}},
        "Treeview.Heading": {"configure": {"background": c.button, "foreground": c.text},
                             "map": {"background": [("active", c.button_active)]}},
        "TNotebook": {"configure": {"background": c.window, "bordercolor": c.border}},
        "TNotebook.Tab": {"configure": {"background": c.tab, "foreground": c.text, "bordercolor": c.border},
                          "map": {"background": [("selected", c.window), ("active", c.button_active)],
                                  "lightcolor": [("selected", c.button), ("!selected", c.tab)]}},
        "TScrollbar": {"configure": {"background": c.button, "troughcolor": c.trough, "bordercolor": c.border},
                       "map": {"background": [("active", c.button_active)]}},
        "TCheckbutton": indicator,
        "TRadiobutton": indicator,
        "Toolbutton": {"map": {**pressed, "background": [("disabled", c.window), ("pressed", c.button_active),
                                                         ("selected", c.button_active), ("active", c.button)]}},
        "TSpinbox": {"map": {"background": [("active", c.window)],  # (it shows under the field of a tall one)
                             "fieldbackground": [("disabled", c.window)],  # (Tk 9.1's clam has its own, for entries too)
                             "arrowcolor": [("disabled", c.disabled)]}},
        "TScale": {"configure": {"background": c.button}, "map": {"background": [("active", c.button_active)]}},
        "TProgressbar": {"configure": {"background": ACCENT, "lightcolor": ACCENT, "darkcolor": ACCENT}},
    })


# ----- the title bar -----

def title_bar(window, dark):
    """On Windows 10 and 11, a dark title bar (the system draws it, so Tk's colors can't)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE; 19 before Windows 10 20H1
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)  # redraw the frame (NOMOVE|NOSIZE|NOZORDER|FRAMECHANGED)
    except (AttributeError, OSError):
        pass  # an older Windows: the title bar stays as it is
