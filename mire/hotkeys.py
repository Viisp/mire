"""Raccourcis clavier globaux (RegisterHotKey) : fonctionnent même quand le jeu a le focus."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
WM_HOTKEY = 0x0312

_SPECIAL = {
    "Espace": 0x20, "Tab": 0x09, "Entrée": 0x0D, "Retour": 0x08,
    "Inser": 0x2D, "Suppr": 0x2E, "Début": 0x24, "Fin": 0x23, "PageHaut": 0x21, "PageBas": 0x22,
    "Gauche": 0x25, "Haut": 0x26, "Droite": 0x27, "Bas": 0x28,
    "Pause": 0x13, "Verr.Défil": 0x91,
}
NAME_TO_VK: dict[str, int] = dict(_SPECIAL)
NAME_TO_VK.update({f"F{i}": 0x6F + i for i in range(1, 25)})
NAME_TO_VK.update({chr(c): c for c in range(ord("A"), ord("Z") + 1)})
NAME_TO_VK.update({str(d): 0x30 + d for d in range(10)})
NAME_TO_VK.update({f"Pav.{d}": 0x60 + d for d in range(10)})
VK_TO_NAME = {v: k for k, v in NAME_TO_VK.items()}

_MOD_NAMES = [("Ctrl", MOD_CONTROL), ("Alt", MOD_ALT), ("Maj", MOD_SHIFT), ("Win", MOD_WIN)]


def parse(text: str):
    """'Ctrl+Alt+F8' -> (modificateurs, code touche) ou None."""
    mods, vk = 0, None
    for part in [s.strip() for s in text.split("+") if s.strip()]:
        for name, bit in _MOD_NAMES:
            if part == name:
                mods |= bit
                break
        else:
            vk = NAME_TO_VK.get(part)
    return (mods, vk) if vk else None


def format_hotkey(mods: int, vk: int) -> str:
    name = VK_TO_NAME.get(vk)
    if not name:
        return ""
    return "+".join([n for n, bit in _MOD_NAMES if mods & bit] + [name])


class HotkeyManager(QObject, QAbstractNativeEventFilter):
    pressed = Signal(str)   # nom de l'action

    def __init__(self, parent=None):
        QObject.__init__(self, parent)
        QAbstractNativeEventFilter.__init__(self)
        self._actions: dict[int, str] = {}
        self._next_id = 1

    def clear(self):
        for hid in list(self._actions):
            ctypes.windll.user32.UnregisterHotKey(None, hid)
        self._actions.clear()

    def register(self, action: str, text: str) -> bool:
        """Enregistre un raccourci. Renvoie False s'il est invalide ou déjà pris par un autre programme."""
        parsed = parse(text)
        if not parsed:
            return False
        mods, vk = parsed
        hid = self._next_id
        if not ctypes.windll.user32.RegisterHotKey(None, hid, mods | MOD_NOREPEAT, vk):
            return False
        self._next_id += 1
        self._actions[hid] = action
        return True

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam in self._actions:
                self.pressed.emit(self._actions[msg.wParam])
                return True, 0
        return False, 0
