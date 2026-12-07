"""Tests des corrections de l'audit : robustesse de la config, images, caches, fenêtre à la demande."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MIRE_DATA_DIR", tempfile.mkdtemp(prefix="mire-test-"))

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QWheelEvent
from PySide6.QtWidgets import QApplication

from mire.model import Crosshair, Store


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def write_config(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


# ------------------------------------------------------------------ configuration
def test_load_clamps_and_cleans_values(tmp_path):
    p = tmp_path / "c.json"
    write_config(p, {"active": "x", "settings": {"monitor": -5, "visible": "oui", "hotkey_toggle": 12},
                     "profiles": [
                         {"name": "x" * 90, "length": 99999, "thickness": -3, "opacity": "abc", "color": "rouge",
                          "offset_x": 10 ** 9, "kind": "bizarre", "arm_top": 0,
                          "layers": [{"length": 5000, "color": "#00ff00"}] * 20 + ["pas un dict"]},
                         "pas un profil", 42, None,
                     ]})
    s = Store(p)
    assert len(s.profiles) == 1                                  # les entrées invalides sont ignorées
    c = s.profiles[0]
    assert (c.length, c.thickness, c.opacity) == (60, 1, 100)    # bornes ; opacité illisible -> valeur par défaut
    assert c.offset_x == 300 and c.kind == "shape" and c.arm_top is False
    assert c.color == "#39E06B" and len(c.name) == 32
    assert len(c.layers) == 8 and c.layers[0]["length"] == 60 and c.layers[0]["color"] == "#00FF00"
    assert s.active == 0 and s.settings.monitor == 0 and s.settings.hotkey_toggle == "F8" and s.settings.visible is True


def test_corrupt_config_is_kept_aside(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{ceci n'est pas du json", encoding="utf-8")
    s = Store(p)
    assert len(s.profiles) == 1                                  # le programme démarre quand même
    assert p.with_suffix(".bad.json").read_text(encoding="utf-8").startswith("{ceci")   # et l'original est conservé
    s.save()
    assert json.loads(p.read_text(encoding="utf-8"))["profiles"]


def test_save_failure_does_not_crash(tmp_path):
    s = Store(tmp_path / "c.json")
    s.path = tmp_path / "dossier-absent" / "c.json"              # écriture impossible
    s.save()                                                     # ne doit pas lever


def test_all_layers_fast_path_and_isolation():
    plain = Crosshair()
    assert plain.all_layers()[0] is plain                        # pas de copie quand il n'y a qu'une couche
    multi = Crosshair(layers=[{"length": 3}])
    layers = multi.all_layers()
    assert len(layers) == 2 and layers[0] is not multi and layers[0].layers == []
    layers[0].length = 33
    assert multi.length == 10                                    # l'original n'est pas modifié


# ------------------------------------------------------------------ images
def make_png(path, w, h):
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor("#ff00ff"))
    assert img.save(str(path))


def test_import_image_downscales_and_prunes(qapp, tmp_path):
    big = tmp_path / "gros.png"
    make_png(big, 3000, 1500)
    s = Store(tmp_path / "c.json")
    dest = Path(s.import_image(str(big)))
    img = QImage(str(dest))
    assert dest.suffix == ".png" and max(img.width(), img.height()) == 512
    orphan = Path(s.import_image(str(big)))
    s.current.image_path, s.current.kind = str(dest), "image"
    s.save()
    assert dest.exists() and not orphan.exists()                 # l'image utilisée reste, l'orpheline est supprimée


def test_import_bad_image_is_refused(qapp, tmp_path):
    fake = tmp_path / "faux.png"
    fake.write_bytes(b"ce n'est pas une image")
    with pytest.raises(ValueError):
        Store(tmp_path / "c.json").import_image(str(fake))


def test_image_cache(qapp, tmp_path):
    from mire.render import image_for
    f = tmp_path / "a.png"
    make_png(f, 20, 20)
    assert image_for(str(f)) is image_for(str(f))                # lue une seule fois
    time.sleep(0.02)
    make_png(f, 40, 40)
    assert image_for(str(f)).width() == 40                       # relue si le fichier change
    assert image_for(str(tmp_path / "absente.png")) is None


# ------------------------------------------------------------------ interface
def test_slider_wheel_needs_focus(qapp):
    from mire.ui.widgets import Slider
    s = Slider(0, 100, 50)
    s.show()
    ev = QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, 120), Qt.NoButton, Qt.NoModifier,
                     Qt.NoScrollPhase, False)
    s.clearFocus()
    qapp.sendEvent(s, ev)
    assert s.value() == 50 and not ev.isAccepted()               # sans focus : la molette fait défiler la page
    s.close()


def test_preview_cache_is_reused(qapp):
    from mire.ui.preview import Preview
    pv = Preview()
    pv.resize(500, 300)
    pv.show()
    pv.grab()
    first = dict(pv._cache)
    assert set(first) == {"scene", "ruler", "inset"}
    pv.set_crosshair(Crosshair(length=20))
    pv.grab()
    assert all(pv._cache[k] is first[k] for k in first)          # changer le viseur ne refait pas le décor
    pv.scene = 2
    pv.grab()
    assert pv._cache["scene"] is not first["scene"]              # changer de décor, si
    pv.close()


def test_overlay_resizes_by_steps(qapp):
    from mire.overlay import Overlay
    store = Store(Path(tempfile.mkdtemp()) / "c.json")
    ov = Overlay(store)
    sizes = set()
    for length in range(10, 14):
        store.current.length = length
        ov.refresh()
        sizes.add(ov.width())
    assert len(sizes) == 1                                       # même palier : pas de redimensionnement à chaque pas
    ov.hide()


def test_controller_builds_window_on_demand(qapp):
    from mire.app import Controller
    store = Store(Path(tempfile.mkdtemp()) / "c.json")
    store.settings.hotkey_toggle = store.settings.hotkey_next = "Ctrl+Alt+Maj+F9"
    ctl = Controller(qapp, store, with_tray=False)
    try:
        assert ctl.window is None                                # lancement réduit : aucune fenêtre construite
        ctl.set_visible(False)
        ctl.set_visible(True)
        ctl.add_profile()                                        # fonctionne sans fenêtre
        assert len(store.profiles) == 2
        assert any("déjà prise" in m for m in ctl.hk_failed)     # même touche pour les deux actions : signalé
        w = ctl.ensure_window()
        assert w is ctl.window and ctl.ensure_window() is w      # construite une fois, réutilisée
    finally:
        ctl.hk.clear()
        ctl.overlay.hide()


def test_catalogue_import_runs_in_background(qapp):
    from mire.ui.catalogue_dialog import CatalogueDialog
    d = CatalogueDialog()
    got = []
    d.chosen.connect(got.append)
    d.code.setText("0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0")
    d._import()
    assert not d.go.isEnabled()                                  # occupé pendant l'import
    end = time.time() + 5
    while not got and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    assert got and got[0].color == "#00FFFF"
    d.close()


def test_catalogue_import_error_message(qapp):
    from mire.ui.catalogue_dialog import CatalogueDialog
    d = CatalogueDialog()
    d.show()
    d.code.setText("n'importe quoi ; avec un point-virgule")
    d._import()
    end = time.time() + 5
    while not d.go.isEnabled() and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    assert d.error.isVisible() and d.go.isEnabled()
    d.close()


def test_shared_link_offset_is_bounded():
    from mire import crosshairx
    model = {"type": "model", "layer": {"size": 1}, "position": {"x": 10 ** 8, "y": -10 ** 8},
             "line": {"color": "#ff0000", "length": 5, "offset": 4, "opacity": 1, "thickness": 2, "visible": ["left"]},
             "dot": {"diameter": 0, "opacity": 0}, "outline": {"thickness": 0, "opacity": 1}}
    ch = crosshairx.parse_any(json.dumps([model]))
    assert (ch.offset_x, ch.offset_y) == (300, -300)


class _FakeScreen:
    def __init__(self, maker, model, serial, name):
        self._m, self._mo, self._s, self._n = maker, model, serial, name

    def manufacturer(self): return self._m
    def model(self): return self._mo
    def serialNumber(self): return self._s
    def name(self): return self._n


def test_ecran_retrouve_par_son_identite_meme_si_son_numero_change():
    from mire.model import Settings, find_screen, screen_key
    dell, lg = _FakeScreen("Dell", "U2720Q", "A1", "\\\\.\\DISPLAY1"), _FakeScreen("LG", "27GL850", "B2", "\\\\.\\DISPLAY2")
    s = Settings(monitor=1, monitor_key=screen_key(lg))
    assert find_screen([dell, lg], s) is lg
    assert find_screen([lg, dell], s) is lg          # Windows a inversé l'ordre
    assert find_screen([dell], s) is dell            # écran débranché : celui qui reste
    assert find_screen([], s) is None
    old = Settings(monitor=1)                        # config d'avant, sans identité : le numéro
    assert find_screen([dell, lg], old) is lg
    twin_a, twin_b = _FakeScreen("Dell", "P24", "", "a"), _FakeScreen("Dell", "P24", "", "b")
    twins = Settings(monitor=1, monitor_key=screen_key(twin_b))
    assert find_screen([twin_a, twin_b], twins) is twin_b   # deux écrans identiques : le numéro départage
