"""A DataTable's columns as a pandas DataFrame's, and back: what to_pandas(), from_pandas() and
update_pandas() (readymade.controls.datatable) are made of. Free of Tk, as readymade.data is.

pandas is only imported when one of them is called: programs that don't use it don't need it."""

from __future__ import annotations

import datetime
from decimal import Decimal

_WHOLE_FLOATS = 2 ** 53  # (past it, a float no longer holds every whole number)


def need_pandas(what):
    """The pandas module; ImportError saying how to get it if it isn't installed."""
    try:
        import pandas
    except ImportError as e:
        raise ImportError(f"{what} needs pandas: Project > Add Library... in the IDE, or pip install pandas") from e
    return pandas


def need_frame(df, what):
    pandas = need_pandas(what)
    if not isinstance(df, pandas.DataFrame):
        raise TypeError(f"{what} takes a pandas DataFrame, not a {type(df).__name__}")


# ----- to pandas -----

def series_of(kind, values, index):
    """A column's values as a pandas Series, None as a missing value."""
    pandas = need_pandas("to_pandas()")
    if kind.kind == "choice":
        # (values not among the choices are missing in a Categorical: there are none, as convert() refuses them)
        return pandas.Series(pandas.Categorical(values, categories=list(dict.fromkeys(kind.choices))), index=index)
    if kind.kind == "money":
        values = [None if value is None else float(value) for value in values]
    dtype = {"text": "string", "money": "Float64", "check": "boolean", "datetime": "datetime64[us]",
             "number": "Int64" if kind.decimals == 0 else "Float64"}.get(kind.kind, "object")  # (dates and times)
    return pandas.Series(values, index=index, dtype=dtype)


# ----- from pandas -----

def flat(df):
    """(df with one level of columns, their names text, and its index made columns; its row
    labels). An index of plain numbers with no name isn't data: it's the labels, and makes no
    column. Any other (a group-by's, a pivot's) is a column (or several), and labels is None."""
    pandas = need_pandas("from_pandas()")
    df = df.copy(deep=False)
    # (First, as reset_index() can't add to a pivot's columns when they're a category's.)
    df.columns = [" ".join(str(part) for part in name if str(part)) if isinstance(name, tuple) else str(name)
                  for name in df.columns]
    index = df.index
    if index.nlevels == 1 and index.name is None and (len(df) == 0 or pandas.api.types.is_integer_dtype(index.dtype)):
        return df, index.tolist()
    df = df.reset_index()
    df.columns = [str(name) for name in df.columns]
    return df, None


def values_of(series):
    """A Series' values as Python's own, None for a missing one."""
    import numpy

    def plain(value):
        if hasattr(value, "to_pydatetime"):  # (a Timestamp)
            value = value.to_pydatetime(warn=False)
        elif isinstance(value, numpy.generic):
            value = value.item()
        if isinstance(value, datetime.datetime) and value.tzinfo is not None:
            value = value.replace(tzinfo=None)  # (the time as it reads there: a DataTable has no time zones)
        return value

    return [None if missing else plain(value) for value, missing in zip(series.tolist(), series.isna().tolist())]


def definition_of(name, series):
    """A column's definition (a dict) for a Series: its kind from its dtype, or for one of
    Python's objects, from the values."""
    types = need_pandas("from_pandas()").api.types
    dtype = series.dtype
    if types.is_bool_dtype(dtype):
        return {"name": name, "kind": "check"}
    if types.is_integer_dtype(dtype):
        return {"name": name, "kind": "number", "decimals": 0}
    if types.is_float_dtype(dtype):
        return {"name": name, "kind": "number"}
    if types.is_datetime64_any_dtype(dtype):
        return {"name": name, "kind": "datetime"}
    if hasattr(dtype, "categories"):
        choices = dtype.categories.tolist()
        if choices and all(isinstance(c, str) and c.strip() for c in choices):
            if len({c.strip().lower() for c in choices}) == len(choices):  # (a choice's are told apart so)
                return {"name": name, "kind": "choice", "choices": choices}
            return {"name": name, "kind": "text"}
    return {"name": name, **_kind_of([value for value in values_of(series) if value is not None])}


def _kind_of(values):
    def all_are(*types):
        return bool(values) and all(isinstance(value, types) for value in values)

    if all_are(bool):
        return {"kind": "check"}
    if any(isinstance(value, bool) for value in values):
        return {"kind": "text"}
    if all_are(int):
        return {"kind": "number", "decimals": 0}
    if all_are(int, float):
        return {"kind": "number"}
    if all_are(Decimal) and all(value.is_finite() for value in values):
        return {"kind": "money", "decimals": max(2, *(-value.as_tuple().exponent for value in values))}
    if all_are(datetime.date):  # (a datetime is one too)
        return {"kind": "datetime" if any(isinstance(value, datetime.datetime) for value in values) else "date"}
    if all_are(datetime.time):
        return {"kind": "time"}
    return {"kind": "text"}


def cells_of(kind, series, labels):
    """A Series' values as a column of this kind (a ColumnKind) holds them. ValueError, saying
    which row, for one that can't be."""
    cells = []
    for r, value in enumerate(values_of(series)):
        # pandas makes whole numbers floats (3.0) in a column with one missing: 3 again here,
        # where it would show (a column of set decimals shows those).
        if (isinstance(value, float) and value.is_integer() and abs(value) < _WHOLE_FLOATS
                and (kind.kind == "text" or (kind.kind == "number" and kind.decimals is None))):
            value = int(value)
        try:
            cells.append(kind.convert(value))
        except (ValueError, OverflowError) as e:  # (OverflowError: infinity as a whole number)
            why = str(e) if isinstance(e, ValueError) else f"{kind.name}: {value!r} isn't a whole number"
            raise ValueError(f"row {labels[r] if labels is not None else r}: {why}") from None
    return cells
