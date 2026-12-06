"""Catalogue : modèles et réticules de joueurs, recherche, import d'un code collé."""
from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QVBoxLayout,
                               QWidget)

from . import theme as T
from .preview import PresetTile
from .widgets import button
from .. import catalogue, crosshairx
from ..model import Crosshair

COLUMNS = 6


class _Done(QObject):
    finished = Signal(object, str)          # (viseur ou None, message d'erreur)


class _ImportJob(QRunnable):
    """Import hors du fil principal : un lien de partage fait une requête réseau (jusqu'à 8 s de délai)."""

    def __init__(self, text: str, done: _Done):
        super().__init__()
        self.text, self.done = text, done

    def run(self):
        try:
            self.done.finished.emit(crosshairx.parse_any(self.text), "")
        except crosshairx.ImportError_ as e:
            self.done.finished.emit(None, str(e))
        except Exception:
            self.done.finished.emit(None, "Code non reconnu : colle le lien ou le code en entier.")


class CatalogueDialog(QDialog):
    chosen = Signal(object)        # Crosshair à ajouter comme nouveau profil

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Catalogue")
        self.resize(780, 600)
        self.setMinimumSize(640, 480)
        self.setStyleSheet(f"QDialog {{ background: {T.BG}; }}")
        self.entries = catalogue.all_entries()
        self.tiles: list[tuple[str, str, PresetTile]] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 16)
        lay.setSpacing(16)

        head = QHBoxLayout()
        title = QLabel("Catalogue")
        title.setStyleSheet("font-size: 18px;")
        head.addWidget(title)
        head.addStretch(1)
        self.count = QLabel("")
        self.count.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        head.addWidget(self.count)
        lay.addLayout(head)

        self.search = QLineEdit()
        self.search.setStyleSheet(T.LINEEDIT_QSS)
        self.search.setPlaceholderText("Rechercher")
        self.search.textChanged.connect(self._filter)
        lay.addWidget(self.search)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        T.style_scroll(scroll)
        body = QWidget()
        self._body = body
        self.grid = QGridLayout(body)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setSpacing(8)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)
        for section, ch in self.entries:
            tile = PresetTile(ch, parent=body)
            tile.hide()
            tile.setToolTip(f"Ajouter « {ch.name} » à tes profils")
            tile.clicked.connect(lambda c=ch: self._pick(c))
            self.tiles.append((section, ch.name.lower(), tile))

        paste = QHBoxLayout()
        paste.setSpacing(8)
        self.code = QLineEdit()
        self.code.setStyleSheet(T.LINEEDIT_QSS)
        self.code.setPlaceholderText("Coller un lien de partage Crosshair X ou un code de réticule")
        self.code.returnPressed.connect(self._import)
        paste.addWidget(self.code, 1)
        self.go = button("Importer", None, "primary")
        self.go.clicked.connect(self._import)
        paste.addWidget(self.go)
        lay.addLayout(paste)
        self.error = QLabel("")
        self.error.setStyleSheet(f"color: {T.DANGER}; font-size: 12px;")
        self.error.hide()
        lay.addWidget(self.error)
        self._filter("")

    def _filter(self, text: str):
        q = text.strip().lower()
        self._body.setUpdatesEnabled(False)           # une seule mise en page à la fin, pas une par vignette
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w is not None and not isinstance(w, PresetTile):
                w.hide()                              # intitulés de rubrique : recréés à chaque filtre
                w.deleteLater()
        shown, row, col = 0, 0, 0
        last_section = None
        for section, name, tile in self.tiles:
            if q not in name and q:
                tile.hide()
                continue
            if section != last_section:
                if col:
                    row, col = row + 1, 0
                label = QLabel(section, self._body)
                label.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px; padding: 8px 0 0 2px;")
                self.grid.addWidget(label, row, 0, 1, COLUMNS)
                label.show()
                row += 1
                last_section = section
            self.grid.addWidget(tile, row, col)
            tile.show()
            col += 1
            shown += 1
            if col == COLUMNS:
                row, col = row + 1, 0
        self.count.setText(f"{shown} réticules")
        self._body.setUpdatesEnabled(True)

    def reset(self):
        """Rouvre le catalogue à zéro (le dialogue est gardé en mémoire d'une ouverture à l'autre)."""
        self.go.setEnabled(True)
        self.go.setText("Importer")
        self.search.clear()
        self.code.clear()
        self.error.hide()
        self.search.setFocus()

    def _pick(self, ch: Crosshair):
        self.chosen.emit(ch.copy())
        self.accept()

    def _import(self):
        text = self.code.text().strip()
        if not text or not self.go.isEnabled():
            return
        self.go.setEnabled(False)
        self.go.setText("Chargement…")
        self.error.hide()
        self._done = _Done()                       # garde la référence tant que la tâche tourne
        self._done.finished.connect(self._imported)
        QThreadPool.globalInstance().start(_ImportJob(text, self._done))

    def _imported(self, ch, message: str):
        self.go.setEnabled(True)
        self.go.setText("Importer")
        if ch is None:
            self.error.setText(message)
            self.error.show()
            return
        self._pick(ch)
