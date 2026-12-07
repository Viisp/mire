"""Assemblage : fenêtre, overlay, raccourcis, zone de notification."""
import ctypes
import logging
import os
import sys
from ctypes import wintypes
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication

from . import autoupdate, hotkeys, paths, startup
from .app_shell import make_tray, set_identity, single_instance
from .model import PRESETS, Store, data_dir
from .overlay import Overlay
from .ui import theme as T
from .ui.toast import Toast
from .version import VERSION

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


def trim_memory():
    """Rend à Windows les pages mémoire inutilisées (Qt en garde beaucoup après avoir construit une fenêtre).
    Elles reviennent à la demande : le viseur, lui, ne touche presque rien."""
    try:
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetProcessWorkingSetSize(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.c_size_t(-1), ctypes.c_size_t(-1))
    except Exception:
        pass


class Controller:
    def __init__(self, app: QApplication, store: Store, with_tray: bool = True):
        self.app, self.store = app, store
        self.overlay = Overlay(store)           # le viseur d'abord : il doit apparaître le plus vite possible
        self.window = None                      # la fenêtre n'est construite qu'à la première ouverture
        self.hk_failed: list[str] = []
        self.toast = Toast()
        self.hk = hotkeys.HotkeyManager()
        app.installNativeEventFilter(self.hk)
        self.hk.pressed.connect(self.on_hotkey)

        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(store.save)

        app.aboutToQuit.connect(store.save)     # fin de session Windows, arrêt par le système : rien n'est perdu

        self.tray = None
        if with_tray:
            icon = str(paths.asset("icon.ico"))
            self.tray = make_tray(app, icon, "Mire", self.show_window, self.quit)
            menu = self.tray.contextMenu()
            menu.setStyleSheet(T.MENU_QSS)
            self.tray_toggle = QAction("Afficher le viseur", menu)
            self.tray_toggle.setCheckable(True)
            self.tray_toggle.toggled.connect(self.set_visible)
            menu.insertAction(menu.actions()[1], self.tray_toggle)  # avant le séparateur
            self._sync_tray()

        app.screenAdded.connect(self.on_screens)
        app.screenRemoved.connect(self.on_screens)
        app.primaryScreenChanged.connect(self.on_screens)
        self.register_hotkeys()
        self._check_startup()
        if not store.settings.monitor_key:          # config d'avant : on retient l'identité de l'écran utilisé
            from .model import screen_key
            screen = self.overlay.screen_target()
            if screen is not None:
                store.settings.monitor_key = screen_key(screen)
                self.save_soon()
        self.overlay.refresh()
        g = self.overlay.geometry()
        log.info("démarrage : profil actif %d « %s » (%d profils), visible=%s, overlay %dx%d en %d,%d, écran %d",
                 store.active, store.current.name, len(store.profiles), store.settings.visible,
                 g.width(), g.height(), g.x(), g.y(), store.settings.monitor)

    def _check_startup(self):
        """« Démarrer avec Windows » doit dire vrai : une réinstallation ou un dossier déplacé peut avoir
        retiré l'entrée de Windows ou la faire pointer vers un ancien emplacement."""
        s = self.store.settings
        try:
            if s.start_with_windows:
                startup.set_enabled(True)                  # réécrite à chaque lancement : toujours le bon chemin
            elif startup.is_enabled():
                s.start_with_windows = True                # ajoutée ailleurs (installeur) : l'interrupteur le montre
                self.save_soon()
        except OSError:
            log.exception("démarrage avec Windows : vérification impossible")

    # --- fenêtre ---
    def ensure_window(self):
        """Construit la fenêtre au premier besoin : un lancement réduit n'en paie jamais le coût (temps et mémoire),
        ni même celui d'importer son code."""
        if self.window is None:
            from .ui.window import MainWindow
            w = MainWindow(self.store)
            w.editor.changed.connect(self.on_edit)
            w.settings.changed.connect(self.on_setting)
            w.sidebar.profileSelected.connect(self.select_profile)
            w.sidebar.addRequested.connect(self.add_profile)
            w.sidebar.duplicateRequested.connect(self.duplicate_profile)
            w.sidebar.deleteRequested.connect(self.delete_profile)
            w.sidebar.visibilityToggled.connect(self.set_visible)
            w.catalogueChosen.connect(self.add_from_catalogue)
            w.closedToTray.connect(self.on_closed_to_tray)
            w.settings.show_hotkey_problems(self.hk_failed)
            self.window = w
        return self.window

    def show_window(self):
        self.ensure_window()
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
        QTimer.singleShot(1000, trim_memory)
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
        if self.window:
            self.window.sidebar.set_visible_state(bool(v))
        self._sync_tray()
        self.overlay.refresh()
        self.save_soon()

    def on_screens(self, *_):
        if self.window:
            self.window.settings.reload_monitors()
        self.overlay.refresh()

    # --- profils ---
    def _profiles_changed(self):
        if self.window:
            self.window.sync_profile()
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
        self.ensure_window().show_page(0)

    def duplicate_profile(self):
        self.store.duplicate(self.store.active)
        self._profiles_changed()

    def delete_profile(self):
        if len(self.store.profiles) <= 1:
            return
        from .ui.confirm import ConfirmDialog
        name = self.store.current.name
        if ConfirmDialog.ask(self.window, "Supprimer ce profil ?",
                             f"« {name} » sera supprimé de la liste. Cette action est définitive.", "Supprimer"):
            self.store.remove(self.store.active)
            self._profiles_changed()

    # --- réglages ---
    def register_hotkeys(self):
        self.hk.clear()
        failed, taken = [], set()
        for action, key, label in (("toggle", self.store.settings.hotkey_toggle, "afficher / masquer"),
                                   ("next", self.store.settings.hotkey_next, "profil suivant")):
            if not key:
                continue
            if key in taken:                               # même combinaison pour les deux actions
                failed.append(f"{label} ({key}) : déjà prise par l'autre raccourci")
            elif not self.hk.register(action, key):
                failed.append(f"{label} ({key})")
            taken.add(key)
        self.hk_failed = failed
        if self.window:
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
    T.apply_theme(app)
    set_identity(app, APP_ID, str(paths.asset("icon.ico")))
    app.setQuitOnLastWindowClosed(False)
    holder = {}
    server = single_instance(os.environ.get("MIRE_INSTANCE", "Mire-single-instance"),   # variable utile aux tests isolés
                             on_second_launch=lambda: holder["c"].show_window() if "c" in holder else None)
    store = Store()
    ctl = Controller(app, store)
    holder["c"] = ctl
    if not ("--cache" in argv or store.settings.start_hidden):
        ctl.show_window()
    # mise à jour de Mire (rien n'occupe Mire : elle peut s'installer à tout moment)
    visible = lambda: ctl.window is not None and ctl.window.isVisible()  # noqa: E731
    upd = autoupdate.Updater(
        "Mire", "mire", VERSION, auto=lambda: store.settings.auto_update, quit_app=ctl.quit, data_dir=data_dir(),
        relaunch_args=lambda: "" if visible() else "--cache", parent_window=lambda: ctl.window if visible() else None,
        log=log.info)
    upd.start()
    QTimer.singleShot(2500, trim_memory)
    code = app.exec()
    log.info("arrêt (code %s), profil actif %d", code, store.active)
    del server
    return code
