"""What a DataTable's row formula (lambda row: row["Price"] * row["Qty"]) depends on besides its
row. One that uses nothing else needs working out again only for a row that changes; one that
reads the form, say (lambda row: row["Price"] * self.rate), for every row, as what it reads may
have changed since."""

from __future__ import annotations

import builtins
import datetime
import dis
import functools
import re
import types
from decimal import Decimal
from fractions import Fraction

# Values that can't change where they are (a name can be given another, but that's seen).
_CONSTANTS = (int, float, complex, str, bytes, type(None), Decimal, Fraction, datetime.date, datetime.time,
              datetime.timedelta, datetime.timezone, re.Pattern)
# Modules whose functions give the same for the same, but for those in _CLOCK.
_MODULES = {"math", "cmath", "datetime", "_datetime", "decimal", "_decimal", "fractions", "numbers", "re", "string",
            "statistics", "_statistics", "operator", "_operator", "itertools", "textwrap", "unicodedata", "colorsys"}
_CLOCK = {"now", "today", "utcnow"}
_BUILTINS = {"abs", "all", "any", "ascii", "bin", "bool", "bytes", "chr", "complex", "dict", "divmod", "enumerate",
             "filter", "float", "format", "frozenset", "hash", "hex", "int", "isinstance", "issubclass", "len", "list",
             "map", "max", "min", "oct", "ord", "pow", "range", "repr", "reversed", "round", "set", "slice", "sorted",
             "str", "sum", "tuple", "type", "zip"}


def outside(function):
    """What a function uses besides its arguments, as a tuple to compare with a later one (the
    same: it gives the same for the same row), or None if that can't be known: it uses something
    that can change without a sign, like an object, a list or the time."""
    found = []
    return tuple(found) if _look(function, found, set()) else None


def _look(function, found, seen):
    if not isinstance(function, types.FunctionType):
        return False
    if function in seen:
        return True
    seen.add(function)
    names, plain = _names(function.__code__)
    if not plain:
        return False
    values = [*(function.__defaults__ or ()), *(function.__kwdefaults__ or {}).values()]
    try:
        values += [cell.cell_contents for cell in function.__closure__ or ()]
    except ValueError:  # (not given a value yet)
        return False
    for name in names:
        if name in function.__globals__:
            values.append(function.__globals__[name])
        elif name not in _BUILTINS or not hasattr(builtins, name):
            return False
    return all(_steady(value, found, seen) for value in values)


def _steady(value, found, seen):
    """Whether a value a function uses can't change unseen; it's noted in found."""
    if type(value) is tuple:
        found.append(len(value))
        return all(_steady(item, found, seen) for item in value)
    if isinstance(value, _CONSTANTS):
        found.append((type(value), value))
        return type(value).__module__ in ("builtins", "datetime", "decimal", "fractions", "re")  # (not someone's own kind)
    found.append(value)
    if isinstance(value, types.ModuleType):
        return value.__name__ in _MODULES
    if getattr(value, "__module__", None) in _MODULES:
        return isinstance(value, (type, types.FunctionType, types.BuiltinFunctionType))
    return _look(value, found, seen) if isinstance(value, types.FunctionType) else False


@functools.lru_cache(maxsize=256)
def _names(code):
    """(the global names some code uses, those of functions inside it too, whether that's all
    there is to it: it imports nothing, sets no global and doesn't ask the time)."""
    names, plain = set(), _CLOCK.isdisjoint(code.co_names)
    for step in dis.get_instructions(code):
        if step.opname in ("LOAD_GLOBAL", "LOAD_NAME"):
            names.add(step.argval)
        elif step.opname in ("IMPORT_NAME", "STORE_GLOBAL", "DELETE_GLOBAL", "STORE_DEREF") and (
                step.opname != "STORE_DEREF" or step.argval in code.co_freevars):
            plain = False
    for inner in code.co_consts:
        if isinstance(inner, types.CodeType):
            more, inner_plain = _names(inner)
            names |= more
            plain = plain and inner_plain
    return frozenset(names), plain
