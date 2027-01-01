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
    from readymade.ide import tooltips
    from readymade.ide.app import App

    root = tk.Tk()
    app = App(root, tmp_path / "Hello")
    app.form.set_form_size(1500, 1200)
    root.update()
    monkey, usual = pytest.MonkeyPatch(), wheel.SEQUENCES
    monkey.setattr(wheel, "SEQUENCES", ("<TouchpadScroll>",))
    try:
        for panel, height in ((app.toolbox, 330), (app.properties, 480)):  # (too short for all of it, not for any)
            root.geometry(f"900x{height}")
            root.update()
            assert panel._bar.winfo_ismapped()
            bound = {}
            wheel.on_scroll(bound.__setitem__, panel._wheeled)
            bound["<TouchpadScroll>"](SimpleNamespace(delta=65512))  # 24 pixels down
            root.update()
            assert abs(panel._scroller.canvasy(0) - 24) <= 1
            bound["<TouchpadScroll>"](SimpleNamespace(delta=100))  # back, no further than the top
            root.update()
            assert panel._scroller.canvasy(0) == 0
            turn = ("<Button-5>", {}) if "<Button-5>" in usual else ("<MouseWheel>", {"delta": -120})
            between = panel.grid_frame if panel is app.properties else panel._grid  # (not only over what's in it)
            between.event_generate(turn[0], x=0, y=0, **turn[1])
            root.update()
            assert panel._scroller.canvasy(0) > 0
            tooltips._show(panel, "A tip")  # (out of the way once it scrolls)
            assert tooltips._Tip.window is not None
            panel._wheeled(0, 5)
            assert tooltips._Tip.window is None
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
