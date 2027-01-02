"""Help topics for F1: controls, forms and menu items (from readymade's own docstrings
and event lists), and a short overview of the IDE. Help on code comes from Jedi;
see assist.py."""

from __future__ import annotations

import inspect
import sys
from dataclasses import dataclass

from readymade import menus, names
from readymade.controls import REGISTRY
from readymade.form import FORM_EVENTS, Form
from readymade.menus import MenuItem


@dataclass(frozen=True)
class Topic:
    title: str
    subtitle: str = ""
    text: str = ""
    docs_url: str = ""  # the Python documentation's page about it, if there is one


# What makes each event's handler run.
EVENTS = {
    "click": "it's clicked (for a list or check box: its choice changes)",
    "dblclick": "it's double-clicked",
    "mousedown": "a mouse button is pressed over it; x and y say where",
    "mouseup": "the mouse button is released; x and y say where",
    "mousemove": "the mouse moves over it; x and y say where",
    "drag": "the mouse moves with its button held down; x and y say where",
    "gotfocus": "it gets the keyboard focus",
    "lostfocus": "it loses the keyboard focus",
    "keypress": "a key is pressed while it has the focus; key is the character typed, or a name like \"Enter\", \"Esc\" or \"Ctrl+S\"",
    "change": "its contents or value change",
    "timer": "interval milliseconds have passed",
    "nodeclick": "a node is chosen (clicked, or with the arrow keys); node is the Node",
    "expand": "a node is opened, showing the nodes under it; node is the Node",
    "collapse": "a node is closed; node is the Node",
    "itemclick": "a row is chosen (clicked, or with the arrow keys); item is the ListItem",
    "columnclick": "a column's header is clicked; column is its number, counting from 0",
    "cellchange": "the user changes a cell (code changing one doesn't run it); row and column are its numbers, "
                  "counting from 0",
    "cellvalidate": "before the user's change to a cell is kept (typed, ticked, chosen, pasted); value is the new "
                    "one, already its column's kind. Return False, or a message saying why, to refuse it "
                    "(cellrefused then says so)",
    "cellrefused": "the user's change to a cell wasn't kept: it can't be the column's kind (letters for a number), "
                   "or cellvalidate refused it; reason says why, for the program to tell the user as it likes "
                   "(the table shows nothing itself)",
    "rowinvalid": "the cursor left a row the user changed (or a paste changed) that breaks the columns' rules; "
                  "problems lists them (each: row, column, value, rule, limit, and str(problem) says it). The "
                  "change is kept: the program decides what to do",
    "rowadd": "the user makes a new row (in the blank row at the bottom); row is its number: a place for defaults",
    "rowdelete": "the user deletes a row (with Delete); row was its number, and values are what it held",
    "rowclick": "the cell cursor moves to another row; row is its number",
    "load": "the form is loaded, before it's first shown",
    "unload": "the form is closing; return True to keep it open",
    "resize": "the form changes size",
    "keydown": "a key goes down anywhere in the form, once (not again as it repeats); key is the key itself, like "
               "\"A\", \"Left\", \"Space\" or \"Shift\": for games, with keyup",
    "keyup": "a key held down is let go (or the form loses the keyboard); key names it as keydown did",
}


def _doc(thing):
    return inspect.getdoc(thing) or ""


def _first_line(thing):
    return _doc(thing).split("\n\n")[0].replace("\n", " ")


def _members(cls, names):
    width = max(len(n) for n in names)
    return "\n".join(f"  {name:<{width}}  {_first_line(getattr(cls, name, None))}" for name in names)


def _events(owner, events):
    """The handlers' lines; for a control array's control (owner "Digit[3]"), the array's
    shared handlers, told which control by index."""
    base, index = names.split_element(owner)
    first = ("self",) if index is None else ("self", "index")
    return "\n".join(
        f"  {base}_{e.name}({', '.join((*first, *e.params))})\n      runs when {EVENTS.get(e.name, e.name)}"
        for e in events
    )


def _methods(cls):
    return [name for name, value in inspect.getmembers(cls)
            if not name.startswith("_") and inspect.isfunction(value) and _doc(value)
            and name not in ("create_widget", "widgets", "design_widgets", "bind_event", "connect",
                             "prop_defaults", "new_spec", "run", "load")]


def control(type_name, name=None):
    """Help on a control type; with name, about that control (its handlers' names use it)."""
    cls = REGISTRY[type_name]
    title = name or type_name
    name = name or f"{type_name}1"
    designable = list(cls.prop_defaults())
    parts = [_doc(cls), "Properties\n" + _members(cls, designable)]
    in_code = [n for n, v in inspect.getmembers(cls) if isinstance(v, property) and not n.startswith("_")
               and n not in designable and _doc(v)]
    if in_code:
        parts.append("More properties, for code\n" + _members(cls, in_code))
    methods = _methods(cls)
    if methods:
        parts.append("Methods\n" + _members(cls, methods))
    parts.append(f"Events (double-click {name} in the designer to write one)\n" + _events(name, cls.events))
    return Topic(title, f"{type_name} control, readymade.controls.{type_name}",
                 "\n\n".join(parts))


def form(name="Form1"):
    parts = [
        _doc(Form),
        "Properties\n" + _members(Form, ["text", "width", "height", "minwidth", "minheight", "maxwidth", "maxheight",
                                         "resizable", "backcolor", "cursor", "default_button", "cancel_button"]),
        "Methods\n" + _members(Form, ["show", "hide", "close", "run", "add_control", "remove_control", "on", "off"]),
        "Events (double-click the form in the designer to write Form_load)\n" + _events("Form", FORM_EVENTS),
    ]
    return Topic(name, "Form, readymade.Form", "\n\n".join(parts))


def menu_item(name):
    parts = [_doc(MenuItem), "Properties\n" + _members(MenuItem, ["text", "enabled", "checked"]),
             f"Event\n  {name}_click(self)\n      runs when it's chosen, or its shortcut is pressed"]
    return Topic(name, "menu item, readymade.menus.MenuItem (Tools > Menu Editor)", "\n\n".join(parts))


def prop(type_name, name):
    """Help on one property: of a control type, or of the form (type_name "Form")."""
    cls = Form if type_name == "Form" else REGISTRY[type_name]
    if name == "name":
        text = "The name your code uses for it, as in self.Label1, and in its handlers' names, like Label1_click."
    elif name == "index":
        text = ("Its index in a control array: controls with one name that share their event handlers, as "
                "VB's did. Digit[0], Digit[1]... are self.Digit[0], self.Digit[1]... in code too, and "
                "Digit_click(self, index) is told which was clicked. Give a control an index (0, say) to start "
                "an array; a pasted copy of one of its controls joins it. Empty: not in one.")
    elif name == "page":
        text = ("Which page of its TabStrip it's on, counting from 0. It shows only while that page does. "
                "Set in the designer: a new number moves it (and what's in it) to that page.")
    else:
        text = _doc(getattr(cls, name, None)) or "(No help for this property yet.)"
    return Topic(name, f"property of {type_name}", text)


def _table(rows):
    width = max(len(left) for left, _ in rows)
    return [f"  {left.ljust(width)}   {right}" for left, right in rows]


def finding(platform=sys.platform):
    """F1 in the find bar or the Find tab."""
    mac = platform == "darwin"

    def keys(shortcut):
        return menus.display(shortcut, platform)

    return Topic("Find and Replace", "in the code window, and in every file", "\n".join([
        f"{keys('Ctrl+F')} finds in the code that's showing; {keys('Ctrl+Alt+F' if mac else 'Ctrl+H')} replaces too.",
        "What's selected is what it looks for to start with. Every match is marked; the count",
        "says which one is chosen (2 of 5).",
        "",
        *_table([(f"Enter, \u2193 or {keys('Ctrl+G' if mac else 'F3')}", "the next match (after the last, the first)"),
                 (f"Shift+Enter, \u2191 or {keys('Ctrl+Shift+G' if mac else 'Shift+F3')}", "the one before"),
                 ("Esc or \u00d7", "close the find bar")]),
        "",
        "  Aa   Match case: with it on, \"Count\" doesn't find \"count\".",
        "  ab   Whole word: \"price\" doesn't find the start of \"prices\".",
        "  .*   Regular expression, as Python's re reads it: pric\\w+ finds price and prices,",
        "       ^def finds def at the start of a line. Replace can use \\1, \\2 for what the",
        "       ( ) groups found: find (\\w+) = (\\w+), replace with \\2 = \\1 to swap them.",
        "",
        "Replace changes the chosen match and goes to the next; Replace All changes every one",
        "(Undo takes them all back at once).",
        "",
        f"Find in Files ({keys('Ctrl+Shift+F')}, the Find tab) looks in all the project's code and other text",
        "files, open ones as they are in their tabs (changes not saved yet included), with the",
        "same three choices. Click a result to go to it.",
    ]))


def panel(name, platform=sys.platform):
    """F1 in one of the IDE's windows: "immediate", "problems", "explorer", "toolbox",
    "locals", "watches", "call stack" or "breakpoints"."""
    def keys(shortcut):
        return menus.display(shortcut, platform)

    topics = {
        "immediate": ("Immediate window", "Python, typed in", [
            "Type a line of Python and press Enter; Up and Down bring back earlier lines.",
            "\"? expression\" prints a value, as VB's Print did: ? Label1.text",
            "",
            "Where it runs:",
            *_table([("Nothing running", "in the IDE itself, to try things out"),
                     ("The program running", "in the program: form is the startup form, its controls go by name"),
                     ("", "(Label1.text), and so does every form that's loaded (forms.Settings)"),
                     ("Paused", "in the paused function, with its variables (from Python 3.13 you"),
                     ("", "can change them: count = 0); Call Stack chooses which function")]),
            "",
            "The program's print() output and its errors appear here too. When the prompt says",
            "input:, the program is waiting for input(), and the next line typed answers it.",
        ]),
        "problems": ("Problems", "what the lint tools find", [
            "Every problem the lint tools find in the project's code, open files or not.",
            "Click one, or press Enter, to go to it.",
            "",
            "Project > Linting... chooses the tools (ruff, pyflakes and the like); they check as you",
            "type and when you save. In the code a problem is underlined, with a dot in the line",
            "numbers (rest the mouse on it to read it), and the bar under the code says what's",
            "wrong on the cursor's line.",
        ]),
        "explorer": ("Project Explorer", "the project's parts", [
            "Forms and Modules: the project's code. Double-click to open; right-click for more",
            "(View Code, Set as Startup, Rename, Remove). F2 renames, changing the code that uses it",
            "too; Remove says first what uses it. Delete removes.",
            "(startup) marks the form F5 shows first.",
            "",
            "The Python row: the interpreter that runs the program. Double-click to choose another;",
            "right-click to create an environment (.venv) for the project.",
            "Libraries: what the program uses (pyproject.toml's dependencies), installed in its",
            "environment. Double-click to add one.",
            "",
            "Files: everything else in the project folder. Text opens in a tab; pictures and the",
            "like in their own program. Right-click for new files and folders, renaming, removing",
            "(to the Recycle Bin or Trash), and Bundle with Make EXE, for files the program needs.",
            "(bundled) marks what Make EXE puts in the program, including the pictures forms show.",
            "Changes made outside readymade show when you come back to it.",
        ]),
        "toolbox": ("Toolbox", "the controls to draw", [
            "Choose a control, then drag on the form to draw it (double-click a tool to drop one in",
            "the middle of the form). Pointer selects and moves controls; it comes back after each",
            "control is drawn (the arrow, top left). Rest the mouse on a tool for its name and what",
            "it's for; F1 with one chosen is help on it. Drag the Toolbox's edge to fit more across.",
        ]),
        "locals": ("Locals", "the paused function's variables", [
            "While the program is paused: the variables of the function chosen in Call Stack (the",
            "one it's paused in, to start with), with their values and types.",
            "",
            "Open an object, list or dict (\u25b8) to see its parts; they stay open as you step.",
            "Double-click a value, or press F2, to change it: type any Python expression and press",
            "Enter (a paused function's own variables can change from Python 3.13).",
            "Resting the mouse on a name in the code shows its value too.",
        ]),
        "watches": ("Watches", "expressions you keep an eye on", [
            "Debug > Add Watch... adds one. The columns: the expression, its value and type, what",
            "it does (Watch), and where it applies (Context).",
            "",
            *_table([("\u0394", "it pauses the program on the line after its value changes"),
                     ("\u25cf", "it pauses the program when its value becomes true"),
                     ("(no mark)", "it only shows its value")]),
            "",
            "While the program runs, a watch not tied to a function shows its value as it changes;",
            "a function's watch shows its value as the function left it. View > Watches shows them",
            "when the program isn't paused. Double-click or Enter to change one, Delete to remove",
            "it, right-click for more.",
        ]),
        "call stack": ("Call Stack", "how the program got here", [
            "While the program is paused: the function it's in at the top, the one that called it",
            "below, and so on (only your project's code; readymade's and Python's are left out).",
            "",
            "Click one to see its place in the code and its variables in Locals; the Immediate",
            "window then runs Python there, and the Watches show their values there.",
        ]),
        "breakpoints": ("Breakpoints", "where the program pauses", [
            "Every breakpoint in the project, and the watches that pause the program.",
            "",
            *_table([("\u25cf  on", "the program pauses before the line runs"),
                     ("\u25cb  off", "switched off: it stays, but the program goes by (click to switch)"),
                     ("\u0394  watch", "a watch that pauses the program (see Watches)")]),
            "",
            "Click a row to go to its line; double-click or Enter for its condition, hit count or",
            f"message; Delete removes it; right-click for more. {keys('Ctrl+Shift+F9')} removes them all.",
        ]),
    }
    title, subtitle, lines = topics[name]
    return Topic(title, subtitle, "\n".join(lines))


def dialog(name, platform=sys.platform):
    """The Help button (or F1) in a dialog: "watch", "breakpoint", "options", "columns" or "make exe"."""
    topics = {
        "watch": ("Add Watch", "keeping an eye on an expression", [
            "Expression: any Python expression: a name (total), a part (self.basket[0]), a test",
            "(total > 100).",
            "",
            "Context: where it applies. A function: worked out only while that function runs, with",
            "its variables. A file: its module's own names. Anywhere: what the paused function sees,",
            "or while the program runs, the forms and controls (as the Immediate window does).",
            "",
            "Watch type:",
            *_table([("Watch the expression", "shows its value when the program is paused (and while"),
                     ("", "it runs, for watches not tied to a function)"),
                     ("Break when true", "pauses the program as soon as it becomes true"),
                     ("", "(once, saying why, if it's neither true nor false, as a"),
                     ("", "numpy array or a DataTable's column is: ask .any() or .all())"),
                     ("Break when it changes", "pauses on the line after its value changes; the message"),
                     ("", "names the line that changed it, marked green (a variable first"),
                     ("", "getting a value counts as a change)")]),
            "",
            "The two that break check after every line in their context, which slows the program,",
            "so choose a function when you can. They're listed in the Breakpoints tab too.",
        ]),
        "breakpoint": ("Breakpoint Condition", "pausing only sometimes", [
            "When this is true: a Python expression, like total > 100. The program pauses only when",
            "it's true. It's checked before the line runs, so the names in it must exist then; one",
            "that fails pauses the program and says why. Empty: whenever the line is reached.",
            "",
            "Hit count: how many times the line has been reached (counted from the start of each",
            "run, and only when the condition is true):",
            *_table([("Always", "every time"),
                     ("is", "only that time: is 3 pauses the third time"),
                     ("at least", "from that time on"),
                     ("a multiple of", "every so many times: 10 pauses the 10th, 20th, ...")]),
            "",
            "Instead of stopping, write this (a logpoint): the program carries on, and writes the",
            "message in the Immediate window each time, with names in {braces} worked out, as a",
            "Python f-string does: total is {subtotal}, or {price:.2f}. It's the print() you'd add",
            "and later remove. A logpoint is a diamond in the line numbers.",
        ]),
        "options": ("Options", "yours, for all your projects", [
            "Code font and Indent: how the code looks, and how many spaces Tab puts in.",
            "Theme: Light, or Dark throughout the IDE; System is whichever your computer is set to. The",
            "forms keep their own colors.",
            "",
            "Break on errors in event handlers: when an event handler fails, the program pauses",
            "at the line that failed, with its variables in Locals, instead of just printing the",
            "error. Continue skips the rest of that event.",
            "",
            "Also where an error is raised, even if a try catches it: pauses as soon as an error",
            "is raised in your code, before any try sees it (VB's Break on All Errors). It finds",
            "errors a try is hiding. It watches every line of your code, so the program runs a",
            "little slower: leave it off until you need it.",
        ]),
        "columns": ("Columns", "what each of a DataTable's columns holds", [
            "A DataTable is a database table on screen: each column holds one kind of value, for",
            "every row, or nothing (None, as a database's NULL). The columns are listed on the left:",
            "Add puts a new one after the one chosen; Move Up and Down change their order. The",
            "chosen one's settings are on the right: those that fit its kind.",
            "",
            *_table([("Name", "what code, CSV files and a database call it: self.Items[\"Qty\"]"),
                     ("Header", "what's shown over it, if not its name (code can use either)"),
                     ("Kind", "what it holds:")]),
            *_table([("    text", "words, as typed (the usual)"),
                     ("    number", "a number: whole, or a float"),
                     ("    money", "an amount, exact to the cent (a decimal.Decimal)"),
                     ("    date", "a day (a datetime.date): its month drops down to choose one"),
                     ("    time", "a time of day (a datetime.time): the times drop down"),
                     ("    datetime", "a day and a time (a datetime.datetime)"),
                     ("    check", "a tick, True or False"),
                     ("    choice", "one of its choices, from a list that drops down")]),
            "",
            "Settings for some kinds:",
            *_table([("Decimal places", "a number's or money's: kept to that many (money's usual: 2;"),
                     ("", "money 0 is whole dollars, or yen)"),
                     ("Format", "how a date or time shows, in strftime's codes: %Y-%m-%d is"),
                     ("", "2026-10-14, %m/%d/%Y is 10/14/2026, %-I:%M %p is 9:30 PM (%-d,"),
                     ("", "%-I: no leading zero). Empty: the usual"),
                     ("", "How a number or money shows, with {} for the number: {:,} is 1,234,"),
                     ("", "{:,.2f} is 1,234.50, {:.1%} is 12.5% (of 0.125), ${:,.2f} is $1,234.50."),
                     ("", "Only how it shows: Decimal places is what's kept (for 12.5%, 3 or empty)"),
                     ("Minutes between", "a time's: the times dropped down are this far apart (30)"),
                     ("Choices", "a choice's, one a line"),
                     ("Most characters", "text's: the longest it can be"),
                     ("Least, Most", "the smallest and largest value a number, money, date or time"),
                     ("", "can have")]),
            "",
            *_table([("Default", "a new row's value (empty: nothing, None)"),
                     ("Required", "it can't be left empty"),
                     ("Unique", "no two rows can hold the same value (empty ones aside)"),
                     ("Key", "what tells rows apart, for a database: required and unique"),
                     ("Readonly", "the user can't change it (code can)"),
                     ("Hidden", "kept, but not shown (a database's key, say)"),
                     ("Temporary", "the program's own (bookkeeping): never saved to a database")]),
            "",
            "The rules (Required, Unique, Key, Least, Most, Most characters) hold for your code:",
            "a change that breaks one raises DataError, and nothing changes. The user's changes are",
            "kept, rules broken and all: the rowinvalid event says what's wrong when the cursor",
            "leaves the row, for your program to decide what to do (and problems() lists them).",
            "Resting the mouse on a row that breaks a rule says which, in a tooltip.",
            "",
            "A formula (a column worked out from others) and a validator (a rule of your own) are",
            "functions, so they're set in code, in Form_load:",
            "    self.Items.columns[\"Total\"].formula = lambda row: row[\"Price\"] * row[\"Qty\"]",
            "    self.Items.columns[\"Price\"].validator = lambda price: price < 1_000_000",
            "",
            "From Database (with dbfile and dbtable set) adds the columns the database's table has and",
            "the list hasn't. A column the database hasn't is the program's own, and isn't saved.",
            "",
            "Each column is checked as you type (what's wrong is said in red); OK won't take one",
            "that's wrong.",
        ]),
        "make exe": ("Make EXE", "a program that runs without Python", [
            "Program name: the program file's name. Version, Company, Description and Copyright:",
            "Windows shows them in the program's Properties > Details; a Mac's Get Info shows the",
            "version and copyright.",
            "",
            "Icon: the program file's, and its windows'. A square .png of 256 pixels or more is best.",
            "",
            "One file: a single program file, easy to hand to people; it starts a little slower,",
            "as it unpacks itself each time. One folder: the program with what it needs beside it;",
            "it starts quicker; hand people the whole folder. On a Mac it's always an .app.",
            "",
            "LICENSES.txt: Python, Tcl/Tk, readymade and most libraries ask for their license",
            "notices to come along when you give a program away; this gathers them, beside it.",
            "",
            "Databases: those your DataTables name (dbfile), and what becomes of each, as its dbmode",
            "says. An editable one goes in, and is copied to the user's data folder the first time",
            "the program needs it; that copy is the user's, so a new version of your program leaves",
            "it alone. The copy's folder has the program's name: keep the name from one version to",
            "the next, or the new one starts with a new copy.",
            "",
            "It's made in the project's dist folder, by PyInstaller in the project's own",
            "environment (installed there the first time).",
        ]),
    }
    title, subtitle, lines = topics[name]
    return Topic(title, subtitle, "\n".join(lines))


def home(platform=sys.platform):
    """The overview, with shortcuts as this system writes them (⌘ on a Mac)."""
    mac = platform == "darwin"

    def keys(shortcut):
        return menus.display(shortcut, platform)

    click = "\u2318-click" if mac else "Ctrl+click"
    ctrl = "\u2318" if mac else "Ctrl"
    redo = "Ctrl+Shift+Z" if mac else "Ctrl+Y"
    complete = "\u2303Space" if mac else "Ctrl+Space"  # the Control key on a Mac too
    step_into = keys("Ctrl+F11") if mac else "F11"  # (macOS keeps F11 for Show Desktop)
    return Topic("readymade", "Visual Basic style forms for Python", "\n".join([
        "Press F1 for help on whatever you're working on: a name in the code, the control",
        "selected in the designer, or a property in the Properties panel.",
        "",
        "Designing",
        "  Draw controls from the Toolbox; double-click one to write its event handler.",
        f"  {click.capitalize()} and drag a box to select several; the Format menu aligns and sizes them.",
        f"  Arrows move the selection ({ctrl}: 1 pixel); Shift+arrows resize it.",
        f"  {keys('Ctrl+Z')} / {keys(redo)} undo and redo; {keys('Ctrl+X')}, C and V cut, copy and paste controls.",
        f"  {keys('Ctrl+Shift+V')} (Paste with Code) brings their event handlers too, renamed to match.",
        f"  {click.capitalize()}-drag inside a Frame boxes the controls in it.",
        "  An & in a caption makes an access key: \"&Save\" is " + ("Ctrl+Option+S" if mac else "Alt+S") + ", which clicks",
        "  it (a Label's goes to the control after it). && shows an &." + (
            " Macs don't underline the letter," if mac else ""),
        *(["  and their menus have no access keys (macOS draws them)."] if mac else []),
        f"  Tools > Menu Editor ({keys('Ctrl+E')}) designs the form's menus.",
        "  A control's anchor keeps it to edges of the form (or its Frame) as that resizes:",
        "  \"bottom right\" for OK buttons, \"top left right\" to stretch across. Or dock it:",
        "  top, bottom, left or right fills that edge, fill takes what's left (a toolbar, a status line);",
        "  with splitter True the user can drag its inner edge. The form's minwidth, minheight,",
        "  maxwidth, maxheight and resizable limit how the user can size it.",
        "  A toolbar: a Frame with border False docked to the top, holding flat Buttons with pictures;",
        "  a CheckBox or OptionButton with appearance \"button\" is a toggle (Bold) or one of a group.",
        "  A Grid lays controls out in rows and columns (columns = \"auto, *, 2*, 120\"):",
        "  draw controls into its cells; arrows move them between cells, Shift+arrows span more.",
        "  Format > Tab Order: click the controls in the order Tab should visit them. Click a",
        "  Label just before its box: Tab passes it by, but its access key goes to the next one.",
        "  On a TabStrip, click a tab to number what's on that page; the numbers carry on.",
        "  Control arrays, as in VB: give a control an index (0), then paste copies of it.",
        "  Digit[0], Digit[1]... (self.Digit[0] in code) share Digit_click(self, index).",
        "",
        "Code",
        f"  F12 or {click} goes to a definition ({keys('Ctrl+[' if mac else 'Alt+Left')} comes back).",
        f"  {complete} completes a name, or lists a call's arguments. Help on the chosen one shows",
        "  beside the list; F1 puts it in the Help tab.",
        f"  Tab and Shift+Tab indent and outdent; {keys('Ctrl+/')} comments lines out and in.",
        f"  {keys('Ctrl+F')} finds, {keys('Ctrl+Alt+F' if mac else 'Ctrl+H')} replaces ({keys('Ctrl+G' if mac else 'F3')} for the next);"
        f" {keys('Ctrl+Shift+F')} finds in every file.",
        f"  {keys('Shift+Alt+F')} formats the code (choose a formatter in Project > Formatting).",
        f"  {'Preferences' if mac else 'Tools > Options'}: the code font, indent width and theme (light, dark or the system's).",
        "",
        "Running",
        "  F5 runs the program. The Immediate window runs Python inside it while it runs;",
        "  \"? expression\" prints a value. Shift+F5 ends it.",
        "  File > Make EXE packages the program to run without Python: its name, version and",
        "  details, one file or one folder, with the license notices of what it carries.",
        "  The Icon row in the Project tree gives it, and its windows, an icon (or Project > Program Icon).",
        "  Project > Program Theme makes it dark, or light or dark as the computer it runs on is set. The designer shows it.",
        "  Pictures keep their colors, so give icons a light shape with a dark outline: it shows on light, dark and highlights.",
        "",
        "The project",
        "  The Project Explorer: double-click to open. Right-click for new files and folders, to",
        f"  rename (F2), or to remove (to the {'Recycle Bin' if platform == 'win32' else 'Trash'}). Files lists the project's other files:",
        "  text opens here, anything else in its own program. Right-click > Bundle with Make EXE",
        "  for files the program needs (the pictures forms show are bundled already). Changes",
        "  made outside readymade show when you come back to it.",
        "",
        "Debugging (break mode)",
        "  An error in an event handler pauses the program at the failed line (Tools > Options",
        "  can turn that off). F9 or a click in the line numbers sets a breakpoint.",
        "  While paused: Locals shows the function's variables, Call Stack how it got there, and",
        "  the Immediate window runs Python in that function. F5 continues, F10 steps over,",
        f"  {step_into} steps into, {keys('Shift+F11')} steps out, {keys('Ctrl+F10')} runs to the cursor; F6 pauses at the",
        "  next event. After an error, Continue skips the rest of that event.",
        f"  {keys('Ctrl+Shift+F10')} (Set Next Statement) goes on from the cursor's line instead, in the",
        f"  same function. F10 or {step_into} with nothing running starts it, pausing as its first event starts.",
        "  Right-click a line number for a breakpoint's condition (stop when total > 100) or hit",
        "  count (stop on the 5th time); those breakpoints show a +. Or have it write a message",
        "  in the Immediate window instead of stopping (\"total is {subtotal}\"): a diamond.",
        "  While paused, rest the mouse on a name to see its value; double-click a value in Locals",
        "  to change it; drag the yellow arrow to choose the next line. View > Breakpoints lists",
        "  them all: click a dot there to switch one off (hollow) without losing it.",
        "  Tools > Options can also pause where an error is raised, even if a try catches it.",
        "  Debug > Add Watch: an expression to watch in a function or file, which can break the",
        "  program when it becomes true or changes. Shift+F9 shows a value at once.",
        "  View > Watches shows them while the program runs too; a function's watch shows its",
        "  value as the function left it. A watch that breaks names (and marks) the line that",
        "  changed the value: the program pauses on the next one, as that's when it's noticed.",
        "",
        "In your code",
        "  from readymade import msgbox, inputbox, open_file_dialog, save_file_dialog,",
        "      folder_dialog, color_dialog, font_dialog, pause, in_thread, doevents, while_running,",
        "      app_path, user_path, sql_tables",
        "  forms.Name is a form's shared instance: forms.Settings.show(modal=True)",
        "  app_path(\"data\", \"prices.csv\") is a file in the program's folder, even after",
        "  Make EXE (bundle them with the Project Explorer: right-click > Bundle with Make EXE).",
        "  user_path(\"scores.txt\") is a file the program can write: in the user's data folder,",
        "  after Make EXE. sql_tables(\"shop.db\") names an SQLite database's tables.",
    ]))
