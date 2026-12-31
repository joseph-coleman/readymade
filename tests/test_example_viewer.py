"""examples/viewer, the SQLite viewer: it does what its README.md says (run on a copy)."""

import importlib.util
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

pytestmark = pytest.mark.usefixtures("display")
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "viewer"
AS_PUBLISHED = shutil.ignore_patterns(".readymade", "__pycache__", ".venv")


def test_opens_a_database_and_shows_its_tables(tmp_path, monkeypatch):
    folder = shutil.copytree(EXAMPLE, tmp_path / "viewer", ignore=AS_PUBLISHED)
    spec = importlib.util.spec_from_file_location("viewer", folder / "Form1.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path, said = tmp_path / "shop.db", []
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript("CREATE TABLE a (x INTEGER); INSERT INTO a VALUES (1), (2);"
                                 "CREATE TABLE b (y TEXT); INSERT INTO b VALUES ('hi');")
    monkeypatch.setattr(module, "open_file_dialog", lambda *a, **kw: str(path))
    monkeypatch.setattr(module, "msgbox", lambda text, **kw: said.append(text))
    form = module.Form1(folder / "Form1.form")
    form.show()
    try:
        form.OpenButton.click() if hasattr(form.OpenButton, "click") else form.OpenButton_click()
        assert form.Tables.items == ["a", "b"] and len(form.Rows.rows) == 2 and "2 rows in a" in form.Status.text
        form.Tables.text = "b"
        form.Tables_click()
        assert form.Rows[0, "y"] == "hi" and not form.Rows.editable and form.text.startswith("b - ")
        (tmp_path / "shop2.db").write_text("not one" * 200)
        form.open_database(tmp_path / "shop2.db")
        assert "Can't open" in said[0] and len(form.Rows.rows) == 1
    finally:
        if form.Rows.database is not None:
            form.Rows.database.close()
        form.root.destroy()
