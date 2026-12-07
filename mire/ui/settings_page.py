"""Page « Réglages » : raccourcis, écran, démarrage."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from . import theme as T
from .widgets import HotkeyField, Row, Toggle
from ..model import Store, find_screen, screen_key
from ..version import VERSION


class _NoWheelCombo(QComboBox):
    """Liste déroulante qui laisse la molette faire défiler la page au lieu de changer d'écran."""

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, e):
        e.ignore() if not self.hasFocus() else super().wheelEvent(e)


def _title(text):
    lab = QLabel(text)
    lab.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
    return lab


def _rule():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background: {T.LINE_SOFT};")
    return f


class SettingsPage(QWidget):
    changed = Signal(str)     # nom du réglage modifié

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 24)
        lay.setSpacing(0)
        head = QLabel("Réglages")
        head.setStyleSheet("font-size: 18px;")
        lay.addWidget(head)

        col = QVBoxLayout()
        col.setSpacing(0)
        wrap = QWidget()
        wrap.setMaximumWidth(560)
        wrap.setLayout(col)
        lay.addSpacing(8)
        lay.addWidget(wrap)
        lay.addStretch(1)

        col.addSpacing(16)
        col.addWidget(_title("Raccourcis"))
        col.addSpacing(8)
        self.hk_toggle = HotkeyField(store.settings.hotkey_toggle)
        self.hk_toggle.changed.connect(lambda v: self._hotkey("hotkey_toggle", v))
        col.addWidget(Row("Afficher / masquer", self.hk_toggle))
        self.hk_next = HotkeyField(store.settings.hotkey_next)
        self.hk_next.changed.connect(lambda v: self._hotkey("hotkey_next", v))
        col.addWidget(Row("Profil suivant", self.hk_next))
        self.hk_note = QLabel("")
        self.hk_note.setWordWrap(True)
        self.hk_note.setStyleSheet(f"color: {T.DANGER}; font-size: 12px; padding: 4px 0 0 124px;")
        self.hk_note.hide()
        col.addWidget(self.hk_note)

        col.addSpacing(24)
        col.addWidget(_title("Écran"))
        col.addSpacing(8)
        self.monitor = _NoWheelCombo()
        self.monitor.setStyleSheet(T.COMBO_QSS)
        self.monitor.setFixedWidth(260)
        self.monitor.currentIndexChanged.connect(self._monitor)
        col.addWidget(Row("Afficher sur", self.monitor))

        col.addSpacing(24)
        col.addWidget(_title("Démarrage"))
        col.addSpacing(12)
        self.autostart = Toggle("Lancer avec Windows", "Mire démarre avec la session et reste près de l'horloge.",
                                store.settings.start_with_windows)
        self.autostart.toggled.connect(lambda v: self._flag("start_with_windows", v))
        col.addWidget(self.autostart)
        col.addSpacing(16)
        col.addWidget(_rule())
        col.addSpacing(16)
        self.hidden = Toggle("Démarrer réduit", "La fenêtre reste fermée, seul le viseur s'affiche.",
                             store.settings.start_hidden)
        self.hidden.toggled.connect(lambda v: self._flag("start_hidden", v))
        col.addWidget(self.hidden)
        col.addSpacing(16)
        col.addWidget(_rule())
        col.addSpacing(16)
        self.keep_top = Toggle("Garder le viseur au premier plan",
                               "Le replace au-dessus du jeu toutes les 1,5 s. À couper seulement s'il gêne autre chose.",
                               store.settings.keep_on_top_refresh)
        self.keep_top.toggled.connect(lambda v: self._flag("keep_on_top_refresh", v))
        col.addWidget(self.keep_top)
        col.addSpacing(16)
        col.addWidget(_rule())
        col.addSpacing(16)
        self.auto_update = Toggle("Mettre à jour automatiquement",
                                  f"Activé : s'installe tout seul. Désactivé : Mire demande d'abord. Version {VERSION}",
                                  store.settings.auto_update)
        self.auto_update.toggled.connect(lambda v: self._flag("auto_update", v))
        col.addWidget(self.auto_update)

        col.addSpacing(32)
        note = QLabel("Le viseur s'affiche par-dessus les jeux en fenêtré ou en plein écran sans bordure. "
                      "En plein écran exclusif, certains jeux le masquent : passe alors le jeu en « sans bordure ».")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        col.addWidget(note)
        self.reload_monitors()

    def reload_monitors(self):
        self.monitor.blockSignals(True)
        self.monitor.clear()
        for i, s in enumerate(QGuiApplication.screens()):
            g = s.geometry()
            r = s.devicePixelRatio()
            name = f"Écran {i + 1} · {round(g.width() * r)} × {round(g.height() * r)}"
            if s == QGuiApplication.primaryScreen():
                name += " · principal"
            self.monitor.addItem(name)
        screens = QGuiApplication.screens()
        chosen = find_screen(screens, self.store.settings)
        self.monitor.setCurrentIndex(screens.index(chosen) if chosen in screens else 0)
        self.monitor.blockSignals(False)

    def load(self):
        s = self.store.settings
        self.hk_toggle.setValue(s.hotkey_toggle)
        self.hk_next.setValue(s.hotkey_next)
        self.autostart.setChecked(s.start_with_windows)
        self.hidden.setChecked(s.start_hidden)
        self.keep_top.setChecked(s.keep_on_top_refresh)
        self.auto_update.setChecked(s.auto_update)
        self.reload_monitors()

    def show_hotkey_problems(self, failed: list[str]):
        if failed:
            self.hk_note.setText("Raccourci indisponible (déjà utilisé) : " + ", ".join(failed))
            self.hk_note.show()
        else:
            self.hk_note.hide()

    def _hotkey(self, key, value):
        setattr(self.store.settings, key, value)
        self.changed.emit(key)

    def _monitor(self, i):
        self.store.settings.monitor = i
        screens = QGuiApplication.screens()
        self.store.settings.monitor_key = screen_key(screens[i]) if 0 <= i < len(screens) else ""
        self.changed.emit("monitor")

    def _flag(self, key, value):
        setattr(self.store.settings, key, value)
        self.changed.emit(key)
