"""Assemblage : fenêtre, overlay, raccourcis, zone de notification."""
import ctypes
import logging
import sys
from ctypes import wintypes
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication

from . import hotkeys, paths, startup
from .app_shell import make_tray, set_identity, single_instance
from .model import PRESETS, Store, data_dir
from .overlay import Overlay
from .ui import theme as T
from .ui.confirm import ConfirmDialog
from .ui.toast import Toast
from .ui.window import MainWindow

APP_ID = "Tom.Mire"
log = logging.getLogger("mire")


def setup_logging():
    """Journal dans %APPDATA%\\Mire\\mire.log : l'app tourne sans console, une erreur serait sinon invisible."""
    handler = RotatingFileHandler(data_dir() / "mire.log", maxBytes=200_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.setLevel(logging.INFO)
    log.addHandler(handler)

    def hook(kind, value, tb):
        log.error("exception non gérée", exc_info=(kind, value, tb))

    sys.excepthook = hook
    if sys.stderr is None:                  # pythonw : pas de console, on envoie stderr dans le journal
        class _ToLog:
            def write(self, text):
                if text.strip():
                    log.error(text.rstrip())

            def flush(self):
                pass

        sys.stderr = _ToLog()


class Controller:
    def __init__(self, app: QApplication, store: Store, with_tray: bool = True):
        self.app, self.store = app, store
        self.overlay = Overlay(store)
        self.window = MainWindow(store)
        self.toast = Toast()
        self.hk = hotkeys.HotkeyManager()
        app.installNativeEventFilter(self.hk)
        self.hk.pressed.connect(self.on_hotkey)

        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(store.save)

        w = self.window
        w.editor.changed.connect(self.on_edit)
        w.settings.changed.connect(self.on_setting)
        w.sidebar.profileSelected.connect(self.select_profile)
        w.sidebar.addRequested.connect(self.add_profile)
        w.sidebar.duplicateRequested.connect(self.duplicate_profile)
        w.sidebar.deleteRequested.connect(self.delete_profile)
        w.sidebar.visibilityToggled.connect(self.set_visible)
        w.catalogueChosen.connect(self.add_from_catalogue)
        w.closedToTray.connect(self.on_closed_to_tray)

        self.tray = None
        if with_tray:
            icon = str(paths.asset("icon.ico"))
            self.tray = make_tray(app, icon, "Mire", self.show_window, self.quit)
            menu = self.tray.contextMenu()
            self.tray_toggle = QAction("Afficher le viseur", menu)
            self.tray_toggle.setCheckable(True)
            self.tray_toggle.toggled.connect(self.set_visible)
            menu.insertAction(menu.actions()[1], self.tray_toggle)  # avant le séparateur
            self._sync_tray()

        app.screenAdded.connect(self.on_screens)
        app.screenRemoved.connect(self.on_screens)
        app.primaryScreenChanged.connect(self.on_screens)
        self.register_hotkeys()
        self.overlay.refresh()
        g = self.overlay.geometry()
        log.info("démarrage : profil actif %d « %s » (%d profils), visible=%s, overlay %dx%d en %d,%d, écran %d",
                 store.active, store.current.name, len(store.profiles), store.settings.visible,
                 g.width(), g.height(), g.x(), g.y(), store.settings.monitor)

    # --- fenêtre ---
    def show_window(self):
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()
        # Windows refuse parfois de passer une fenêtre devant quand l'app n'a pas le focus :
        # un aller-retour « au-dessus de tout » la ramène devant sans voler le clavier.
        hwnd = wintypes.HWND(int(self.window.winId()))
        flags = 0x0001 | 0x0002 | 0x0040      # NOSIZE | NOMOVE | SHOWWINDOW
        for after in (-1, -2):                # TOPMOST puis NOTOPMOST
            ctypes.windll.user32.SetWindowPos(hwnd, ctypes.c_void_p(after), 0, 0, 0, 0, flags)

    def on_closed_to_tray(self):
        if self.tray and not self.store.settings.tray_notice_shown:
            self.store.settings.tray_notice_shown = True
            self.save_soon()
            self.tray.showMessage("Mire tourne toujours",
                                  "Le viseur reste affiché. Clique sur l'icône près de l'horloge pour rouvrir la fenêtre.")

    def quit(self):
        self.store.save()
        self.hk.clear()
        self.overlay.hide()
        if self.tray:
            self.tray.hide()
        self.app.quit()

    # --- état ---
    def save_soon(self):
        self._save_timer.start()

    def _sync_tray(self):
        if self.tray:
            self.tray_toggle.blockSignals(True)
            self.tray_toggle.setChecked(self.store.settings.visible)
            self.tray_toggle.blockSignals(False)

    def on_edit(self):
        self.overlay.refresh()
        self.save_soon()

    def set_visible(self, v: bool):
        self.store.settings.visible = bool(v)
        self.window.sidebar.set_visible_state(bool(v))
        self._sync_tray()
        self.overlay.refresh()
        self.save_soon()

    def on_screens(self, *_):
        self.window.settings.reload_monitors()
        self.overlay.refresh()

    # --- profils ---
    def _profiles_changed(self):
        self.window.sync()
        self.overlay.refresh()
        self.save_soon()

    def select_profile(self, i: int):
        self.store.active = i
        self._profiles_changed()

    def add_profile(self):
        self.store.add(PRESETS[0])
        self._profiles_changed()

    def add_from_catalogue(self, ch):
        self.store.add(ch)
        self._profiles_changed()
        self.window.show_page(0)

    def duplicate_profile(self):
        self.store.duplicate(self.store.active)
        self._profiles_changed()

    def delete_profile(self):
        if len(self.store.profiles) <= 1:
            return
        name = self.store.current.name
        if ConfirmDialog.ask(self.window, "Supprimer ce profil ?",
                             f"« {name} » sera supprimé de la liste. Cette action est définitive.", "Supprimer"):
            self.store.remove(self.store.active)
            self._profiles_changed()

    # --- réglages ---
    def register_hotkeys(self):
        self.hk.clear()
        failed = []
        for action, key, label in (("toggle", self.store.settings.hotkey_toggle, "afficher / masquer"),
                                   ("next", self.store.settings.hotkey_next, "profil suivant")):
            if key and not self.hk.register(action, key):
                failed.append(f"{label} ({key})")
        self.window.settings.show_hotkey_problems(failed)
        self.window.sidebar.refresh()

    def on_setting(self, name: str):
        s = self.store.settings
        if name in ("hotkey_toggle", "hotkey_next"):
            self.register_hotkeys()
        elif name == "start_with_windows":
            try:
                startup.set_enabled(s.start_with_windows)
            except OSError:
                pass
        self.overlay.refresh()
        self.save_soon()

    def on_hotkey(self, action: str):
        screen = self.overlay.screen_target()
        if action == "toggle":
            self.set_visible(not self.store.settings.visible)
            self.toast.show_message("Viseur affiché" if self.store.settings.visible else "Viseur masqué", screen)
        elif action == "next":
            self.store.next_profile()
            self._profiles_changed()
            self.toast.show_message(f"Profil : {self.store.current.name}", screen)


def run(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    setup_logging()
    log.info("lancement : %s", " ".join(argv))
    app = QApplication(argv)
    app.setApplicationName("Mire")
    app.setStyleSheet(T.QSS)
    app.setFont(T.ui_font(13))
    set_identity(app, APP_ID, str(paths.asset("icon.ico")))
    app.setQuitOnLastWindowClosed(False)
    holder = {}
    server = single_instance("Mire-single-instance",
                             on_second_launch=lambda: holder["c"].show_window() if "c" in holder else None)
    store = Store()
    ctl = Controller(app, store)
    holder["c"] = ctl
    if not ("--cache" in argv or store.settings.start_hidden):
        ctl.show_window()
    code = app.exec()
    log.info("arrêt (code %s), profil actif %d", code, store.active)
    del server
    return code
