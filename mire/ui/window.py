"""Fenêtre principale : barre latérale (navigation, profils, interrupteur) et pages."""
from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget)

from . import theme as T
from .editor import EditorPage
from .icons import draw_icon
from .settings_page import SettingsPage
from .widgets import Keycaps, Switch, button
from .. import paths
from ..model import Store


class NavItem(QWidget):
    clicked = Signal()

    def __init__(self, icon, text, parent=None):
        super().__init__(parent)
        self.icon, self.text, self.active = icon, text, False
        self.setFixedHeight(36)
        self.setCursor(Qt.PointingHandCursor)

    def set_active(self, v):
        self.active = v
        self.update()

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
        r = QRectF(self.rect())
        if self.active or self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T.RAISED if self.active else T.SIDE))
            p.drawRoundedRect(r, 8, 8)
        color = T.TEXT if self.active else T.TEXT_2
        draw_icon(p, self.icon, QRectF(12, 10, 16, 16), color)
        p.setPen(QColor(color))
        p.setFont(T.ui_font(13))
        p.drawText(QRectF(36, 0, r.width() - 36, r.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text)


class ProfileList(QWidget):
    """Liste des profils : pastille de la couleur du viseur, nom, ligne active un cran au-dessus."""
    selected = Signal(int)
    ROW = 36

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self._hover = -1
        self.rebuild()

    def rebuild(self):
        self.setFixedHeight(max(1, len(self.store.profiles)) * (self.ROW + 2))
        self.update()

    def _index_at(self, y):
        i = int(y // (self.ROW + 2))
        return i if 0 <= i < len(self.store.profiles) else -1

    def mousePressEvent(self, e):
        i = self._index_at(e.position().y())
        if i >= 0:
            self.selected.emit(i)

    def mouseMoveEvent(self, e):
        h = self._index_at(e.position().y())
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setFont(T.ui_font(13))
        for i, ch in enumerate(self.store.profiles):
            r = QRectF(0, i * (self.ROW + 2), self.width(), self.ROW)
            active = i == self.store.active
            if active or i == self._hover:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(T.RAISED if active else T.SIDE))
                p.drawRoundedRect(r, 8, 8)
            p.setPen(QPen(QColor(255, 255, 255, 40), 1))
            p.setBrush(QColor(ch.color if ch.kind == "shape" else T.TEXT_3))
            p.drawEllipse(QRectF(r.x() + 14, r.center().y() - 4, 8, 8))
            p.setPen(QColor(T.TEXT if active else T.TEXT_2))
            p.drawText(QRectF(r.x() + 36, r.y(), r.width() - 44, r.height()), Qt.AlignVCenter | Qt.AlignLeft,
                       self.fontMetrics().elidedText(ch.name, Qt.ElideRight, int(r.width() - 48)))


class Sidebar(QWidget):
    pageRequested = Signal(int)
    profileSelected = Signal(int)
    addRequested = Signal()
    duplicateRequested = Signal()
    deleteRequested = Signal()
    visibilityToggled = Signal(bool)
    catalogueRequested = Signal()

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        self.setFixedWidth(240)
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#sidebar {{ background: {T.SIDE}; border-right: 1px solid {T.LINE}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 20, 16, 16)
        lay.setSpacing(0)

        brand = QHBoxLayout()
        brand.setContentsMargins(4, 0, 0, 0)
        brand.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(QPixmap(str(paths.asset("icon.png"))).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        mark.setFixedSize(24, 24)
        name = QLabel("Mire")
        name.setStyleSheet("font-size: 16px; font-weight: 500;")
        brand.addWidget(mark)
        brand.addWidget(name)
        brand.addStretch(1)
        lay.addLayout(brand)
        lay.addSpacing(24)

        self.nav = [NavItem("crosshair", "Viseur"), NavItem("sliders", "Réglages")]
        for i, n in enumerate(self.nav):
            n.clicked.connect(lambda i=i: self.pageRequested.emit(i))
            lay.addWidget(n)
            lay.addSpacing(2)
        self.nav[0].set_active(True)

        lay.addSpacing(22)
        head = QHBoxLayout()
        head.setContentsMargins(4, 0, 0, 0)
        lab = QLabel("Profils")
        lab.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        head.addWidget(lab)
        head.addStretch(1)
        self.btn_add = button("", "plus", "quiet")
        self.btn_dup = button("", "copy", "quiet")
        self.btn_del = button("", "trash", "quiet")
        for b, tip, sig in ((self.btn_add, "Nouveau profil", self.addRequested),
                            (self.btn_dup, "Dupliquer le profil", self.duplicateRequested),
                            (self.btn_del, "Supprimer le profil", self.deleteRequested)):
            b.setFixedSize(28, 28)
            b.setToolTip(tip)
            b.clicked.connect(sig)
            head.addWidget(b)
        lay.addLayout(head)
        lay.addSpacing(8)
        self.profiles = ProfileList(store)
        self.profiles.selected.connect(self.profileSelected)
        lay.addWidget(self.profiles)
        lay.addSpacing(12)
        cat = button("Catalogue", "grid", "quiet")
        cat.setToolTip("Parcourir les réticules et importer un code")
        cat.clicked.connect(self.catalogueRequested)
        lay.addWidget(cat)
        lay.addStretch(1)

        card = QWidget()
        card.setObjectName("card")
        card.setAttribute(Qt.WA_StyledBackground, True)
        card.setStyleSheet(f"QWidget#card {{ background: {T.RAISED}; border: none; border-radius: 12px; }}")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(8)
        top = QHBoxLayout()
        t = QLabel("Afficher le viseur")
        t.setStyleSheet("background: transparent;")
        top.addWidget(t, 1)
        self.switch = Switch(store.settings.visible)
        self.switch.toggled.connect(self.visibilityToggled)
        top.addWidget(self.switch)
        cl.addLayout(top)
        self.keys = Keycaps(store.settings.hotkey_toggle)
        cl.addWidget(self.keys)
        lay.addWidget(card)

    def set_page(self, i):
        for k, n in enumerate(self.nav):
            n.set_active(k == i)

    def set_visible_state(self, v):
        self.switch.blockSignals(True)
        self.switch.setChecked(v)
        self.switch._pos = 1.0 if v else 0.0
        self.switch.update()
        self.switch.blockSignals(False)

    def refresh(self):
        self.profiles.rebuild()
        self.keys.setText(self.store.settings.hotkey_toggle)
        self.btn_del.setEnabled(len(self.store.profiles) > 1)


def _dark_titlebar(hwnd):
    """Barre de titre de la même couleur que le fond (Windows 11), comme les autres apps."""
    try:
        import ctypes
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(1)), 4)
        for attr, rgb in ((35, 0x141414), (34, 0x141414), (36, 0xECECEC)):
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(ctypes.c_int(rgb)), 4)
    except Exception:
        pass


class MainWindow(QMainWindow):
    closedToTray = Signal()
    catalogueChosen = Signal(object)

    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        self._catalogue = None
        self.setWindowTitle("Mire")
        self.resize(1280, 760)
        self.setMinimumSize(1180, 680)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.sidebar = Sidebar(store)
        lay.addWidget(self.sidebar)
        self.pages = QStackedWidget()
        self.editor = EditorPage(store)
        self.settings = SettingsPage(store)
        self.pages.addWidget(self.editor)
        self.pages.addWidget(self.settings)
        lay.addWidget(self.pages, 1)

        self.sidebar.pageRequested.connect(self.show_page)
        self.sidebar.catalogueRequested.connect(self.open_catalogue)
        self.editor.nameChanged.connect(lambda _: self.sidebar.refresh())
        self.editor.changed.connect(self.sidebar.profiles.update)
        _dark_titlebar(int(self.winId()))

    def open_catalogue(self):
        if self._catalogue is None:
            from .catalogue_dialog import CatalogueDialog
            self._catalogue = CatalogueDialog(self)
            self._catalogue.chosen.connect(self.catalogueChosen)
        else:
            self._catalogue.reset()
        self._catalogue.exec()

    def show_page(self, i):
        self.pages.setCurrentIndex(i)
        self.sidebar.set_page(i)

    def sync_profile(self):
        """Après un changement de profil : l'éditeur et la liste. Les réglages généraux n'ont pas bougé."""
        self.editor.load()
        self.sidebar.refresh()

    def sync(self):
        """Recharge tout depuis le magasin."""
        self.sync_profile()
        self.settings.load()
        self.sidebar.set_visible_state(self.store.settings.visible)

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        self.closedToTray.emit()
