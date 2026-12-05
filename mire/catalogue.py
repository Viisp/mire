"""Catalogue : modèles de Mire et réticules de joueurs connus.

Les codes viennent d'une base publique de réticules partagés (relevés le 5 décembre 2026) ; chaque ligne
est « nom|code ». Ils sont convertis par `reticle_codes.parse`."""
from . import reticle_codes
from .model import PRESETS, Crosshair

_PLAYERS = """DavidP|0;P;c;4;h;0;0l;4;0a;1;0f;0;1b;0
Cutler|0;P;c;5;h;0;0l;4;0o;4;0a;1;0f;0;1b;0
Kyedae|0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
Dafran|0;P;c;1;h;0;0t;4;0o;4;0a;1;0f;0;1b;0
Horcus|0;P;c;1;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
Vice|0;P;c;5;h;0;f;0;0l;2;0o;4;0a;1;0f;0;1b;0
AZK|0;P;c;1;h;0;0l;4;0a;1;0f;0;1b;0
Doma|0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
Babybay|0;P;c;5;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1t;0;1l;0;1o;0;1a;0;1m;0;1f;0
Ec1s|0;P;c;1;h;0;0l;5;0o;1;0a;1;0f;0;1b;0
Al0rante|0;P;c;7;h;0;d;1;z;1;f;0;0t;1;0o;2;0a;1;0f;0;1b;0
Zellsis|0;P;c;4;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0
Dephh|0;P;o;1;f;0;0l;4;0a;1;0f;0;1b;0
Seb|0;P;c;5;o;1;0t;1;0l;4;0a;1;0f;0;1b;0
Kryptix|0;P;c;1;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0
Autimatic|0;P;c;1;h;0;0l;4;0o;4;0a;1;0f;0;1b;0
Pyth|0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
JOLLZTV|0;s;1;P;c;4;o;1;f;0;0t;1;0l;3;0o;1;0a;1;0f;0;1b;0;S;c;0;s;1.08;o;1
Nitr0|0;P;t;2;o;1;0l;3;0a;1;0f;0;1b;0
pAura|0;P;h;0;0l;4;0o;4;0a;1;0f;0;1b;0
paTiTek|0;P;o;1;d;1;0t;0;0l;0;0o;0;0a;1;0f;0;1b;0
NBK|0;P;h;0;0t;1;0l;1;0o;2;0a;1;0f;0;1b;0
Ninja|0;P;c;5;h;0;0l;7;0a;1;0f;0;1b;0
Aimdll|0;P;c;1;o;1;0t;1;0l;4;0o;1;0a;1;0f;0;1b;0
JasonR|0;P;c;1;o;1;d;1;0l;3;0o;5;0a;1;0f;0;1b;0
Summit1g|0;P;o;1;0l;5;0o;2;0a;1;0f;0;1b;0
Shinobi|0;P;c;1;h;0;0l;4;0o;4;0a;1;0f;0;1b;0
Rubino|0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
Patiphan|0;P;c;5;h;0;d;1;0t;6;0l;1;0a;1;0f;0;1b;0
Relyks|0;P;o;1;0t;1;0l;2;0a;1;0f;0;1t;0;1l;0;1o;5;1a;1;1m;0;1f;0
Cryocells|0;P;h;0;f;0;0l;4;0o;0;0a;1;0f;0;1b;0
Floppy|0;P;c;4;t;2;o;1;d;1;0l;4;0o;4;0a;1;0f;0;1b;0
Wippie|0;P;c;4;o;1;f;0;0t;1;0l;4;0o;0;0a;1;0f;0;1b;0
Shadow|0;P;c;1;o;1;0l;2;0a;1;0f;0;1b;0
Dicey|0;P;c;5;h;0;f;0;0t;1;0l;3;0o;1;0a;1;0f;0;1b;0
N0thing|0;P;c;1;o;0.969;0l;4;0a;1;0f;0;1b;0
Shanks|0;P;c;1;o;1;0l;4;0o;2;0a;1;0f;0;1b;0
Dizzy|0;P;c;1;o;1;0t;1;0a;1;0f;0;1b;0
Steel|0;P;c;4;h;0;f;0;0l;3;0o;2;0a;1;0f;0;1b;0
Skadoodle|0;P;o;1;0t;1;0l;2;0o;2;0a;1;0f;0;1t;1;1l;0;1o;1;1a;1;1m;0;1f;0
Tarik|0;P;o;1;d;1;0b;0;1b;0
DaZeD|0;P;c;1;h;0;0l;4;0a;1;0f;0;1b;0
Hazed|0;P;c;7;h;0;f;0;0l;3;0o;2;0a;1;0f;0;1b;0
Curry|0;P;c;1;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0
Lakia|0;P;h;0;0t;5;0l;1;0o;2;0a;1;0f;0;1b;0
Brax|0;P;c;1;h;0;0l;4;0a;1;0f;0;1b;0
Zekken|0;P;h;0;f;0;0t;1;0l;3;0o;1;0a;1;0f;0;1b;0
b0i|0;P;h;0;0l;4;0o;2;0a;1;0f;0;1b;0
Drone|0;P;c;1;o;1;0l;1;0o;2;0a;1;0f;0;1b;0
Koldamenta|0;P;c;7;h;0;f;0;0l;0;0o;4;0a;1;0f;0;1t;4;1o;1;1a;1;1m;0;1f;0
Lowel|0;P;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0
Dimasick|0;P;c;1;h;0;d;1;0l;3;0o;2;0a;1;0f;0;1b;0
ZachaREEE|0;P;c;5;h;0;f;0;0t;1;0l;4;0o;2;0a;1;0f;0;1b;0
Keloqz|0;P;c;5;h;0;d;1;z;1;a;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0"""


def players() -> list[Crosshair]:
    out = []
    for line in _PLAYERS.splitlines():
        name, code = line.split("|", 1)
        try:
            out.append(reticle_codes.parse(code, name))
        except ValueError:
            continue
    return out


def all_entries() -> list[tuple[str, Crosshair]]:
    """(rubrique, viseur) : d'abord les modèles de Mire, puis les joueurs."""
    return [("Modèles", p.copy()) for p in PRESETS] + [("Joueurs", p) for p in players()]
