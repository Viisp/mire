"""Direction visuelle.
Produit    : réglage et affichage d'un viseur par-dessus un jeu PC.
Caractère  : précis, calme, instrumental.
Monde      : réticule de lunette, banc d'optique, graduations.
Moment     : l'aperçu du viseur sur un fond de jeu, seul endroit où la couleur est riche.
Signature  : règle graduée en pixels autour de l'aperçu.
Accent     : vermillon, utilisé rarement (sélection, interrupteur actif).
"""
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QToolTip

BG = "#141414"
SIDE = "#0F0F0F"
SURFACE = "#1A1A1A"
RAISED = "#232323"
HOVER = "#2B2B2B"
LINE = "#2A2A2A"
LINE_SOFT = "#202020"
TEXT = "#ECECEC"
TEXT_2 = "#A3A3A3"
TEXT_3 = "#707070"
ACCENT = "#F2542D"
ACCENT_INK = "#141414"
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


def apply_theme(app):
    """Couleurs par la palette (Fusion), sans feuille de style globale : une QSS d'application force chaque
    widget, même dessiné à la main, à passer par le moteur de style, et coûtait ~300 ms à chaque ouverture."""
    app.setStyle("Fusion")
    pal = QPalette()
    for role, color in ((QPalette.Window, BG), (QPalette.WindowText, TEXT), (QPalette.Base, SURFACE),
                        (QPalette.AlternateBase, RAISED), (QPalette.Text, TEXT), (QPalette.Button, SURFACE),
                        (QPalette.ButtonText, TEXT), (QPalette.BrightText, TEXT), (QPalette.ToolTipBase, RAISED),
                        (QPalette.ToolTipText, TEXT), (QPalette.Highlight, ACCENT),
                        (QPalette.HighlightedText, ACCENT_INK), (QPalette.PlaceholderText, TEXT_3),
                        (QPalette.Link, ACCENT)):
        pal.setColor(role, QColor(color))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(TEXT_3))
    app.setPalette(pal)
    app.setFont(ui_font(13))
    QToolTip.setPalette(pal)
    QToolTip.setFont(ui_font(12))


# Styles locaux : appliqués seulement aux widgets qui en ont besoin (champ, liste déroulante, ascenseur, menu).
LINEEDIT_QSS = f"""
QLineEdit {{
    background: {SURFACE}; color: {TEXT}; border: 1px solid {LINE}; border-radius: 4px; padding: 0 12px; min-height: 32px;
    selection-background-color: {ACCENT}; selection-color: {ACCENT_INK};
}}
QLineEdit:focus {{ border-color: {TEXT_3}; }}
"""
COMBO_QSS = f"""
QComboBox {{ background: {SURFACE}; color: {TEXT}; border: 1px solid {LINE}; border-radius: 4px; padding: 0 12px; min-height: 32px; }}
QComboBox:hover {{ border-color: {TEXT_3}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {RAISED}; color: {TEXT}; border: 1px solid {LINE}; selection-background-color: {HOVER};
    selection-color: {TEXT}; padding: 4px; outline: 0;
}}
"""
SCROLLBAR_QSS = f"""
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 3px; min-height: 32px; margin: 2px 3px; }}
QScrollBar::handle:vertical:hover {{ background: {TEXT_3}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
"""
MENU_QSS = f"""
QMenu {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE}; padding: 4px; }}
QMenu::item {{ padding: 6px 20px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {HOVER}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 4px 8px; }}
"""


def style_scroll(scroll):
    """Zone défilante sans cadre, avec un ascenseur fin."""
    from PySide6.QtWidgets import QFrame
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.verticalScrollBar().setStyleSheet(SCROLLBAR_QSS)
