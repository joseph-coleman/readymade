"""A DataTable's rows as a pandas DataFrame and back: to_pandas(), from_pandas(), update_pandas().
Skipped without pandas installed."""

import datetime
import sqlite3
import sys
from decimal import Decimal as D

import pytest

from readymade import Form, formfile
from readymade.controls import REGISTRY
from readymade.data import DataError

pd = pytest.importorskip("pandas", minversion="2.0")
pytestmark = pytest.mark.usefixtures("display")

COLUMNS = [{"name": "Item", "required": True}, {"name": "Category", "choices": ["car", "boat"]}, "Price : money",
           {"name": "Qty", "kind": "number", "decimals": 0, "min": 0, "default": 1}, "New : check"]
ROWS = [["Mini", "car", "43.85", 2, True], ["Dinghy", "boat", 10, 0, False], ["Beetle", "car", 100, None, None],
        ["Kit", None, None, 5, True]]


@pytest.fixture
def make_table(tmp_path):
    made = []

    def make(columns=COLUMNS, rows=ROWS):
        design = formfile.FormDesign(name="Form1", width=480, height=260)
        design.controls.append(REGISTRY["DataTable"].new_spec("Stock", 8, 8, 460, 240))
        formfile.save(design, tmp_path / "Form1.form")
        form = Form(tmp_path / "Form1.form")
        form.show()
        form.root.update()
        made.append(form)
        form.Stock.columns = columns
        form.Stock.rows = rows
        return form.Stock

    yield make
    for form in made:
        if form.Stock.database is not None:
            form.Stock.database.close()
        form.root.destroy()


@pytest.fixture
def table(make_table):
    return make_table()


def values(table):
    return [row.tolist() for row in table.rows]


# ----- to_pandas -----

def test_dtypes_and_missing_values(table):
    df = table.to_pandas()
    assert [str(t) for t in df.dtypes] == ["string", "category", "Float64", "Int64", "boolean"]
    assert df["Price"][0] == 43.85 and df["Price"].isna().tolist() == [False, False, False, True]
    assert df["Category"].cat.categories.tolist() == ["car", "boat"] and pd.isna(df["Category"][3])
    assert df.index.tolist() == [0, 1, 2, 3]


def test_dates_and_an_empty_table(make_table):
    columns = ["Day : date", "At : time", "When : datetime", "Size : number"]
    row = [datetime.date(2026, 10, 1), datetime.time(9, 30), datetime.datetime(1500, 1, 2, 3, 4), 1.5]
    table = make_table(columns, [row, [None] * 4])
    df = table.to_pandas()
    assert df["Day"][0] == row[0] and df["At"][0] == row[1] and str(df["When"].dtype) == "datetime64[us]"
    table.from_pandas(df)
    assert values(table) == [row, [None] * 4]
    assert [table.columns[i].kind for i in range(4)] == ["date", "time", "datetime", "number"]
    table.rows = []
    df = table.to_pandas()
    assert len(df) == 0 and list(df.columns) == ["Day", "At", "When", "Size"]
    table.from_pandas(df)
    assert values(table) == []


def test_hidden_and_formula_columns(table):
    table.columns.append({"name": "Total", "kind": "money", "formula": lambda row: row["Price"] * row["Qty"]})
    table.columns["New"].hidden = True
    df = table.to_pandas()
    assert "New" not in df and df["Total"][0] == 87.7
    assert "New" in table.to_pandas(hidden=True)
    table.columns["Item"].key = True
    table.columns["Item"].hidden = True
    assert "Item" in table.to_pandas()  # (the key, always)


def test_without_pandas(table, monkeypatch):
    monkeypatch.setitem(sys.modules, "pandas", None)
    with pytest.raises(ImportError, match="Add Library"):
        table.to_pandas()


# ----- update_pandas -----

def test_update_some_rows(table):
    before = values(table)
    df = table.to_pandas()
    cars = df.loc[df["Category"] == "car"].copy()
    cars["Price"] = 0.9 * cars["Price"]
    table.update_pandas(cars)
    assert table["Price"].tolist() == [D("39.47"), D("10.00"), D("90.00"), None]  # (39.465: a half up)
    before[0][2], before[2][2] = D("39.47"), D("90.00")
    assert values(table) == before


def test_unchanged_is_a_round_trip(table):
    before = values(table)
    table.update_pandas(table.to_pandas(hidden=True))
    assert values(table) == before
    table.from_pandas(table.to_pandas(), columns="keep")
    assert values(table) == before


def test_update_finds_rows_that_moved(table):
    df = table.to_pandas()
    table.sort("Item")
    del table.rows[0]  # (Beetle)
    table.rows.insert(0, ["New one", "car", 1, 1, False])
    table.update_pandas(df.loc[df["Item"] == "Mini", ["Qty"]].assign(Qty=9))
    assert {row["Item"]: row["Qty"] for row in table.rows} == {"New one": 1, "Dinghy": 0, "Kit": 5, "Mini": 9}
    with pytest.raises(ValueError, match="no row number 2"):  # (Beetle's gone: not another row's)
        table.update_pandas(df)
    assert table.to_pandas().index.tolist() == [4, 1, 3, 0]


def test_an_old_frame_never_changes_new_rows(table):
    df = table.to_pandas()
    table.rows = ROWS
    with pytest.raises(ValueError, match="no row number 0"):
        table.update_pandas(df.assign(Qty=7))
    assert table["Qty"].tolist() == [2, 0, None, 5]


def test_update_by_key(table):
    table.columns["Item"].key = True
    df = table.to_pandas().reset_index(drop=True).iloc[::-1].reset_index(drop=True)
    df["Qty"] = [1, 2, 3, 4]
    table.update_pandas(df)
    assert table["Qty"].tolist() == [4, 3, 2, 1]
    table.update_pandas(df[["Item", "Qty"]].set_index("Item") * 2)  # (the key as the index)
    assert table["Qty"].tolist() == [8, 6, 4, 2]
    with pytest.raises(ValueError, match="needs Stock's key, Item"):
        table.update_pandas(df[["Qty"]])
    with pytest.raises(ValueError, match="no row Item Yacht"):
        table.update_pandas(df.replace({"Item": {"Mini": "Yacht"}}))
    with pytest.raises(ValueError, match="twice"):
        table.update_pandas(pd.concat([df, df]))


def test_a_refused_update_changes_nothing(table):
    before, df = values(table), table.to_pandas()
    with pytest.raises(DataError, match="less than"):
        table.update_pandas(df.assign(Price=1.0, Qty=[1, 1, 1, -1]))
    with pytest.raises(ValueError, match="row 0: Price: 'lots'"):
        table.update_pandas(df.assign(Qty=8, Price="lots"))
    with pytest.raises(ValueError, match="no column 'Discount'"):
        table.update_pandas(df.assign(Qty=8, Discount=1))
    with pytest.raises(ValueError, match="needs the index"):
        table.update_pandas(df[["Category", "Qty"]].set_index("Category"))
    with pytest.raises(TypeError, match="DataFrame"):
        table.update_pandas([[1]])
    with pytest.raises(ValueError, match="isn't a whole number"):
        table.update_pandas(df[["Qty"]].astype(float).fillna(float("inf")))
    assert values(table) == before
    with table.unchecked():
        table.update_pandas(df.assign(Qty=-1))
    assert table["Qty"].tolist() == [-1] * 4
    table.update_pandas(table.to_pandas().assign(Price=5.0))  # (Qty's rule broken already: not this change's)
    assert table["Price"].tolist() == [D(5)] * 4


def test_update_works_formulas_out_and_skips_them(table):
    table.columns.append({"name": "Total", "kind": "money", "formula": lambda row: row["Price"] * row["Qty"]})
    df = table.to_pandas().iloc[:1].assign(Qty=10, Total=1.0)
    table.update_pandas(df)
    assert table[0, "Total"] == D("438.50")


# ----- from_pandas -----

def test_columns_from_the_dtypes(table):
    df = pd.DataFrame({"n": [1, 2], "x": [1.5, None], "ok": [True, False], "s": ["a", None],
                       "when": pd.to_datetime(["2026-10-01 09:30", None]).tz_localize("UTC"),
                       "size": pd.Categorical(["S", "M"], categories=["S", "M", "L"]), "cost": [D("1.255"), D("2")],
                       "case": pd.Categorical(["a", "A"]), "mix": [1, "b"], 7: [3, None],
                       "span": pd.to_timedelta([1, 2], unit="D")})
    table.from_pandas(df)
    kinds = {name: table.columns[name].kind for name in table.names}
    assert kinds == {"n": "number", "x": "number", "ok": "check", "s": "text", "when": "datetime", "size": "choice",
                     "cost": "money", "case": "text", "mix": "text", "7": "number", "span": "text"}
    assert table.columns["size"].choices == ["S", "M", "L"] and table.columns["cost"].decimals == 3
    assert values(table)[0][:7] == [1, 1.5, True, "a", datetime.datetime(2026, 10, 1, 9, 30), "S", D("1.255")]
    assert values(table)[1][:5] == [2, None, False, None, None]
    assert table["case"].tolist() == ["a", "A"] and str(table[0, "7"]) == "3"


def test_group_bys_and_pivots(table):
    df = table.to_pandas()
    table.from_pandas(df.groupby("Category", observed=True)[["Qty"]].sum())
    assert table.names == ["Category", "Qty"] and values(table) == [["car", 2], ["boat", 0]]
    table.from_pandas(df.pivot_table(index="New", columns="Category", values="Qty", aggfunc="sum", observed=True))
    assert table.names[0] == "New" and "car" in table.names
    table.from_pandas(df.groupby("Category", observed=True).agg({"Qty": ["min", "max"]}))
    assert table.names == ["Category", "Qty min", "Qty max"]


def test_keep_the_columns(table):
    table.from_pandas(pd.DataFrame({"item": ["Van"], "PRICE": [43.849999], "Other": [1]}), columns="keep")
    assert values(table) == [["Van", None, D("43.85"), 1, None]]  # (Qty's default)
    before = values(table)
    with pytest.raises(DataError):
        table.from_pandas(pd.DataFrame({"Item": ["Van", None]}), columns="keep")
    with pytest.raises(ValueError, match="none of Stock's columns"):
        table.from_pandas(pd.DataFrame({"Other": [1]}), columns="keep")
    with pytest.raises(ValueError, match="same name"):
        table.from_pandas(pd.DataFrame([[1, 2]], columns=["a", "A"]))
    with pytest.raises(ValueError, match="schema"):
        table.from_pandas(pd.DataFrame({"Item": ["Van"]}), columns="mine")
    assert values(table) == before


def test_part_of_the_frame_loaded_updates_it(table):
    df = pd.DataFrame({"a": [1, 2, 3]})
    df = df[df["a"] > 1]
    table.from_pandas(df)
    table.update_pandas(df[df["a"] == 3] * 10)
    assert table["a"].tolist() == [2, 30]


# ----- with a database -----

def test_update_then_save_to_the_database(make_table, tmp_path):
    path = tmp_path / "shop.db"
    with sqlite3.connect(path) as connection:
        connection.executescript("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, price DECIMAL(10,2));"
                                 "INSERT INTO items (name, price) VALUES ('Rake', 12.5), ('Hoe', 9.99);")
    connection.close()
    table = make_table()
    table.load_sql(path, "items")
    table.columns["id"].hidden = True
    table.rows.append({"name": "Spade", "price": 20})  # (no id till it's saved)
    df = table.to_pandas()
    assert "id" in df
    df["price"] = df["price"] * 2
    table.update_pandas(df.iloc[1:])
    assert table["price"].tolist() == [D("12.50"), D("19.98"), D("40.00")]
    changes = table.changes()
    assert changes.edited == [1] and changes.added == [2] and not changes.deleted and not changes.columns
    table.save_sql()
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT * FROM items").fetchall() == [(1, "Rake", 12.5), (2, "Hoe", 19.98),
                                                                        (3, "Spade", 40)]
    connection.close()
    table.from_pandas(df)  # (its own columns: no longer the database's)
    assert table.database is None and not table.changed
    with pytest.raises(ValueError, match="weren't loaded from a database"):
        table.save_sql()
