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
    """Tk says how macOS shows this program, which isn't always as the system is set: macOS keeps
    some programs light (those made for a macOS from before it had a dark look). So ask both."""
    # (There's no such setting when it's light.)
    return mac_shows_dark(root) or _answer("defaults", "read", "-g", "AppleInterfaceStyle") == "Dark"


def mac_shows_dark(root):
    """Whether macOS shows this program dark."""
    ask = ("winfo", "isdark", root) if tk.TkVersion >= 9.1 else ("::tk::unsupported::MacWindowStyle", "isdark", root)
    try:
        return bool(root.tk.getboolean(root.tk.call(*ask)))
    except tk.TclError:
        return False


def _linux():
    """The desktop's color scheme, where it keeps one in GNOME's settings (as many desktops do)."""
    return "prefer-dark" in _answer("gsettings", "get", "org.gnome.desktop.interface", "color-scheme")


def _answer(*command):
    """What a command prints; "" if it isn't there, fails or takes too long."""
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=1)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""
