"""Compose l'icône finale : le tracé (quatre branches arrondies et un point) vient du logo vectoriel généré
sur Higgsfield (Recraft, assets/logo-b.svg, repère 2048) ; la tuile est dessinée ici pour avoir des bords
parfaits, comme pour les autres apps. Écrit assets/icon.png et assets/icon.ico (16 à 256 px)."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"
OUT = 2048
TILE, PAPER = "#F2542D", "#F5F1EA"   # vermillon et papier : mêmes couleurs que les autres apps

# Cotes relevées dans logo-b.svg (repère 2048) : barres de 200 de large, point de rayon 104
BARS = [  # (x0, y0, x1, y1)
    (924, 164, 1124, 812), (924, 1236, 1124, 1884),
    (164, 924, 816, 1124), (1228, 924, 1880, 1124),
]
DOT = (1024, 1024, 104)


def glyph() -> Image.Image:
    """Tracé crème sur fond transparent, recadré au plus juste, dessiné à 2x pour lisser les bords."""
    k = 2
    img = Image.new("L", (OUT * k, OUT * k), 0)
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in BARS:
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=100 * k, fill=255)
    cx, cy, r = DOT
    d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=255)
    img = img.resize((OUT, OUT), Image.LANCZOS)
    return img.crop(img.getbbox())


def main():
    tile = Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))
    m = int(OUT * 0.04)
    ImageDraw.Draw(tile).rounded_rectangle([m, m, OUT - m, OUT - m], radius=int(OUT * 0.215), fill=TILE)
    g = glyph()
    s = OUT * 0.56 / g.width
    g = g.resize((int(g.width * s), int(g.height * s)), Image.LANCZOS)
    ink = Image.new("RGBA", g.size, PAPER)
    ink.putalpha(g)
    tile.alpha_composite(ink, ((OUT - g.width) // 2, (OUT - g.height) // 2))

    OUT_DIR.mkdir(exist_ok=True)
    big = tile.resize((1024, 1024), Image.LANCZOS)
    big.save(OUT_DIR / "icon.png")
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    big.save(OUT_DIR / "icon.ico", sizes=[(s_, s_) for s_ in sizes])
    print("icône écrite dans", OUT_DIR)


if __name__ == "__main__":
    main()
