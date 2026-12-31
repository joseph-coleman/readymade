"""The README's first program works as it's written: its two files, on their own."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def block(kind):
    found = re.findall(rf"```{kind}\n(.*?)```", README, re.DOTALL)
    assert len(found) == 1  # (tools/make_screenshots.py takes them too)
    return found[0]


@pytest.mark.usefixtures("display")
def test_the_first_program_is_complete(tmp_path):
    (tmp_path / "Form1.py").write_text(block("python"), encoding="utf-8")
    (tmp_path / "Form1.form").write_text(block("json"), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("readme_form", tmp_path / "Form1.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    form = module.Form1(tmp_path / "Form1.form")
    try:
        form.show()
        form.Button1_click()
        assert form.Label2.text == "Hello, World!"
        form.TextBox1.text = " Ada "
        form.Button1_click()
        assert form.Label2.text == "Hello, Ada!"
    finally:
        form.root.destroy()


@pytest.mark.usefixtures("display")
def test_it_runs_with_python_alone(tmp_path):
    """As `python Form1.py`, the form closing itself once it's up."""
    code = block("python").replace("    def Button1_click", "    def Form_load(self):\n        self.root.after(100, self.close)\n\n    def Button1_click")
    (tmp_path / "Form1.py").write_text(code, encoding="utf-8")
    (tmp_path / "Form1.form").write_text(block("json"), encoding="utf-8")
    done = subprocess.run([sys.executable, "Form1.py"], cwd=tmp_path, env={**os.environ, "PYTHONPATH": str(ROOT)},
                          capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0 and not done.stderr


def test_its_pictures_are_there():
    names = re.findall(r"!\[.+?\]\(https://raw\.githubusercontent\.com/joseph-coleman/readymade/main/(.+?)\)", README)
    assert len(names) == README.count("![") == 4
    assert all((ROOT / name).is_file() for name in names)
    assert json.loads(block("json"))["name"] == "Form1"
