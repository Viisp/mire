"""Mesure du démarrage réel : lancement de l'app puis attente de son viseur à l'écran (couleur de test magenta).
Usage :  python tools/startup_time.py [dossier_du_code] [--cache] [--runs=N]
(--cache = lancement réduit, sans fenêtre ; la médiane de N lancements est affichée)"""
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtGui import QGuiApplication

HERE = Path(__file__).resolve().parent.parent


def launch_once(code: Path, extra: list[str], scr, g) -> float | None:
    data = Path(tempfile.mkdtemp(prefix="mire-start-"))
    profile = {"name": "Test", "color": "#FF00FF", "outline": False, "length": 12, "thickness": 4, "gap": 0}
    (data / "config.json").write_text(
        json.dumps({"active": 0, "settings": {"visible": True}, "profiles": [profile]}), encoding="utf-8")
    env = dict(os.environ, MIRE_DATA_DIR=str(data), MIRE_INSTANCE="Mire-test-" + data.name)
    t0 = time.perf_counter()
    proc = subprocess.Popen([str(HERE / ".venv" / "Scripts" / "python.exe"), "main.py", *extra], cwd=str(code), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    seen = None
    while time.perf_counter() - t0 < 15:
        img = scr.grabWindow(0, g.width() // 2 - 4, g.height() // 2 - 4, 8, 8).toImage()
        if any((c := img.pixelColor(x, y)).red() == 255 and c.green() == 0 and c.blue() == 255
               for x in range(8) for y in range(8)):
            seen = time.perf_counter() - t0
            break
        time.sleep(0.01)
    time.sleep(0.6)
    proc.kill()
    return seen


def main():
    args = sys.argv[1:]
    code = next((Path(a) for a in args if not a.startswith("--")), HERE)
    extra = [a for a in args if a == "--cache"]
    runs = next((int(a.split("=")[1]) for a in args if a.startswith("--runs=")), 1)
    app = QGuiApplication([])
    scr = QGuiApplication.primaryScreen()
    g = scr.geometry()
    times = [t for t in (launch_once(code, extra, scr, g) for _ in range(runs)) if t]
    label = f"{code.name or 'mire'} {'(lancement réduit)' if extra else '(fenêtre ouverte)'}"
    if not times:
        print(f"{label:<44} viseur jamais apparu")
        return
    ms = sorted(t * 1000 for t in times)
    print(f"{label:<44} médiane {statistics.median(ms):5.0f} ms  (min {ms[0]:.0f}, max {ms[-1]:.0f}, {len(ms)} lancements)")


if __name__ == "__main__":
    main()
