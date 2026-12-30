"""Edit > Back and Forward: to where you were before Go to Definition, or a jump from the
Find, Problems or Breakpoints tab, and on again, as a browser's do."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass
from pathlib import Path

from readymade.ide.part import Part

MOST = 50  # places remembered


@dataclass(frozen=True)
class Place:
    """Somewhere in a document. A code line is remembered by its text too, to find it again
    after changes above it (or after the file was closed and opened)."""

    editor: object  # its document, which may have been closed (its path is still where to find it)
    design: bool = False  # in a form's designer, not its code
    line: int = 1
    column: int = 0
    text: str = ""

    def same_as(self, other):
        """Whether it's as good as the same place: the same line."""
        return other is not None and (Path(self.editor.code_path), self.design, self.design or self.line) == (
            Path(other.editor.code_path), other.design, other.design or other.line)


class Navigation(Part):
    def __init__(self, app):
        super().__init__(app)
        self.behind: list[Place] = []
        self.ahead: list[Place] = []

    def forget(self):
        """Another project was opened."""
        self.behind.clear()
        self.ahead.clear()

    def place(self, editor=None, index="insert"):
        """Where you are now (or a place in an editor's code), or None."""
        given, editor = editor is not None, editor or self.app.current_editor()
        if editor is None:
            return None
        if not given and editor.showing_design():
            return Place(editor, design=True)
        text = editor.code.text
        line, column = map(int, text.index(index).split("."))
        return Place(editor, False, line, column, text.get(f"{line}.0", f"{line}.end"))

    @contextlib.contextmanager
    def jump(self, start=None):
        """Around a jump: Back returns to where it started (start, or where you are), if it went anywhere."""
        start = start or self.place()
        yield
        if start is not None and not start.same_as(self.place()):
            if not self.behind or not start.same_as(self.behind[-1]):
                self.behind.append(start)
                del self.behind[:-MOST]
            self.ahead.clear()

    def back(self):
        """Edit > Back."""
        self._go(self.behind, self.ahead)

    def forward(self):
        """Edit > Forward."""
        self._go(self.ahead, self.behind)

    def _go(self, places, others):
        here = self.place()
        while places:
            place = places.pop()
            if place.same_as(here) or not self._show(place):
                continue  # (there already, or its file is gone: the one before it)
            if here is not None:
                others.append(here)
            return

    def _show(self, place):
        editor = place.editor if place.editor in self.editors else None
        if editor is None:
            path = Path(place.editor.code_path)
            if not path.exists():
                return False
            if place.editor.plain or not (place.editor.read_only or path.parent == self.project.folder):
                editor = self.app.files.open_file(path.relative_to(self.project.folder).as_posix())
            else:
                editor = self.app.open_code(path)
            if editor is None:
                return False
        if place.design:
            editor.show_design()
            editor.surface.canvas.focus_set()
        else:
            if editor.has_design:
                editor.show_code()
            else:
                self.app.documents.select(editor.frame)
            editor.code.show_location(self._line_now(editor.code, place), place.column)
        self.app.tab_changed()
        return True

    @staticmethod
    def _line_now(code, place):
        """The line a place is on now: the nearest with its text, or else the one with its number."""
        lines = code.get_source().split("\n")
        same = [n for n, line in enumerate(lines, 1) if line == place.text and line.strip()]
        return min(same, key=lambda n: abs(n - place.line)) if same else min(place.line, len(lines))
