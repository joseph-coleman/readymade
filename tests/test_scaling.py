"""High-DPI screens: forms and controls in units of 1/96 inch, the screen in its own pixels."""

import subprocess
import sys
from types import SimpleNamespace

import pytest

from readymade import Form, formfile, pictures, scaling
from readymade.controls import REGISTRY

SCALES = (1.25, 1.5, 1.75, 2, 3)


@pytest.fixture(params=SCALES)
def scale(request, monkeypatch):
    monkeypatch.setattr(scaling, "factor", request.param)
    return request.param


@pytest.fixture
def make_form(tmp_path, display):
    """make_form(("Button", "Button1", {...}), ..., width=, height=): a form, shown."""
    made = []

    def make(*controls, width=301, height=201):
        specs = []
        for kind, name, props in controls:
            spec = REGISTRY[kind].new_spec(name, 0, 0, container=props.get("container"))
            specs.append({**spec, **props})
        formfile.save(formfile.FormDesign("Form1", "Form1", width, height, controls=specs), tmp_path / "Form1.form")
        form = Form(tmp_path / "Form1.form")
        made.append(form)
        form.show()
        form.root.update()
        return form

    yield make
    for form in made:
        if form.loaded:
            form.root.destroy()


def pixels(control):
    w = control.widget
    return w.winfo_x(), w.winfo_y(), w.winfo_width(), w.winfo_height()


def geometry(control):
    return control.left, control.top, control.width, control.height


# ----- the arithmetic -----

def test_at_the_usual_scale_nothing_changes():
    assert scaling.factor == 1
    for convert in (scaling.px, scaling.exact, scaling.units, scaling.whole):
        assert convert(7) == 7 and type(convert(7)) is int
    assert scaling.box((1, 2, 3, 0)) == (1, 2, 3, 0)


def test_units_survive_the_trip_to_pixels(scale):
    for n in range(-50, 500):
        assert round(scaling.units(scaling.px(n))) == n
        assert scaling.units(scaling.exact(n)) == n
    assert scaling.line(0) == 0 and scaling.line(1) >= 1


def test_neighbors_still_touch(scale):
    x = 3
    for width in (7, 11, 1, 24, 13, 5):
        left, _, wide, _ = scaling.box((x, 0, width, 10))
        assert left + wide == scaling.box((x + width, 0, 5, 10))[0]
        x += width


@pytest.mark.parametrize("value, factor", [("", 1), ("1.5", 1.5), ("2", 2), ("0.5", 1), ("nan", 1), ("inf", 1), ("big", 1)])
def test_the_scale_asked_for(monkeypatch, value, factor):
    monkeypatch.setenv("READYMADE_SCALE", value)
    assert scaling._asked() == factor


def test_the_scale_measured_is_tidied():
    assert [scaling._tidy(dpi / 96) for dpi in (95.9, 144.07, 287.7, 120, 75)] == [1, 1.5, 3, 1.25, 1]


# ----- forms and controls -----

def test_a_form_and_its_controls(make_form, scale):
    form = make_form(("Button", "Button1", {"left": 11, "top": 21, "width": 95, "height": 27}))
    assert (form.root.winfo_width(), form.root.winfo_height()) == (scaling.px(301), scaling.px(201))
    assert (form.width, form.height) == (301, 201)
    assert geometry(form.Button1) == (11, 21, 95, 27)
    assert pixels(form.Button1) == scaling.box((11, 21, 95, 27))
    form.width = 333
    form.Button1.left += 5
    form.root.update()
    assert form.width == 333 and form.root.winfo_width() == scaling.px(333)
    assert geometry(form.Button1) == (16, 21, 95, 27) and all(type(n) is int for n in geometry(form.Button1))


def test_anchors_reach_the_edge(make_form, scale):
    form = make_form(("Button", "Button1", {"left": 10, "top": 10, "width": 281, "height": 30,
                                            "anchor": "top left right"}))
    for wide in (467, 468, 469, 611):  # (the user's resizing: any number of the screen's pixels)
        form.root.geometry(f"{wide}x400")
        form.root.update()
        x, _, w, _ = pixels(form.Button1)
        assert abs(wide - (x + w) - 10 * scale) <= 1
        assert form.width == round(wide / scale)
    form.root.geometry(f"{scaling.px(301)}x{scaling.px(201)}")
    form.root.update()
    assert geometry(form.Button1) == (10, 10, 281, 30)  # (back as designed, nothing gathered on the way)


def test_docked_controls_fill_the_form(make_form, scale):
    form = make_form(("Frame", "Side", {"dock": "left", "width": 81, "splitter": True}),
                     ("Frame", "Rest", {"dock": "fill"}))
    for wide in (467, 468, 469):
        form.root.geometry(f"{wide}x333")
        form.root.update()
        x, y, w, h = pixels(form.Rest)
        assert (x + w, y + h) == (wide, 333)
        assert x == scaling.px(81 + 6)  # (6: the splitter)
    assert form.Side.width == 81
    form.Side._drag_splitter(SimpleNamespace(x_root=form.Side.widget.winfo_rootx() + scaling.px(120), y_root=0))
    assert form.Side.width == 120


def test_a_grid(make_form, scale):
    form = make_form(("Grid", "Grid1", {"width": 280, "height": 160, "columns": "80, *", "rows": "*"}),
                     ("Button", "Button1", {"container": "Grid1", "row": 0, "column": 0, "anchor": "top bottom left right"}))
    assert form.Button1.width == 80 and pixels(form.Button1)[2] == scaling.box(form.Button1._rect())[2]


def test_controls_made_while_running(make_form, scale):
    form = make_form()
    form.root.geometry("701x500")
    form.root.update()
    button = form.add_control("Button", "Late", left=100, top=10, width=50, height=20, anchor="top right")
    form.root.update()
    x, _, w, _ = pixels(button)
    assert abs((701 - x - w) - (301 - 150) * scale) <= 1


def test_the_mouse_is_in_units(make_form, scale):
    form = make_form(("Label", "Label1", {"width": 200, "height": 100}))
    seen = []
    form.Label1.on("mousedown", lambda x, y: seen.append((x, y)))
    form.Label1.widget.event_generate("<ButtonPress-1>", x=scaling.px(40), y=scaling.px(30))
    assert seen == [(40, 30)]


# ----- drawing -----

def test_a_canvas(make_form, scale):
    form = make_form(("Canvas", "Canvas1", {"width": 200, "height": 100}))
    canvas = form.Canvas1
    box = canvas.rectangle(10, 20, 30, 40, fill="#ff0000", thickness=2)
    assert canvas.widget.coords(box._item) == [n * scale for n in (10, 20, 40, 60)]
    assert (box.x, box.y, box.thickness, box.points) == (10, 20, 2, [(10, 20), (40, 60)])
    box.move(5, 0)
    box.y = 21
    assert (box.x, box.y) == (15, 21)
    left, top, right, bottom = box.bounds
    assert 12 <= left <= 15 and 45 <= right <= 48 and 18 <= top <= 21 and 61 <= bottom <= 64
    assert canvas.shape_at(16, 22) is box and canvas.shape_at(100, 90) is None
    assert canvas.circle(50, 50, 9).x == 50
    canvas.line(0, 0, 9, 9, dashed=True, arrow="end")
    seen = []
    canvas.on("mousedown", lambda x, y, shape: seen.append((x, y, shape)))
    canvas.widget.event_generate("<ButtonPress-1>", x=scaling.px(20), y=scaling.px(30))
    assert seen == [(20, 30, box)]


def shown_size(control):
    return control._photo.width(), control._photo.height()


def test_drawing_on_an_image_is_the_same_on_every_screen(make_form, scale):
    pytest.importorskip("PIL")
    form = make_form(("Image", "Image1", {}))
    image = form.Image1
    image.new(80, 60)
    image.line(0, 0, 79, 59, color="#ff0000")
    form.root.update()
    assert image.picture_size == (80, 60) == (image.width, image.height)
    assert shown_size(image) == (scaling.px(80), scaling.px(60))


def test_a_picture_and_its_sharper_one(make_form, tmp_path, scale):
    PIL = pytest.importorskip("PIL.Image")
    PIL.new("RGB", (20, 10), "#ff0000").save(tmp_path / "logo.png")
    form = make_form(("Image", "Image1", {"picture": "logo.png"}))
    assert (form.Image1.width, form.Image1.height) == (20, 10) == form.Image1.picture_size
    assert shown_size(form.Image1) == (scaling.px(20), scaling.px(10))
    PIL.new("RGB", (40, 20), "#0000ff").save(tmp_path / "logo@2x.png")
    form.Image1.picture = "logo.png"
    assert form.Image1.picture_size == (20, 10) and shown_size(form.Image1) == (scaling.px(20), scaling.px(10))
    r, g, b = form.Image1._photo._PhotoImage__photo.get(5, 5)
    assert (r, b) == (0, 255)  # (the @2x one)


def test_the_sharper_picture_is_only_for_sharper_screens(tmp_path, display, make_form):
    PIL = pytest.importorskip("PIL.Image")
    PIL.new("RGB", (20, 10)).save(tmp_path / "logo.png")
    PIL.new("RGB", (40, 20)).save(tmp_path / "logo@2x.png")
    form = make_form(("Image", "Image1", {"picture": "logo.png"}))
    assert shown_size(form.Image1) == (20, 10)
    assert pictures.sharper(tmp_path / "logo.png") == tmp_path / "logo@2x.png"
    assert pictures.sharper(tmp_path / "logo@2x.png") is None


def test_a_figure_is_drawn_sharp(make_form, scale):
    Figure = pytest.importorskip("matplotlib.figure").Figure
    figure = Figure(figsize=(2, 1), dpi=50, facecolor="#ff0000")
    form = make_form(("Image", "Image1", {}), ("Image", "Image2", {"sizing": "stretch", "width": 120, "height": 90}))
    form.Image1.picture = figure
    assert form.Image1.picture_size == (100, 50) == (form.Image1.width, form.Image1.height)
    assert form.Image1._drawing.size == (int(100 * scale), int(50 * scale)) == shown_size(form.Image1)
    form.Image1.point(0, 0)  # (drawn on: a pixel to a unit from now on)
    assert form.Image1.picture_size == (100, 50) == form.Image1._drawing.size
    form.Image2.picture = Figure(figsize=(2, 1), dpi=50)
    assert shown_size(form.Image2) == (scaling.px(120), scaling.px(90))


# ----- columns -----

def test_datatable_widths(make_form, scale):
    form = make_form(("DataTable", "Table1", {"width": 280, "height": 150}))
    count = len(form.Table1.widths)
    form.Table1.widths = [53] * count
    assert form.Table1.widths == [53] * count
    assert form.Table1._pixel_widths() == [scaling.px(53)] * count


# ----- a whole program, asking for its scale -----

@pytest.mark.parametrize("asked, expected", [(None, "1 100"), ("1", "1 100"), ("1.5", "1.5 150")])
def test_a_program(display, monkeypatch, asked, expected):
    if asked is None:
        if sys.platform == "win32":
            pytest.skip("this screen's own scale, whatever it is")
        monkeypatch.delenv("READYMADE_SCALE", raising=False)
    else:
        monkeypatch.setenv("READYMADE_SCALE", asked)
    code = "from readymade.form import app_root; from readymade import scaling; app_root(); print(scaling.factor, scaling.px(100))"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30, check=False)
    assert done.stdout.strip() == expected, done.stderr


# ----- the designer -----

@pytest.fixture(params=(1.5, 1.75))  # (the awkward ones; each starts the IDE, so not all)
def app(request, monkeypatch, tmp_path, display):
    import tkinter as tk

    from readymade.ide.app import App

    monkeypatch.setattr(scaling, "factor", request.param)
    root = tk.Tk()
    app = App(root, tmp_path / "Hello")
    root.geometry("1270x790+0+0")
    app.form.set_form_size(320, 200)
    root.update()
    yield app
    app.runner.stop()
    root.destroy()


def mouse(surface, x, y, inside=None):
    """A mouse event at (x, y), in units, on the form or in a widget."""
    widget = inside or surface.canvas
    return SimpleNamespace(x_root=widget.winfo_rootx() + scaling.px(x), y_root=widget.winfo_rooty() + scaling.px(y),
                           state=0, widget=widget)


def drag(surface, start, *points, inside=None):
    start(mouse(surface, *points[0], inside))
    for point in points[1:]:
        surface._motion(mouse(surface, *point, inside))
    surface._release(mouse(surface, *points[-1], inside))


def test_drawing_moving_and_resizing(app):
    form, surface = app.form, app.form.surface
    assert surface.canvas.winfo_reqwidth() == scaling.px(320)
    app.toolbox.buttons["Button"].invoke()
    drag(surface, surface._canvas_press, (41, 23), (100, 40), (137, 57))  # (snapped to the grid of 8)
    app.root.update()
    button = surface.controls["Button1"]
    assert geometry(button) == (40, 24, 96, 32) and pixels(button) == scaling.box((40, 24, 96, 32))

    handle = surface.handles[1, 1]  # (its bottom right one, centered on the corner)
    assert abs(handle.winfo_x() + handle.winfo_width() / 2 - scaling.px(136)) <= 1
    assert abs(handle.winfo_y() + handle.winfo_height() / 2 - scaling.px(56)) <= 1

    drag(surface, lambda e: surface._start_drag(e, "move", button), (50, 30), (60, 33), (75, 47))
    drag(surface, lambda e: surface._start_drag(e, (1, 1)), (160, 72), (185, 79))
    spec = form.design.control("Button1")
    assert [spec[k] for k in ("left", "top", "width", "height")] == [64, 40, 120, 40]
    assert all(type(spec[k]) is int for k in ("left", "top", "width", "height"))


def test_drawing_in_a_frame_and_boxing_controls(app):
    form, surface = app.form, app.form.surface
    form.add_control("Frame", 40, 40, 200, 120)
    app.root.update()
    inner = surface.controls["Frame1"].inner
    app.toolbox.buttons["Label"].invoke()
    drag(surface, surface._canvas_press, (17, 15), (90, 41), inside=inner)
    label = form.design.control("Label1")
    assert (label["container"], label["left"], label["top"], label["width"], label["height"]) == ("Frame1", 16, 16, 72, 24)
    form.add_control("Button", 248, 8, 64, 24)
    app.root.update()
    drag(surface, surface._canvas_press, (230, 2), (300, 50))
    assert set(form.selection) == {"Frame1", "Button1"}


def test_choosing_grid_cells(app):
    form, surface = app.form, app.form.surface
    form.add_control("Grid", 8, 8, 300, 180)
    form.set_property("Grid1", "columns", "*, *, *")
    form.add_control("Button", 10, 10, container="Grid1")
    app.root.update()
    grid = surface.controls["Grid1"]
    x, y, width, height = grid.cell_box(1, 2)
    drag(surface, lambda e: surface._start_drag(e, "move", surface.controls["Button1"]), (20, 20),
         (x + width // 2, y + height // 2), inside=grid.inner)
    spec = form.design.control("Button1")
    assert (spec["row"], spec["column"]) == (1, 2)


def test_dragging_the_forms_corner(app):
    form, surface = app.form, app.form.surface
    surface._form_handle_press(mouse(surface, 320, 200))
    surface._form_handle_motion(mouse(surface, 401, 250))
    surface._form_handle_release(None)
    assert (form.design.width, form.design.height) == (400, 248)
    surface._form_handle_press(mouse(surface, 400, 248))  # (just a click: the same size)
    surface._form_handle_release(None)
    assert (form.design.width, form.design.height) == (400, 248)


def test_saving_changes_nothing(app):
    """Opening and saving a form on a high-DPI screen leaves its file as it was."""
    form = app.form
    for kind in REGISTRY:
        form.add_control(kind, 9, 9)
    form.set_property("Label1", "left", "13")
    app.save()
    before = form.path.read_text(encoding="utf-8")
    for name in list(form.surface.controls):
        form.select(name)
    form.surface.rebuild()
    app.root.update()
    app.save()
    assert form.path.read_text(encoding="utf-8") == before
    specs = [c for c in form.design.controls if "width" in c]
    assert all((c["width"], c["height"]) == REGISTRY[c["type"]].default_size for c in specs)


def test_the_ides_own_sizes(app):
    import tkinter as tk
    from tkinter import ttk

    from readymade.ide import options

    factor, px = scaling.factor, scaling.px
    assert app.toolbox._size == px(20)  # an icon made for the scale, not stretched
    code = app.form.code
    code.toggle_breakpoint(1)
    code._draw_numbers()
    left, top, right, bottom = code.gutter.bbox("breakpoint")
    assert abs((right - left) - 10 * factor) <= 4 and right <= px(16)
    app.show_options()
    dialog = next(w for w in app.root.winfo_children() if isinstance(w, tk.Toplevel))
    assert dialog.padding == px(12)
    dialog.destroy()
    for theme in ("dark", "light"):  # (Tk 8's clam has its sizes in pixels, and Dark is made from it)
        options.apply_chrome(app, options.themes.THEMES[theme].chrome)
        if tk.TkVersion < 8.7:
            assert app.toolbox._bar.winfo_reqwidth() >= px(14)
            assert int(ttk.Style(app.root).lookup("Treeview", "rowheight")) == px(20)


@pytest.mark.parametrize("dpi, system, tk_version, expected", [
    (144, "win32", 8.6, 1.5), (105.7, "win32", 9.0, 1.1), (100, "x11", 9.0, 1), (143.9, "x11", 9.0, 1.5),
    (144, "x11", 8.6, 1), (144, "aqua", 9.0, 1), (72, "win32", 9.0, 1)])
def test_measuring_the_screen(monkeypatch, dpi, system, tk_version, expected):
    monkeypatch.setattr(scaling.tk, "TkVersion", tk_version)
    root = SimpleNamespace(tk=SimpleNamespace(call=lambda *args: system), winfo_fpixels=lambda distance: dpi)
    assert scaling._measured(root) == expected


def test_several_sizes_at_once(scale):
    assert scaling.px(4, 0) == (scaling.px(4), 0)


def test_choosing_a_picture_brings_its_sharper_one(tmp_path):
    from readymade.ide.editors import bring_in

    elsewhere, project = tmp_path / "elsewhere", tmp_path / "project"
    elsewhere.mkdir()
    project.mkdir()
    (elsewhere / "logo.png").write_bytes(b"one")
    (elsewhere / "logo@2x.png").write_bytes(b"two")
    assert bring_in(project, elsewhere / "logo.png") == "images/logo.png"
    assert (project / "images" / "logo@2x.png").read_bytes() == b"two"
