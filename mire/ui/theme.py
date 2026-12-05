"""Direction visuelle.
Produit    : réglage et affichage d'un viseur par-dessus un jeu PC.
Caractère  : précis, calme, instrumental.
Monde      : réticule de lunette, banc d'optique, graduations.
Moment     : l'aperçu du viseur sur un fond de jeu, seul endroit où la couleur est riche.
Signature  : règle graduée en pixels autour de l'aperçu.
Accent     : vermillon, utilisé rarement (sélection, interrupteur actif).
"""
from PySide6.QtGui import QColor, QFont, QFontDatabase

BG = "#151618"
SURFACE = "#1B1C1F"
RAISED = "#222428"
HOVER = "#2A2C31"
LINE = "#2C2E33"
LINE_SOFT = "#232529"
TEXT = "#E7E8EA"
TEXT_2 = "#A0A4AB"
TEXT_3 = "#6F737B"
ACCENT = "#F2693F"
ACCENT_INK = "#1C0A04"
DANGER = "#E5645A"

UI_FONT = "Segoe UI Variable Text"
UI_FONT_FALLBACK = "Segoe UI"
MONO_FONT = "Cascadia Mono"


def ui_font(size=10, weight=QFont.Normal) -> QFont:
    f = QFont(UI_FONT if UI_FONT in QFontDatabase.families() else UI_FONT_FALLBACK)
    f.setPointSizeF(size * 0.75)  # tailles données en px
    f.setWeight(weight)
    return f


def mono_font(size=10) -> QFont:
    f = QFont(MONO_FONT if MONO_FONT in QFontDatabase.families() else "Consolas")
    f.setPointSizeF(size * 0.75)
    return f


def qc(hex_color: str, alpha: float = 1.0) -> QColor:
    c = QColor(hex_color)
    c.setAlphaF(alpha)
    return c


QSS = f"""
* {{ outline: 0; }}
QWidget {{ background: transparent; color: {TEXT}; font-family: "{UI_FONT}", "{UI_FONT_FALLBACK}"; font-size: 13px; }}
QMainWindow, #root {{ background: {BG}; }}
QToolTip {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE}; padding: 4px 8px; }}
QLineEdit {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 8px; padding: 0 12px; min-height: 32px;
    selection-background-color: {ACCENT}; selection-color: {ACCENT_INK};
}}
QLineEdit:focus {{ border-color: {TEXT_3}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 3px; min-height: 32px; margin: 2px 3px; }}
QScrollBar::handle:vertical:hover {{ background: {TEXT_3}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QComboBox {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 8px; padding: 0 12px; min-height: 32px;
}}
QComboBox:hover {{ border-color: {TEXT_3}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {RAISED}; border: 1px solid {LINE}; selection-background-color: {HOVER};
    selection-color: {TEXT}; padding: 4px; outline: 0;
}}
QMenu {{ background: {RAISED}; border: 1px solid {LINE}; padding: 4px; }}
QMenu::item {{ padding: 6px 20px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {HOVER}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 4px 8px; }}
"""
