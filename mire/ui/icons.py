"""Jeu d'icônes de trait : 16 px, trait de 1,5 px, dessinées au pinceau (aucun fichier externe)."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def _pen(color, w=1.5):
    pen = QPen(QColor(color), w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def draw_icon(p: QPainter, name: str, rect: QRectF, color: str):
    """Dessine l'icône `name` dans `rect` (carré). Repère interne : 16 x 16."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    p.translate(rect.x(), rect.y())
    s = rect.width() / 16.0
    p.scale(s, s)
    p.setPen(_pen(color))
    p.setBrush(Qt.NoBrush)
    if name == "crosshair":
        p.drawEllipse(QPointF(8, 8), 5, 5)
        for a, b in (((8, 1), (8, 5)), ((8, 11), (8, 15)), ((1, 8), (5, 8)), ((11, 8), (15, 8))):
            p.drawLine(QPointF(*a), QPointF(*b))
    elif name == "sliders":
        for y, x in ((4, 5), (8, 11), (12, 7)):
            p.drawLine(QPointF(2, y), QPointF(14, y))
            p.setBrush(QColor("#1A1A1A"))
            p.drawEllipse(QPointF(x, y), 1.8, 1.8)
            p.setBrush(Qt.NoBrush)
    elif name == "plus":
        p.drawLine(QPointF(8, 3), QPointF(8, 13))
        p.drawLine(QPointF(3, 8), QPointF(13, 8))
    elif name == "copy":
        p.drawRoundedRect(QRectF(5.5, 5.5, 8, 8), 1.5, 1.5)
        path = QPainterPath()
        path.moveTo(3.5, 10.5)
        path.lineTo(3.5, 4)
        path.quadTo(3.5, 2.5, 5, 2.5)
        path.lineTo(10.5, 2.5)
        p.drawPath(path)
    elif name == "trash":
        p.drawLine(QPointF(2.5, 4.5), QPointF(13.5, 4.5))
        p.drawLine(QPointF(6, 4.5), QPointF(6, 2.5))
        p.drawLine(QPointF(6, 2.5), QPointF(10, 2.5))
        p.drawLine(QPointF(10, 2.5), QPointF(10, 4.5))
        p.drawRoundedRect(QRectF(4, 4.5, 8, 9), 1.5, 1.5)
    elif name == "image":
        p.drawRoundedRect(QRectF(2, 3, 12, 10), 2, 2)
        p.drawEllipse(QPointF(5.8, 6.6), 1.1, 1.1)
        path = QPainterPath()
        path.moveTo(2.6, 11.6)
        path.lineTo(6.4, 8.6)
        path.lineTo(9, 10.6)
        path.lineTo(11, 9)
        path.lineTo(13.4, 11.2)
        p.drawPath(path)
    elif name == "reset":
        path = QPainterPath()
        path.arcMoveTo(QRectF(3, 3, 10, 10), 40)
        path.arcTo(QRectF(3, 3, 10, 10), 40, 280)
        p.drawPath(path)
        p.drawLine(QPointF(10.6, 2.2), QPointF(12.6, 4.4))
        p.drawLine(QPointF(12.6, 4.4), QPointF(9.6, 5.2))
    elif name == "grid":
        for x, y in ((2.5, 2.5), (9, 2.5), (2.5, 9), (9, 9)):
            p.drawRoundedRect(QRectF(x, y, 4.5, 4.5), 1.2, 1.2)
    elif name == "chevron":
        p.drawPolyline([QPointF(4, 6), QPointF(8, 10), QPointF(12, 6)])
    p.restore()


def make_icon(name: str, color: str, size: int = 16) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_icon(p, name, QRectF(0, 0, size, size), color)
    p.end()
    return QIcon(pm)
