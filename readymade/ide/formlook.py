"""The look of the forms in the designer: the one their program will have when it runs.

It's the project's theme (Project > Program Theme), so it can differ from the IDE's own. The
forms are inside the IDE's window, so each kind of widget gets its colors where only the
designer's forms see them: Tk's own widgets from the option database, under the form's class
(FORM_CLASS), and ttk's from the Preview. styles."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

from readymade import darktheme, systemtheme
from readymade.project import ProjectError

FORM_CLASS = "DesignedForm"  # the widget class of the designer's window, which the form is in

# The ttk styles controls use: in the designer, each has its own Preview. one.
_PREVIEWED = ("TCombobox", "TSpinbox", "Horizontal.TScrollbar", "Vertical.TScrollbar", "Horizontal.TScale",
              "Vertical.TScale", "Horizontal.TProgressbar", "Vertical.TProgressbar", "TNotebook", "TNotebook.Tab",
              "Treeview", "Treeview.Heading", "Toolbutton")
_PREVIEW_COLORS = ("background", "foreground", "fieldbackground", "troughcolor", "bordercolor", "lightcolor",
                   "darkcolor", "arrowcolor", "insertcolor", "selectbackground", "selectforeground")
_ELEMENT_DEFAULTS = {"fieldbackground": "white", "arrowcolor": "black", "insertcolor": "black"}  # (unset in clam's styles)

# The Tk widgets forms are made of.
_WIDGETS = (tk.Frame, tk.LabelFrame, tk.Label, tk.Button, tk.Checkbutton, tk.Radiobutton, tk.Entry, tk.Text, tk.Listbox,
            tk.Canvas, tk.Menubutton, tk.Menu, tk.Scrollbar, tk.Scale, tk.Spinbox)


def _wanted(app, system_dark):
    """The dark colors the project's program will have, or None if it'll be light."""
    theme = None
    if app.project is not None:
        try:
            theme = app.project.setting("theme")
        except (OSError, ProjectError):  # (a pyproject.toml being edited, say)
            return darktheme.designed
    if theme == "system":
        dark = system_dark
    elif theme == "dark":
        dark = True
    else:  # the usual look: only a Mac's follows the system
        dark = sys.platform == "darwin" and systemtheme.mac_shows_dark(app.root)
    return darktheme.COLORS if dark else None


def show(app, system_dark, again=False):
    """Draw the open forms in their program's look, if it has changed (or again: the IDE's own
    theme has, and ttk's styles belong to a theme)."""
    look = _wanted(app, system_dark)
    changed = look is not darktheme.designed
    darktheme.designed = look
    if look is not None or getattr(app, "forms_were_dark", False):  # (until then, Tk's own colors are the ones)
        app.forms_were_dark = True
        _color_widgets(app.root, look)
    if not (changed or again):
        return
    _color_styles(app, look)
    for editor in app.editors:
        if editor.surface is not None:
            editor.surface.apply_look()


def _color_widgets(root, look):
    """What Tk's own widgets start with in the designer's forms. (The option database can't forget
    a color, so for the light look they're given Tk's own.)"""
    usual = darktheme.usual_colors(look) if look is not None else {}
    names = {name.split(".")[-1] for name in darktheme.usual_colors(darktheme.COLORS)}
    for make in _WIDGETS:
        sample = make(root)
        kind = sample.winfo_class()
        for name in names:
            if name.lower() not in sample.keys():
                continue
            color = str(sample.configure(name.lower())[3])
            if not (sys.platform == "darwin" and kind == "Button"):  # (a Mac draws those itself, always light)
                color = usual.get(f"{kind}.{name}", usual.get(name, color))
            root.option_add(f"*{FORM_CLASS}*{kind}.{name}", color)
        sample.destroy()


def _color_styles(app, look):
    """Set the Preview. styles, in the ttk theme the IDE is using now."""
    style, light = ttk.Style(app.root), app.light_theme
    ensure_dark_theme(style, light)
    source, other = (light, darktheme.DARK_TTK) if look is None else (darktheme.DARK_TTK, light)
    shown, rest = _in_theme(style, source, lambda: _styles(style)), _in_theme(style, other, lambda: _styles(style))
    for name, (colors, states) in shown.items():
        # (What the other theme has and this one doesn't is set to nothing, or it would show through.)
        style.configure(f"Preview.{name}", **colors)
        style.map(f"Preview.{name}", **{**dict.fromkeys(rest[name][1], []), **states})
    style.configure("Preview.TNotebook", padding=0)  # (a TabStrip's pages: none, as when it runs)


def _styles(style):
    """{style: (its colors, its colors by state)} for those previewed, in the theme being asked."""
    found = {}
    for name in _PREVIEWED:
        colors = {key: value for key in _PREVIEW_COLORS
                  if (value := str(style.lookup(name, key)) or _ELEMENT_DEFAULTS.get(key))}
        parts, states = name.split("."), dict(style.map(".") or {})
        for i in reversed(range(len(parts))):  # (a style has what the ones it's named after have)
            states.update(style.map(".".join(parts[i:])) or {})
        found[name] = colors, states
    return found


def ensure_dark_theme(style, light):
    if darktheme.DARK_TTK not in style.theme_names():
        _in_theme(style, light, lambda: darktheme.create(style, darktheme.COLORS, light))


def _in_theme(style, theme, work):
    """What work() gives when it asks about styles in a theme, without changing to it (which
    would redraw everything)."""
    found = []
    command = style.master.register(lambda: found.append(work()))
    try:
        style.tk.call("ttk::style", "theme", "settings", theme, command)
    finally:
        style.master.deletecommand(command)
    return found[0]
