"""The IDE's options (Tools > Options..., or Preferences... on a Mac): the code font, the
indent width and the color theme. They're your own, for all your projects, kept in
your user settings (see readymade.usersettings):

    "code-font": "Consolas, 11"    ("" for the system's usual fixed-width font)
    "indent-width": 4              (spaces for Tab; generated handlers always use 4)
    "theme": "system"              (light or dark as the system is; or "light" or "dark")
    "break-on-errors": true        (an error in an event handler pauses the program there)
    "break-on-all-errors": false   (also where an error is raised, even if a try catches it)
"""

from __future__ import annotations

import tkinter as tk
import weakref
from tkinter import font as tkfont
from tkinter import ttk

from readymade import appearance, darktheme, systemtheme, usersettings
from readymade.ide import helptext, themes, tooltips
from readymade.ide.dialog import Dialog
from readymade.protocol import Cmd
from readymade.scaling import px

CODE_FONT = "ReadymadeCode"  # the named font code shows in; changing it changes every place at once
INDENTS = (2, 4, 8)


def code_font():
    """The code font option, like "Consolas, 11"; "" for the usual."""
    try:
        return appearance.format_font(usersettings.get("code-font", ""))
    except ValueError:
        return ""


def indent_width():
    width = usersettings.get("indent-width", 4)
    return width if width in INDENTS else 4


def break_on_errors():
    return usersettings.get("break-on-errors", True) is not False


def break_on_all_errors():
    return break_on_errors() and usersettings.get("break-on-all-errors", False) is True


_system_dark = False  # as check_system() last found it (theme() is called too often to ask each time)


def theme_choice():
    """The theme option: "system", "light" or "dark"."""
    choice = usersettings.get("theme", "system")
    return choice if choice in ("system", *themes.THEMES) else "light"


def theme():
    """The theme to show: the one chosen, or the system's."""
    choice = theme_choice()
    if choice == "system":
        return themes.DARK if _system_dark else themes.LIGHT
    return themes.THEMES[choice]


def check_system(app):
    """See whether the system is light or dark now. True if that changes the IDE's theme (apply() shows it)."""
    global _system_dark
    before = theme()
    _system_dark = systemtheme.is_dark(app.root)
    return theme() is not before


def follow_system(app):
    """Change the IDE's theme if the system's has changed, and it's the one to show."""
    if check_system(app):
        apply(app)


def ensure_code_font(widget):
    """Make the named code font (once per Tk), from the option. Returns its name."""
    if CODE_FONT not in widget.tk.splitlist(widget.tk.call("font", "names")):
        widget.tk.call("font", "create", CODE_FONT, *_font_options(widget))
    return CODE_FONT


def _font_options(widget):
    usual = tkfont.nametofont("TkFixedFont", root=widget).actual()
    family, size, styles = appearance.parse_font(code_font())
    return ("-family", family or usual["family"], "-size", size or usual["size"],
            "-weight", "bold" if "bold" in styles else "normal",
            "-slant", "italic" if "italic" in styles else "roman")


def apply(app):
    """Put the options into effect in the running IDE: fonts, indents and colors change at once."""
    from readymade.ide import codeview

    ensure_code_font(app.root)
    app.root.tk.call("font", "configure", CODE_FONT, *_font_options(app.root))
    codeview.set_indent(indent_width())
    chosen = theme()
    apply_chrome(app, chosen.chrome)
    for editor in app.editors:
        editor.code.apply_theme(chosen)
    for panel in (app.immediate, app.help, app.problems, app.locals, app.watches_panel, app.call_stack,
                  app.breakpoints_panel):
        panel.apply_theme(chosen)


DARK_TTK = darktheme.DARK_TTK  # the ttk theme of the Dark option; Light is the IDE's usual one (clam)


def apply_chrome(app, chrome):
    """Color the IDE around the code: chrome's colors, or with None the usual look."""
    style = ttk.Style(app.root)
    if chrome is None:
        style.theme_use(app.light_theme)
    else:
        if DARK_TTK not in style.theme_names():
            _create_dark_theme(style, chrome, app.light_theme)
        style.theme_use(DARK_TTK)
    _style_own(style, chrome)
    window = style.lookup(".", "background")
    app.root.configure(background=window)
    app.root.option_add("*Toplevel.background", window)  # dialogs opened later
    app.toolbox.apply_chrome(chrome)
    app.properties.apply_chrome(chrome)
    for editor in app.editors:
        surface = editor.surface
        if surface is not None:
            surface.apply_chrome(chrome)
    color_menus(app.root.nametowidget(app.root["menu"]), chrome)
    for menu in (app.explorer.menu, app.explorer.python_menu, app.explorer.icon_menu, app.explorer.libraries_menu,
                 app.explorer.files_menu, app.watches_panel.menu, app.breakpoints_panel.menu):
        color_menus(menu, chrome)
    darktheme.title_bar(app.root, chrome is not None)


def _style_own(style, chrome):
    """readymade's own ttk styles, which each theme needs (a theme keeps its own styles)."""
    style.configure("Dots.TButton", padding=px(2, 0))
    style.configure("Note.TLabel", foreground=chrome.note if chrome else "gray40")


# The form's ttk controls in the designer keep the light look (their Preview. styles): they show
# the running program, not the IDE.
_PREVIEWED = ("TCombobox", "TSpinbox", "Horizontal.TScrollbar", "Vertical.TScrollbar", "Horizontal.TScale",
              "Vertical.TScale", "Horizontal.TProgressbar", "Vertical.TProgressbar", "TNotebook", "TNotebook.Tab",
              "Treeview", "Treeview.Heading", "Toolbutton")
_PREVIEW_COLORS = ("background", "foreground", "fieldbackground", "troughcolor", "bordercolor", "lightcolor",
                   "darkcolor", "arrowcolor", "insertcolor")
_ELEMENT_DEFAULTS = {"fieldbackground": "white", "arrowcolor": "black", "insertcolor": "black"}  # (unset in clam's styles)


def _create_dark_theme(style, c, light):
    previews = {f"Preview.{name}": {"configure": {key: value for key in _PREVIEW_COLORS
                                                  if (value := str(style.lookup(name, key)) or _ELEMENT_DEFAULTS.get(key))},
                                    "map": style.map(name) or {}}
                for name in _PREVIEWED}  # (the light theme is the one in use here)
    previews["Preview.TNotebook"]["configure"]["padding"] = 0  # (a TabStrip's pages: none, as when it runs)
    darktheme.create(style, c, light, previews)


_usual_menu_colors: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # menu -> its colors before Dark


def color_menus(menu, chrome):
    """Color a menu and its submenus, where the system lets Tk: all of them on Linux, and on Windows
    all but the menu bar itself (Tk's 9.1 branch has a fix, bug 11bd4a, that should color it too).
    macOS draws its own."""
    if menu not in _usual_menu_colors:
        _usual_menu_colors[menu] = {key: menu.cget(key) for key in
                                    ("background", "foreground", "activebackground", "activeforeground", "disabledforeground",
                                     "selectcolor")}
    colors = _usual_menu_colors[menu] if chrome is None else {
        "background": chrome.window, "foreground": chrome.text, "activebackground": chrome.selection,
        "activeforeground": chrome.text, "disabledforeground": chrome.disabled, "selectcolor": chrome.text}
    menu.configure(**colors)
    for child in menu.children.values():  # (not by its entries: menubar.py takes off submenus that can't be used)
        color_menus(child, chrome)


class OptionsDialog(Dialog):
    """Tools > Options...: choose the code font, indent width, theme and whether to break on
    errors. OK saves and applies them."""

    def __init__(self, app):
        super().__init__(app, "Options")
        self.font = tk.StringVar(self, code_font())
        self.indent = tk.StringVar(self, str(indent_width()))
        self.theme = tk.StringVar(self, theme_choice())
        self.break_on_errors = tk.BooleanVar(self, break_on_errors())
        self.break_on_all = tk.BooleanVar(self, usersettings.get("break-on-all-errors", False) is True)

        body = self.body
        ttk.Label(body, text="Code font:").grid(row=0, column=0, sticky="w", pady=px(4))
        shown = ttk.Label(body, width=28, relief="sunken", padding=px(4, 1))
        shown.grid(row=0, column=1, sticky="w", padx=px(8, 4))
        self.font.trace_add("write", lambda *_: shown.configure(text=self.font.get() or "(the usual)"))
        shown.configure(text=self.font.get() or "(the usual)")
        ttk.Button(body, text="...", width=3, command=self._choose_font).grid(row=0, column=2)
        ttk.Button(body, text="Usual", command=lambda: self.font.set("")).grid(row=0, column=3, padx=px(4, 0))
        ttk.Label(body, text="Indent:").grid(row=1, column=0, sticky="w", pady=px(4))
        indent = ttk.Frame(body)
        indent.grid(row=1, column=1, columnspan=3, sticky="w", padx=px(8, 0))
        ttk.Combobox(indent, textvariable=self.indent, values=[str(n) for n in INDENTS], state="readonly",
                     width=4).pack(side=tk.LEFT)
        ttk.Label(indent, text="spaces").pack(side=tk.LEFT, padx=px(4, 0))
        ttk.Label(body, text="Theme:").grid(row=2, column=0, sticky="w", pady=px(4))
        choices = ttk.Frame(body)
        choices.grid(row=2, column=1, columnspan=3, sticky="w", padx=px(8, 0))
        for name, label in (("system", "System"), ("light", "Light"), ("dark", "Dark")):
            ttk.Radiobutton(choices, text=label, value=name, variable=self.theme).pack(side=tk.LEFT, padx=px(0, 8))
        errors = ttk.Checkbutton(body, text="Break on errors in event handlers (when run from here)",
                                 variable=self.break_on_errors, command=self._errors_chosen)
        errors.grid(row=3, column=0, columnspan=4, sticky="w", pady=px(4, 0))
        tooltips.tip(errors, "When an event handler fails, the program pauses at the line that failed, with its "
                             "variables in Locals (instead of only printing the error)")
        self.all_errors = ttk.Checkbutton(
            body, text="Also where an error is raised, even if a try catches it (slower)", variable=self.break_on_all)
        self.all_errors.grid(row=4, column=0, columnspan=4, sticky="w", padx=px(20, 0), pady=px(2, 4))
        tooltips.tip(self.all_errors, "Pause as soon as an error is raised in your code, before a try catches it: "
                                      "for errors a try is hiding. It watches every line, so it's slower.")
        self._errors_chosen()
        ttk.Label(body, text="These are yours, for all your projects.", style="Note.TLabel").grid(
            row=5, column=0, columnspan=4, sticky="w", pady=px(8, 0))
        self.add_buttons(help=lambda: helptext.dialog("options"))

    def _errors_chosen(self):
        self.all_errors.configure(state="normal" if self.break_on_errors.get() else "disabled")

    def _choose_font(self):
        from readymade.dialogs import FontChooser

        chosen = FontChooser.ask(self, self.font.get(), title="Code Font")
        if chosen is not None:
            self.font.set(chosen)

    def ok(self):
        usersettings.set("code-font", self.font.get())
        usersettings.set("indent-width", int(self.indent.get()))
        usersettings.set("theme", self.theme.get())
        usersettings.set("break-on-errors", self.break_on_errors.get())
        usersettings.set("break-on-all-errors", self.break_on_all.get())
        apply(self.app)
        if self.app.session is not None:  # the running program too
            self.app.session.send(cmd=Cmd.BREAK_ON_ERRORS, on=self.break_on_errors.get(), all=break_on_all_errors())
        self.destroy()
