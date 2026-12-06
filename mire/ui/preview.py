"""Aperçu du viseur sur un fond de jeu, tuiles de modèles et sélecteur de branches."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from . import theme as T
from ..model import Crosshair
from ..render import paint_crosshair

# Fonds d'essai : on vérifie qu'un viseur reste lisible sur du clair, du sombre, du vert, du sable.
SCENES = ["Béton", "Nuit", "Herbe", "Sable"]


def paint_scene(p: QPainter, rect: QRectF, index: int):
    """Décor stylisé de jeu : ciel, horizon, quelques volumes. Sert uniquement à juger la lisibilité."""
    p.save()
    p.setClipRect(rect)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    hz = y + h * 0.56
    sky, ground, far, near = [
        ("#C9CDD0", "#8E9296", "#A9AEB2", "#767B80"),
        ("#141A26", "#0C0F16", "#1D2636", "#272F42"),
        ("#9CC0DD", "#4E7C3B", "#6D9A57", "#3A6130"),
        ("#E5CDA0", "#C09A62", "#D2B27C", "#A98450"),
    ][index]
    g = QLinearGradient(0, y, 0, hz)
    g.setColorAt(0, QColor(sky).darker(112))
    g.setColorAt(1, QColor(sky))
    p.fillRect(QRectF(x, y, w, hz - y), g)
    g2 = QLinearGradient(0, hz, 0, y + h)
    g2.setColorAt(0, QColor(ground))
    g2.setColorAt(1, QColor(ground).darker(125))
    p.fillRect(QRectF(x, hz, w, y + h - hz), g2)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(far))
    for fx, fw, fh in ((0.06, 0.16, 0.22), (0.26, 0.10, 0.14), (0.62, 0.20, 0.26), (0.86, 0.12, 0.17)):
        p.drawRect(QRectF(x + w * fx, hz - h * fh, w * fw, h * fh))
    p.setBrush(QColor(near))
    p.drawRect(QRectF(x + w * 0.70, hz - h * 0.08, w * 0.10, h * 0.08))
    p.drawRect(QRectF(x + w * 0.12, hz - h * 0.05, w * 0.07, h * 0.05))
    p.setPen(QPen(QColor(0, 0, 0, 38), 1))
    for i in range(1, 6):
        yy = hz + (y + h - hz) * (i / 6.0) ** 1.6
        p.drawLine(QPointF(x, yy), QPointF(x + w, yy))
    p.restore()


class Preview(QWidget):
    """Zone d'aperçu : décor, viseur agrandi, règle graduée en pixels réels (la signature de l'app)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ch = Crosshair()
        self.scene = 0
        self.zoom = 4
        self.setMinimumSize(360, 260)
        self._cache = {}            # pixmaps du décor, de la règle et du cadre 1:1 ; refaits seulement si leur clé change
        self._cache_key = None

    def set_crosshair(self, ch):
        self.ch = ch
        self.update()

    def _pixmap(self, name, size, draw):
        """Pixmap du décor / de la règle : redessiné seulement quand la taille, le décor ou le zoom changent."""
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), dpr, self.scene, self.zoom)     # clé du widget, pas du pixmap demandé
        if key != self._cache_key:
            self._cache.clear()
            self._cache_key = key
        pm = self._cache.get(name)
        if pm is None:
            pm = QPixmap(int(size.width() * dpr), int(size.height() * dpr))
            pm.setDevicePixelRatio(dpr)
            pm.fill(Qt.transparent)
            pp = QPainter(pm)
            pp.setRenderHint(QPainter.Antialiasing, True)
            if name != "inset":                     # coins arrondis du cadre, appliqués une fois pour toutes
                corners = QPainterPath()
                corners.addRoundedRect(QRectF(0, 0, size.width(), size.height()), 12, 12)
                pp.setClipPath(corners)
            draw(pp)
            pp.end()
            self._cache[name] = pm
        return pm

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        p.setClipRect(self.rect())
        cx, cy = r.width() / 2, r.height() / 2
        size = self.size()
        p.drawPixmap(0, 0, self._pixmap("scene", size, lambda pp: paint_scene(pp, QRectF(0, 0, size.width(), size.height()), self.scene)))
        paint_crosshair(p, self.ch, round(cx), round(cy), self.zoom)
        p.drawPixmap(0, 0, self._pixmap("ruler", size, lambda pp: self._ruler(pp, QRectF(0, 0, size.width(), size.height()), cx, cy)))
        self._inset(p, r)
        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 22), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)

    def _ruler(self, p, r, cx, cy):
        """Graduations tous les 4 px réels, repère 0 au centre du viseur."""
        strip = 20
        p.fillRect(QRectF(r.x(), r.bottom() - strip, r.width(), strip), QColor(8, 9, 11, 70))
        p.fillRect(QRectF(r.x(), r.y(), strip, r.height() - strip), QColor(8, 9, 11, 70))
        p.setFont(T.mono_font(10))
        step = 4 * self.zoom
        n = 0
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        while True:
            dx = n * step
            drawn = False
            for sgn in (1, -1):
                x = cx + sgn * dx
                if strip < x < r.right() and not (sgn == -1 and n == 0):
                    major = n % 4 == 0
                    p.setPen(QPen(QColor(255, 255, 255, 200 if major else 90), 1))
                    p.drawLine(QPointF(round(x) + 0.5, r.bottom() - (9 if major else 5)), QPointF(round(x) + 0.5, r.bottom()))
                    if major and step * 4 >= 28:
                        p.setPen(QColor(255, 255, 255, 190))
                        p.drawText(QRectF(x - 20, r.bottom() - strip - 1, 40, 12), Qt.AlignCenter, str(n * 4))
                    drawn = True
            for sgn in (1, -1):
                y = cy + sgn * dx
                if 0 < y < r.bottom() - strip and not (sgn == -1 and n == 0):
                    major = n % 4 == 0
                    p.setPen(QPen(QColor(255, 255, 255, 200 if major else 90), 1))
                    p.drawLine(QPointF(r.x(), round(y) + 0.5), QPointF(r.x() + (9 if major else 5), round(y) + 0.5))
                    drawn = True
            if not drawn:
                break
            n += 1

    def _inset(self, p, r):
        """Cadre « taille réelle » : le viseur tel qu'il apparaîtra à l'écran, sans agrandissement."""
        box = QRectF(r.right() - 92, r.y() + 12, 80, 80)
        p.save()
        path = QPainterPath()
        path.addRoundedRect(box, 8, 8)
        p.setClipPath(path)
        small = QSize(80, 80)
        p.drawPixmap(box.topLeft(), self._pixmap("inset", small, lambda pp: paint_scene(pp, QRectF(-120, -60, 320, 200), self.scene)))
        paint_crosshair(p, self.ch, box.center().x(), box.center().y(), 1)
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(box, 8, 8)
        p.setFont(T.mono_font(10))
        p.setPen(QColor(255, 255, 255, 210))
        p.fillRect(QRectF(box.x() + 6, box.bottom() - 18, 38, 13), QColor(8, 9, 11, 170))
        p.drawText(QRectF(box.x() + 6, box.bottom() - 18, 38, 13), Qt.AlignCenter, "1:1")


class PresetTile(QWidget):
    """Tuile de modèle : petite vignette du viseur et son nom."""
    clicked = Signal()

    def __init__(self, ch: Crosshair, compact=False, parent=None):
        super().__init__(parent)
        self.ch = ch
        self.compact = compact
        self.setFixedSize(52, 44) if compact else self.setFixedSize(92, 76)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"Appliquer le modèle « {ch.name} »")
        self._thumb = None            # pixmap du viseur, créé au premier affichage
        self._thumb_dpr = 0.0

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        hov = self.underMouse()
        path = QPainterPath()
        path.addRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 10, 10)
        if hov:
            p.fillPath(path, QColor(T.RAISED))
            p.setPen(QPen(QColor(T.LINE), 1))
            p.drawPath(path)
        dpr = self.devicePixelRatioF()
        if self._thumb is None or self._thumb_dpr != dpr:
            self._thumb = QPixmap(int(self.width() * dpr), int(self.height() * dpr))
            self._thumb.setDevicePixelRatio(dpr)
            self._thumb.fill(Qt.transparent)
            tp = QPainter(self._thumb)
            tp.setRenderHint(QPainter.Antialiasing, True)
            paint_crosshair(tp, self.ch, self.width() / 2, self.height() / 2 if self.compact else 28, 1)
            tp.end()
            self._thumb_dpr = dpr
        p.drawPixmap(0, 0, self._thumb)
        if self.compact:
            return
        p.setPen(QColor(T.TEXT_2))
        p.setFont(T.ui_font(12))
        p.drawText(QRectF(4, 52, self.width() - 8, 18), Qt.AlignCenter, self.ch.name)


class ArmPicker(QWidget):
    """Mini-croix cliquable : active ou coupe chacune des quatre branches."""
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.arms = {"top": True, "right": True, "bottom": True, "left": True}
        self.setFixedSize(96, 96)
        self.setCursor(Qt.PointingHandCursor)

    def set_arms(self, top, right, bottom, left):
        self.arms = {"top": top, "right": right, "bottom": bottom, "left": left}
        self.update()

    def _rects(self):
        c = 48
        return {
            "top": QRectF(c - 7, 6, 14, 28), "bottom": QRectF(c - 7, 62, 14, 28),
            "left": QRectF(6, c - 7, 28, 14), "right": QRectF(62, c - 7, 28, 14),
        }

    def mousePressEvent(self, e):
        for k, r in self._rects().items():
            if r.adjusted(-4, -4, 4, 4).contains(e.position()):
                self.arms[k] = not self.arms[k]
                self.update()
                self.changed.emit()
                return

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        for k, r in self._rects().items():
            p.setBrush(QColor(T.TEXT if self.arms[k] else T.HOVER))
            p.drawRoundedRect(r, 4, 4)
        p.setBrush(QColor(T.TEXT_3))
        p.drawRect(QRectF(45, 45, 6, 6))
