"""Conversion d'un code de réticule partagé (« 0;P;c;5;h;0;0l;4;... ») en viseur Mire.

Approximations : Mire n'a qu'un jeu de branches, là où le format en a deux (internes et externes).
On prend les branches internes si elles sont visibles, sinon les externes. Les effets liés au tir
et au mouvement sont ignorés. Les couleurs sont celles de la palette du jeu."""
from .model import Crosshair

COLORS = ["#FFFFFF", "#00FF00", "#7FFF00", "#DFFF00", "#FFFF00", "#00FFFF", "#FF00FF", "#FF0000"]


def _pairs(code: str) -> dict:
    parts = code.strip().split(";")
    # « 0;s;1;P;... » : on saute l'en-tête puis on s'arrête avant le réticule de lunette (« S »)
    if "P" not in parts:
        raise ValueError("code non reconnu")
    parts = parts[parts.index("P") + 1:]
    if "S" in parts:
        parts = parts[:parts.index("S")]
    return {parts[i]: parts[i + 1] for i in range(0, len(parts) - 1, 2)}


def _num(d, key, default):
    try:
        return float(d.get(key, default))
    except ValueError:
        return float(default)


def parse(code: str, name: str = "Importé") -> Crosshair:
    d = _pairs(code)
    ch = Crosshair(name=name)
    try:
        idx = int(float(d.get("c", 0)))
    except ValueError:
        idx = 0
    if idx == 8 and "u" in d:
        ch.color = "#" + d["u"][:6].upper()
    else:
        ch.color = COLORS[idx] if 0 <= idx < len(COLORS) else COLORS[0]

    # branches : internes d'abord
    ch.arm_top = ch.arm_right = ch.arm_bottom = ch.arm_left = False
    opacity = None
    for prefix, defaults in (("0", (2, 6, 3, 0.8)), ("1", (2, 2, 10, 0.35))):
        shown = d.get(prefix + "b", "1") != "0"
        t = int(_num(d, prefix + "t", defaults[0]))
        n = int(_num(d, prefix + "l", defaults[1]))
        o = int(_num(d, prefix + "o", defaults[2]))
        a = _num(d, prefix + "a", defaults[3])
        if shown and t > 0 and n > 0 and a > 0:
            ch.arm_top = ch.arm_right = ch.arm_bottom = ch.arm_left = True
            ch.thickness, ch.length, ch.gap = min(t, 20), min(n, 60), min(o, 40)
            opacity = a
            break

    ch.dot = d.get("d", "0") == "1" and _num(d, "a", 1) > 0
    if ch.dot:
        ch.dot_size = max(1, min(int(_num(d, "z", 2)), 20))
        opacity = opacity if opacity is not None else _num(d, "a", 1)

    ch.outline = _num(d, "o", 0) > 0
    ch.outline_thickness = max(1, min(int(_num(d, "t", 1)), 6))
    ch.outline_color = "#000000"
    ch.opacity = int(round(100 * opacity)) if opacity else 100
    if not (ch.arm_top or ch.dot):
        raise ValueError("ce réticule n'a rien de visible")
    return ch
