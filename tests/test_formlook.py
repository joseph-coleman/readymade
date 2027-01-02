"""The designer shows forms as their program will look (readymade.ide.formlook)."""

import sys
import tkinter as tk
from tkinter import ttk

import pytest

from readymade import darktheme, formfile, systemtheme, usersettings
from readymade.controls import REGISTRY
from readymade.darktheme import COLORS as DARK
from readymade.ide import options
from readymade.ide.app import App
from readymade.project import Project

LIGHT_FIELDS = ("#ffffff", "white")
elsewhere = pytest.mark.skipif(sys.platform == "darwin", reason="a Mac's usual look follows the system")


@pytest.fixture
def app(tmp_path):
    project = Project.create(tmp_path / "Shop")
    design = formfile.FormDesign(name="Form1", width=600, height=500)
    for i, (kind, more) in enumerate([
        ("Label", {}), ("TextBox", {}), ("ComboBox", {}), ("UpDown", {}), ("TreeView", {}), ("Slider", {}), ("DataTable", {}),
        ("CheckBox", {"appearance": "button", "flat": True, "value": True}), ("ComboBox", {"backcolor": "#ffe9a0"}),
    ]):
        spec = REGISTRY[kind].new_spec(f"{kind}{i}", 8, 8 + i * 40, 120, 32, None)
        spec.update(more)
        design.controls.append(spec)
    design.menu = [{"name": "File", "text": "File"}]
    formfile.save(design, project.folder / "Form1.form")
    root = tk.Tk()
    app = App(root, project.folder)
    root.update()
    yield app
    app.runner.stop()
    root.update()
    root.destroy()
    darktheme.designed = None


def look(app):
    """The colors the form shows, for each kind of widget."""
    surface, style = app.form.surface, ttk.Style(app.root)
    controls = surface.controls

    def styled(name, option, *states):
        return str(style.lookup(controls[name].widget.cget("style"), option, states))

    return {
        "form": str(surface.canvas.cget("background")), "menu": str(surface.menubar.winfo_children()[0].cget("background")),
        "label": str(controls["Label0"].widget.cget("background")), "text": str(controls["Label0"].widget.cget("foreground")),
        "field": str(controls["TextBox1"].editor.cget("background")),
        "combo": styled("ComboBox2", "fieldbackground"), "updown": styled("UpDown3", "fieldbackground"),
        "tree": styled("TreeView4", "fieldbackground"),
        "toggle": styled("CheckBox7", "background", "selected"), "handle": str(surface.handles[0, 0].cget("background")),
        "chosen": styled("ComboBox8", "fieldbackground"), "on chosen": styled("ComboBox8", "foreground") or "#000000",
    }


DARK_LOOK = {"form": DARK.window, "menu": DARK.window, "label": DARK.window, "text": DARK.text, "field": DARK.field,
             "combo": DARK.field, "updown": DARK.field, "tree": DARK.field,
             "toggle": DARK.button_active, "handle": "white", "chosen": "#ffe9a0", "on chosen": "#000000"}


@elsewhere
def test_forms_look_as_the_program_will_whatever_the_ides_theme(app):
    usersettings.set("theme", "light")
    options.apply(app)
    usual = look(app)
    assert usual["form"] not in DARK_LOOK.values() and usual["handle"] == "black"
    assert usual["field"] in LIGHT_FIELDS and usual["combo"] in LIGHT_FIELDS
    for ide in ("light", "dark", "light"):
        usersettings.set("theme", ide)
        options.apply(app)
        assert str(app.form.surface.form_handle.cget("background")) == ("white" if ide == "dark" else "black")
        own = str(app.root.cget("background")), ttk.Style(app.root).lookup("TCombobox", "fieldbackground")
        label = tk.Label(app.root)
        for theme, expected in (("dark", DARK_LOOK), (None, usual), ("dark", DARK_LOOK), (None, usual)):
            app.files.set_theme(theme)
            assert look(app) == expected, (ide, theme)
            # The IDE's own colors stay as they are.
            assert (str(app.root.cget("background")), ttk.Style(app.root).lookup("TCombobox", "fieldbackground")) == own
            assert str(tk.Label(app.root).cget("background")) == str(label.cget("background"))
        app.files.set_theme("dark")
        usersettings.set("theme", "dark" if ide == "light" else "light")
        options.apply(app)  # the IDE's theme changes with a dark form open
        assert look(app) == DARK_LOOK
        app.files.set_theme(None)


@elsewhere
@pytest.mark.parametrize("ide", ["light", "system"])
def test_same_as_system_follows_it(app, monkeypatch, ide):
    usersettings.set("theme", ide)
    options.apply(app)
    app.files.set_theme("system")
    usual = look(app)
    for dark in (True, False):
        monkeypatch.setattr(systemtheme, "is_dark", lambda root: dark)
        app.files._away = True
        app.files.window_back()
        app.root.update()
        assert look(app) == (DARK_LOOK if dark else usual)


def test_a_dark_project_opens_dark(app, tmp_path):
    app.files.set_theme("dark")
    other = Project.create(tmp_path / "Other")
    assert app.open_path(other.folder)
    app.root.update()
    if sys.platform != "darwin":
        assert darktheme.designed is None
    assert app.open_path(tmp_path / "Shop")
    app.root.update()
    assert look(app) == DARK_LOOK


def test_a_broken_pyproject_keeps_the_look(app):
    app.files.set_theme("dark")
    app.project.pyproject.write_text("[tool", encoding="utf-8")
    options.show_forms(app)
    assert darktheme.designed is DARK


def test_the_usual_look_on_a_mac_follows_the_system(app, monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(systemtheme, "mac_shows_dark", lambda root: True)
    options.show_forms(app)
    assert darktheme.designed is DARK
    # (A Mac draws Tk's own buttons itself, always light: so they keep its text color.)
    button = tk.Button(app.form.surface.canvas)
    assert str(button.cget("foreground")) == str(button.configure("foreground")[3])
    monkeypatch.setattr(systemtheme, "mac_shows_dark", lambda root: False)
    options.show_forms(app)
    assert darktheme.designed is None


def test_a_calendar_has_the_look_too(app):
    """(On its own: it's slow to draw.)"""
    app.files.set_theme("dark")
    app.form.add_control("Calendar", 300, 200)
    calendar = next(c for c in app.form.surface.controls.values() if c.type_name == "Calendar")
    assert str(calendar.widget.cget("background")) == DARK.field


def test_a_light_ide_on_a_dark_mac(app, monkeypatch):
    """There, the colors Tk's own widgets start with are dark ones: the light icons need light buttons."""
    monkeypatch.setattr(sys, "platform", "darwin")
    button = app.toolbox.buttons["Label"]
    for usual in app.toolbox._usual.values():
        usual.update(background="#1e1e1e", selectcolor="#1e1e1e")
    app.toolbox.apply_chrome(None)
    assert darktheme.is_light(str(button.cget("background"))) and str(button.cget("selectcolor")) == "white"


def test_the_timers_icon_names_its_colors(app):
    app.form.add_control("Timer", 300, 300)
    icon = next(c for c in app.form.surface.controls.values() if c.type_name == "Timer").widget
    colors = [icon.itemcget(item, option) for item in icon.find_all()
              for option in (("fill", "outline") if icon.type(item) == "oval" else ("fill",))]
    assert colors == ["white", "black", "black", "black"]
