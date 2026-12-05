"""Modèle de données : viseurs, profils, réglages, sauvegarde JSON."""
import json
import os
import shutil
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


def data_dir() -> Path:
    base = os.environ.get("MIRE_DATA_DIR") or os.path.join(os.environ.get("APPDATA", str(Path.home())), "Mire")
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


@dataclass
class Crosshair:
    """Un viseur. Tailles en pixels écran."""
    name: str = "Classique"
    kind: str = "shape"          # "shape" ou "image"
    # Branches
    arm_top: bool = True
    arm_right: bool = True
    arm_bottom: bool = True
    arm_left: bool = True
    length: int = 10
    thickness: int = 2
    gap: int = 4
    rotation: int = 0            # 0 = croix droite, 45 = X
    # Point central
    dot: bool = False
    dot_size: int = 2
    dot_round: bool = False
    # Cercle
    ring: bool = False
    ring_radius: int = 14
    ring_thickness: int = 2
    # Apparence
    color: str = "#39E06B"
    opacity: int = 100
    outline: bool = True
    outline_thickness: int = 1
    outline_color: str = "#000000"
    # Position
    offset_x: int = 0
    offset_y: int = 0
    # Image personnalisée
    image_path: str = ""
    image_scale: int = 100
    # Couches supplémentaires (viseurs importés à plusieurs couches) : liste de dictionnaires de Crosshair
    layers: list = field(default_factory=list)

    @staticmethod
    def from_dict(d: dict) -> "Crosshair":
        known = {f.name for f in fields(Crosshair)}
        return Crosshair(**{k: v for k, v in d.items() if k in known})

    def to_dict(self) -> dict:
        return asdict(self)

    def copy(self) -> "Crosshair":
        return Crosshair.from_dict(self.to_dict())

    def all_layers(self) -> list["Crosshair"]:
        """Couche principale (sans ses couches) suivie des couches supplémentaires."""
        main = Crosshair.from_dict({**self.to_dict(), "layers": []})
        return [main] + [Crosshair.from_dict(d) for d in self.layers]


def _p(name, **kw) -> Crosshair:
    return Crosshair(name=name, **kw)


# Modèles de départ, affichés dans l'éditeur
PRESETS = [
    _p("Classique", length=10, thickness=2, gap=4),
    _p("Fin", length=8, thickness=1, gap=3, outline=False, color="#FFFFFF"),
    _p("Point", arm_top=False, arm_right=False, arm_bottom=False, arm_left=False,
       dot=True, dot_size=4, dot_round=True, color="#FF4D4D"),
    _p("Cercle", arm_top=False, arm_right=False, arm_bottom=False, arm_left=False,
       ring=True, ring_radius=12, ring_thickness=2, dot=True, dot_size=2, color="#FFFFFF"),
    _p("Croix et point", length=8, thickness=2, gap=5, dot=True, dot_size=2, color="#2EE6D6"),
    _p("T", arm_top=False, length=10, thickness=2, gap=3, color="#FFE14D"),
    _p("X", rotation=45, length=8, thickness=2, gap=4, color="#FF8A3D"),
    _p("Large", length=18, thickness=2, gap=8, color="#FFFFFF"),
]


@dataclass
class Settings:
    visible: bool = True
    hotkey_toggle: str = "F8"
    hotkey_next: str = "F9"
    monitor: int = 0
    start_with_windows: bool = False
    start_hidden: bool = False
    tray_notice_shown: bool = False
    keep_on_top_refresh: bool = True


class Store:
    """Profils + réglages, sauvegardés dans %APPDATA%\\Mire\\config.json."""

    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "config.json")
        self.profiles: list[Crosshair] = []
        self.ids: list[str] = []
        self.active = 0
        self.settings = Settings()
        self.load()

    # --- sauvegarde ---
    def load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        self.profiles = [Crosshair.from_dict(p) for p in raw.get("profiles", [])]
        self.ids = [p.get("id") or uuid.uuid4().hex[:8] for p in raw.get("profiles", [])]
        if not self.profiles:
            self.profiles = [PRESETS[0].copy()]
            self.ids = [uuid.uuid4().hex[:8]]
        s = raw.get("settings", {})
        known = {f.name for f in fields(Settings)}
        self.settings = Settings(**{k: v for k, v in s.items() if k in known})
        self.active = max(0, min(int(raw.get("active", 0)), len(self.profiles) - 1))

    def save(self):
        raw = {
            "active": self.active,
            "settings": asdict(self.settings),
            "profiles": [dict(p.to_dict(), id=i) for p, i in zip(self.profiles, self.ids)],
        }
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    # --- profils ---
    @property
    def current(self) -> Crosshair:
        return self.profiles[self.active]

    def add(self, ch: Crosshair) -> int:
        ch = ch.copy()
        ch.name = self.unique_name(ch.name)
        self.profiles.append(ch)
        self.ids.append(uuid.uuid4().hex[:8])
        self.active = len(self.profiles) - 1
        return self.active

    def duplicate(self, index: int) -> int:
        ch = self.profiles[index].copy()
        ch.name = self.unique_name(ch.name + " copie")
        self.profiles.insert(index + 1, ch)
        self.ids.insert(index + 1, uuid.uuid4().hex[:8])
        self.active = index + 1
        return self.active

    def remove(self, index: int):
        if len(self.profiles) <= 1:
            return
        del self.profiles[index]
        del self.ids[index]
        self.active = max(0, min(self.active, len(self.profiles) - 1))

    def next_profile(self) -> int:
        self.active = (self.active + 1) % len(self.profiles)
        return self.active

    def unique_name(self, base: str) -> str:
        names = {p.name for p in self.profiles}
        if base not in names:
            return base
        n = 2
        while f"{base} {n}" in names:
            n += 1
        return f"{base} {n}"

    # --- images importées ---
    def import_image(self, src: str) -> str:
        """Copie l'image dans le dossier de données pour qu'elle survive au déplacement de l'original."""
        folder = self.path.parent / "images"
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"{uuid.uuid4().hex[:8]}{Path(src).suffix.lower()}"
        shutil.copyfile(src, dest)
        return str(dest)
