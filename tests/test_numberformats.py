"""How number and money columns show: format, percents typed, and the Columns dialog's part."""

import csv
from decimal import Decimal as D

import pytest

from readymade import Form, formfile, numberformats
from readymade.controls import REGISTRY
from readymade.controls.datatable import ColumnKind


def column(kind="number", format="{:,}", **settings):
    return ColumnKind.of({"name": "N", "kind": kind, "format": format, **settings})


def test_shown_so_and_kept_as_it_is():
    assert column().show(1234567) == "1,234,567" and column(format="{:,.2f}").show(1234.5) == "1,234.50"
    percent = column(format="{:.1%}")
    assert percent.show(0.125) == "12.5%" and percent.text(0.125) == "0.125" and percent.show(None) == ""
    assert column(format="{:,.1f} kg").show(-12) == "-12.0 kg"
    dollars = column("money", "${:,.2f}")
    assert dollars.show(D("1234.5")) == "$1,234.50" and dollars.show(D(-5)) == "-$5.00"
    assert dollars.text(D("1234.50")) == "1234.50" and column("money", "${:+,.2f}").show(D(-5)) == "$-5.00"
    assert column("money", "\u00a5{:,.0f}", decimals=0).show(D(1500)) == "\u00a51,500"
    assert column(decimals=2).text(1234.5) == "1234.50"


def test_read_back_as_shown():
    dollars, kilos, percent = column("money", "${:,.2f}"), column(format="{:,.1f} kg"), column(format="{:.1%}")
    assert [dollars.convert(t) for t in ("-$1,234.50", "$5", "5", "-5")] == [D("-1234.50"), D(5), D(5), D(-5)]
    assert kilos.convert("1,234.5 kg") == 1234.5 and kilos.convert("7kg") == 7
    assert percent.convert("12.5%") == 0.125 and percent.convert("0.125") == 0.125 and percent.convert("7 %") == 0.07
    for text, value in (("12.5", 0.125), ("12.5%", 0.125), ("0.125", 0.00125), ("7", 0.07), ("-1,000", -10), ("", None)):
        assert percent.read(text) == value  # (typed: a percent, with its sign or not)
    for kind, bad in ((percent, "lots"), (kilos, "kg"), (column(), "5%"), (dollars, "$")):
        with pytest.raises(ValueError, match="^N: .*isn't a number"):
            kind.read(bad)


def test_editing_loses_nothing():
    percent = column(format="{:.0%}")
    for value in (0.12345, 1 / 3, 0.07, 1, 0, -2.5, 1e-9, 1e20):
        assert percent.read(percent.editing(value)) == value
    assert percent.editing(0.12345) == "12.345%" and percent.editing(1) == "100%"
    assert column(format="{:,.0f}").editing(1234.56) == "1234.56"


def test_formats_that_cant_be():
    for bad in (",.2f", "{} of {}", "{x}", "{0}", "{:q}", "{!r}", "{", "{:{}}", "{:d}", "%Y-%m-%d", 5):
        with pytest.raises(ValueError, match="^N: format: "):
            column(format=bad)
    assert column(format="{:,d}", decimals=0).show(1234) == "1,234"  # (whole numbers can have it)
    with pytest.raises(ValueError, match="percent"):
        column("money", "{:.1%}")
    with pytest.raises(ValueError, match="format is for a"):
        column("text")
    assert numberformats.show("{{{:.1f}}}", 2) == "{2.0}"


def test_its_definition():
    percent = column(format="{:.1%}", max="50%")
    assert percent.max == 0.5 and percent.line() is None
    assert ColumnKind.of(percent.definition()) == percent
    assert ColumnKind.of("N : number").format == "" and ColumnKind.of("N : number").definition() == {
        "name": "N", "kind": "number"}


# ----- in a DataTable -----

@pytest.fixture
def table(display, tmp_path):
    design = formfile.FormDesign(name="Form1", width=480, height=260)
    spec = REGISTRY["DataTable"].new_spec("Stock", 8, 8, 460, 240)
    spec["columns"] = [{"name": "Margin", "kind": "number", "format": "{:.0%}"},
                       {"name": "Price", "kind": "money", "format": "${:,.2f}"}]
    design.controls.append(spec)
    formfile.save(design, tmp_path / "Form1.form")
    form = Form(tmp_path / "Form1.form")
    form.show()
    form.Stock.rows = [[0.12345, 1234.5], [0.5, -5]]
    form.root.update()
    yield form.Stock
    form.root.destroy()


def cells(table):
    return [list(table._tree.item(i, "values")) for i in ("0", "1")]


def test_editing_cells(table):
    assert cells(table) == [["12%", "$1,234.50"], ["50%", "-$5.00"]]
    table.current = (0, 0)
    table._edit()
    assert table._editor.get() == "12.345%"
    table._finish()
    assert table[0, "Margin"] == 0.12345
    table._edit("20")
    table._finish()
    assert table[0, "Margin"] == 0.2 and cells(table)[0][0] == "20%"
    table.current = (0, 1)
    table._edit("-$1,000")
    table._finish()
    assert table[0, "Price"] == D(-1000) and cells(table)[0][1] == "-$1,000.00"


def test_copy_paste_and_csv_have_the_value(table, tmp_path):
    table.current = (0, 0)
    table.copy()
    assert table._tree.clipboard_get() == "0.12345"
    table.current = (1, 0)
    table.paste()
    assert table[1, "Margin"] == 0.12345
    table.paste("12.5%")
    assert table[1, "Margin"] == 0.125
    table.save_csv(tmp_path / "out.csv")
    with open(tmp_path / "out.csv", newline="") as file:
        assert list(csv.reader(file)) == [["Margin", "Price"], ["0.12345", "1234.50"], ["0.125", "-5.00"]]
    before = [row.tolist() for row in table.rows]
    table.load_csv(tmp_path / "out.csv")
    assert [row.tolist() for row in table.rows] == before


def test_changing_the_format_and_the_kind(table):
    margin = table.columns["Margin"]
    margin.format = "{:.2f}"
    assert cells(table)[0][0] == "0.12" and table[0, "Margin"] == 0.12345
    margin.format = None
    assert cells(table)[0][0] == "0.12345"
    margin.format = "{:.1%}"
    margin.kind = "money"  # (a percent isn't money's: gone)
    assert margin.format == "" and cells(table)[0][0] == "0.12"
    price = table.columns["Price"]
    price.kind = "number"  # ($ can stay)
    assert price.format == "${:,.2f}" and cells(table)[0][1] == "$1,234.50"
    price.kind = "date"
    assert price.format == "%Y-%m-%d"
    price.kind = "number"
    assert price.format == ""


def test_the_columns_dialog(display, tmp_path):
    import tkinter as tk

    from readymade.ide.app import App
    from readymade.ide.columneditor import ColumnsEditor

    root = tk.Tk()
    app = App(root, tmp_path / "Hello")
    given = []
    try:
        dialog = ColumnsEditor(app, "columns", ["Margin : number", "Price : money", "Item"], given.append)
        assert "{:.1%}" in dialog.format_field.cget("values")
        dialog.vars["format"].set("{:.1%}")
        assert dialog.sample.cget("text") == "Shown as 12.5%" and dialog.problem.cget("text") == ""
        dialog.vars["format"].set("{:.1")
        assert "format" in dialog.problem.cget("text") and dialog.sample.cget("text") == ""
        dialog.vars["format"].set("{:.1%}")
        dialog.list.selection_set("1")
        dialog.update()
        dialog.vars["format"].set("\u20ac{:,.2f}")
        assert dialog.sample.cget("text") == "Shown as \u20ac1,234.50"
        dialog.list.selection_set("2")
        dialog.update()
        assert not dialog.sample.winfo_manager()
        dialog.ok()
        columns = [ColumnKind.of(line) for line in given[0].splitlines()]
        assert [c.format for c in columns] == ["{:.1%}", "\u20ac{:,.2f}", ""] and "\u20ac" in given[0]
    finally:
        app.runner.stop()
        root.destroy()
