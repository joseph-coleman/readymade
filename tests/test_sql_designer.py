"""A DataTable's database chosen in the designer (dbfile, dbtable, dbmode): its columns there,
its rows as the form loads, its place in a program made with Make EXE; load_sql()'s names."""

import sqlite3
import sys
import tkinter as tk
from contextlib import closing

import pytest

from readymade import Form, form as form_module, formfile, package, sql_tables, user_path
from readymade.controls import REGISTRY

pytestmark = pytest.mark.usefixtures("display")

SHOP = """
CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price DECIMAL(10,2), qty INTEGER, picture BLOB);
INSERT INTO items (name, price, qty) VALUES ('Rake', 12.5, 3), ('Hoe', 9.99, 0), ('Spade', 20, 5);
CREATE TABLE notes (body TEXT, stars INTEGER);
INSERT INTO notes VALUES ('fine', 4), ('meh', 2);
CREATE VIEW cheap AS SELECT name, price FROM items WHERE price < 15;
"""


def make_shop(path):
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(SHOP)
    return path


def select(path, query):
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute(query).fetchall()


# ----- in the program -----

@pytest.fixture
def make_table(tmp_path):
    made = []

    def make(folder=tmp_path, on_load=None, **props):
        design = formfile.FormDesign(name="Form1", width=480, height=260)
        spec = REGISTRY["DataTable"].new_spec("Stock", 8, 8, 460, 240)
        spec.update({"columns": ["name", "qty : number 0", "Picked : check"], "dbfile": "shop.db", "dbtable": "items",
                     **props})
        design.controls.append(spec)
        formfile.save(design, folder / "Form1.form")

        class Form1(Form):
            def Form_load(self):
                if on_load:
                    on_load(self.Stock)

        form = Form1(folder / "Form1.form")
        form.show()
        form.root.update()
        made.append(form)
        return form.Stock

    yield make
    for form in made:
        if form.Stock.database is not None:
            form.Stock.database.close()
        form.root.destroy()


def names(table):
    return [kind.name for kind in table.columns if not kind.hidden]


def test_rows_are_there_before_form_load(make_table, tmp_path):
    shop, seen = make_shop(tmp_path / "shop.db"), []
    table = make_table(on_load=lambda t: seen.append(len(t.rows)))
    assert seen == [3] and names(table) == ["name", "qty", "Picked"]  # (the designer's columns, the key hidden)
    table[0, "qty"] = 4
    table[1, "Picked"] = True  # (the program's own: not saved)
    assert select(shop, "SELECT qty FROM items WHERE id = 1") == [(3,)]  # (only when it's said)
    table.save_sql()
    assert select(shop, "SELECT qty FROM items") == [(4,), (0,), (5,)]


def test_no_database_yet(make_table, tmp_path, capsys):
    table = make_table()
    assert table.database is None and len(table.rows) == 0
    assert "Stock is empty: items wasn't loaded from shop.db (no database" in capsys.readouterr().err
    make_shop(tmp_path / "shop.db")  # (Form_load may make it)
    table.load_sql()
    assert len(table.rows) == 3 and names(table) == ["name", "qty", "Picked"]


def test_rows_never_loaded_make_the_table(make_table, tmp_path, capsys):
    table = make_table(columns=["Item", "Qty : number 0"], dbfile="new.db", dbtable="things")
    table.rows = [["Rake", 3]]
    table.save_sql()
    assert select(tmp_path / "new.db", "SELECT * FROM things") == [("Rake", 3)]
    make_shop(tmp_path / "shop.db")
    late = make_table(dbmode="columns")
    late.dbmode = "editable"
    with pytest.raises(ValueError, match="weren't loaded"):  # (rows there that this never saw)
        late.save_sql()


def test_only_the_columns(make_table, tmp_path):
    make_shop(tmp_path / "shop.db")
    table = make_table(dbmode="columns")
    assert table.database is None and len(table.rows) == 0 and names(table) == ["name", "qty", "Picked"]
    with pytest.raises(ValueError, match="weren't loaded"):
        table.save_sql()


def test_only_read(make_table, tmp_path):
    shop = make_shop(tmp_path / "shop.db")
    table = make_table(dbmode="readonly", editable=False)
    assert len(table.rows) == 3
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        table.database.execute("DELETE FROM items")
    table[0, "qty"] = 100
    for saving in (table.save_sql, lambda: table.save_sql(dbtable="other"),
                   lambda: table.save_sql(shop, "items", replace=True)):
        with pytest.raises(ValueError, match="only read"):
            saving()
    table.save_sql(dbfile="mine.db", dbtable="items")
    assert (table.dbfile, table.dbmode) == ("mine.db", "editable")
    table[0, "qty"] = 101
    table.save_sql()  # (it's the program's own file now)
    assert select(tmp_path / "mine.db", "SELECT max(qty) FROM items") == [(101,)]
    assert select(shop, "SELECT max(qty) FROM items") == [(5,)]


def test_dbmode_in_code_turns_editable_with_it(make_table):
    table = make_table(dbfile="", dbtable="")
    table.dbmode = "readonly"
    assert not table.editable
    table.dbmode = "editable"
    assert table.editable
    with pytest.raises(ValueError, match="dbmode must be one of"):
        table.dbmode = "maybe"


def test_another_table_brings_its_own_columns_and_the_designers_come_back(make_table, tmp_path):
    make_shop(tmp_path / "shop.db")
    table = make_table()
    table.columns["qty"].header = "How many"  # (as Form_load would)
    table.dbtable = "notes"
    assert len(table.rows) == 3  # (it only says which)
    table.load_sql()
    assert names(table) == ["body", "stars"] and len(table.rows) == 2
    table.load_sql(dbtable="items")
    assert names(table) == ["name", "qty", "Picked"] and table.columns["qty"].header == "How many"
    table.load_sql()  # (again: as they are)
    assert table.columns["qty"].header == "How many"
    table.load_sql(columns="schema")
    assert names(table) == ["id", "name", "price", "qty"]


def test_names_and_queries(make_table, tmp_path):
    shop = make_shop(tmp_path / "shop.db")
    table = make_table(dbfile="", dbtable="")
    with pytest.raises(ValueError, match="no database"):
        table.load_sql()
    table.load_sql(dbfile="shop.db", dbtable="items")
    assert (table.dbfile, table.dbtable) == ("shop.db", "items")
    with pytest.raises(ValueError, match="no table 'itmes'"):
        table.load_sql(dbtable="itmes")
    assert table.dbtable == "items"  # (nothing loaded, nothing changed)
    table.load_sql(query="SELECT id, name, qty FROM items WHERE qty > ?", params=(2,))
    table[0, "qty"] = 9
    table.save_sql()
    assert select(shop, "SELECT qty FROM items WHERE id = 1") == [(9,)]
    with pytest.raises(ValueError, match="dbtable=None"):
        table.load_sql(query="SELECT sum(qty) FROM items")
    table.load_sql(dbtable=None, query="SELECT sum(qty) AS total FROM items")
    assert table[0, "total"] == 14 and table.dbtable == ""
    table.load_sql(db=shop, source="SELECT id, qty FROM items", table="items")  # (the names they had)
    assert table.dbtable == "items" and names(table) == ["id", "qty"]
    with pytest.raises(ValueError, match="params are for a query"):
        table.load_sql("shop.db", "items", (1,))
    with pytest.raises(TypeError, match="no argument 'tabel'"):
        table.load_sql(tabel="items")
    table.save_sql(dbfile="backup.db")  # (a table of the same name)
    assert table.dbfile == "backup.db" and len(select(tmp_path / "backup.db", "SELECT * FROM items")) == 3


def test_sql_tables(tmp_path, monkeypatch):
    monkeypatch.setattr(form_module, "_folder", tmp_path)
    make_shop(tmp_path / "sh op#1%.db")  # (characters a URI has its own use for)
    assert sql_tables("sh op#1%.db") == ["items", "notes", "cheap"]
    with pytest.raises(FileNotFoundError):
        sql_tables("none.db")
    assert not (tmp_path / "none.db").exists()
    (tmp_path / "not.db").write_text("not a database, but quite long enough to be looked at" * 20)
    with pytest.raises(sqlite3.DatabaseError):
        sql_tables("not.db")


# ----- in a program made with Make EXE -----

@pytest.fixture
def frozen(tmp_path, monkeypatch):
    """As in a made program: its files in one folder, the user's in another."""
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle), raising=False)
    monkeypatch.setattr(form_module, "_folder", None)
    monkeypatch.setattr(form_module, "_user_name", "Shop")
    monkeypatch.setattr(form_module, "_user_folder", lambda: tmp_path / "user" / "Shop")
    return bundle


def test_a_made_program_edits_the_users_copy(make_table, frozen, tmp_path):
    bundled = make_shop(frozen / "shop.db")
    before = bundled.read_bytes()
    mine = tmp_path / "user" / "Shop" / "shop.db"
    table = make_table(folder=frozen)
    table[0, "qty"] = 50
    table.save_sql()
    assert select(mine, "SELECT qty FROM items WHERE id = 1") == [(50,)] and bundled.read_bytes() == before
    again = make_table(folder=frozen)  # (the next time: the copy's left as it is)
    assert again[0, "qty"] == 50
    assert [p.name for p in mine.parent.iterdir()] == ["shop.db"]


def test_a_made_program_reads_the_bundled_one(make_table, frozen, tmp_path):
    make_shop(frozen / "shop.db")
    assert len(make_table(folder=frozen, dbmode="readonly").rows) == 3
    assert not (tmp_path / "user").exists()
    with pytest.raises(ValueError, match="only read"):
        make_table(folder=frozen, dbmode="readonly").save_sql("shop.db", "copy")


def test_user_path(frozen, tmp_path, monkeypatch):
    assert user_path("notes", "a.txt") == tmp_path / "user" / "Shop" / "notes" / "a.txt"
    assert (tmp_path / "user" / "Shop" / "notes").is_dir() and not user_path("notes", "a.txt").exists()
    monkeypatch.delattr(sys, "frozen")
    monkeypatch.setattr(form_module, "_folder", tmp_path)
    assert user_path("a.txt") == tmp_path / "a.txt"


# ----- in the designer -----

@pytest.fixture
def app(tmp_path):
    from readymade.ide.app import App

    root = tk.Tk()
    app = App(root, tmp_path / "Hello")  # a new project
    make_shop(app.project.folder / "shop.db")
    app.form.add_control("DataTable", 8, 8, 320, 200)
    app.form.select("DataTable1")
    yield app
    app.runner.stop()
    root.destroy()


def test_choosing_a_table_makes_its_columns(app):
    form, props = app.form, app.properties
    spec = form.design.control("DataTable1")
    assert form.choices_for("DataTable1", "dbtable") is None  # (no database yet: typed)
    form.set_property("DataTable1", "dbfile", "shop.db")
    assert tuple(props._editors["dbtable"].cget("values")) == ("", "items", "notes", "cheap")
    form.set_property("DataTable1", "dbtable", "items")
    spec = form.design.control("DataTable1")
    assert [d if isinstance(d, str) else d["name"] for d in spec["columns"]][1:] != ["Amount : number"]
    kinds = form.surface.controls["DataTable1"].columns
    assert [(k.name, k.kind) for k in kinds] == [("id", "number"), ("name", "text"), ("price", "money"), ("qty", "number")]
    assert kinds["name"].required and kinds["id"].readonly
    form.undo()
    assert form.design.control("DataTable1")["columns"] == ["Name", "Amount : number"]
    form.set_property("DataTable1", "dbtable", "cheap")
    assert [k.name for k in form.surface.controls["DataTable1"].columns] == ["name", "price"]
    form.set_property("DataTable1", "dbfile", "later.db")  # (not there yet: the program's to make)
    assert form.design.control("DataTable1")["dbtable"] == "cheap"


def test_not_a_database(app, monkeypatch):
    said = []
    monkeypatch.setattr("readymade.ide.editors.messagebox.showerror", lambda title, text, **kw: said.append(text))
    (app.project.folder / "not.db").write_text("no database at all, whatever its name says it is" * 20)
    assert app.form.set_property("DataTable1", "dbfile", "not.db") is None
    assert "Can't read not.db" in said[0] and app.form.design.control("DataTable1").get("dbfile", "") == ""


def test_a_database_from_elsewhere_is_copied_beside_the_forms(app, tmp_path, monkeypatch):
    make_shop(tmp_path / "other.db")
    monkeypatch.setattr("readymade.ide.editors.filedialog.askopenfilename", lambda **kw: str(tmp_path / "other.db"))
    app.form.choose_file("DataTable1", "dbfile")
    assert app.form.design.control("DataTable1")["dbfile"] == "other.db" and (app.project.folder / "other.db").is_file()


def test_readonly_turns_editable_off_in_the_designer(app):
    form = app.form
    form.set_property("DataTable1", "dbmode", "readonly")
    assert form.design.control("DataTable1")["editable"] is False and not form.surface.controls["DataTable1"].editable
    form.set_property("DataTable1", "editable", "True")  # (to save elsewhere)
    assert form.design.control("DataTable1")["editable"] is True
    form.set_property("DataTable1", "dbmode", "columns")
    assert form.design.control("DataTable1")["editable"] is True


def test_from_database_adds_what_isnt_there(app):
    from readymade.ide.columneditor import ColumnsEditor

    form = app.form
    app.properties._edit_lines("columns")
    dialog = next(w for w in app.root.winfo_children() if isinstance(w, ColumnsEditor))
    assert not hasattr(dialog, "from_database")  # (it names no table)
    dialog.destroy()
    form.set_property("DataTable1", "dbfile", "shop.db")
    form.set_property("DataTable1", "dbtable", "items")
    form.set_property("DataTable1", "columns", "Name : A | B\nMine")
    app.properties._edit_lines("columns")
    dialog = next(w for w in app.root.winfo_children() if isinstance(w, ColumnsEditor) and w.winfo_exists())
    dialog.from_database.invoke()
    assert [c["name"] for c in dialog.columns] == ["Name", "Mine", "id", "price", "qty"]
    assert dialog.columns[0]["kind"] == "choice" and "Added id, price, qty" in dialog.note.cget("text")
    dialog.from_database.invoke()
    assert "Nothing to add" in dialog.note.cget("text") and len(dialog.columns) == 5
    dialog.ok()
    assert len(form.design.control("DataTable1")["columns"]) == 5


def test_make_exe_takes_the_databases_it_should(app):
    from readymade.ide.makeexe import MakeExeDialog

    form, project = app.form, app.project
    form.set_property("DataTable1", "dbfile", "shop.db")
    form.save()
    assert (project.folder / "shop.db", ".") in package.bundled_files(project)[0]
    dialog = MakeExeDialog(app, on_make=lambda: None)
    assert "shop.db (Form1.DataTable1) goes in" in dialog.databases.winfo_children()[0].cget("text")
    dialog.destroy()
    form.set_property("DataTable1", "dbmode", "columns")
    form.save()
    assert (project.folder / "shop.db", ".") not in package.bundled_files(project)[0]
    assert package.databases(project) == [("shop.db", "columns", ["Form1.DataTable1"])]
    assert "set_user_folder('hello')" in package.launcher_source(project, "Form1").lower()
