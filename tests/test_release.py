"""The release notes taken from CHANGELOG.md, and the IDE's icon."""

import importlib.util
import tkinter as tk
from pathlib import Path

import pytest

from readymade.ide import appicon

TOOLS = Path(__file__).resolve().parent.parent / "tools"
CHANGELOG = """# Changes

## 0.3.0 (unreleased)

### New

- A thing

## 0.2.0 (2026-10-17)

- Another

## 0.1.0 (2026-10-12)
"""


@pytest.fixture
def release_notes():
    spec = importlib.util.spec_from_file_location("release_notes", TOOLS / "release_notes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_versions_notes(release_notes):
    assert release_notes.notes("v0.2.0", CHANGELOG) == "- Another\n"
    assert release_notes.notes("v0.3.0rc1", CHANGELOG) == "### New\n\n- A thing\n"


@pytest.mark.parametrize("tag, why", [("v0.3.0", "still has 0.3.0 as"), ("v0.1.0", "says nothing"),
                                      ("v0.4.0", "no section for 0.4.0"), ("v0.2", "no section"), ("latest", "isn't a")])
def test_notes_that_arent_ready(release_notes, tag, why):
    with pytest.raises(ValueError, match=why):
        release_notes.notes(tag, CHANGELOG)


def test_the_changelog_has_every_version(release_notes):
    text = release_notes.CHANGELOG.read_text(encoding="utf-8")
    for tag in ("v0.0.1", "v0.1.0", "v0.2.0", "v0.3.0rc1"):
        assert release_notes.notes(tag, text)


def test_the_ides_icon(display):
    root = tk.Tk()
    try:
        appicon.show(root)
        root.update()
        assert [image.width() for image in root.app_icon] in (list(appicon.SIZES), [512])
    finally:
        root.destroy()
    assert (appicon.ICONS / "readymade.ico").is_file()
