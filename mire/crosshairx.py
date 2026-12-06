"""Import d'un viseur Crosshair X : lien de partage, identifiant, ou modèle collé (JSON / base64).

Un lien de partage « crosshairx.gg/s/<identifiant> » est résolu par le même point d'accès public que celui
qu'appelle la page de partage : il renvoie le modèle du viseur encodé en base64. Le modèle est une liste de
couches (lignes, point, contour) que l'on convertit en couches Mire."""
import base64
import json
import re
import urllib.error
import urllib.request

from . import reticle_codes
from .model import Crosshair

API = "https://8yy0fp6ycd.execute-api.us-east-1.amazonaws.com/Prod/fetchsharedcrosshair?linkId="
_ID = re.compile(r"^[a-z0-9]{8,14}$")
_LINK = re.compile(r"crosshairx\.gg/(?:\w\w/)?s/([a-z0-9]{8,14})", re.I)


class ImportError_(ValueError):
    """Erreur lisible par l'utilisateur."""


def _color(value, default="#FFFFFF") -> str:
    if isinstance(value, str) and re.match(r"^#[0-9a-fA-F]{6}", value):
        return value[:7].upper()
    return default


def _num(d: dict, key: str, default=0.0) -> float:
    try:
        return float(d.get(key, default))
    except (TypeError, ValueError):
        return float(default)


def share_id(text: str) -> str | None:
    text = text.strip()
    m = _LINK.search(text)
    if m:
        return m.group(1)
    return text.lower() if _ID.match(text.lower()) and not text.isdigit() else None


def fetch_shared(link_id: str, timeout: float = 8.0) -> list:
    req = urllib.request.Request(API + link_id, headers={"User-Agent": "Mire"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError:
        raise ImportError_("Ce lien de partage n'existe pas ou n'est plus valide.")
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ImportError_("Impossible de joindre le serveur de partage. Vérifie ta connexion.")
    except ValueError:
        raise ImportError_("Ce lien de partage n'existe pas ou n'est plus valide.")
    model = raw.get("crosshairModel") if isinstance(raw, dict) else None
    if not model:
        raise ImportError_("Ce lien de partage n'existe pas ou n'est plus valide.")
    return decode_model(model)


def _b64(text: str) -> str:
    """Base64 indulgent comme celui de la page de partage : sans remplissage final, variante URL acceptée."""
    clean = re.sub(r"\s+", "", text).replace("-", "+").replace("_", "/")
    return base64.b64decode(clean + "=" * (-len(clean) % 4)).decode("utf-8")


def decode_model(text: str) -> list:
    """Modèle en base64 ou en JSON -> liste de couches (dictionnaires)."""
    text = text.strip()
    try:
        data = json.loads(text if text[:1] in "[{" else _b64(text))
    except (ValueError, UnicodeDecodeError):
        raise ImportError_("Modèle illisible.")
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        raise ImportError_("Modèle illisible.")
    return data


def _layers_of(model: dict) -> list[Crosshair]:
    scale = _num(model.get("layer", {}), "size", 1) or 1.0
    line, dot, outline = model.get("line", {}), model.get("dot", {}), model.get("outline", {})
    # Crosshair X dessine toujours le contour (au moins 1 px) tant que son opacité n'est pas nulle
    o_on = _num(outline, "opacity", 1) > 0.05
    o_thick = max(1, round(_num(outline, "thickness") * scale))
    o_color = _color(outline.get("color"), "#000000")
    out = []

    sides = set(line.get("visible") or [])
    length = round(_num(line, "length") * scale)
    thick = round(_num(line, "thickness") * scale)
    # « offset » = écart total entre deux branches opposées. Relevé sur le rendu officiel : distance du bord
    # intérieur de la branche droite/basse au centre = ⌊offset / 2⌋ (épaisseur paire), ⌊(offset + 1) / 2⌋ (impaire).
    off = _num(line, "offset") * scale
    gap = int((off + (thick % 2)) // 2)
    if sides and length > 0 and thick > 0 and _num(line, "opacity", 1) > 0.02:
        out.append(Crosshair(
            name="couche", arm_top="top" in sides, arm_right="right" in sides,
            arm_bottom="bottom" in sides, arm_left="left" in sides,
            length=max(1, min(length, 60)), thickness=max(1, min(thick, 20)),
            gap=max(0, min(gap, 40)),
            rotation=int(round(_num(line, "rotation"))) % 360,
            color=_color(line.get("color")), opacity=max(5, min(100, round(_num(line, "opacity", 1) * 100))),
            outline=o_on, outline_thickness=min(o_thick, 6), outline_color=o_color,
        ))
    diameter = _num(dot, "diameter") * scale
    if diameter >= 0.5 and _num(dot, "opacity", 1) > 0.02:
        out.append(Crosshair(
            name="couche", arm_top=False, arm_right=False, arm_bottom=False, arm_left=False,
            dot=True, dot_size=max(1, min(round(diameter), 20)), dot_round=dot.get("shape") == "circle",
            color=_color(dot.get("color")), opacity=max(5, min(100, round(_num(dot, "opacity", 1) * 100))),
            outline=o_on, outline_thickness=min(o_thick, 6), outline_color=o_color,
        ))
    return out


def convert(models: list, name: str = "Crosshair X") -> Crosshair:
    layers: list[Crosshair] = []
    first_pos = (0, 0)
    for i, m in enumerate(models):
        if m.get("type", "model") != "model":
            continue
        if i == 0 or not layers:
            pos = m.get("position", {})
            first_pos = (round(_num(pos, "x")), round(_num(pos, "y")))
        layers += _layers_of(m)
    if not layers:
        raise ImportError_("Ce viseur n'a rien de visible.")
    main = layers[0]
    main.name = name
    main.offset_x, main.offset_y = first_pos
    main.layers = [layer.to_dict() for layer in layers[1:]]
    return main


def parse_any(text: str, name: str = "Importé") -> Crosshair:
    """Accepte : lien ou identifiant de partage Crosshair X, modèle JSON / base64, ou code de réticule à points-virgules.
    Le résultat est toujours ramené dans les bornes de Mire (un lien partagé vient d'un inconnu)."""
    text = text.strip()
    if not text:
        raise ImportError_("Rien à importer.")
    if ";" in text and "P" in text.split(";"):
        try:
            found = reticle_codes.parse(text, name)
        except ValueError as e:
            raise ImportError_(f"Code non reconnu : {e}.")
    else:
        link = share_id(text)
        found = convert(fetch_shared(link), f"Partagé {link[:4]}") if link else convert(decode_model(text), name)
    return Crosshair.from_dict(found.to_dict())
