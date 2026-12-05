"""Chemins des ressources, valables en développement comme dans un exécutable gelé."""
import sys
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def asset(name: str) -> Path:
    return ROOT / "assets" / name
