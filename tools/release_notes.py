"""Print a version's notes for its GitHub release: its section of CHANGELOG.md.

    python tools/release_notes.py v0.3.0

The release workflow runs it before publishing anything: it fails (saying why) if the version
has no section, an empty one, or one still marked (unreleased). A pre-release (v0.3.0rc1) has
the notes of the version it leads to, which may still be marked.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


def notes(tag, changelog):
    """The notes for a tag, from the changelog's text. ValueError if they aren't ready."""
    found = re.fullmatch(r"v?(\d+(?:\.\d+)*)((?:a|b|rc|\.?dev)\d*)?", tag)
    if found is None:
        raise ValueError(f"{tag!r} isn't a version's tag, like v0.3.0 or v0.3.0rc1")
    version, prerelease = found.groups()
    # Each section: its heading's version, the rest of the heading, and what's under it.
    sections = re.findall(r"^## (\S+)[ \t]*(.*)\n((?:(?!## ).*(?:\n|\Z))*)", changelog, re.MULTILINE)
    for name, rest, text in sections:
        if name != version:
            continue
        if not text.strip():
            raise ValueError(f"CHANGELOG.md says nothing under {version}")
        if "unreleased" in rest.lower() and not prerelease:
            raise ValueError(f"CHANGELOG.md still has {version} as {rest}: put the date there")
        return text.strip() + "\n"
    raise ValueError(f"CHANGELOG.md has no section for {version} (a line: ## {version} (the date))")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        print(notes(sys.argv[1], CHANGELOG.read_text(encoding="utf-8")), end="")
    except ValueError as e:
        sys.exit(f"release_notes: {e}")


if __name__ == "__main__":
    main()
