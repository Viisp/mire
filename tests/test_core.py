import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["MIRE_DATA_DIR"] = tempfile.mkdtemp(prefix="mire-test-")  # jamais les vraies données

from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QApplication

from mire import hotkeys
from mire.model import PRESETS, Crosshair, Store
from mire.render import extent, paint_crosshair


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_store_roundtrip(tmp_path):
    s = Store(tmp_path / "c.json")
    s.add(PRESETS[3])
    s.settings.hotkey_toggle = "Ctrl+F2"
    s.save()
    s2 = Store(tmp_path / "c.json")
    assert [p.name for p in s2.profiles] == [p.name for p in s.profiles]
    assert s2.active == s.active
    assert s2.settings.hotkey_toggle == "Ctrl+F2"


def test_store_profiles(tmp_path):
    s = Store(tmp_path / "c.json")
    n = len(s.profiles)
    s.duplicate(0)
    assert len(s.profiles) == n + 1 and s.active == 1
    assert len({p.name for p in s.profiles}) == n + 1          # noms uniques
    s.remove(1)
    assert len(s.profiles) == n
    s.remove(0)                                                # on garde toujours un profil
    assert len(s.profiles) == 1
    s.remove(0)
    assert len(s.profiles) == 1


def test_store_ignores_corrupt_file(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{pas du json", encoding="utf-8")
    s = Store(p)
    assert len(s.profiles) == 1


def test_hotkey_parse_format():
    assert hotkeys.parse("F8") == (0, 0x77)
    assert hotkeys.parse("Ctrl+Alt+X") == (hotkeys.MOD_CONTROL | hotkeys.MOD_ALT, ord("X"))
    assert hotkeys.parse("n'importe quoi") is None
    assert hotkeys.format_hotkey(hotkeys.MOD_CONTROL | hotkeys.MOD_SHIFT, 0x71) == "Ctrl+Maj+F2"


def _render(ch, side=64):
    img = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    paint_crosshair(p, ch, side / 2, side / 2)
    p.end()
    return img


def test_render_cross_pixels(qapp):
    ch = Crosshair(color="#00FF00", outline=False, length=10, thickness=2, gap=4, opacity=100)
    img = _render(ch)
    c = 32
    assert img.pixelColor(c, c).alpha() == 0                      # le centre est vide (écart)
    assert img.pixelColor(c + 6, c).name() == "#00ff00"            # branche droite
    assert img.pixelColor(c - 7, c - 1).name() == "#00ff00"        # branche gauche, 2 px d'épaisseur
    assert img.pixelColor(c + 6, c - 5).alpha() == 0               # pas de pixel hors branche
    assert img.pixelColor(c + 15, c).alpha() == 0                  # au-delà de la longueur


def test_render_arms_off(qapp):
    ch = Crosshair(color="#00FF00", outline=False, arm_top=False)
    img = _render(ch)
    assert img.pixelColor(32, 32 - 8).alpha() == 0
    assert img.pixelColor(32, 32 + 8).alpha() == 255


def test_render_opacity_and_outline(qapp):
    ch = Crosshair(color="#FFFFFF", outline=True, outline_color="#000000", outline_thickness=1, opacity=50)
    img = _render(ch)
    inner = img.pixelColor(32 + 6, 32)
    assert 120 <= inner.alpha() <= 135                             # moitié opaque, contour non visible dessous
    assert inner.red() > 240


def test_render_dot_and_ring(qapp):
    ch = Crosshair(arm_top=False, arm_right=False, arm_bottom=False, arm_left=False,
                   dot=True, dot_size=4, ring=True, ring_radius=12, ring_thickness=2,
                   color="#FF0000", outline=False)
    img = _render(ch)
    assert img.pixelColor(32, 32).alpha() == 255                   # point central
    assert img.pixelColor(32 + 12, 32).alpha() > 200               # anneau
    assert img.pixelColor(32 + 7, 32).alpha() == 0                 # vide entre les deux


def test_extent_covers_drawing(qapp):
    for preset in PRESETS:
        ch = preset.copy()
        e = extent(ch)
        img = _render(ch, e * 2 + 8)
        # rien ne doit toucher le bord de la couche : sinon l'overlay couperait le viseur
        w = img.width()
        for i in range(w):
            for (x, y) in ((i, 0), (i, w - 1), (0, i), (w - 1, i)):
                assert img.pixelColor(x, y).alpha() == 0, (preset.name, x, y)


def test_overlay_on_screen(qapp):
    """Affiche vraiment l'overlay et lit un pixel de l'écran au centre."""
    if QGuiApplication.primaryScreen() is None:
        pytest.skip("pas d'écran")
    from mire.overlay import Overlay
    store = Store(Path(os.environ["MIRE_DATA_DIR"]) / "overlay.json")
    store.profiles[0] = Crosshair(color="#FF00FF", outline=False, length=12, thickness=4, gap=0)
    ov = Overlay(store)
    ov.refresh()
    for _ in range(10):
        qapp.processEvents()
    screen = QGuiApplication.primaryScreen()
    geo = screen.geometry()
    QTimer.singleShot(0, lambda: None)
    for _ in range(20):
        qapp.processEvents()
    pix = screen.grabWindow(0, geo.x() + geo.width() // 2 - 3, geo.y() + geo.height() // 2 - 3, 8, 8).toImage()
    col = pix.pixelColor(3, 3)
    assert (col.red(), col.green(), col.blue()) == (255, 0, 255), col.name()
    ov.hide()


def test_reticle_code_parse():
    from mire import reticle_codes
    ch = reticle_codes.parse("0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0", "T")
    assert (ch.color, ch.length, ch.gap, ch.thickness, ch.outline, ch.dot) == ("#00FFFF", 4, 2, 2, False, False)
    ch = reticle_codes.parse("0;P;c;1;o;1;d;1;0l;3;0o;5;0a;1;0f;0;1b;0", "T")
    assert ch.outline and ch.dot and ch.length == 3 and ch.gap == 5
    ch = reticle_codes.parse("0;s;1;P;c;4;o;1;0t;1;0l;3;0o;1;0a;1;1b;0;S;c;0;s;1.08;o;1", "T")   # partie lunette ignorée
    assert ch.color == "#FFFF00" and ch.thickness == 1
    ch = reticle_codes.parse("0;P;o;1;d;1;0b;0;1b;0", "T")                                       # point seul
    assert ch.dot and not ch.arm_top
    with pytest.raises(ValueError):
        reticle_codes.parse("n'importe quoi")
    with pytest.raises(ValueError):
        reticle_codes.parse("0;P;0b;0;1b;0")                                                     # rien de visible


def test_catalogue_content():
    from mire import catalogue
    entries = catalogue.all_entries()
    assert len([e for e in entries if e[0] == "Joueurs"]) >= 50
    assert len({c.name for _, c in entries}) == len(entries)
