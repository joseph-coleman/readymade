"""Scrolling with the wheel or a trackpad, in what each system's Tk sends."""

import tkinter as tk
from types import SimpleNamespace

import pytest

from readymade import wheel

pytestmark = pytest.mark.usefixtures("display")


@pytest.mark.parametrize("delta, pixels", [  # (as a MacBook's trackpad sent them, with Tk 9.1)
    (-131072, (-2, 0)), (-1114109, (-17, 3)), (-2293760, (-35, 0)), (65539, (1, 3)), (65475, (0, -61)), (24, (0, 24)),
    (65512, (0, -24))])
def test_trackpad_deltas(delta, pixels):
    across, down = wheel.trackpad_deltas(delta)
    assert (across, down) == pixels


def handlers(**options):
    bound, moved = {}, []
    wheel.on_scroll(bound.__setitem__, lambda *amount: moved.append(amount), **options)
    return bound, moved


def test_notches(monkeypatch):
    monkeypatch.setattr(wheel, "_OLD", False)
    bound, moved = handlers(notch=80)
    turn = bound["<MouseWheel>"]
    assert turn(SimpleNamespace(num="??", delta=-120, state=0)) == "break"
    turn(SimpleNamespace(num="??", delta=240, state=0x1))
    assert moved == [(0, 80), (-160, 0)]


def test_a_trackpad_scrolls_the_ides_panels(tmp_path):
    from readymade.ide.app import App

    root = tk.Tk()
    app = App(root, tmp_path / "Hello")
    root.geometry("900x330")
    app.form.set_form_size(1500, 1200)
    root.update()
    monkey = pytest.MonkeyPatch()
    monkey.setattr(wheel, "SEQUENCES", ("<TouchpadScroll>",))
    try:
        for panel in (app.toolbox, app.properties):
            assert panel._bar.winfo_ismapped()
            bound = {}
            wheel.on_scroll(bound.__setitem__, panel._wheeled)
            bound["<TouchpadScroll>"](SimpleNamespace(delta=65512))  # 24 pixels down
            root.update()
            assert abs(panel._scroller.canvasy(0) - 24) <= 1
            bound["<TouchpadScroll>"](SimpleNamespace(delta=100))  # back, no further than the top
            root.update()
            assert panel._scroller.canvasy(0) == 0
        surface = app.form.surface
        bound = {}
        wheel.on_scroll(bound.__setitem__, surface._wheeled)
        bound["<TouchpadScroll>"](SimpleNamespace(delta=(-30 << 16) | (-20 & 0xFFFF)))
        assert surface._offset == [30, 20]
        if tk.TkVersion >= 8.7:  # (what's bound, when Tk knows the event)
            assert surface.bind_class(surface._wheel_tag, "<TouchpadScroll>")
            assert app.toolbox._scroller.bind("<TouchpadScroll>")
    finally:
        monkey.undo()
        app.runner.stop()
        root.destroy()
