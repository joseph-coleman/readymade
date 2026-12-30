"""Finding what a docstring says about an argument, in each of the usual styles."""

import textwrap

from readymade.ide import docstrings

NUMPY = textwrap.dedent("""\
    Read a file.

    sep : not this one, as it's before the parameters.

    Parameters
    ----------
    path : str
        The file.
    sep : str, default ','
        What's between values, as in :func:`~csv.reader`.

        ``None`` guesses.
    how : {'left', 'right'},
        default 'left'
        Which side.
    first, last : int
        Rows to read.
    **kwds
        The rest.

    Returns
    -------
    list
    """)
GOOGLE = textwrap.dedent("""\
    Read a file.

    Args:
        path (str): The file.
        sep (str, optional): What's between
            values.
        limit: How many rows.

    Returns:
        A list.
    """)
SPHINX = textwrap.dedent("""\
    Read a file.

    :param str path: The file.
    :param sep: What's between
        values.
    :type sep: str or None
    :returns: a list
    """)


def test_numpys_style():
    assert docstrings.argument(NUMPY, "path") == ("str", "The file.")
    assert docstrings.argument(NUMPY, "sep") == ("str, default ','", "What's between values, as in reader.\n\nNone guesses.")
    assert docstrings.argument(NUMPY, "how") == ("{'left', 'right'}, default 'left'", "Which side.")
    assert docstrings.argument(NUMPY, "last") == ("int", "Rows to read.")
    assert docstrings.argument(NUMPY, "kwds") == ("", "The rest.")
    assert docstrings.argument(NUMPY, "missing") is None


def test_googles_and_sphinxs_styles():
    assert docstrings.argument(GOOGLE, "path") == ("str", "The file.")
    assert docstrings.argument(GOOGLE, "sep") == ("str, optional", "What's between\nvalues.")
    assert docstrings.argument(GOOGLE, "limit") == ("", "How many rows.")
    assert docstrings.argument(SPHINX, "path") == ("str", "The file.")
    assert docstrings.argument(SPHINX, "sep") == ("str or None", "What's between values.")
    assert docstrings.argument("", "sep") is None


def test_pythons_own_style():
    doc = "Prints the values.\n\nsep\n  string inserted between values.\nend\n  string appended."
    assert docstrings.argument(doc, "sep") == ("", "string inserted between values.")


def test_reflowing_joins_paragraphs_only():
    long = "This line is about as long as a docstring's lines usually are,"
    assert docstrings.reflow(f"{long}\nand goes on.\n\nAnother.") == f"{long} and goes on.\n\nAnother."
    kept = f"{long}\n* a list's item\n* another\n\n>>> code(that_is_long_enough_to_look_like_a_paragraph, 1)\nresult"
    assert docstrings.reflow(kept) == kept
    assert docstrings.reflow(f"* {long}\n  and goes on.") == f"* {long} and goes on."
