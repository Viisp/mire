"""Composants maison : interrupteur, curseur, contrôle segmenté, sélecteur de couleur, raccourci."""
from PySide6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal, Property
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QColorDialog, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from . import theme as T
from .icons import make_icon
from .. import hotkeys


def _rr(p: QPainter, rect: QRectF, radius: float):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


class Switch(QAbstractButton):
    """Interrupteur 36 x 20. Seul élément de chrome à prendre la couleur d'accent."""

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(36, 20)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"pos_", self)
        self._anim.setDuration(120)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on):
        self._anim.stop()
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def get_pos(self):
        return self._pos

    def set_pos(self, v):
        self._pos = v
        self.update()

    pos_ = Property(float, get_pos, set_pos)

    def paintEvent(self, _):
        # interrupteur façon Geist (référence de Tom) : piste pilule, rond clair avec une ombre fine
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h, t = self.width(), self.height(), self._pos
        off, on = QColor("#0a0a0a"), QColor(T.ACCENT)
        p.setBrush(QColor(*(int(off.getRgb()[i] + (on.getRgb()[i] - off.getRgb()[i]) * t) for i in range(3))))
        p.setPen(QPen(QColor(255, 255, 255, 60 if self.hasFocus() else 36), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), (h - 1) / 2, (h - 1) / 2)
        d = h - 2
        x = 1 + (w - d - 2) * t
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 70))
        p.drawEllipse(QRectF(x - 0.5, 1.5, d + 1, d + 1))
        p.setBrush(QColor("#ededed"))
        p.drawEllipse(QRectF(x, 1, d, d))


class Slider(QWidget):
    """Curseur 20 px de haut : rail fin, remplissage neutre, pastille claire."""
    valueChanged = Signal(int)

    def __init__(self, lo, hi, value=0, parent=None):
        super().__init__(parent)
        self.lo, self.hi, self._v = lo, hi, value
        self.setFixedHeight(20)
        self.setMinimumWidth(120)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._drag = False

    def value(self):
        return self._v

    def setValue(self, v, emit=False):
        v = max(self.lo, min(self.hi, int(v)))
        if v != self._v:
            self._v = v
            self.update()
            if emit:
                self.valueChanged.emit(v)

    def _from_x(self, x):
        w = max(1, self.width() - 14)
        return round(self.lo + (x - 7) / w * (self.hi - self.lo))

    def mousePressEvent(self, e):
        self._drag = True
        self.setValue(self._from_x(e.position().x()), True)

    def mouseMoveEvent(self, e):
        if self._drag:
            self.setValue(self._from_x(e.position().x()), True)

    def mouseReleaseEvent(self, e):
        self._drag = False

    def wheelEvent(self, e):
        # La molette ne règle que le curseur qui a le focus : sinon, faire défiler le panneau déformait les réglages.
        if self.hasFocus():
            self.setValue(self._v + (1 if e.angleDelta().y() > 0 else -1), True)
            e.accept()
        else:
            e.ignore()

    def keyPressEvent(self, e: QKeyEvent):
        step = {Qt.Key_Left: -1, Qt.Key_Down: -1, Qt.Key_Right: 1, Qt.Key_Up: 1}.get(e.key())
        if step:
            self.setValue(self._v + step, True)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w = self.width() - 14
        frac = (self._v - self.lo) / max(1, self.hi - self.lo)
        x = 7 + w * frac
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.HOVER))
        p.drawRoundedRect(QRectF(7, 8, w, 4), 2, 2)
        on = self.isEnabled()
        p.setBrush(QColor(T.TEXT_3 if on else T.LINE))
        p.drawRoundedRect(QRectF(7, 8, x - 7, 4), 2, 2)
        p.setBrush(QColor(T.TEXT if on else T.TEXT_3))
        p.drawEllipse(QPointF(x, 10), 6.5, 6.5)
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(T.ACCENT), 1.5))
            p.drawEllipse(QPointF(x, 10), 8.5, 8.5)


class Segmented(QWidget):
    """Contrôle segmenté : une option active, surface un cran au-dessus."""
    changed = Signal(int)

    def __init__(self, options, index=0, flat=False, parent=None):
        super().__init__(parent)
        self.options, self._i, self.flat = options, index, flat
        self.setFixedHeight(32)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self._hover = -1
        self._x = float(index)            # position du fond, en nombre de cases
        self._anim = QPropertyAnimation(self, b"thumb", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def _get_x(self):
        return self._x

    def _set_x(self, v):
        self._x = v
        self.update()

    thumb = Property(float, _get_x, _set_x)

    def index(self):
        return self._i

    def setIndex(self, i, emit=False):
        if i != self._i:
            self._i = i
            self._anim.stop()
            if self.isVisible():
                self._anim.setStartValue(self._x)
                self._anim.setEndValue(float(i))
                self._anim.start()
            else:
                self._x = float(i)
            self.update()
            if emit:
                self.changed.emit(i)

    def _cell(self, i):
        w = (self.width() - 4) / len(self.options)
        return QRectF(2 + i * w, 2, w, self.height() - 4)

    def mousePressEvent(self, e):
        for i in range(len(self.options)):
            if self._cell(i).contains(e.position()):
                self.setIndex(i, True)

    def mouseMoveEvent(self, e):
        h = next((i for i in range(len(self.options)) if self._cell(i).contains(e.position())), -1)
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, _):
        self._hover = -1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self.flat:
            p.fillPath(_rr(p, QRectF(self.rect()), 4), QColor(T.SURFACE))
            p.setPen(QPen(QColor(T.LINE), 1))
            p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 4, 4)
        p.setFont(T.ui_font(13))
        w = (self.width() - 4) / len(self.options)
        p.fillPath(_rr(p, QRectF(2 + self._x * w, 2, w, self.height() - 4), 4), QColor(T.HOVER))
        for i, name in enumerate(self.options):
            r = self._cell(i)
            if i == self._i:
                p.setPen(QColor(T.TEXT))
            else:
                if i == self._hover:
                    p.fillPath(_rr(p, r, 4), QColor(T.RAISED))
                p.setPen(QColor(T.TEXT_2))
            p.drawText(r, Qt.AlignCenter, name)


class ColorSwatch(QPushButton):
    """Pastille de couleur + code hexadécimal ; ouvre le sélecteur de couleur de Windows."""
    changed = Signal(str)

    def __init__(self, color="#FFFFFF", parent=None):
        super().__init__(parent)
        self._c = color
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(32)
        self.setMinimumWidth(108)
        self.clicked.connect(self._pick)

    def color(self):
        return self._c

    def setColor(self, c):
        self._c = c
        self.update()

    def _pick(self):
        c = QColorDialog.getColor(QColor(self._c), self.window(), "Couleur")
        if c.isValid():
            self._c = c.name().upper()
            self.update()
            self.changed.emit(self._c)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        hov = self.underMouse()
        p.fillPath(_rr(p, QRectF(self.rect()), 4), QColor(T.RAISED if hov else T.SURFACE))
        p.setPen(QPen(QColor(T.TEXT_3 if hov else T.LINE), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 4, 4)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(QColor(self._c))
        p.drawRoundedRect(QRectF(8.5, 8.5, 15, 15), 4, 4)
        p.setPen(QColor(T.TEXT))
        p.setFont(T.mono_font(12))
        p.drawText(QRectF(32, 0, self.width() - 40, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self._c.upper())


def paint_keycaps(p: QPainter, keys, x=0.0, y=0.0):
    """Dessine un raccourci sous forme de touches : Ctrl  Alt  F8."""
    p.setFont(T.mono_font(12))
    fm = p.fontMetrics()
    for k in keys:
        w = max(24, fm.horizontalAdvance(k) + 16)
        r = QRectF(x, y + 1, w, 26)
        p.setPen(QPen(QColor(T.LINE), 1))
        p.setBrush(QColor(T.RAISED))
        p.drawRoundedRect(r, 6, 6)
        p.setPen(QColor(T.TEXT))
        p.drawText(r, Qt.AlignCenter, k)
        x += w + 4


def split_keys(text):
    return [k for k in text.split("+") if k] if text else []


class Keycaps(QWidget):
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._keys = []
        self.setFixedHeight(28)
        self.setText(text)

    def setText(self, text):
        self._keys = split_keys(text)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self._keys:
            p.setPen(QColor(T.TEXT_3))
            p.setFont(T.ui_font(12))
            p.drawText(self.rect(), Qt.AlignVCenter | Qt.AlignLeft, "Aucun raccourci")
            return
        paint_keycaps(p, self._keys)


class HotkeyField(QPushButton):
    """Clique, puis appuie sur la combinaison voulue. Échap annule, Retour arrière retire le raccourci."""
    changed = Signal(str)

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text
        self._listening = False
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(32)
        self.setFocusPolicy(Qt.StrongFocus)
        self.clicked.connect(self._listen)
        self._fit()

    def _fit(self):
        """La case prend la taille de ce qu'elle montre (touches, « Aucun » ou la consigne), pas plus."""
        from PySide6.QtGui import QFontMetrics
        if self._listening:
            w = QFontMetrics(T.ui_font(13)).horizontalAdvance("Appuie sur les touches") + 24
        else:
            keys = split_keys(self._text)
            if keys:
                fm = QFontMetrics(T.mono_font(12))
                w = 8 + sum(max(24, fm.horizontalAdvance(k) + 16) + 4 for k in keys) + 4
            else:
                w = QFontMetrics(T.ui_font(13)).horizontalAdvance("Aucun") + 24
        self.setFixedWidth(max(48, int(w)))

    def text_value(self):
        return self._text

    def setValue(self, t):
        self._text = t
        self._fit()
        self.update()

    def _listen(self):
        self._listening = True
        self.grabKeyboard()
        self._fit()
        self.update()

    def _stop(self):
        self._listening = False
        self.releaseKeyboard()
        self._fit()
        self.update()

    def focusOutEvent(self, e):
        if self._listening:
            self._stop()
        super().focusOutEvent(e)

    def keyPressEvent(self, e: QKeyEvent):
        if not self._listening:
            return super().keyPressEvent(e)
        key = e.key()
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr):
            return
        if key == Qt.Key_Escape:
            return self._stop()
        if key == Qt.Key_Backspace:
            self._text = ""
            self._stop()
            return self.changed.emit("")
        mods = 0
        m = e.modifiers()
        if m & Qt.ControlModifier:
            mods |= hotkeys.MOD_CONTROL
        if m & Qt.AltModifier:
            mods |= hotkeys.MOD_ALT
        if m & Qt.ShiftModifier:
            mods |= hotkeys.MOD_SHIFT
        if m & Qt.MetaModifier:
            mods |= hotkeys.MOD_WIN
        txt = hotkeys.format_hotkey(mods, e.nativeVirtualKey())
        if txt:
            self._text = txt
            self._stop()
            self.changed.emit(txt)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        hov = self.underMouse() or self._listening
        p.fillPath(_rr(p, QRectF(self.rect()), 8), QColor(T.RAISED if hov else T.SURFACE))
        p.setPen(QPen(QColor(T.ACCENT if self._listening else (T.TEXT_3 if hov else T.LINE)), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8, 8)
        if self._listening:
            p.setPen(QColor(T.ACCENT))
            p.setFont(T.ui_font(13))
            p.drawText(self.rect().adjusted(12, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, "Appuie sur les touches")
            return
        keys = split_keys(self._text)
        if keys:
            paint_keycaps(p, keys, 8, 2)
        else:
            p.setPen(QColor(T.TEXT_3))
            p.setFont(T.ui_font(13))
            p.drawText(self.rect().adjusted(12, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, "Aucun")


GLASS_KIND = {"primary": "primary", "ghost": "secondary", "danger": "danger-solid"}


def button(text="", icon=None, variant="ghost", parent=None, height=32) -> QPushButton:
    """Bouton aux couleurs du thème. primary, ghost et danger sont en verre (GlassButton) ; quiet reste un
    bouton discret (texte seul, sans fond)."""
    if variant in GLASS_KIND:
        from .glass import PAD, GlassButton
        b = GlassButton(text, GLASS_KIND[variant], {"text": T.TEXT, "ink": T.BG, "accent": T.DANGER}, parent)
        b.setFixedHeight(height + 2 * PAD)           # la marge sert au verre pour gonfler sans être rogné
        if icon:
            b.setIcon(make_icon(icon, T.BG if variant in ("primary", "danger") else T.TEXT_2))
            b.setIconSize(QSize(16, 16))
        return b
    b = QPushButton(text, parent)
    b.setCursor(Qt.PointingHandCursor)
    b.setFixedHeight(height)
    if icon:
        b.setIcon(make_icon(icon, T.TEXT_2))
        b.setIconSize(QSize(16, 16))
    base = "border-radius: 4px; padding: 0 12px; font-size: 13px;"
    b.setStyleSheet(f"QPushButton {{ background: transparent; color: {T.TEXT_2}; border: none; {base} }}"
                    f"QPushButton:hover {{ background: {T.RAISED}; color: {T.TEXT}; }}"
                    f"QPushButton:pressed {{ background: {T.HOVER}; }}")
    return b


class Row(QWidget):
    """Ligne de réglage : libellé à gauche (hauteur fixe 40), contrôle à droite."""

    def __init__(self, label, control, value_label=None, hint=None, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        self.label = QLabel(label)
        self.label.setStyleSheet(f"color: {T.TEXT_2};")
        self.label.setFixedWidth(112)
        lay.addWidget(self.label)
        control.setSizePolicy(QSizePolicy.Expanding if hasattr(control, "valueChanged") else QSizePolicy.Preferred,
                              QSizePolicy.Fixed)
        lay.addWidget(control, 1 if hasattr(control, "valueChanged") else 0)
        self.value = None
        if value_label is not None:
            self.value = QLabel(value_label)
            self.value.setFont(T.mono_font(12))
            self.value.setStyleSheet(f"color: {T.TEXT_2};")
            self.value.setFixedWidth(44)
            self.value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lay.addWidget(self.value)
        elif not hasattr(control, "valueChanged"):
            lay.addStretch(1)
        self.control = control

    def setValueText(self, t):
        if self.value:
            self.value.setText(t)


class Toggle(QWidget):
    """Libellé + interrupteur sur une ligne, avec une aide facultative en dessous."""
    toggled = Signal(bool)

    def __init__(self, title, hint="", checked=False, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QVBoxLayout
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        col = QVBoxLayout()
        col.setSpacing(2)
        t = QLabel(title)
        col.addWidget(t)
        if hint:
            self.setToolTip(hint)      # explication au survol plutôt qu'un pavé sous chaque option
        lay.addLayout(col, 1)
        self.switch = Switch(checked)
        self.switch.toggled.connect(self.toggled)
        lay.addWidget(self.switch, 0, Qt.AlignVCenter)

    def setChecked(self, v):
        self.switch.blockSignals(True)
        self.switch.setChecked(v)
        self.switch._pos = 1.0 if v else 0.0
        self.switch.update()
        self.switch.blockSignals(False)


class _CollapseHeader(QWidget):
    clicked = Signal()

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.title, self.open = title, False
        self.setFixedHeight(44)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        from .icons import draw_icon
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(QColor(T.LINE_SOFT), 1))
        p.drawLine(0, 0, self.width(), 0)
        hot = self.underMouse() or self.hasFocus()
        p.setPen(QColor(T.TEXT if (self.open or hot) else T.TEXT_2))
        p.setFont(T.ui_font(13))
        p.drawText(QRectF(0, 0, self.width() - 32, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.title)
        p.save()
        p.translate(self.width() - 16, self.height() / 2)
        p.rotate(0 if self.open else -90)
        draw_icon(p, "chevron", QRectF(-8, -8, 16, 16), T.TEXT if hot else T.TEXT_3)
        p.restore()


class Collapsible(QWidget):
    """Section repliable : un titre, un chevron, un contenu. `body` est le layout à remplir."""

    def __init__(self, title, open=False, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.head = _CollapseHeader(title)
        self.content = QWidget()
        self.body = QVBoxLayout(self.content)
        self.body.setContentsMargins(0, 0, 0, 16)
        self.body.setSpacing(0)
        lay.addWidget(self.head)
        lay.addWidget(self.content)
        self.head.clicked.connect(lambda: self.set_open(not self.head.open))
        self.set_open(open)

    def set_open(self, v):
        self.head.open = v
        self.content.setVisible(v)
        self.head.update()
