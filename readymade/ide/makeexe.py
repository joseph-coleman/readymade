"""File > Make EXE...: the program's details, then Make (see readymade.package)."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

from readymade import package, pictures
from readymade.ide import helptext
from readymade.ide.dialog import Dialog
from readymade.ide.tooltips import tip
from readymade.scaling import px


_DATABASE_MODES = {
    "editable": "goes in, with its rows as they are now; each user works on a copy of their own",
    "readonly": "goes in, with its rows as they are now; it's only read",
    "columns": "doesn't go in (only its columns are used)"}


def databases_note(databases):
    """What becomes of the databases the DataTables use (package.databases()), a line each."""
    return "\n".join(f"{file} ({', '.join(tables)}) {_DATABASE_MODES.get(mode, mode)}." for file, mode, tables in databases)


class MakeExeDialog(Dialog):
    """The name, version and details of the program to make, one file or one folder, and
    license notices. Make saves them (in pyproject.toml, for next time) and calls on_make()."""

    def __init__(self, app, on_make):
        super().__init__(app, "Make EXE")
        self.on_make = on_make
        d = package.details(app.project)
        self.fields = {key: tk.StringVar(self, d[key]) for key in ("name", "version", "company", "description",
                                                                   "copyright")}
        self.one_folder = tk.BooleanVar(self, d["one_folder"])
        self.notices = tk.BooleanVar(self, d["notices"])

        body = self.body
        first = None
        for row, (key, label) in enumerate((("name", "Program name:"), ("version", "Version:"),
                                            ("company", "Company:"), ("description", "Description:"),
                                            ("copyright", "Copyright:"))):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", pady=px(2))
            entry = ttk.Entry(body, textvariable=self.fields[key], width=40)
            entry.grid(row=row, column=1, sticky="we", padx=px(8, 0), pady=px(2))
            first = first or entry
        where = ("A Mac's Get Info shows the version and copyright; the company and description\n"
                 "are for Windows, which shows them all in the program's Properties."
                 if sys.platform == "darwin" else "Windows shows these in the program's Properties.")
        ttk.Label(body, text=where, style="Note.TLabel").grid(row=5, column=1, sticky="w", padx=px(8, 0))
        self.icon = app.project.setting("icon") or None  # as chosen here (saved with Make)
        ttk.Label(body, text="Icon:").grid(row=6, column=0, sticky="w", pady=px(8, 0))
        icon = ttk.Frame(body)
        icon.grid(row=6, column=1, sticky="we", padx=px(8, 0), pady=px(8, 0))
        self.preview = ttk.Label(icon)
        self.preview.pack(side=tk.LEFT)
        self.icon_said = ttk.Label(icon, width=24)
        self.icon_said.pack(side=tk.LEFT, padx=px(8), fill=tk.X, expand=True)
        choose = ttk.Button(icon, text="Choose...", command=self.choose_icon)
        choose.pack(side=tk.LEFT)
        tip(choose, "A picture for the program's file and its windows: a square .png, 256 pixels or more, is best")
        self.remove = ttk.Button(icon, text="Remove", command=lambda: self.show_icon(None))
        self.remove.pack(side=tk.LEFT, padx=px(4, 0))
        self.show_icon(self.icon)
        kind = ttk.LabelFrame(body, text="Make it as", padding=px(8))
        kind.grid(row=7, column=0, columnspan=2, sticky="we", pady=px(10, 0))
        if sys.platform == "darwin":
            ttk.Label(kind, text="An .app (on a Mac, a program is always one).").pack(anchor="w")
        else:
            for text, value, said in (
                    ("One file, easy to hand to people", False,
                     "A single program file. It starts a little slower, as it unpacks itself each time."),
                    ("One folder with the program and what it needs (it starts quicker)", True,
                     "The program with its parts beside it, in a folder: hand people the whole folder.")):
                choice = ttk.Radiobutton(kind, text=text, value=value, variable=self.one_folder)
                choice.pack(anchor="w")
                tip(choice, said)
        notices = ttk.Checkbutton(body, text="Put LICENSES.txt beside it: the notices of Python, readymade and the\n"
                                             "libraries it carries, which their licenses ask to come along",
                                  variable=self.notices)
        notices.grid(row=8, column=0, columnspan=2, sticky="w", pady=px(10, 0))
        tip(notices, "Their licenses (MIT, BSD, the PSF's) ask for their notices to come along when you give the "
                     "program to others: this gathers them in one file")
        said = databases_note(package.databases(app.project))
        if said:
            self.databases = ttk.LabelFrame(body, text="Databases", padding=px(8))
            self.databases.grid(row=9, column=0, columnspan=2, sticky="we", pady=px(10, 0))
            ttk.Label(self.databases, text=said, wraplength=px(430), justify="left").pack(anchor="w")
        self.note = ttk.Label(body, style="Note.TLabel", wraplength=px(440))
        self.note.grid(row=10, column=0, columnspan=2, sticky="w", pady=px(8, 0))
        self.add_buttons(ok="Make", help=lambda: helptext.dialog("make exe"))
        first.focus_set()

    def choose_icon(self):
        path = self.app.files.ask_icon(self)
        if path:
            self.show_icon(path)

    def show_icon(self, path):
        """Take path as the icon (None: readymade's plain one), and show it."""
        self.icon = path
        said = path or "(plain)"
        try:
            file = self.app.project.folder / path if path else package.PLAIN_ICONS / "program-32.png"
            self._photo = pictures.load(file, (32, 32), keep_shape=True, master=self)[0]
        except (OSError, tk.TclError):
            self._photo, said = "", f"{path} (can't be shown here)"
        self.preview.configure(image=self._photo)
        self.icon_said.configure(text=said)
        self.remove.configure(state=tk.NORMAL if path else tk.DISABLED)

    def chosen(self):
        return {**{key: var.get().strip() for key, var in self.fields.items()},
                "one_folder": self.one_folder.get(), "notices": self.notices.get()}

    def ok(self):
        self.make()

    def make(self):
        chosen = self.chosen()
        try:
            package.check_name(chosen["name"])
        except ValueError as e:
            self.note.configure(text=str(e))
            self.bell()
            return
        package.set_details(self.app.project, chosen)
        if self.icon != (self.app.project.setting("icon") or None):
            self.app.files.set_icon(self.icon)
        self.destroy()
        self.on_make()
