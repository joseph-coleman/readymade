"""Finding whether the system is light or dark (readymade.systemtheme), with each system's answer faked."""

import subprocess
import sys
import tkinter as tk
from types import SimpleNamespace

import pytest

from readymade import systemtheme
from readymade.systemtheme import is_dark, mac_shows_dark  # (the real ones: conftest.py replaces the module's)


class Registry:
    """A stand-in for winreg, with AppsUseLightTheme as given (None: not there)."""

    HKEY_CURRENT_USER = object()

    def __init__(self, value):
        self.value = value

    def OpenKey(self, root, path):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def QueryValueEx(self, key, name):
        assert name == "AppsUseLightTheme"
        if self.value is None:
            raise FileNotFoundError(name)
        return self.value, 4


@pytest.mark.parametrize("value, dark", [(0, True), (1, False), (None, False)])
def test_windows(monkeypatch, value, dark):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setitem(sys.modules, "winreg", Registry(value))
    assert is_dark(None) is dark


@pytest.mark.parametrize("version, command", [(8.6, "::tk::unsupported::MacWindowStyle"), (9.0, "::tk::unsupported::MacWindowStyle"),
                                              (9.1, "winfo")])
@pytest.mark.parametrize("answer, setting, dark", [
    (1, "", True), (0, "", False), (None, "", False), (None, "Dark\n", True),
    (0, "Dark\n", True),  # a program macOS keeps light, on a dark Mac
])
def test_mac(monkeypatch, version, command, answer, setting, dark):
    def call(*words):
        assert words[:2] == (command, "isdark")
        if answer is None:
            raise tk.TclError("no such command")
        return answer

    def run(words, **options):  # (an error when there's no such setting, as on a light Mac)
        assert words[-1] == "AppleInterfaceStyle"
        return subprocess.CompletedProcess(words, 0 if setting else 1, setting, "")

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(systemtheme, "mac_shows_dark", mac_shows_dark)  # (the real one: see conftest.py)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(tk, "TkVersion", version)
    assert is_dark(SimpleNamespace(tk=SimpleNamespace(call=call, getboolean=bool))) is dark


@pytest.mark.parametrize("answer, dark", [
    ((0, "'prefer-dark'\n"), True), ((0, "'default'\n"), False), ((0, "'prefer-light'\n"), False), ((1, ""), False),
    (FileNotFoundError("gsettings"), False), (subprocess.TimeoutExpired("gsettings", 1), False),
])
def test_linux(monkeypatch, answer, dark):
    def run(command, **options):
        if isinstance(answer, Exception):
            raise answer
        return subprocess.CompletedProcess(command, answer[0], answer[1], "")

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(subprocess, "run", run)
    assert is_dark(None) is dark
