"""What a row formula uses besides its row: whether only a changed row needs working out again."""

import datetime
import math
import random
from decimal import Decimal

from readymade.formulas import outside

TAX = Decimal("0.2")
RATES = {"car": 2}


def net(row):
    return row["Price"] / (1 + TAX)


def looked_up(row):
    return RATES[row["Kind"]]


def test_formulas_that_use_only_their_row():
    fee, bands = 3, (10, 20)
    for formula in (lambda row: row["Price"] * row["Qty"],
                    lambda row: round(max(row["Price"], 0) * 1.5, 2) if row["Qty"] else None,
                    lambda row: math.ceil(row["Price"]) + fee + bands[0],
                    lambda row, rate=2: row["Price"] * rate,
                    lambda row: sum(row[c] for c in ("A", "B")),
                    lambda row: datetime.timedelta(days=row["Days"]) + row["Start"],
                    net, lambda row: net(row) * 2):
        assert outside(formula) is not None and outside(formula) == outside(formula)


def test_formulas_that_use_what_can_change_unseen():
    class Form:
        rate = 2

    form, rates = Form(), [1, 2]
    for formula in (lambda row: row["Price"] * form.rate, lambda row: row["Price"] * rates[0], looked_up,
                    lambda row: looked_up(row) + 1, lambda row: (datetime.date.today() - row["Start"]).days,
                    lambda row: random.random(), lambda row: row["Price"] * missing,  # noqa: F821
                    lambda row, rates=rates: rates[0], form.__str__, rates.__getitem__, RATES.get):
        assert outside(formula) is None


def test_a_constant_given_another_value_is_seen(monkeypatch):
    fee = 3

    def formula(row):
        return net(row) + fee

    before = outside(formula)
    fee = 4
    assert outside(formula) != before
    before = outside(formula)
    monkeypatch.setitem(globals(), "TAX", Decimal("0.25"))  # (used by net, which it calls)
    assert outside(formula) != before
