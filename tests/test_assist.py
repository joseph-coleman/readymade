"""Completion and Go to Definition: the form declarations (always), and Jedi's answers (if installed)."""

from pathlib import Path

import pytest

from readymade.ide import assist

FORM_CODE = '''from readymade import Form


class Form1(Form):
    def Button1_click(self):
        self.Label1.te
        self.helper()

    def helper(self):
        pass
'''


def test_forms_declare_their_controls_and_menu_items_for_jedi():
    prepared = assist.prepare(FORM_CODE, "Form1", [("Label", "Label1"), ("Button", "Button1")], ["mnuOpen"])
    lines = prepared.source.split("\n")
    assert lines[3] == "class Form1(Form):"
    assert lines[4].strip().startswith("from readymade import controls as _readymade_controls")
    assert lines[5:8] == ["    Label1: _readymade_controls.Label", "    Button1: _readymade_controls.Button",
                          "    mnuOpen: _readymade_menus.MenuItem"]
    assert prepared.to_jedi(1) == 1 and prepared.to_jedi(6) == 10  # lines below the class move down 4
    assert prepared.from_jedi(10) == 6 and prepared.from_jedi(6) is None  # an added line isn't in the editor
    assert prepared.added[6] == ("control", "Label1", "Label") and prepared.added[8] == ("menu", "mnuOpen", "MenuItem")


def test_code_without_the_form_class_is_left_alone():
    assert assist.prepare("x = 1\n").source == "x = 1\n"
    assert assist.prepare(FORM_CODE, "Renamed", [("Label", "Label1")]).source == FORM_CODE


needs_jedi = pytest.mark.skipif(not assist.AVAILABLE, reason="needs Jedi (pip install -e '.[ide]')")


@pytest.fixture
def ask(tmp_path):
    assistant = assist.Assistant(Path(__file__).parent.parent)
    prepared = assist.prepare(FORM_CODE, "Form1", [("Label", "Label1"), ("Button", "Button1")], ["mnuOpen"])
    path = tmp_path / "Form1.py"

    def ask(kind, line, column):
        method = assistant.complete if kind == "complete" else assistant.definition
        return method(prepared, line, column, path, tmp_path, None)

    ask.path = path
    return ask


@needs_jedi
def test_completion_knows_the_controls(ask):
    assert [c.name for c in ask("complete", 6, 22)] == ["text"]  # self.Label1.te|
    names = [c.name for c in ask("complete", 7, 13)]  # self.|helper()
    assert {"Label1", "Button1", "mnuOpen", "helper", "close", "show"} <= set(names)
    assert not [n for n in names if n.startswith("_readymade")]  # the added lines stay hidden


@needs_jedi
def test_definitions(ask):
    assert ask("definition", 6, 14) == assist.Definition("control", "Label1")
    helper = ask("definition", 7, 15)
    assert (helper.kind, helper.path, helper.line, helper.column) == ("file", ask.path, 9, 8)  # its real line
    form = ask("definition", 1, len("from readymade import "))  # Form
    assert form.kind == "file" and form.path.name == "form.py" and form.name == "Form"


@needs_jedi
def test_help_on_code(tmp_path):
    source = ('import os\nfrom readymade import Form, msgbox\n\n\nclass Form1(Form):\n    def Form_load(self):\n'
              '        self.Label1.text = os.path.join("a", "b").upper()\n        msgbox(len("x"))\n')
    prepared = assist.prepare(source, "Form1", [("Label", "Label1")])
    assistant = assist.Assistant(Path(__file__).parent.parent)

    def help_at(line, column):
        return assistant.help(prepared, line, column, tmp_path / "Form1.py", tmp_path, None)

    assert help_at(7, 14) == ("control", "Label1", "Label")  # the IDE shows the control's own help
    text = help_at(7, 21)  # .text: a readymade property; Jedi doesn't read property docstrings, so readymade does
    assert text.title.endswith(".text") and "The text it shows" in text.text
    join = help_at(7, 36)
    assert join.title == "os.path.join" and join.docs_url == "https://docs.python.org/3/library/os.path.html#os.path.join"
    assert help_at(7, 51).docs_url == "https://docs.python.org/3/library/stdtypes.html#str.upper"
    assert help_at(8, 15).docs_url == "https://docs.python.org/3/library/functions.html#len"
    msgbox = help_at(8, 10)
    assert msgbox.title == "readymade.dialogs.msgbox" and "Show a message" in msgbox.text and msgbox.docs_url == ""


@needs_jedi
def test_completion_in_a_control_array(tmp_path):
    source = ("from readymade import Form\n\n\nclass Form1(Form):\n    def Digit_click(self, index):\n"
              "        self.Digit[index].te\n        self.Digit.ad\n")
    prepared = assist.prepare(source, "Form1", [("Button", "Digit[0]"), ("Button", "Digit[1]")])
    assistant = assist.Assistant(Path(__file__).parent.parent)

    def complete(line, column):
        return [c.name for c in assistant.complete(prepared, line, column, tmp_path / "Form1.py", tmp_path, None)]

    assert complete(6, 28) == ["text"]  # self.Digit[index].te|: one of the Buttons
    assert complete(7, 21) == ["add"]  # self.Digit.ad|: the array
    # F1 and Go to Definition on self.Digit: its first control (the designer selects it; help shows index)
    assert assistant.help(prepared, 6, 17, tmp_path / "Form1.py", tmp_path, None) == ("control", "Digit[0]", "Button")


@needs_jedi
def test_completion_of_arguments_an_overload_hides(tmp_path):
    # As pandas 3 declares read_csv: most arguments are only in the function itself, after its overloads.
    (tmp_path / "reader.py").write_text(
        "from typing import overload\n\n\n"
        "@overload\ndef read(path, *, chunksize: int, **kwds) -> list: ...\n\n\n"
        "@overload\ndef read(path, *, chunksize: None = ..., **kwds) -> str: ...\n\n\n"
        "def read(path, *, sep=',', skiprows=None, skipfooter=0, chunksize=None):\n    return path\n", encoding="utf-8")
    assistant = assist.Assistant(Path(__file__).parent.parent)

    def complete(call):  # at the | in it
        source = "import reader\n\nx = 1\n" + call.replace("|", "")
        before = ("import reader\n\nx = 1\n" + call).split("|")[0]
        found = assistant.complete(assist.prepare(source), before.count("\n") + 1, len(before.split("\n")[-1]),
                                   tmp_path / "main.py", tmp_path, None)
        return [c.name for c in found if c.name.endswith("=")]

    assert complete('reader.read("a.csv", |)') == ["chunksize=", "sep=", "skipfooter=", "skiprows="]
    assert complete('reader.read("a.csv", sk|)') == ["skipfooter=", "skiprows="]
    assert complete('reader.read("a.csv",\n            sep=";", s|)') == ["skipfooter=", "skiprows="]  # sep is given
    assert complete('reader.read("a.csv", sep=s|)') == []  # a value, not an argument's name
    assert complete('reader.read("a.csv", sep=[1, s|])') == []
    assert complete('reader.read("s|")') == []


@needs_jedi
def test_describing_completions(tmp_path):
    (tmp_path / "reader.py").write_text(
        "from typing import overload\n\n\n"
        "@overload\ndef read(path, *, chunksize: int, **kwds) -> list: ...\n\n\n"
        "@overload\ndef read(path, *, chunksize: None = ..., **kwds) -> str: ...\n\n\n"
        "def read(path, *, sep: str = ',', skiprows: int | None = None, chunksize=None):\n"
        '    \"\"\"Read a file.\n\n    Parameters\n    ----------\n    skiprows : int, optional\n'
        '        Lines to skip.\n    \"\"\"\n\n\n'
        'class Box:\n    def __init__(self, width=3):\n        \"\"\"Args:\n            width: How wide.\n        \"\"\"\n',
        encoding="utf-8")
    assistant = assist.Assistant(Path(__file__).parent.parent)

    def describe(code, chosen):
        source = "import reader\nfrom readymade import Form\n\n\nclass Form1(Form):\n    def go(self):\n        " + code
        prepared = assist.prepare(source, "Form1", [("Label", "Label1")])
        return assistant.describe(prepared, 7, 8 + len(code), tmp_path / "Form1.py", tmp_path, None, chosen)

    skiprows = describe("reader.read('a', ", "skiprows=")
    assert (skiprows.title, skiprows.subtitle) == ("skiprows", "argument of read")
    assert skiprows.text == "int, optional, default None\n\nLines to skip."
    assert describe("reader.read('a', ", "sep=").text == "str, default ','\n\nRead a file."  # (nothing on sep itself)
    assert describe("reader.Box(", "width=").text == "default 3\n\nHow wide."
    read = describe("reader.", "read")
    assert read.text.startswith("read(path, *, sep=',', skiprows=None, chunksize=None)\n\nRead a file.")
    assert describe("self.", "Label1") == ("control", "Label1", "Label")
    assert "The text it shows" in describe("self.Label1.", "text").text
    assert describe("reader.", "nothing") is None and describe("", "if") is None
