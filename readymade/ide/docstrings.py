"""Reading docstrings: what one says about one argument (in NumPy's, Google's or Sphinx's
style, or as Python's own do), and its reStructuredText marks taken out."""

from __future__ import annotations

import re
import textwrap

_NUMPY = re.compile(r"^[ \t]*(Other )?Parameters[ \t]*\n[ \t]*-{3,}[ \t]*$", re.MULTILINE)
_GOOGLE = re.compile(r"^[ \t]*(Args|Arguments|Parameters|Keyword Args|Keyword Arguments):[ \t]*$", re.MULTILINE)


def argument(doc, name):
    """(its type or "", what it's for) as doc describes the argument called name, or None."""
    sphinx = re.search(rf"^([ \t]*):param\s+(?:([^:\n]*?)\s+)?\*{{0,2}}{re.escape(name)}\s*:(.*(?:\n\1[ \t]+\S.*)*)", doc, re.MULTILINE)
    if sphinx:
        kind = sphinx[2] or getattr(re.search(rf":type\s+{re.escape(name)}\s*:\s*(.*)", doc), "group", lambda _: "")(1)
        return plain(kind), plain(re.sub(r"\s*\n\s*", " ", sphinx[3]).strip())
    section = _NUMPY.search(doc)
    numpy = section is not None
    section = section or _GOOGLE.search(doc)
    lines = (doc[section.end():] if section else doc).split("\n")
    # "name", "name : type", "name (type): what it's for", or several: "a, b : type"
    entry = re.compile(rf"^(\s*)(?:\*{{0,2}}\w+\s*,\s*)*\*{{0,2}}{re.escape(name)}(?:\s*,\s*\*{{0,2}}\w+)*\s*"
                       r"(?:\(([^)]*)\))?\s*(?::(?!:)\s*(.*))?$")
    for number, line in enumerate(lines):
        found = entry.match(line)
        if not found:
            continue
        indent, kind, said = len(found[1]), found[2] or "", found[3] or ""
        body = []
        for below in lines[number + 1:]:
            if below.strip() and len(below) - len(below.lstrip()) <= indent:
                break
            body.append(below)
        text = textwrap.dedent("\n".join(body)).strip()
        if numpy:
            kind, said = said, ""
            while kind.endswith(",") and text:  # (a long type goes on, on the next line)
                more, _, text = text.partition("\n")
                kind = f"{kind} {more.strip()}"
        if said or text:
            return plain(kind), plain("\n".join(filter(None, [said, text])))
    return None


def reflow(text):
    """Text with the lines of a paragraph joined, to be wrapped to fit where it's shown. Lists,
    code, tables and short lines stay as they are."""
    lines: list[str] = []
    for line in text.split("\n"):
        before = lines[-1] if lines else ""
        indent = len(line) - len(line.lstrip())
        begins = re.match(r"\s*([-*+\u2022]\s|\d+[.)]\s|\.\. |>>>|\.\.\. |:\w|[-=~]{3,}|\w+ : )", line)
        # (a list item's own lines are indented past its mark)
        mark = re.match(r"\s*(?:[-*+\u2022]|\d+[.)])\s+", before)
        level = mark.end() if mark else len(before) - len(before.lstrip())
        full = len(before.split("\n")[-1]) >= 50 and not before.lstrip().startswith((">>>", "... ", ".. "))
        if line.strip() and full and indent == level and not begins and "  " not in line.strip():
            lines[-1] = f"{before} {line.strip()}"
        else:
            lines.append(line)
    return "\n".join(lines)


def summary(doc):
    """A docstring's first paragraph."""
    return plain(re.split(r"\n\s*\n", doc.strip(), maxsplit=1)[0])


def plain(text):
    """Text without reStructuredText's marks: ``None`` is None, :func:`~os.path.join` is join."""
    text = re.sub(r":(?:\w+:)?\w+:`~[^`]*?([^`.]+)`", r"\1", text)
    text = re.sub(r":(?:\w+:)?\w+:`([^`<]+?)\s*(?:<[^`]*>)?`", r"\1", text)
    text = re.sub(r"``([^`]+)``", r"\1", text)
    return re.sub(r"`([^`<\n]+?)\s*<[^`]*>`_+", r"\1", text)
