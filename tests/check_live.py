"""Vérification en conditions réelles (à lancer à la main, pas par pytest) :
raccourci global F8 simulé au clavier, clics qui traversent l'overlay, profil suivant avec F9.
Utilise un dossier de données temporaire."""
import ctypes
import os
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["MIRE_DATA_DIR"] = tempfile.mkdtemp(prefix="mire-live-")

from PySide6.QtWidgets import QApplication

from mire.app import Controller
from mire.model import PRESETS, Store
from mire.ui import theme as T

user32 = ctypes.windll.user32
VK_F8, VK_F9 = 0x7A, 0x7B      # F11 / F12, avec Ctrl + Alt + Maj
MODS = (0x11, 0x12, 0x10)
KEYUP = 0x0002


def press(vk):
    for m in MODS:
        user32.keybd_event(m, 0, 0, 0)
    user32.keybd_event(vk, 0, 0, 0)
    user32.keybd_event(vk, 0, KEYUP, 0)
    for m in reversed(MODS):
        user32.keybd_event(m, 0, KEYUP, 0)


def pump(app, seconds=0.4):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def main():
    app = QApplication(sys.argv)
    T.apply_theme(app)
    store = Store()
    store.add(PRESETS[2])
    store.active = 0
    store.settings.hotkey_toggle, store.settings.hotkey_next = "Ctrl+Alt+Maj+F11", "Ctrl+Alt+Maj+F12"
    ctl = Controller(app, store, with_tray=False)
    pump(app)
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("OK   " if cond else "ECHEC"), label)
        ok = ok and cond

    check("overlay visible au départ", ctl.overlay.isVisible())

    press(VK_F8)
    pump(app)
    check("raccourci « afficher » masque le viseur", not ctl.overlay.isVisible() and not store.settings.visible)
    press(VK_F8)
    pump(app)
    check("raccourci « afficher » le réaffiche", ctl.overlay.isVisible() and store.settings.visible)

    press(VK_F9)
    pump(app)
    check("raccourci « profil suivant » passe au profil suivant", store.active == 1)
    press(VK_F9)
    pump(app)
    check("raccourci « profil suivant » revient au premier", store.active == 0)

    geo = ctl.overlay.screen_target().geometry()
    cx, cy = geo.x() + geo.width() // 2, geo.y() + geo.height() // 2
    ex = user32.GetWindowLongPtrW(wintypes.HWND(int(ctl.overlay.winId())), -20)
    check("styles : transparent aux clics + sans activation + calque",
          bool(ex & 0x20) and bool(ex & 0x08000000) and bool(ex & 0x80000))
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    under = user32.WindowFromPoint(wintypes.POINT(cx, cy))
    check("les clics traversent (la fenêtre sous le centre n'est pas l'overlay)",
          under != int(ctl.overlay.winId()))
    ex2 = user32.GetWindowLongPtrW(wintypes.HWND(int(ctl.overlay.winId())), -20)
    check("WS_EX_TOPMOST posé", bool(ex2 & 0x8))
    ctl.hk.clear()
    ctl.overlay.hide()
    print("TOUT BON" if ok else "DES ECHECS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
