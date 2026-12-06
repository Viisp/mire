"""Mesures de performance (données de test dans un dossier temporaire) :
démarrage, mémoire, coût des affichages et des réglages.   python tools/profile.py"""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MIRE_DATA_DIR"] = tempfile.mkdtemp(prefix="mire-prof-")

T0 = time.perf_counter()
import ctypes  # noqa: E402
from ctypes import wintypes  # noqa: E402

from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from mire import crosshairx  # noqa: E402
from mire.app import Controller  # noqa: E402
from mire.model import PRESETS, Store  # noqa: E402
from mire.render import paint_crosshair  # noqa: E402
from mire.ui import theme as T  # noqa: E402


class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), wintypes.DWORD]


def rss_mb() -> float:
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 1048576


def timed(label, fn, n=1):
    """Médiane de n passes (la moyenne est faussée par les pics dus au reste du système)."""
    runs = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        runs.append((time.perf_counter() - t) * 1000)
    runs.sort()
    ms = runs[len(runs) // 2]
    print(f"  {label:<52} {ms:8.2f} ms  (min {runs[0]:.2f})")
    return ms


def main():
    print(f"imports                                              {(time.perf_counter() - T0) * 1000:8.0f} ms | RAM {rss_mb():.0f} Mo")
    app = QApplication([])
    T.apply_theme(app)
    store = Store()
    store.profiles[0] = crosshairx.convert(__import__("json").loads(
        (ROOT / "tests" / "shared_sample.json").read_text(encoding="utf-8"))) if (ROOT / "tests" / "shared_sample.json").exists() else store.profiles[0]
    t = time.perf_counter()
    ctl = Controller(app, store, with_tray=False)
    print(f"Controller (overlay + fenêtre + raccourcis)          {(time.perf_counter() - t) * 1000:8.0f} ms | RAM {rss_mb():.0f} Mo")
    t = time.perf_counter()
    ctl.show_window()
    for _ in range(5):
        app.processEvents()
    print(f"1er affichage de la fenêtre                          {(time.perf_counter() - t) * 1000:8.0f} ms | RAM {rss_mb():.0f} Mo")

    win = ctl.window
    ed = win.editor
    ch = store.current

    def paint_preview():
        img = QImage(ed.preview.size(), QImage.Format_ARGB32_Premultiplied)
        ed.preview.render(img)

    def paint_overlay():
        img = QImage(ctl.overlay.size(), QImage.Format_ARGB32_Premultiplied)
        ctl.overlay.render(img)

    def paint_layer():
        img = QImage(64, 64, QImage.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        paint_crosshair(p, ch, 32, 32)
        p.end()

    print("Coûts unitaires :")
    timed("aperçu (Preview.paintEvent), caches chauds", paint_preview, 100)

    def paint_preview_cold():
        ed.preview._cache.clear()
        paint_preview()

    timed("aperçu, caches vidés (redimensionnement)", paint_preview_cold, 40)
    timed("overlay (Overlay.paintEvent)", paint_overlay, 200)
    timed("paint_crosshair seul (64x64)", paint_layer, 500)
    timed("tuile de modèle (1re peinture)", lambda: win.editor.findChildren(type(win.editor.preview).__mro__[0])[0].update(), 1)

    ed.set_panel_open(True, animate=False)
    for _ in range(5):
        app.processEvents()
    sl = ed.rows["length"].control
    vals = [i % 40 + 1 for i in range(60)]

    def drag():
        for v in vals:
            sl.setValue(v, True)
            app.processEvents()

    ms = timed("glisser un curseur : 60 pas (total, avec rendu)", drag, 5)
    print(f"  {'  soit par pas':<52} {ms / 60:8.2f} ms")

    def switch_profiles():
        for i in range(len(store.profiles)):
            ctl.select_profile(i)
            app.processEvents()

    for p in PRESETS[:6]:
        store.add(p)
    timed("changer de profil : 7 changements d'affilée", lambda: switch_profiles(), 5)

    t = time.perf_counter()
    win.open_catalogue.__func__  # noqa: B018  (existence)
    from mire.ui.catalogue_dialog import CatalogueDialog
    dlg = CatalogueDialog(win)
    dlg.show()
    app.processEvents()
    app.processEvents()
    print(f"  {'ouverture du catalogue (création + affichage)':<52} {(time.perf_counter() - t) * 1000:8.2f} ms")
    dlg.close()
    app.processEvents()
    print(f"RAM finale {rss_mb():.0f} Mo")
    ctl.hk.clear()
    ctl.overlay.hide()


if __name__ == "__main__":
    main()
