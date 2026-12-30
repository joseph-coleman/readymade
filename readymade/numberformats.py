"""How a DataTable's number and money columns show their values: a format as str.format has it,
with one {} for the number and any text around it: "{:,}" (1,234,567), "{:.1%}" (12.5%),
"${:,.2f}", "{:,.1f} kg". Only what's shown: the value stays as it is. Free of Tk."""

from __future__ import annotations

import functools
import re
from decimal import Decimal, InvalidOperation
from string import Formatter
from typing import NamedTuple

_SIGNED = re.compile(r"^(?:.?[<>=^])?[+ ]")  # (a spec that says how a sign shows: "+,.2f")


class _Parts(NamedTuple):
    before: str
    spec: str
    after: str

    @property
    def percent(self):
        return self.spec.endswith("%")


@functools.lru_cache(maxsize=256)
def _parts(format):
    """A format's text before the number, its spec, and the text after. ValueError if it hasn't
    one plain {}."""
    text, spec = ["", ""], None
    for literal, field, found, conversion in Formatter().parse(format):
        text[spec is not None] += literal
        if field is None:
            continue
        if field or conversion or spec is not None or "{" in found:
            raise ValueError("one {} for the number, with nothing in it before the colon")
        spec = found
    if spec is None:
        raise ValueError("no {} for the number")
    return _Parts(text[0], spec, text[1])


def is_percent(format):
    return bool(format) and _parts(format).percent


def check(format, kind, decimals):
    """format, if a column of this kind (number or money) can use it; else ValueError."""
    help = 'a number\'s is like "{:,}" (1,234), "{:,.2f}" (1,234.50), "{:.1%}" (12.5%) or "${:,.2f}"'
    if not isinstance(format, str):
        raise ValueError(f"format: {format!r} isn't text; {help}")
    samples = (Decimal("1234.5"),) if kind == "money" else (1234,) if decimals == 0 else (1234, 1234.5)
    try:
        for sample in samples:
            show(format, sample)
    except (ValueError, OverflowError) as e:
        raise ValueError(f"format: {format!r} can't show the column's numbers ({e}); {help}") from None
    if kind == "money" and is_percent(format):
        raise ValueError(f"format: {format!r} is a percent, for a number column, not money")
    return format


def show(format, value):
    """A number as format shows it. A minus goes before a currency sign: -$5.00, not $-5.00."""
    before, spec, after = _parts(format)
    if value < 0 and before.strip() and not _SIGNED.match(spec):
        return f"-{before}{-value:{spec}}{after}"
    return f"{before}{value:{spec}}{after}"


def bare(format, text):
    """What's typed or pasted as format shows it ("-$1,234.50", "12 kg"), without the format's
    own text ("-1,234.50", "12")."""
    before, _, after = (part.strip() for part in _parts(format))
    text = text.strip()
    if after:
        text = text.removesuffix(after).rstrip()
    if before:
        sign = text[:1] if text[:1] in ("-", "+") else ""
        if text[len(sign):].lstrip().startswith(before):
            text = sign + text[len(sign):].lstrip().removeprefix(before).lstrip()
    return text


def from_percent(text):
    """"12.5%" as 0.125 (worked out as a Decimal: 7% is 0.07, exactly as 0.07 is). ValueError if
    it's not a number."""
    try:
        return float(Decimal(text.strip().removesuffix("%").strip().replace(",", "")) / 100)
    except InvalidOperation:
        raise ValueError(f"{text!r} isn't a number") from None


def as_percent(value):
    """0.125 as "12.5%", with every digit it has: to edit it, and lose nothing."""
    amount = Decimal(repr(value)) * 100
    if not amount.is_finite():
        return str(value)
    text = f"{amount:f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text) + "%"
