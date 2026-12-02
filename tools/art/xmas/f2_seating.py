"""Christmas set, F2: seating and tables (plan: docs/art/furniture/christmas/plan.md).

Built on F1's approved look (tools/art/xmas/f1_style.py: its painters, ramps and room), at 16 texels a block:
- armchair: F1's wingback, in red and in green velvet;
- ottoman: a tufted velvet footstool (one block, seat 0.63 high) with a gold-piped top, a gold rosette front and
  back, a wood rail and short legs; red and green;
- side table: an octagonal top on a pedestal with cross feet, dark wood, a felt doily (red or green) with a gold edge;
- coffee table: two blocks long, low (0.56), dark wood, a felt runner down its length (red or green);
- dining table: two blocks long, one high, turned-look legs, an apron, a felt runner hanging over both ends and a
  holly centrepiece with berries (red or green runner).

Seats (for Nexo, F7): armchair 0.63 blocks up, ottoman 0.63.
Every piece keeps to a Nexo item model: within -16..32 units of its block, turns about one axis in 22.5 degree steps.

Writes docs/art/furniture/christmas/f2_seating/. Run from the repository root: python tools/art/xmas/f2_seating.py
"""
import math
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

OUT = ROOT / "docs/art/furniture/christmas/f2_seating"
VELVETS = {"red": f1.RAMPS["velvet"],
           "green": [(10, 34, 34), (16, 56, 42), (24, 82, 52), (40, 108, 60), (72, 140, 76), (124, 174, 108)]}
CLOTHS = {"red": [(76, 12, 34), (122, 22, 40), (166, 34, 44), (200, 62, 56), (228, 110, 88)],
          "green": [(12, 36, 34), (20, 62, 44), (32, 90, 54), (54, 120, 64), (96, 152, 84)]}
SEAT = {"armchair": 10 / 16, "ottoman": 10 / 16}


# ==== the pieces =========================================================================================================

def colour(g, variant):
    """Tags a piece's velvet and cloth cubes with its colour (mat@green), so the painters pick that ramp."""
    for c in g.children:
        if hasattr(c, "mat") and (c.mat.startswith("velvet") or c.mat in ("cloth", "doily")):
            c.mat = f"{c.mat}@{variant}"


def armchair(m, at, variant):
    f1.armchair(m, at)
    g = next(x for x in reversed(m.groups) if x.name == "armchair")
    g.name = f"armchair_{variant}"
    colour(g, variant)


def ottoman(m, at, variant):
    x0, z0 = at
    g = m.group(f"ottoman_{variant}", (x0, 0, z0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box(f"otto_leg{sx}{sz}", (x0 + sx * 5.5, 1.5, z0 + sz * 5.5), (2, 3, 2), "wood")
    g.box("otto_rail", (x0, 3.5, z0), (14, 1, 14), "wood")
    g.box("otto_base", (x0, 6, z0), (13, 4, 13), "velvet_rosette")
    top = g.box("otto_top", (x0, 9, z0), (13.6, 2, 13.6), "velvet_cap")
    top.tuft = 6.0                                        # buttons further apart: at 4 a wide top reads as a checkerboard
    colour(g, variant)


def side_table(m, at, variant):
    x0, z0 = at
    g = m.group(f"side_{variant}", (x0, 0, z0))
    for r in (0, 90):
        g.box(f"side_foot{r}", (x0, 0.75, z0), (11, 1.5, 2.2), "wood", rotation=(0, r, 0))
    g.box("side_post", (x0, 6, z0), (2.6, 9, 2.6), "wood")
    g.box("side_collar", (x0, 10.6, z0), (4, 1.2, 4), "gold")
    for r in (0, 45):
        g.box(f"side_top{r}", (x0, 11.9, z0), (12, 1.4, 12 * math.tan(math.radians(22.5)) + 0.01), "wood",
              rotation=(0, r, 0))
        g.box(f"side_topx{r}", (x0, 11.9, z0), (12 * math.tan(math.radians(22.5)) + 0.01, 1.4, 12), "wood",
              rotation=(0, r, 0))
    for r in (0, 45):
        g.box(f"side_doily{r}", (x0, 12.75, z0), (9, 0.3, 9 * math.tan(math.radians(22.5))), "doily",
              rotation=(0, r, 0))
        g.box(f"side_doilyx{r}", (x0, 12.75, z0), (9 * math.tan(math.radians(22.5)), 0.3, 9), "doily",
              rotation=(0, r, 0))
    colour(g, variant)


def coffee_table(m, at, variant):
    x0, z0 = at                                           # two blocks long, along x
    g = m.group(f"coffee_{variant}", (x0, 0, z0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box(f"coffee_leg{sx}{sz}", (x0 + sx * 13.5, 3.5, z0 + sz * 5.5), (2, 7, 2), "wood")
    g.box("coffee_apron", (x0, 6.75, z0), (27, 1.5, 11), "wood")
    g.box("coffee_top", (x0, 8.25, z0), (31, 1.5, 15), "wood_top")
    g.box("coffee_runner", (x0, 9.15, z0), (31.2, 0.3, 5), "cloth")
    for sx in (-1, 1):
        g.box(f"coffee_drop{sx}", (x0 + sx * 15.75, 7.6, z0), (0.3, 3, 5), "cloth")
    colour(g, variant)


def dining_table(m, at, variant):
    x0, z0 = at
    g = m.group(f"dining_{variant}", (x0, 0, z0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box(f"dine_leg{sx}{sz}", (x0 + sx * 13.5, 6.5, z0 + sz * 5.5), (2.4, 13, 2.4), "wood")
            g.box(f"dine_foot{sx}{sz}", (x0 + sx * 13.5, 0.5, z0 + sz * 5.5), (3, 1, 3), "wood")
            g.box(f"dine_knee{sx}{sz}", (x0 + sx * 13.5, 9, z0 + sz * 5.5), (3, 1.2, 3), "wood")
    g.box("dine_apron", (x0, 13.25, z0), (28, 1.5, 12), "wood")
    g.box("dine_top", (x0, 14.75, z0), (32, 1.5, 16), "wood_top")
    g.box("dine_runner", (x0, 15.65, z0), (32.2, 0.3, 6), "cloth")
    for sx in (-1, 1):
        g.box(f"dine_drop{sx}", (x0 + sx * 16.25, 13.6, z0), (0.3, 4.4, 6), "cloth")
    for i, (dx, rot) in enumerate(((-2.5, 22.5), (0, -22.5), (2.5, 22.5))):    # holly centrepiece
        g.box(f"dine_holly{i}", (x0 + dx, 16.4, z0), (4, 0.6, 1.6), "holly", rotation=(0, rot, 0))
    for i, (dx, dz) in enumerate(((-1.2, 0.4), (0, -0.5), (1.2, 0.4), (0.4, 0.8))):
        g.box(f"dine_berry{i}", (x0 + dx, 17.0, z0 + dz), (1, 1, 1), "berry")
    colour(g, variant)


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (0, -2, 0), (128, 4, 96), "v_oak_planks")
    g.box("v_wall", (0, 24, 50), (128, 48, 4), "v_spruce_planks")
    g.box("v_shelf", (56, 8, 40), (16, 16, 16), "v_bookshelf")


def scene(variant):
    m = Model(f"xmas_f2_{variant}")
    room(m)
    armchair(m, (-36, 24), variant)
    ottoman(m, (-36, 0), variant)
    side_table(m, (-14, 32), variant)
    coffee_table(m, (-6, 2), variant)
    dining_table(m, (28, 26), variant)
    return m


# ==== paint: F1's painters, with a colour per cube ------------------------------------------------------------------

def cloth(c, f, p, n):
    """Felt: a fine weave, lit from the top-left, a gold border along its long edges."""
    a, b = f1.local(c, f, p)
    w, h = f1.size(c, f)
    if f == "up" and (b < 1 or b > h - 1) and w > h:
        return f1.rgba(f1.ramp("gold", 0.55 + 0.2 * float(n @ f1.LIGHT)))
    if f == "up" and (a < 1 or a > w - 1) and h > w:
        return f1.rgba(f1.ramp("gold", 0.55 + 0.2 * float(n @ f1.LIGHT)))
    x = f1.light(n, 0.5, 0.25)
    x += 0.05 if (math.floor(p[0]) + math.floor(p[2])) % 2 == 0 else -0.03          # the weave
    x += 0.03 * (f1.hash01(p[0], p[1], p[2], 17) - 0.5)
    if f not in ("up", "down"):
        x -= 0.08                                                 # the drop hangs in the table's shade
    return f1.rgba(f1.ramp("cloth", x))


def doily(c, f, p, n):
    """The side table's felt doily: one octagon, a gold rim all round (the octagon's own distance, not each bar's)."""
    cx, cz = (c.frm[0] + c.to[0]) / 2, (c.frm[2] + c.to[2]) / 2
    centre = c.corners().mean(0)
    dx, dz = abs(math.floor(p[0]) + 0.5 - centre[0]), abs(math.floor(p[2]) + 0.5 - centre[2])
    r = max(dx, dz, (dx + dz) / math.sqrt(2))
    if f == "up" and r > 3.4:
        return f1.rgba(f1.ramp("gold", 0.55 + 0.2 * float(n @ f1.LIGHT)))
    x = f1.light(n, 0.52, 0.25) + (0.05 if (math.floor(p[0]) + math.floor(p[2])) % 2 == 0 else -0.03)
    if f == "up" and r < 1.2:
        x += 0.12                                                  # a lighter centre
    return f1.rgba(f1.ramp("cloth", x))


def velvet_cap(c, f, p, n):
    """The ottoman's top: tufted, its top edge piped in gold."""
    a, b = f1.local(c, f, p)
    if f in ("north", "south", "east", "west") and b < 1:
        return f1.rgba(f1.ramp("gold", 0.56 + 0.3 * float(n @ f1.LIGHT)))
    return f1.velvet(c, f, p, n, True)


def velvet_rosette(c, f, p, n):
    """The ottoman's body: plain velvet, a gold rosette in the middle of the front and back."""
    a, b = f1.local(c, f, p)
    w, h = f1.size(c, f)
    if f in ("north", "south"):
        r = math.hypot(math.floor(a) + 0.5 - w / 2, math.floor(b) + 0.5 - h / 2)
        if r < 0.8:
            return f1.rgba(f1.ramp("gold", 0.82))
        if r < 1.6:
            return f1.rgba(f1.ramp("gold", 0.48))
    return f1.velvet(c, f, p, n, False)


def wood_top(c, f, p, n):
    """A table top: wood with planks along its length, a lit front edge."""
    if f == "up":
        x = f1.light(n, 0.46, 0.25)
        x += 0.08 * math.cos((p[2] + 0.6 * math.sin(p[0] * 0.5)) * 2.4)
        if math.floor(p[2]) % 5 == 0:
            x -= 0.12                                             # plank seams
        return f1.rgba(f1.ramp("wood", x))
    return f1.wood(c, f, p, n)


BASE_PAINT = f1.paint


def paint(c, f, p, n):
    mat = c.mat
    variant = None
    if "@" in mat:
        mat, variant = mat.split("@")
        f1.RAMPS["velvet"] = VELVETS[variant]
        f1.RAMPS["cloth"] = CLOTHS[variant]
    try:
        c.mat = mat
        if mat == "cloth":
            return cloth(c, f, p, n)
        if mat == "doily":
            return doily(c, f, p, n)
        if mat == "velvet_cap":
            return velvet_cap(c, f, p, n)
        if mat == "velvet_rosette":
            return velvet_rosette(c, f, p, n)
        if mat == "wood_top":
            return wood_top(c, f, p, n)
        return BASE_PAINT(c, f, p, n)
    finally:
        c.mat = mat if variant is None else f"{mat}@{variant}"
        f1.RAMPS["velvet"] = VELVETS["red"]


f1.paint = paint


# ==== render ==============================================================================================================

VIEWS = [
    {"name": "room", "location": (4.2, 5.2, 3.0), "target": (-0.2, -0.8, 0.7), "scale": 8, "player": False, "lens": 30},
    {"name": "room_eye", "location": (1.0, 4.4, 1.62), "target": (-0.3, -0.8, 0.6), "scale": 7, "player": False,
     "lens": 26},
    {"name": "armchair", "location": (-0.5, 1.6, 1.8), "target": (-2.25, -1.5, 0.7), "scale": 2.4, "player": False},
    {"name": "ottoman", "location": (-0.9, 1.9, 1.3), "target": (-2.25, 0, 0.35), "scale": 1.5, "player": False},
    {"name": "side_table", "location": (0.4, 0.6, 1.5), "target": (-0.88, -2.0, 0.5), "scale": 1.4, "player": False},
    {"name": "coffee_table", "location": (1.4, 2.4, 1.6), "target": (-0.38, -0.12, 0.35), "scale": 2.6,
     "player": False},
    {"name": "dining_table", "location": (3.6, 1.0, 2.3), "target": (1.75, -1.6, 0.75), "scale": 2.8,
     "player": False},
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f1.VIEWS = VIEWS
    for variant in ("red", "green"):
        m = scene(variant)
        atlas, keys, positions, height = f1.build_atlas(m)
        path = OUT / f"f2_{variant}_atlas.png"
        atlas.save(path)
        a4.GLOWING = f1.GLOWING
        bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
        f1.render(m, bb, path, OUT / variant)
        if variant == "red":
            gpath = OUT / "f2_red_atlas_grey.png"
            grey(atlas).save(gpath)
            f1.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Christmas set, F2: seating and tables (red, green, grey)", VIEWS,
                    rows=(("red", "red"), ("green", "green"), ("grey", "grey")), name="sheet.png")
    m = scene("red")
    sizes = {}
    for prefix in ("chair_", "otto_", "side_", "coffee_", "dine_"):
        pts = np.vstack([c.corners() for c in m.cubes if c.name.startswith(prefix)])
        sizes[prefix[:-1]] = [round(float(v) / 16, 2) for v in pts.max(0) - pts.min(0)]
    print("sizes (blocks)", sizes)


if __name__ == "__main__":
    main()
