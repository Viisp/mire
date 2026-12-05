"""Captures de l'interface dans shots/ (données de test dans un dossier temporaire, jamais les vraies)."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MIRE_DATA_DIR"] = tempfile.mkdtemp(prefix="mire-shots-")

from PySide6.QtWidgets import QApplication  # noqa: E402

from mire import paths  # noqa: E402
from mire.model import PRESETS, Store  # noqa: E402
from mire.ui import theme as T  # noqa: E402
from mire.ui.window import MainWindow  # noqa: E402


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(T.QSS)
    app.setFont(T.ui_font(13))
    store = Store()
    for preset in (PRESETS[2], PRESETS[3], PRESETS[6]):
        store.add(preset)
    store.active = 0
    win = MainWindow(store)
    win.resize(1280, 760)
    win.show()
    out = ROOT / "shots"
    out.mkdir(exist_ok=True)

    def snap(name):
        app.processEvents()
        win.grab().save(str(out / f"{name}.png"))

    snap("1-viseur")
    win.editor.scene_pick.setIndex(2, True)
    store.active = 3
    win.sync()
    snap("2-x-herbe")
    win.show_page(1)
    snap("3-reglages")
    print("captures dans", out)


if __name__ == "__main__":
    main()
