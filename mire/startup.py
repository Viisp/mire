"""Démarrage avec Windows : clé Run de l'utilisateur (aucun droit administrateur)."""
import os
import sys
import winreg
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "Mire"
ROOT = Path(__file__).resolve().parent.parent


def command() -> str:
    if getattr(sys, "frozen", False):          # version installée : le programme se lance seul
        return f'"{sys.executable}" --cache'
    wscript = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "wscript.exe")
    return f'"{wscript}" "{ROOT / "lancer.vbs"}" --cache'


def is_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, VALUE)
            return True
    except OSError:
        return False


def set_enabled(on: bool):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, VALUE, 0, winreg.REG_SZ, command())
        else:
            try:
                winreg.DeleteValue(k, VALUE)
            except OSError:
                pass
