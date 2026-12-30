"""examples/sales, a DataTable worked on with pandas: it does what its README.md says (run on a
copy). Skipped without pandas installed."""

import importlib.util
import shutil
import time
from decimal import Decimal as D
from pathlib import Path

import pytest

pytest.importorskip("pandas", minversion="2.0")
pytestmark = pytest.mark.usefixtures("display")
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sales"
AS_PUBLISHED = shutil.ignore_patterns(".readymade", "__pycache__", ".venv")  # (not this machine's)


@pytest.fixture
def form(tmp_path, monkeypatch):
    folder = shutil.copytree(EXAMPLE, tmp_path / "sales", ignore=AS_PUBLISHED)
    monkeypatch.chdir(folder)
    spec = importlib.util.spec_from_file_location("sales", folder / "Form1.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    form = module.Form1("Form1.form")
    form.show()
    for _ in range(10):
        form.root.update()
        time.sleep(0.005)
    yield form
    form.root.destroy()


def test_the_summary(form):
    assert [row.tolist()[:3] for row in form.Summary.rows] == [
        ["Car", 11, D("615.95")], ["Boat", 7, D("341.10")], ["Bike", 5, D("211.85")]]


def test_shares_are_percents(form):
    assert sum(form.Summary["Share"]) == pytest.approx(1)
    assert [form.Summary._tree.set(str(r), "c3") for r in range(3)] == ["52.7%", "29.2%", "18.1%"]


def test_ten_percent_off_one_category(form):
    form.Sales.sort("Item")
    before = {row["Item"]: row["Price"] for row in form.Sales.rows}
    form.Category.text = "Boat"
    form.Discount_click()
    after = {row["Item"]: row["Price"] for row in form.Sales.rows}
    assert after == {**before, "Life jacket": D("39.47"), "Anchor": D("70.20")}
    assert form.Summary[1, "Total"] == D("307.02") and form.Status.text == "10% off 2 Boat rows"
