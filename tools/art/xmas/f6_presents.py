"""Christmas set, F6: presents (plan: docs/art/furniture/christmas/plan.md).

F1's approved present (its paper painter: per-face light, a raised ribbon with its shadow, embossed stars, the lid's
shadow, end folds), made in five shapes and six colour schemes, at 16 texels a block:
- shapes: cube (F1's), flat, long, tall, stacked (a box with a smaller one on top, turned 22.5 degrees);
- colours (paper / ribbon): red / gold (F1's), green / red, blue / silver, white / red, gold / green, purple / gold.
Each shape-colour pair is one Nexo furniture item (one model per shape, its texture per colour).

Staged as a row of the shapes (red / gold), a row of the cube in every colour, and a mixed heap round F1's tree.

Writes docs/art/furniture/christmas/f6_presents/ (cleared on each run: the README is rewritten by hand after).
Run from the repository root: python tools/art/xmas/f6_presents.py
"""
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import Model  # noqa: E402
from bosses import archevoker_s4 as a4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import f1_style as f1  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f6_presents"
PAPERS = {
    "red": f1.RAMPS["paper"],
    "green": [(10, 40, 36), (18, 66, 46), (30, 96, 58), (50, 126, 68), (92, 160, 92), (140, 196, 128)],
    "blue": [(16, 24, 70), (28, 44, 116), (44, 74, 168), (72, 112, 206), (126, 160, 236), (180, 204, 250)],
    "white": [(150, 156, 178), (190, 194, 210), (220, 222, 230), (238, 238, 240), (250, 250, 248), (255, 255, 255)],
    "gold": [(110, 70, 26), (160, 112, 34), (204, 156, 48), (232, 192, 76), (248, 222, 128), (255, 242, 190)],
    "purple": [(44, 14, 60), (74, 24, 98), (108, 40, 140), (146, 70, 176), (190, 120, 210), (226, 176, 238)],
}
RIBBONS = {
    "gold": f1.RAMPS["gold"],
    "red": [(90, 10, 30), (144, 20, 36), (196, 36, 44), (226, 70, 64), (246, 120, 104), (255, 176, 160)],
    "silver": [(96, 102, 124), (140, 146, 166), (184, 188, 204), (216, 218, 228), (238, 240, 246), (255, 255, 255)],
    "green": [(14, 46, 34), (24, 80, 46), (40, 116, 58), (66, 148, 74), (108, 180, 104), (164, 214, 150)],
}
SCHEMES = {"red": "gold", "green": "red", "blue": "silver", "white": "red", "gold": "green", "purple": "gold"}


def tag(g, scheme):
    for c in g.children:
        if hasattr(c, "mat") and c.mat in ("paper", "paper_lid", "gold"):
            c.mat = f"{c.mat}@{scheme}"


def bow(g, name, x, y, z, k=1.0):
    g.box(f"{name}_knot", (x, y + 1 * k, z), (2 * k, 2 * k, 2 * k), "gold")
    for s in (-1, 1):
        g.box(f"{name}_loop{s}", (x + s * 2.6 * k, y + 1.6 * k, z), (4 * k, 2.6 * k, 1.6 * k), "gold",
              rotation=(0, 0, -22.5 * s))
        g.box(f"{name}_tail{s}", (x + s * 1.6 * k, y + 0.2 * k, z - s * 2.2 * k), (1.6 * k, 0.4, 4 * k), "gold",
              rotation=(0, 22.5 * s, 0))


def box(g, name, x, z, w, h, d, y0=0.0, rot=0.0, k=1.0):
    """A present w x h x d (units, lid included): the box, a lid one texel wider each way and 2 tall, a bow."""
    lid = 2.0 if h > 5 else 1.5
    g.box(f"{name}_box", (x, y0 + (h - lid) / 2, z), (w, h - lid, d), "paper", rotation=(0, rot, 0))
    g.box(f"{name}_lid", (x, y0 + h - lid / 2, z), (w + 2, lid, d + 2), "paper_lid", rotation=(0, rot, 0))
    bow(g, name, x, y0 + h, z, k)


def present(m, shape, scheme, x, z):
    g = m.group(f"gift_{shape}_{scheme}_{x}_{z}", (x, 0, z))
    if shape == "cube":
        box(g, "g", x, z, 12, 11, 12)
    elif shape == "flat":
        box(g, "g", x, z, 14, 5, 10, k=0.8)
    elif shape == "long":
        box(g, "g", x, z, 22, 6, 8, k=0.8)
    elif shape == "tall":
        box(g, "g", x, z, 8, 15, 8, k=0.8)
    elif shape == "stacked":
        box(g, "g", x, z, 12, 9, 12, k=0.01)
        g.children = [c for c in g.children if not getattr(c, "name", "").startswith("g_knot")
                      and "loop" not in getattr(c, "name", "") and "tail" not in getattr(c, "name", "")]
        m.cubes[:] = [c for c in m.cubes if c.group is not g or c in g.children]
        box(g, "s", x, z, 8, 7, 8, y0=9, rot=22.5, k=0.75)
    tag(g, scheme)


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (0, -2, 10), (150, 4, 120), "v_oak_planks")
    g.box("v_wall", (0, 28, 72), (150, 56, 4), "v_spruce_planks")


def scene():
    m = Model("xmas_f6")
    room(m)
    for i, shape in enumerate(("flat", "long", "cube", "tall", "stacked")):
        present(m, shape, "red", -52 + i * 26, -24)
    for i, scheme in enumerate(SCHEMES):
        present(m, "cube", scheme, -50 + i * 20, 4)
    f1.tree(m, (0, 48))
    heap = [("cube", "green", -20, 34), ("flat", "blue", -18, 60), ("tall", "purple", -30, 48), ("stacked", "white", 18, 32),
            ("long", "gold", 26, 58), ("cube", "red", 34, 40), ("flat", "purple", 0, 24), ("tall", "red", -34, 26)]
    for shape, scheme, x, z in heap:
        present(m, shape, scheme, x, z)
    return m


BASE_PAINT = f1.paint


def paint(c, f, p, n):
    mat = c.mat
    if "@" not in mat:
        return BASE_PAINT(c, f, p, n)
    base, scheme = mat.split("@")
    f1.RAMPS["paper"] = PAPERS[scheme]
    f1.RAMPS["gold"] = RIBBONS[SCHEMES[scheme]]
    try:
        c.mat = base
        return BASE_PAINT(c, f, p, n)
    finally:
        c.mat = mat
        f1.RAMPS["paper"] = PAPERS["red"]
        f1.RAMPS["gold"] = RIBBONS["gold"]


f1.paint = paint
f1.GLOWING = ("star",)

# Blender: (x, -z, y) / 16
VIEWS = [
    {"name": "room", "location": (0.4, 5.6, 3.0), "target": (0, -1.2, 0.6), "scale": 9, "player": False, "lens": 26},
    {"name": "shapes", "location": (0.3, 6.2, 1.9), "target": (0, 1.5, 0.3), "scale": 7.6, "player": False},
    {"name": "colours", "location": (0.2, 3.8, 1.5), "target": (0, -0.25, 0.3), "scale": 7.0, "player": False},
    {"name": "heap", "location": (0.9, -0.7, 2.2), "target": (0.1, -2.9, 0.8), "scale": 4.2, "player": False},
]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    m = scene()
    atlas, keys, positions, height = f1.build_atlas(m)
    path = OUT / "f6_atlas.png"
    atlas.save(path)
    a4.GLOWING = f1.GLOWING
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
    f1.VIEWS = VIEWS
    f1.render(m, bb, path, OUT / "colour")
    gpath = OUT / "f6_atlas_grey.png"
    grey(atlas).save(gpath)
    f1.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Christmas set, F6: presents (five shapes, six colours)", VIEWS, name="sheet.png")
    for shape in ("flat", "long", "cube", "tall", "stacked"):
        mm = Model("x")
        present(mm, shape, "red", 0, 0)
        pts = np.vstack([c.corners() for c in mm.cubes])
        print(shape, [round(float(v) / 16, 2) for v in pts.max(0) - pts.min(0)])


if __name__ == "__main__":
    main()
