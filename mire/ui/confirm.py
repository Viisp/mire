"""Boîte de confirmation aux couleurs de l'app (remplace la boîte système)."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from . import theme as T
from .icons import draw_icon
from .widgets import button


class _IconTile(QWidget):
    """Pastille 44 px : icône de trait sur une surface un cran au-dessus."""

    def __init__(self, icon: str, color: str, parent=None):
        super().__init__(parent)
        self.icon, self.color = icon, color
        self.setFixedSize(44, 44)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setBrush(QColor(T.RAISED))
        p.setPen(QPen(QColor(T.LINE), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, 43, 43), 12, 12)
        draw_icon(p, self.icon, QRectF(12, 12, 20, 20), self.color)


class ConfirmDialog(QDialog):
    def __init__(self, parent, title: str, text: str, confirm: str, cancel: str = "Annuler",
                 icon: str = "trash", danger: bool = True):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setFixedWidth(440)
        self.setStyleSheet(f"QDialog {{ background: {T.SURFACE}; }}")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 20)
        lay.setSpacing(0)

        top = QHBoxLayout()
        top.setSpacing(16)
        top.addWidget(_IconTile(icon, T.DANGER if danger else T.TEXT_2), 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(6)
        head = QLabel(title)
        head.setStyleSheet("font-size: 16px; font-weight: 500;")
        body = QLabel(text)
        body.setWordWrap(True)
        body.setStyleSheet(f"color: {T.TEXT_2}; font-size: 13px;")
        col.addWidget(head)
        col.addWidget(body)
        top.addLayout(col, 1)
        lay.addLayout(top)
        lay.addSpacing(24)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        no = button(cancel, None, "ghost")
        no.setMinimumWidth(96)
        no.clicked.connect(self.reject)
        yes = button(confirm, None, "danger" if danger else "primary")
        yes.setMinimumWidth(112)
        yes.clicked.connect(self.accept)
        row.addWidget(no)
        row.addWidget(yes)
        lay.addLayout(row)
        no.setDefault(True)           # Entrée annule : le geste le moins risqué
        no.setFocus()

    @staticmethod
    def ask(parent, title: str, text: str, confirm: str, **kw) -> bool:
        return ConfirmDialog(parent, title, text, confirm, **kw).exec() == QDialog.Accepted
