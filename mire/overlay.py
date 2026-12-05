"""Fenêtre transparente posée au centre de l'écran : le viseur lui-même."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

from .model import Store
from .render import extent, paint_crosshair

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x0001, 0x0002, 0x0010, 0x0040

_user32 = ctypes.windll.user32
_user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
_user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
_user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
_user32.SetWindowPos.argtypes = [wintypes.HWND, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, ctypes.c_uint]


class Overlay(QWidget):
    def __init__(self, store: Store):
        super().__init__(None)
        self.store = store
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setFocusPolicy(Qt.NoFocus)
        self._dpr = 1.0
        # Les jeux en fenêtré sans bordure reprennent parfois le premier plan : on le reprend régulièrement.
        self._keep_top = QTimer(self)
        self._keep_top.setInterval(1500)
        self._keep_top.timeout.connect(self._raise_topmost)
        self.refresh()

    # --- état ---
    def screen_target(self):
        screens = QGuiApplication.screens()
        idx = min(max(0, self.store.settings.monitor), len(screens) - 1)
        return screens[idx]

    def refresh(self):
        """Recalcule taille, position et visibilité d'après le profil actif."""
        ch = self.store.current
        screen = self.screen_target()
        self._dpr = dpr = screen.devicePixelRatio()
        geo = screen.geometry()
        side_phys = (extent(ch) + 2) * 2
        side = int(-(-side_phys // dpr))          # arrondi au pixel logique supérieur
        side += side % 2                          # pair : le centre tombe sur une frontière de pixel
        x = round(geo.x() + geo.width() / 2 + ch.offset_x / dpr - side / 2)
        y = round(geo.y() + geo.height() / 2 + ch.offset_y / dpr - side / 2)
        self.setGeometry(x, y, side, side)
        want = self.store.settings.visible
        if want and not self.isVisible():
            self.show()
            self._apply_native()
        elif not want and self.isVisible():
            self.hide()
        self.update()
        if want:
            self._keep_top.start() if self.store.settings.keep_on_top_refresh else self._keep_top.stop()
        else:
            self._keep_top.stop()

    # --- natif ---
    def _hwnd(self):
        return wintypes.HWND(int(self.winId()))

    def _apply_native(self):
        hwnd = self._hwnd()
        style = _user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        _user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)
        self._raise_topmost()

    def _raise_topmost(self):
        if self.isVisible():
            _user32.SetWindowPos(self._hwnd(), ctypes.c_void_p(HWND_TOPMOST), 0, 0, 0, 0,
                                 SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)

    # --- dessin ---
    def paintEvent(self, _):
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.scale(1 / self._dpr, 1 / self._dpr)          # on dessine en pixels physiques
        c = self.width() * self._dpr / 2
        paint_crosshair(p, self.store.current, c, c)
        p.end()
