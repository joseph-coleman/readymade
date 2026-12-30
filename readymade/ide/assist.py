"""Completion and Go to Definition, using Jedi (part of `pip install readymade[ide]`).

A form's controls and menu items aren't in its code (they come from the .form
file), so before Jedi reads a form's code, a few lines declaring them are
added to the class, in Jedi's copy only:

    class Form1(Form):
        from readymade import controls as _readymade_controls, menus as _readymade_menus
        Label1: _readymade_controls.Label
        Digit: _readymade_controls.ControlArray[_readymade_controls.Button]   (a control array)
        mnuOpen: _readymade_menus.MenuItem

Then `self.` completes to the controls and `self.Label1.` to a Label's
properties. Line numbers are shifted back for the editor, and a definition
found in the added lines is reported as that control or menu item.
"""

from __future__ import annotations

import ast
import functools
import io
import re
import threading
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from readymade import names

jedi: Any = None
try:
    import jedi
except ImportError:  # the IDE works without it, minus these features
    pass

AVAILABLE = jedi is not None
_HIDDEN = "_readymade_"  # names of the added lines, never shown


@dataclass(frozen=True)
class Completion:
    name: str
    kind: str  # function, class, module, property, statement, ...


@dataclass(frozen=True)
class Definition:
    kind: str  # "control", "menu", "file", or "builtin" (no source to show)
    name: str
    path: Path | None = None
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class Prepared:
    """A form's code as Jedi sees it: added declarations after the class line."""
    source: str
    after: int  # the class line; lines below it are shifted down
    added: dict  # added line number -> (kind, name)

    def to_jedi(self, line):
        return line + len(self.added) if line > self.after else line

    def from_jedi(self, line):
        if line in self.added:
            return None
        return line - len(self.added) if line > self.after + len(self.added) else line


def prepare(source, class_name="", controls=(), menu_items=()):
    """Add declarations for a form's controls (type, name) and menu items (names) to its class."""
    lines = source.split("\n")
    header = next((i for i, line in enumerate(lines, 1) if re.match(rf"class\s+{re.escape(class_name)}\b.*:\s*$", line)), None)
    if not class_name or header is None:
        return Prepared(source, 0, {})
    body = next((line for line in lines[header:] if line.strip()), "    ")
    indent = body[: len(body) - len(body.lstrip())] or "    "
    added_lines = [f"{indent}from readymade import controls as {_HIDDEN}controls, menus as {_HIDDEN}menus"]
    added = {header + 1: ("import", "", "")}
    declared = set()
    for type_name, name in controls:
        base, index = names.split_element(name)
        if base in declared:
            continue  # (a control array: once, by its name)
        declared.add(base)
        added[header + 1 + len(added_lines)] = ("control", name, type_name)  # (an array: its first, to select)
        kind = f"{_HIDDEN}controls.{type_name}"
        added_lines.append(f"{indent}{base}: {kind if index is None else f'{_HIDDEN}controls.ControlArray[{kind}]'}")
    for name in menu_items:
        added[header + 1 + len(added_lines)] = ("menu", name, "MenuItem")
        added_lines.append(f"{indent}{name}: {_HIDDEN}menus.MenuItem")
    return Prepared("\n".join(lines[:header] + added_lines + lines[header:]), header, added)


class Assistant:
    """Answers completion and definition questions about a project's code. Jedi isn't
    thread-safe, so questions are answered one at a time."""

    def __init__(self, readymade_root):
        self.readymade_root = str(readymade_root)
        self._lock = threading.Lock()
        self._projects = {}

    def _project(self, folder, python):
        key = (str(folder), str(python) if python else None)
        if key not in self._projects:
            try:
                self._projects[key] = jedi.Project(folder, environment_path=key[1], added_sys_path=[self.readymade_root])
            except Exception:  # an environment Jedi can't use: fall back to its own Python
                self._projects[key] = jedi.Project(folder, added_sys_path=[self.readymade_root])
        return self._projects[key]

    def _script(self, prepared, path, folder, python):
        return jedi.Script(prepared.source, path=str(path), project=self._project(folder, python))

    def complete(self, prepared, line, column, path, folder, python):
        """Completions at (line, column) of the editor's code (lines from 1, columns from 0)."""
        with self._lock:
            try:
                script = self._script(prepared, path, folder, python)
                found = script.complete(prepared.to_jedi(line), column)
            except Exception:  # Jedi can fail on unusual code; then there's simply nothing to offer
                return []
            items = [Completion(c.name, c.type) for c in found if not c.name.startswith(_HIDDEN)]
            try:
                more = _overloaded_arguments(script, prepared.source, prepared.to_jedi(line), column, path)
            except Exception:
                more = []
        have = {item.name for item in items}
        more = [Completion(name, "param") for name in more if name not in have]
        if more:
            items = sorted(items + more, key=lambda c: (c.name.startswith("__"), c.name.startswith("_"), c.name.lower()))
        return items

    def help(self, prepared, line, column, path, folder, python):
        """Help on the name at (line, column): a Topic, ("control", name, type) or ("menu", name, ...)
        for a form's own, or None."""
        from readymade.ide.helptext import Topic

        with self._lock:
            try:
                found = self._script(prepared, path, folder, python).help(prepared.to_jedi(line), column)
                if not found:
                    return None
                name = found[0]
                if name.module_path and Path(name.module_path) == Path(path) and name.line in prepared.added:
                    return prepared.added[name.line]
                text = name.docstring()
                if not text.strip() and name.type in ("statement", "instance", "param"):
                    inferred = name.infer()  # a variable: help on what it holds
                    if inferred:
                        name, text = inferred[0], inferred[0].docstring()
                full = name.full_name or name.name
                kind = name.type
            except Exception:  # Jedi can fail on unusual code
                return None
        if not text.strip() and full.startswith("readymade."):
            full, text = _readymade_doc(full)  # e.g. properties, whose docstrings Jedi doesn't read
        where = full.rsplit(".", 1)[0] if "." in full and kind != "module" else ""
        subtitle = kind + (f" in {where}" if where and where != "builtins" else "")
        return Topic(full, subtitle, text.strip() or "(No documentation.)", _docs_url(kind, full))

    def definition(self, prepared, line, column, path, folder, python):
        """Where the name at (line, column) is defined, or None."""
        with self._lock:
            try:
                found = self._script(prepared, path, folder, python).goto(prepared.to_jedi(line), column, follow_imports=True)
            except Exception:
                return None
        if not found:
            return None
        target = found[0]
        if target.module_path and Path(target.module_path) == Path(path) and target.line in prepared.added:
            kind, name, _ = prepared.added[target.line]
            return Definition(kind, name)
        if not target.module_path or target.line is None:
            return Definition("builtin", target.name)
        line = prepared.from_jedi(target.line) if Path(target.module_path) == Path(path) else target.line
        return Definition("file", target.name, Path(target.module_path), line, target.column)


# ----- the arguments of overloaded functions -----
#
# A function can be declared several times for type checkers (@overload), then once for real. Jedi
# reads only the declarations, and those may leave most arguments to **kwds: pandas 3's read_csv
# names 3 there and about 50 in the function itself. So the function's own are read from its code.

def _overloaded_arguments(script, source, line, column, path):
    """["skiprows=", ...]: arguments of the call around (line, column) that Jedi doesn't know."""
    lines = source.split("\n")
    typed = re.search(r"\w*$", lines[line - 1][:column]).group()
    names, seen = {}, set()
    for signature in script.get_signatures(line, column):
        if not any(p.kind.name == "VAR_KEYWORD" for p in signature.params) or signature.line is None:
            continue
        where = (signature.module_path, signature.line)
        if where in seen:
            continue
        seen.add(where)
        first, start = signature.bracket_start
        before = "\n".join([*lines[: line - 1], lines[line - 1][: column - len(typed)]])
        call = "\n".join(before.split("\n")[first - 1:])[start:]  # from its bracket to the name being typed
        given = _arguments_given(call)
        if given is None:
            return []
        if signature.module_path is None or Path(signature.module_path) == Path(path):
            tree = ast.parse(source)
        else:
            tree = _parsed(str(signature.module_path), Path(signature.module_path).stat().st_mtime_ns)
        known = {p.name for p in signature.params}  # (Jedi offers these itself, if they aren't given yet)
        names.update((f"{name}=", None) for name in _own_arguments(tree, signature.name, signature.line)
                     if name not in known | given and name.lower().startswith(typed.lower()))
    return list(names)


def _arguments_given(call):
    """The names given by keyword in the start of a call, like `("a.csv", sep=";", `, or None if
    its end isn't where another argument begins."""
    given, tokens, depth = set(), [], 0
    try:
        for token in tokenize.generate_tokens(io.StringIO(call).readline):
            if token.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT,
                                  tokenize.ENDMARKER):
                tokens.append((token.type, token.string))
    except (tokenize.TokenError, SyntaxError) as error:
        if "string" in str(error):
            return None  # inside a string
        # (otherwise: the call isn't finished yet)
    for i, (kind, text) in enumerate(tokens):
        if kind == tokenize.OP and text in "([{":
            depth += 1
        elif kind == tokenize.OP and text in ")]}":
            depth -= 1
        elif text == "=" and depth == 1 and tokens[i - 1][0] == tokenize.NAME:
            given.add(tokens[i - 1][1])
    return given if depth == 1 and tokens[-1][1] in ("(", ",") else None


@functools.lru_cache(maxsize=8)
def _parsed(path, _modified):
    return ast.parse(Path(path).read_bytes())


def _own_arguments(tree, name, line):
    """The arguments a function takes by name, given one of its @overload declarations (the one on
    a line): those of the function itself, which follows them."""
    for parent in ast.walk(tree):
        body = getattr(parent, "body", None)
        if not isinstance(body, list):  # (a lambda's body is an expression)
            continue
        same = [node for node in body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
        if any(node.lineno == line and _is_overload(node) for node in same):
            return [arg.arg for node in same if not _is_overload(node) for arg in node.args.args + node.args.kwonlyargs]
    return []


def _is_overload(function):
    return any(ast.unparse(decorator).split(".")[-1] == "overload" for decorator in function.decorator_list)


def _docs_url(kind, full):
    """The Python documentation's page about a standard-library name, or ""."""
    import sys

    top = full.split(".")[0]
    if kind == "keyword" or top.startswith("_"):
        return ""
    if top == "builtins":
        rest = full[len("builtins."):]
        # Functions and types like len and int are on the built-in functions page; methods like str.upper on stdtypes.
        return f"https://docs.python.org/3/library/{'stdtypes' if '.' in rest else 'functions'}.html#{rest}"
    if top in sys.stdlib_module_names:
        if kind == "module":
            return f"https://docs.python.org/3/library/{full}.html"
        module = full.rsplit(".", 1)[0]
        return f"https://docs.python.org/3/library/{module if module.count('.') <= 1 else top}.html#{full}"
    return ""


def _readymade_doc(full):
    """(its name, its docstring) for something in readymade, read from readymade itself (it's
    loaded in the IDE). Jedi sometimes names an attribute where something sets it, inside a
    method ("Label.accesskey.text" for self.text = ... there): that's the class's attribute."""
    import importlib
    import inspect

    parts = full.split(".")
    for split in range(len(parts) - 1, 0, -1):
        try:
            thing = importlib.import_module(".".join(parts[:split]))
        except ImportError:
            continue
        path = parts[:split]
        for part in parts[split:-1]:
            inner = inspect.getattr_static(thing, part, None)
            if not (inspect.isclass(inner) or inspect.ismodule(inner)):
                break  # (inside a method: the attribute is the class's)
            thing = inner
            path.append(part)
        found = inspect.getattr_static(thing, parts[-1], None)  # (a class's: from its parents too)
        if found is None:
            return full, ""
        return ".".join([*path, parts[-1]]), inspect.getdoc(found) or ""
    return full, ""
