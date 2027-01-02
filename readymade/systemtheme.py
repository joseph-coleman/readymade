"""Whether the system is set to light or dark.

Tk only says so on a Mac, and on Windows from Tk 9.1, so elsewhere the system is asked
directly. Nothing here changes any colors."""

from __future__ import annotations

import subprocess
import sys
import tkinter as tk


def is_dark(root):
    """Whether programs should be dark, by the system's setting. False if there's no telling."""
    if sys.platform == "win32":
        return _windows()
    if sys.platform == "darwin":
        return _mac(root)
    return _linux()


def _windows():
    """Settings > Personalization > Colors: the mode for apps."""
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:  # (a Windows from before it had the setting)
        return False


def _mac(root):
    ask = ("winfo", "isdark", root) if tk.TkVersion >= 9.1 else ("::tk::unsupported::MacWindowStyle", "isdark", root)
    try:
        return bool(root.tk.getboolean(root.tk.call(*ask)))
    except tk.TclError:
        return False


def _linux():
    """The desktop's color scheme, where it keeps one in GNOME's settings (as many desktops do)."""
    try:
        answer = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                                capture_output=True, text=True, timeout=1)
    except (OSError, subprocess.SubprocessError):  # (no gsettings, or no answer)
        return False
    return answer.returncode == 0 and "prefer-dark" in answer.stdout
