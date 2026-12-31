"""Take the README's screenshots: docs/images/{ide,designer,code,running}.png.

    python tools/make_screenshots.py

The program in them is the README's own (its Form1.py and Form1.form), in a temporary project;
ide.png shows examples/controls. They look as readymade does on the system it's run on. It opens
windows on the screen for a few seconds: leave the mouse and keyboard alone meanwhile. Needs
Pillow and Jedi (pip install -e ".[ide]"). On Linux, run it on a desktop, or with xvfb-run.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"


def readme_files():
    """The README's Form1.py and Form1.form."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return [re.search(rf"```{kind}\n(.*?)```", text, re.DOTALL).group(1) for kind in ("python", "json")]


def wait(root, seconds=0.6, until=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not (until and until()):
        root.update()
        time.sleep(0.01)
    root.update()


def shoot(window, name):
    """The window as it is on the screen, with its title bar (if the system gives it one)."""
    from PIL import ImageGrab

    wait(window)
    x, y, width = window.winfo_rootx(), window.winfo_rooty(), window.winfo_width()
    top = int(window.geometry().split("+")[2])  # (above the title bar, or the menu bar)
    box = (x, min(top, y), x + width, y + window.winfo_height())
    kinds = {"xdisplay": os.environ["DISPLAY"]} if os.environ.get("DISPLAY") else {}
    picture = ImageGrab.grab(**kinds)
    scale = picture.width / window.winfo_screenwidth()  # (a Mac's screen has two pixels to a point)
    OUT.mkdir(parents=True, exist_ok=True)
    picture.crop([round(v * scale) for v in box]).convert("RGB").save(OUT / f"{name}.png", optimize=True)
    print(f"docs/images/{name}.png")


def ide(project, size):
    from readymade.ide import appicon
    from readymade.ide.app import App

    root = tk.Tk(className="Readymade")
    appicon.show(root)
    app = App(root, project)
    root.geometry(f"{size}+40+40")
    root.attributes("-topmost", True)  # (nothing else in the picture)
    root.focus_force()
    wait(root)
    app.bottom_area.master.sashpos(0, app.bottom_area.master.winfo_height() - 130)  # (more of the form, less below)
    wait(root)
    return root, app


def main():
    temporary = Path(tempfile.mkdtemp(prefix="readymade-"))
    os.environ["READYMADE_CONFIG_DIR"] = str(temporary / "settings")  # (not your own settings)
    sys.path.insert(0, str(ROOT))
    from readymade import form as form_module
    from readymade.ide import appicon
    from readymade.project import Project

    appicon.before_window()
    try:
        controls = shutil.copytree(ROOT / "examples" / "controls", temporary / "controls",
                                   ignore=shutil.ignore_patterns(".readymade", "__pycache__", ".venv"))
        root, app = ide(controls, "1340x790")
        app.open_form("Form1", "design")
        shoot(root, "ide")
        app.runner.stop()
        root.destroy()

        code, layout = readme_files()
        project = Project.create(temporary / "hello")
        (project.folder / "Form1.py").write_text(code, encoding="utf-8")
        (project.folder / "Form1.form").write_text(layout, encoding="utf-8")

        root, app = ide(project.folder, "1240x640")
        app.form.select("Button1")
        shoot(root, "designer")

        app.form.show_code()
        view = app.form.code
        view.objects.set("Button1")
        view.events.set("click")
        line = next(n for n, text in enumerate(code.splitlines(), 1) if "TextBox1.text" in text)
        start = code.splitlines()[line - 1].index("text.strip")
        view.text.delete(f"{line}.{start}", f"{line}.end")  # (as it's being typed)
        view.text.insert(f"{line}.{start}", "t")
        view.text.mark_set("insert", f"{line}.{start + 1}")
        view.text.focus_force()
        view.on_complete(view, True)
        wait(root, 15, until=lambda: view.completions.window is not None)
        view.completions.move([found.name for found in view.completions.shown].index("text"))
        wait(root, 15, until=lambda: view.completions.panel is not None and "text" in view.completions._topics)  # (its help, beside it)
        for popup in (view.completions.window, view.completions.panel):  # (over the window kept on top)
            if popup is not None:
                popup.attributes("-topmost", True)
                popup.lift()
        shoot(root, "code")
        app.runner.stop()
        root.destroy()

        form_module.use_icon(None)
        namespace = {"__name__": "hello"}
        exec(compile(code, "Form1.py", "exec"), namespace)  # (the README's own)
        form = namespace["Form1"](project.folder / "Form1.form")
        form.root.geometry("+80+80")
        form.show()
        form.root.attributes("-topmost", True)
        form.TextBox1.text = "Marcel"
        form.Button1_click()
        shoot(form.root, "running")
        form.root.destroy()
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    main()
