"""Dessin du viseur. Utilisé tel quel par l'overlay et par l'aperçu de l'éditeur."""
import math
import os
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform

from .model import Crosshair


@lru_cache(maxsize=16)
def _load_image(path: str, mtime: int) -> QImage:
    return QImage(path)


def image_for(path: str) -> QImage | None:
    """Image du viseur, lue sur le disque une seule fois (et relue si le fichier change)."""
    try:
        img = _load_image(path, os.stat(path).st_mtime_ns)
    except OSError:
        return None
    return None if img.isNull() else img


def extent(ch: Crosshair) -> int:
    """Demi-largeur (en pixels) du dessin, contour compris : sert à dimensionner l'overlay."""
    return max(_extent_layer(layer) for layer in ch.all_layers())


def _extent_layer(ch: Crosshair) -> int:
    if ch.kind == "image":
        img = image_for(ch.image_path)
        if img is None:
            return 16
        return int(max(img.width(), img.height()) * ch.image_scale / 200) + 2
    r = 0.0
    if any((ch.arm_top, ch.arm_right, ch.arm_bottom, ch.arm_left)):
        r = max(r, ch.gap + ch.length + ch.thickness)
    if ch.dot:
        r = max(r, ch.dot_size)
    if ch.ring:
        r = max(r, ch.ring_radius + ch.ring_thickness)
    if ch.outline:
        r += ch.outline_thickness
    return int(math.ceil(r)) + 2


def _shape_path(ch: Crosshair) -> QPainterPath:
    """Forme du viseur centrée sur (0, 0). Les rectangles tombent sur des pixels entiers."""
    t = ch.thickness
    lo = -(t // 2)
    # Épaisseur impaire : le trait central occupe le pixel [0, 1] ; les branches gauche et haut sont alors
    # décalées d'un pixel pour que le viseur reste symétrique autour de ce pixel.
    shift = t % 2
    arms_path = QPainterPath()
    arms_path.setFillRule(Qt.WindingFill)
    if ch.arm_right:
        arms_path.addRect(QRectF(ch.gap, lo, ch.length, t))
    if ch.arm_left:
        arms_path.addRect(QRectF(shift - ch.gap - ch.length, lo, ch.length, t))
    if ch.arm_bottom:
        arms_path.addRect(QRectF(lo, ch.gap, t, ch.length))
    if ch.arm_top:
        arms_path.addRect(QRectF(lo, shift - ch.gap - ch.length, t, ch.length))
    if ch.rotation % 360:
        arms_path = QTransform().rotate(ch.rotation).map(arms_path)
    path = QPainterPath()
    path.setFillRule(Qt.WindingFill)
    path = path.united(arms_path)

    if ch.dot:
        d = ch.dot_size
        dot = QPainterPath()
        if ch.dot_round:
            dot.addEllipse(QRectF(-(d // 2), -(d // 2), d, d))
        else:
            dot.addRect(QRectF(-(d // 2), -(d // 2), d, d))
        path = path.united(dot)

    if ch.ring:
        rr, rt = ch.ring_radius, ch.ring_thickness
        outer = QPainterPath()
        outer.addEllipse(QPointF(0, 0), rr + rt / 2.0, rr + rt / 2.0)
        inner = QPainterPath()
        inner.addEllipse(QPointF(0, 0), max(0.1, rr - rt / 2.0), max(0.1, rr - rt / 2.0))
        path = path.united(outer.subtracted(inner))
    return path


def paint_crosshair(p: QPainter, ch: Crosshair, cx: float, cy: float, scale: float = 1.0):
    """Dessine le viseur centré en (cx, cy), dans le repère courant du peintre.
    `scale` agrandit le dessin (aperçu) sans toucher au modèle. Les couches s'empilent dans l'ordre."""
    for layer in ch.all_layers():
        _paint_layer(p, layer, cx, cy, scale, extent(ch))


def _paint_layer(p: QPainter, ch: Crosshair, cx: float, cy: float, scale: float, half: int):
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    opacity = max(0, min(100, ch.opacity)) / 100.0
    p.setOpacity(p.opacity() * opacity)

    if ch.kind == "image":
        img = image_for(ch.image_path)
        if img is not None:
            w = img.width() * ch.image_scale / 100.0 * scale
            h = img.height() * ch.image_scale / 100.0 * scale
            p.drawImage(QRectF(cx - w / 2, cy - h / 2, w, h), img)
        p.restore()
        return

    path = _shape_path(ch)
    # Dessin à pleine opacité dans une couche à part, puis la couche est posée avec l'opacité voulue :
    # sinon le contour transparaîtrait sous le remplissage.
    side = int(math.ceil(half * 2 * scale)) + 4
    layer = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
    layer.fill(0)
    lp = QPainter(layer)
    lp.setRenderHint(QPainter.Antialiasing, True)
    lp.translate(side / 2.0, side / 2.0)
    lp.scale(scale, scale)
    if ch.outline and ch.outline_thickness > 0:
        pen = QPen(QColor(ch.outline_color), ch.outline_thickness * 2)
        pen.setJoinStyle(Qt.MiterJoin)
        lp.strokePath(path, pen)
    lp.fillPath(path, QColor(ch.color))
    lp.end()
    p.drawImage(int(round(cx - side / 2.0)), int(round(cy - side / 2.0)), layer)
    p.restore()
