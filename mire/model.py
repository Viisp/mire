"""Modèle de données : viseurs, profils, réglages, sauvegarde JSON."""
import json
import logging
import os
import re
import uuid
from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path

log = logging.getLogger("mire")

# Bornes de chaque réglage : tout ce qui vient d'un fichier, d'un lien ou d'un import est ramené dedans.
RANGES = {
    "length": (1, 60), "thickness": (1, 20), "gap": (0, 40), "rotation": (0, 359),
    "dot_size": (1, 20), "ring_radius": (4, 60), "ring_thickness": (1, 12),
    "opacity": (0, 100), "outline_thickness": (1, 6),
    "offset_x": (-300, 300), "offset_y": (-300, 300), "image_scale": (10, 400),
}
BOOLS = ("arm_top", "arm_right", "arm_bottom", "arm_left", "dot", "dot_round", "ring", "outline")
COLORS = ("color", "outline_color")
MAX_LAYERS = 8
MAX_IMAGE_PX = 512
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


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
        return _clean(Crosshair(**{k: v for k, v in d.items() if k in known}))

    def to_dict(self) -> dict:
        return asdict(self)

    def copy(self) -> "Crosshair":
        return Crosshair.from_dict(self.to_dict())

    def all_layers(self) -> list["Crosshair"]:
        """Couche principale suivie des couches supplémentaires. Sans couches en plus, c'est le viseur lui-même
        (rien à copier : appelé à chaque dessin) ; les appelants ne doivent pas le modifier."""
        if not self.layers:
            return [self]
        # Les couches ont déjà été validées à l'entrée (from_dict) : on les reconstruit sans les revalider,
        # c'est le chemin chaud de chaque dessin.
        return [replace(self, layers=[])] + [Crosshair(**d) for d in self.layers]


def _clean(ch: "Crosshair") -> "Crosshair":
    """Valide un viseur venu de l'extérieur : types, bornes, couleurs, nombre de couches."""
    default = Crosshair()
    for key, (lo, hi) in RANGES.items():
        try:
            v = int(round(float(getattr(ch, key))))
        except (TypeError, ValueError, OverflowError):
            v = getattr(default, key)
        setattr(ch, key, max(lo, min(hi, v)))
    for key in BOOLS:
        setattr(ch, key, bool(getattr(ch, key)))
    for key in COLORS:
        v = getattr(ch, key)
        setattr(ch, key, v.upper() if isinstance(v, str) and _HEX.match(v) else getattr(default, key))
    ch.kind = ch.kind if ch.kind in ("shape", "image") else "shape"
    ch.name = (str(ch.name).strip() or "Sans nom")[:32]
    ch.image_path = ch.image_path if isinstance(ch.image_path, str) else ""
    layers = ch.layers if isinstance(ch.layers, list) else []
    ch.layers = [Crosshair.from_dict({**l, "layers": []}).to_dict() for l in layers[:MAX_LAYERS] if isinstance(l, dict)]
    return ch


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
    monitor_key: str = ""          # identité de l'écran choisi (fabricant, modèle, n° de série) : son numéro peut changer
    start_with_windows: bool = False
    start_hidden: bool = False
    tray_notice_shown: bool = False
    auto_update: bool = False          # mise à jour de Mire : False = demander « Mettre à jour ? », True = toute seule
    keep_on_top_refresh: bool = True


def _clean_settings(raw) -> "Settings":
    s = Settings()
    if not isinstance(raw, dict):
        return s
    for f in fields(Settings):
        if f.name not in raw:
            continue
        v, default = raw[f.name], getattr(s, f.name)
        if isinstance(default, bool):
            setattr(s, f.name, bool(v))
        elif isinstance(default, int):
            try:
                setattr(s, f.name, max(0, int(v)))
            except (TypeError, ValueError):
                pass
        elif isinstance(v, str) and len(v) <= (200 if f.name == "monitor_key" else 40):
            setattr(s, f.name, v)
    return s


def screen_key(screen) -> str:
    """Identité stable d'un écran : Windows peut changer l'ordre (et donc le numéro) des écrans
    après un redémarrage ou un câble rebranché."""
    parts = [screen.manufacturer(), screen.model(), screen.serialNumber()]
    if not any(parts):
        parts = [screen.name()]
    return "|".join(p.strip() for p in parts)[:200]


def find_screen(screens, settings):
    """L'écran choisi, retrouvé par son identité ; à défaut par son numéro."""
    if not screens:
        return None
    if settings.monitor_key:
        same = [i for i, s in enumerate(screens) if screen_key(s) == settings.monitor_key]
        if same:     # deux écrans identiques sans n° de série : le numéro départage
            return screens[settings.monitor if settings.monitor in same else same[0]]
    return screens[min(max(0, settings.monitor), len(screens) - 1)]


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
        """Lit la config. Un fichier abîmé est mis de côté (config.bad.json) au lieu d'être écrasé en silence,
        et un profil illisible est ignoré sans empêcher les autres de se charger."""
        raw = {}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError:
            pass                                    # première utilisation : pas encore de fichier
        except ValueError:
            try:
                self.path.replace(self.path.with_suffix(".bad.json"))
                log.error("config illisible, copie conservée dans %s", self.path.with_suffix(".bad.json"))
            except OSError:
                pass
        if not isinstance(raw, dict):
            raw = {}
        self.profiles, self.ids = [], []
        entries = raw.get("profiles", [])
        for p in entries if isinstance(entries, list) else []:
            if not isinstance(p, dict):
                continue
            try:
                self.profiles.append(Crosshair.from_dict(p))
            except Exception:                      # un profil corrompu ne doit pas bloquer le démarrage
                log.exception("profil ignoré")
                continue
            self.ids.append(str(p.get("id") or uuid.uuid4().hex[:8])[:16])
        if not self.profiles:
            self.profiles = [PRESETS[0].copy()]
            self.ids = [uuid.uuid4().hex[:8]]
        self.settings = _clean_settings(raw.get("settings"))
        try:
            active = int(raw.get("active", 0))
        except (TypeError, ValueError):
            active = 0
        self.active = max(0, min(active, len(self.profiles) - 1))

    def save(self):
        raw = {
            "active": self.active,
            "settings": asdict(self.settings),
            "profiles": [dict(p.to_dict(), id=i) for p, i in zip(self.profiles, self.ids)],
        }
        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            log.exception("sauvegarde impossible")      # disque plein, dossier en lecture seule : ne pas planter
            return
        self._prune_images()

    def _prune_images(self):
        """Supprime les images importées qui ne sont plus utilisées par aucun profil."""
        folder = self.path.parent / "images"
        if not folder.is_dir():
            return
        used = set()
        for p in self.profiles:
            for layer in p.all_layers():
                if layer.image_path:
                    used.add(Path(layer.image_path).name)
        for f in folder.iterdir():
            if f.name not in used and re.fullmatch(r"[0-9a-f]{8}\.png", f.name):
                try:
                    f.unlink()
                except OSError:
                    pass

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
        """Copie l'image dans le dossier de données (elle survit au déplacement de l'original), en PNG et réduite
        à 512 px : une image géante ferait une fenêtre d'overlay géante, lente à redessiner."""
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage
        img = QImage(src)
        if img.isNull():
            raise ValueError("Image illisible")
        if max(img.width(), img.height()) > MAX_IMAGE_PX:
            img = img.scaled(MAX_IMAGE_PX, MAX_IMAGE_PX, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        folder = self.path.parent / "images"
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"{uuid.uuid4().hex[:8]}.png"
        if not img.save(str(dest), "PNG"):
            raise ValueError("Image illisible")
        return str(dest)
