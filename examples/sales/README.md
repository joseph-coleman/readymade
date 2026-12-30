# A DataTable and pandas

Sales in a DataTable, with [pandas](https://pandas.pydata.org) doing the sums. The DataTable
is where people see and edit the rows. pandas does what it's good at: choosing rows, working on
whole columns, grouping. Open it in the IDE:

    readymade examples/sales

pandas isn't part of Python. It's listed in the project's **pyproject.toml**, so choose
**Project > Create Environment...** to install it, then press **F5**. (examples/plot says more
about a project's libraries.)

**Try:** edit a Qty, and the summary at the bottom follows. Sort the sales by Item, choose a
category and click **10% off**: only that category's prices change, wherever its rows are now.

## Changing some of the rows

```python
df = self.Sales.to_pandas()
chosen = df.loc[df["Category"] == "Car"].copy()
chosen["Price"] = 0.9 * chosen["Price"]
self.Sales.update_pandas(chosen)
```

- `to_pandas()` gives a copy of the rows as a DataFrame. Changing it doesn't change the table.
- `update_pandas()` changes the rows the DataFrame has, and leaves the others alone. No row is
  added or deleted. If a value breaks a column's rules, it raises a DataError and nothing
  changes.
- **How it finds the rows:** if a column has `key` set (or the rows came from a database table
  with a key), by that. This table has none, so by the DataFrame's index: `to_pandas()` gives
  each row a number of its own, which stays with it when the table is sorted or other rows are
  deleted. So keep the index: after `reset_index()` or `merge()`, the numbers are others.
- Total is a formula, so it's in the DataFrame as values, and skipped on the way back: the table
  works it out again.

## Replacing all of the rows

```python
totals = df.groupby("Category", observed=True)[["Qty", "Total"]].sum()
totals["Share"] = totals["Total"] / totals["Total"].sum()
self.Summary.from_pandas(totals, columns="keep")
```

- `from_pandas()` replaces every row. `columns="keep"` fills the columns drawn on the form, so
  Total is shown as money and Share as a percent (its `format` is `{:.1%}`). Without it, the columns are made from the DataFrame's, for data you
  don't know beforehand: `self.Table.from_pandas(pd.read_csv("any.csv"))`.
- The group-by's categories are its index. An index with a name becomes a column; plain row
  numbers don't.

## What the columns become

| DataTable | pandas |
|---|---|
| text | `string` |
| number | `Float64`, or `Int64` with `decimals` 0 |
| money | `Float64` |
| check | `boolean` |
| choice | `category` |
| datetime | `datetime64` |
| date, time | Python's `date` and `time` objects |

An empty cell is a missing value (`pd.NA`), and `None` again on its way back.

**Money** is an exact Decimal in a DataTable and a float in pandas, which is much faster there.
It's rounded to the cent again on its way back. A DataFrame can't say that a float is money,
though: columns made from one have it as a number, until you say
`self.Table.columns["Price"].kind = "money"`.

Hidden columns are left out unless you ask: `to_pandas(hidden=True)`. A key is always there,
as `update_pandas()` needs it.
