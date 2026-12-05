"""Petite bulle affichée un instant au-dessus du jeu (« Viseur masqué », « Profil : T »)."""
from PySide6.QtCore import QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

from . import theme as T


class Toast(QWidget):
    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.text = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text, screen=None, ms=1400):
        self.text = text
        screen = screen or QGuiApplication.primaryScreen()
        w = self.fontMetrics().horizontalAdvance(text) + 56
        self.setFixedSize(max(140, w), 36)
        g = screen.geometry()
        self.move(g.x() + (g.width() - self.width()) // 2, g.y() + 56)
        self.show()
        self.update()
        self._timer.start(ms)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setBrush(QColor(21, 22, 24, 235))
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.drawRoundedRect(r, 10, 10)
        p.setPen(QColor(T.TEXT))
        p.setFont(T.ui_font(13))
        p.drawText(r, Qt.AlignCenter, self.text)
