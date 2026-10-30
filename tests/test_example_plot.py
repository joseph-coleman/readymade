"""examples/plot, the matplotlib chart: it does what its README.md says (run on a copy). Skipped
without matplotlib installed."""

import importlib.util
import shutil
import time
from pathlib import Path

import pytest

from readymade import pictures
from readymade.controls.image import FIGURE_DELAY

pytest.importorskip("matplotlib")
pytestmark = pytest.mark.usefixtures("display")
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "plot"
AS_PUBLISHED = shutil.ignore_patterns(".readymade", "__pycache__", ".venv")  # (not this machine's)


@pytest.fixture
def form(tmp_path, monkeypatch):
    folder = shutil.copytree(EXAMPLE, tmp_path / "plot", ignore=AS_PUBLISHED)
    monkeypatch.chdir(folder)
    spec = importlib.util.spec_from_file_location("plot", folder / "Form1.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    form = module.Form1("Form1.form")
    form.show()
    drawn(form)
    yield form
    form.root.destroy()


def settle(form):
    for _ in range(10):
        form.root.update()
        time.sleep(0.005)


def drawn(form):
    """Settled, and the chart drawn: once it's on screen, and again once resizing stops."""
    settle(form)
    time.sleep(FIGURE_DELAY / 1000 + 0.05)
    settle(form)


def chart(form):
    """The chart's axes, from the Figure the Image shows."""
    return form.Chart.picture.axes[0]


def test_it_starts_with_a_sine(form):
    axes = chart(form)
    assert form.Curve.text == "Sine" and axes.get_title(loc="left") == "Sine, 2 Hz"
    x, y = axes.get_lines()[0].get_data()
    assert x[0] == 0 and x[-1] == 2 and y[0] == pytest.approx(0)
    assert form.FrequencyValue.text == "2 Hz" and axes.xaxis._major_tick_kw["gridOn"]


def test_the_controls_draw_a_new_chart(form):
    first = form.Chart.picture
    form.Curve.list_index = form.Curve.items.index("Square wave")
    form.Frequency.value = 5
    form.ShowGrid.value = False
    form.ShowGrid_click()  # (as clicking it would)
    axes = chart(form)
    assert form.Chart.picture is not first
    assert axes.get_title(loc="left") == "Square wave, 5 Hz" and form.FrequencyValue.text == "5 Hz"
    assert set(axes.get_lines()[0].get_ydata()) == {1.0, -1.0}
    assert not axes.xaxis._major_tick_kw["gridOn"]


def test_the_chart_fills_the_image_at_any_size(form):
    assert form.Chart.picture_size == (form.Chart.width, form.Chart.height)
    form.root.geometry("1000x700")
    drawn(form)
    assert form.Chart.width > 900
    assert pictures.figure_size(form.Chart.picture) == form.Chart.picture_size == (form.Chart.width, form.Chart.height)
