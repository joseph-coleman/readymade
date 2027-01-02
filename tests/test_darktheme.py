"""Programs that are dark (Project > Program Theme; readymade.darktheme)."""

import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from types import SimpleNamespace

import pytest

from readymade import Form, darktheme, formfile, package, systemtheme
from readymade import form as form_module
from readymade.controls import REGISTRY
from readymade.controls.dates import MonthGrid
from readymade.project import Project

pytestmark = pytest.mark.usefixtures("display")
DARK = darktheme.COLORS
elsewhere = pytest.mark.skipif(sys.platform == "darwin", reason="a Mac draws its own dark look")
YELLOW = "#ffe9a0"


@pytest.fixture
def program(tmp_path, monkeypatch):
    """program(theme, (type, name, container, props), ...): a program's form, in a Tk of its own
    (what a dark one sets up would stay for the tests after it)."""
    monkeypatch.setattr(form_module, "_app", None)
    monkeypatch.setattr(form_module, "_icon", None)

    def make(theme, *controls, **form_props):
        form_module.use_theme(theme)
        design = formfile.FormDesign(name="Form1", width=400, height=300, **form_props)
        for type_name, name, container, props in controls:
            spec = REGISTRY[type_name].new_spec(name, 8, 8, container=container)
            spec.update(props)
            design.controls.append(spec)
        formfile.save(design, tmp_path / "Form1.form")
        form = Form(tmp_path / "Form1.form")
        form.show()
        form.root.update()
        return form

    yield make
    for form in form_module.loaded_forms():
        form.root.destroy()
    if form_module._app is not None:
        form_module._app.destroy()
    darktheme.stop()


def color(widget, option="background"):
    return str(widget.cget(option))


def test_without_a_theme_nothing_changes(program):
    form = program(None, ("TextBox", "TextBox1", None, {}), ("Label", "Label1", None, {"backcolor": YELLOW}))
    assert darktheme.active is None
    plain = tk.Toplevel(form.root)
    assert color(form.root) == color(plain)
    assert color(form.TextBox1.widget) == color(tk.Entry(plain))
    assert color(form.Label1.widget, "foreground") == color(tk.Label(plain), "foreground")
    assert ttk.Style(form.root).theme_use() != darktheme.DARK_TTK


@pytest.mark.parametrize("theme, system, dark", [("system", True, True), ("system", False, False), ("dark", False, True),
                                                 ("purple", True, False)])
def test_when_a_program_is_dark(program, monkeypatch, capsys, theme, system, dark):
    monkeypatch.setattr(systemtheme, "is_dark", lambda root: system)
    form = program(theme)
    assert (darktheme.active is not None) == dark
    if sys.platform != "darwin":
        assert (color(form.root) == DARK.window) == dark
    assert ("purple" in capsys.readouterr().err) == (theme == "purple")


def luminance(widget, name):
    red, green, blue = (value / 65535 for value in widget.winfo_rgb(name))
    return red * 0.299 + green * 0.587 + blue * 0.114


@elsewhere
@pytest.mark.parametrize("kind", [name for name in REGISTRY if name not in ("Canvas", "Timer")])
def test_every_control_is_dark(program, kind):
    form = program("dark", (kind, "It", None, {}))

    def check(widget):
        options = widget.keys()
        if "style" in options:  # (ttk)
            style, name = ttk.Style(widget), widget.cget("style") or widget.winfo_class()
            back = style.lookup(name, "fieldbackground") or style.lookup(name, "background")
            fore = style.lookup(name, "foreground")
        else:
            back, fore = color(widget), color(widget, "foreground") if "foreground" in options else ""
        if widget not in getattr(form.It, "_lines", ()):  # (a table's cell cursor)
            assert luminance(widget, back) < 0.3, (widget, back)
        if fore:
            assert luminance(widget, fore) > 0.7, (widget, fore)
        for child in widget.winfo_children():
            if child.winfo_class() not in ("Toplevel", "ComboboxPopdown"):
                check(child)

    check(form.It.widget)


@elsewhere
def test_chosen_colors_stay_and_can_be_read(program):
    form = program("dark", ("Label", "Own", None, {"backcolor": YELLOW}),
                   ("Label", "Both", None, {"backcolor": YELLOW, "forecolor": "#800000"}),
                   ("Label", "Navy", None, {"backcolor": "#000080"}),
                   ("Frame", "Frame1", None, {"backcolor": YELLOW}), ("Label", "Inside", "Frame1", {}),
                   ("CheckBox", "Tick", "Frame1", {}), ("TextBox", "Box", "Frame1", {}), ("CheckBox", "Plain", None, {}),
                   ("ComboBox", "Combo", None, {"backcolor": YELLOW}), ("Canvas", "Canvas1", None, {}))
    assert (color(form.Own.widget), color(form.Own.widget, "foreground")) == (YELLOW, "#000000")
    assert (color(form.Both.widget), color(form.Both.widget, "foreground")) == (YELLOW, "#800000")
    assert color(form.Navy.widget, "foreground") == "#ffffff"
    assert (color(form.Inside.widget), color(form.Inside.widget, "foreground")) == (YELLOW, "#000000")
    assert color(form.Tick.widget, "selectcolor") == "#ffffff"  # its tick is black
    assert color(form.Plain.widget, "selectcolor") == DARK.field
    assert (color(form.Box.widget), color(form.Box.widget, "foreground")) == (DARK.field, DARK.text)
    assert ttk.Style(form.root).lookup(form.Combo.widget.cget("style"), "foreground") == "#000000"
    assert color(form.Canvas1.widget) == "#ffffff"  # for drawing on

    form.Own.backcolor = ""  # from code: back to the usual
    assert (color(form.Own.widget), color(form.Own.widget, "foreground")) == (DARK.window, DARK.text)
    form.backcolor = YELLOW
    assert color(form.Plain.widget, "foreground") == "#000000"


@elsewhere
def test_what_a_mac_draws_keeps_its_text_color(program, monkeypatch):
    """A Mac ignores the backcolor of its own buttons and fields: text to suit it wouldn't suit them."""
    native = ("Button", "ComboBox", "UpDown", "DatePicker", "TimePicker")
    shown = ("Label", "TextBox", "CheckBox", "ListBox", "Calendar")
    form = program("dark", *((kind, kind + "1", None, {"backcolor": YELLOW}) for kind in native + shown),
                   ("CheckBox", "Toggle", None, {"backcolor": YELLOW, "appearance": "button", "flat": True}))
    assert all(form.controls[kind + "1"]._foreground() == "#000000" for kind in native + shown)
    monkeypatch.setattr(sys, "platform", "darwin")
    assert [kind for kind in native + shown if form.controls[kind + "1"]._foreground() is None] == list(native)
    assert form.Toggle._foreground() is None


@elsewhere
def test_a_macs_drop_downs_can_be_read(program, monkeypatch):
    form = program("dark", ("ComboBox", "Combo", None, {"backcolor": YELLOW}))
    monkeypatch.setattr(sys, "platform", "darwin")
    form.Combo._paint()  # its list is yellow, though its field isn't
    drop = form.root.tk.call("ttk::combobox::PopdownWindow", form.Combo.widget) + ".f.l"
    assert [str(form.root.tk.call(drop, "cget", option)) for option in ("-background", "-foreground")] == [YELLOW, "#000000"]
    month = MonthGrid(form.root)
    month.paint(YELLOW, None)
    assert month.fore == "#000000"


@elsewhere
def test_toggles_show_when_they_are_on(program):
    form = program("dark", ("CheckBox", "Button", None, {"appearance": "button"}),
                   ("CheckBox", "Flat", None, {"appearance": "button", "flat": True}),
                   ("CheckBox", "Yellow", None, {"appearance": "button", "flat": True, "backcolor": YELLOW}))
    assert color(form.Button.widget, "selectcolor") == DARK.button_active
    style = ttk.Style(form.root)

    def back(control, *state):
        return style.lookup(control.widget.cget("style"), "background", state)

    assert (back(form.Flat), back(form.Flat, "selected")) == (DARK.window, DARK.button_active)
    assert back(form.Yellow) == YELLOW and back(form.Yellow, "selected") == darktheme.pressed_shade(YELLOW)
    assert style.lookup(form.Flat.widget.cget("style"), "foreground", ["disabled"]) == DARK.disabled


@elsewhere
def test_a_tables_rows(program):
    form = program("dark", ("DataTable", "Table", None, {"columns": [{"name": "Item"}]}))
    table = form.Table
    for item in "abc":
        table.rows.append([item])
    table.rows[2].backcolor = YELLOW
    form.root.update()
    tree = table._tree
    assert luminance(tree, tree.tag_configure("odd", "background")) < 0.3
    tag = next(tag for tag in tree.item("2", "tags") if YELLOW in tag)
    assert str(tree.tag_configure(tag, "foreground")) == "#000000"


def test_a_macs_windows_are_told(monkeypatch):
    told = []
    made = []  # (until it's made, Tk 8.6 ignores what it's told, without an error)
    window = SimpleNamespace(tk=SimpleNamespace(call=lambda *words: made and told.append(words)),
                             update_idletasks=lambda: made.append(True))
    monkeypatch.setattr(sys, "platform", "darwin")
    try:
        for version, dark in ((8.6, True), (9.1, True), (9.1, False)):
            monkeypatch.setattr(tk, "TkVersion", version)
            monkeypatch.setattr(systemtheme, "is_dark", lambda root, dark=dark: dark)
            darktheme.start(None, "system")
            darktheme.window_made(window)
            made.clear()
    finally:
        darktheme.stop()
    assert told == [("::tk::unsupported::MacWindowStyle", "appearance", window, "darkaqua"),
                    ("wm", "attributes", window, "-appearance", "dark"),
                    ("wm", "attributes", window, "-appearance", "light")]
    darktheme.window_made(window)  # no program started
    assert len(told) == 3


@pytest.mark.parametrize("dark", [True, False])
def test_without_a_theme_a_mac_chooses(monkeypatch, dark):
    """macOS makes such a program dark by itself, so its colors have to suit that."""
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(systemtheme, "mac_shows_dark", lambda root: dark)
    try:
        darktheme.start(None, None)
        assert darktheme.active is (DARK if dark else None)
        assert darktheme._mac_appearance == ("dark" if dark else "light")  # (kept, if the Mac's setting changes)
    finally:
        darktheme.stop()


def test_the_project_setting(tmp_path):
    project = Project.create(tmp_path / "Shop")
    source = package.launcher_source(project, "Form1")  # (said without one too: see darktheme.start)
    assert source.index("use_theme(None)") < source.index("forms.Form1.show()")
    project.set_setting("theme", "system")
    source = package.launcher_source(project, "Form1")
    assert source.index("use_theme('system')") < source.index("forms.Form1.show()")
    compile(source, "launcher", "exec")


@elsewhere
@pytest.mark.parametrize("how", ["project", "file"])
def test_running_a_dark_project(tmp_path, how):
    project = Project.create(tmp_path / "Shop")
    project.set_setting("theme", "dark")
    code = project.folder / "Form1.py"
    code.write_text(code.read_text(encoding="utf-8").replace(
        "class Form1(Form):", "class Form1(Form):\n    def Form_load(self):\n        print(self.root['background'])\n"
                              "        self.root.after(1, self.close)\n", 1), encoding="utf-8")
    command = ["-m", "readymade.run", str(project.folder)] if how == "project" else [str(code)]
    done = subprocess.run([sys.executable, *command], capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONPATH": str(Path(package.__file__).parents[1])})
    assert done.stdout.strip() == DARK.window, done.stderr


@elsewhere
def test_disabled_fields_are_dark_on_tk_9_1_too(display):
    """Its clam has light colors of its own for them, which the dark theme starts from."""
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        style.theme_use("clam")
        for name in ("TSpinbox", "TEntry"):
            style.map(name, fieldbackground=[("readonly", "#dcdad5"), ("disabled", "#dcdad5")])
        darktheme.create(style, DARK, "clam")
        style.theme_use(darktheme.DARK_TTK)
        for name in ("TSpinbox", "TEntry", "TCombobox"):
            assert str(style.lookup(name, "fieldbackground", ("disabled",))) == DARK.window
            assert str(style.lookup(name, "fieldbackground", ("readonly",))) == DARK.field
    finally:
        root.destroy()


def test_the_menu(tmp_path):
    from readymade.ide.app import App

    root = tk.Tk()
    app = App(root, tmp_path / "Shop")
    try:
        bar = root.nametowidget(root["menu"])
        menus = {bar.entrycget(i, "label"): bar.nametowidget(bar.entrycget(i, "menu"))
                 for i in range(bar.index("end") + 1) if bar.type(i) == "cascade"}
        themes = menus["Project"].nametowidget(menus["Project"].entrycget("Program Theme", "menu"))

        def ticked():
            themes.tk.eval(themes.cget("postcommand"))
            return [label for label in ("Usual", "Same as System", "Dark")
                    if root.tk.getboolean(root.getvar(themes.entrycget(label, "variable")))]

        assert ticked() == ["Usual"]
        for label, setting in (("Dark", "dark"), ("Same as System", "system"), ("Usual", None)):
            themes.invoke(label)
            root.update()
            assert app.project.setting("theme") == setting and ticked() == [label]
    finally:
        app.runner.stop()
        root.destroy()
