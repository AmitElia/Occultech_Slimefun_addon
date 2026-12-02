"""Christmas set, F4: winter pieces (plan: docs/art/furniture/christmas/plan.md).

On F1's approved look (its painters, ramps and room), at 16 texels a block:
- snowman: built from cubes like stacked snow blocks (the user's choice, round 2), a black top hat with a red band and a holly sprig, coal eyes,
  mouth and buttons, a carrot nose, a red knitted scarf with green stripes and a hanging end, stick arms; under 2
  blocks tall (Nexo's limit);
- snowball pile: a heap of small snow cubes of mixed sizes, a few turned 22.5 degrees, one tumbled away;
- candy cane: two blocks tall, a square shaft and a hook of nine short segments (single-axis turns in 22.5 degree
  steps), red and white stripes spiralling in world space, a green ribbon bow;
- icicle snow cap: a lumpy snow layer that sits on top of a block and overhangs its front, icicles of mixed lengths
  hanging down the front;
- stocking: a red knitted stocking hung on the wall, a white knitted cuff, green heel and toe, a gold loop.

Snow sparkles (a few bright texels), the shadows of snow and ice lean blue; the house rules of docs/art/STYLE.md.

Writes docs/art/furniture/christmas/f4_winter/. Run from the repository root: python tools/art/xmas/f4_winter.py
"""
import math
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

OUT = ROOT / "docs/art/furniture/christmas/f4_winter"
WALL_Z = 48.0
TAN = math.tan(math.radians(22.5))

f1.RAMPS.update({
    "snow": [(112, 132, 176), (160, 178, 212), (202, 214, 234), (232, 238, 248), (250, 252, 255)],
    "coal": [(14, 14, 20), (30, 30, 38), (56, 56, 66), (92, 92, 104)],
    "carrot": [(132, 52, 18), (196, 92, 26), (238, 140, 44), (255, 190, 96)],
    "stick": [(52, 34, 24), (84, 56, 36), (120, 86, 56), (158, 120, 82)],
    "hat": [(10, 10, 16), (22, 22, 30), (38, 38, 50), (66, 66, 82)],
    "ice": [(84, 132, 186), (140, 192, 226), (196, 230, 246), (236, 250, 255)],
    "knit_red": [(96, 16, 36), (148, 28, 42), (196, 46, 50), (226, 86, 70), (246, 132, 106)],
    "knit_white": [(150, 156, 178), (196, 200, 214), (228, 230, 236), (248, 248, 246)],
    "knit_green": [(14, 44, 36), (24, 74, 46), (42, 108, 58), (78, 140, 72)],
    "candy_red": [(110, 10, 30), (176, 24, 36), (222, 54, 56), (246, 120, 110)],
    "candy_white": [(176, 176, 196), (220, 220, 230), (244, 244, 246), (255, 255, 255)],
    "ribbon": [(12, 44, 36), (22, 76, 48), (40, 110, 60), (80, 150, 80)],
})


# ==== shapes ==============================================================================================================

def octagon(g, name, centre, a, h, mat):
    """A regular octagonal prism (apothem a, height h): four bars at 45 degree steps about y."""
    w = 2 * a * TAN + 0.01
    for k in range(4):
        g.box(f"{name}_{k}", centre, (2 * a, h, w), mat, rotation=(0, 45 * k, 0))


def ball(g, name, centre, r, mat):
    """A rounded ball from three octagonal layers."""
    x, y, z = centre
    octagon(g, name + "_mid", (x, y, z), r, r * 1.1, mat)
    octagon(g, name + "_top", (x, y + r * 0.72, z), r * 0.72, r * 0.5, mat)
    octagon(g, name + "_bot", (x, y - r * 0.72, z), r * 0.72, r * 0.5, mat)


# ==== the pieces =========================================================================================================

def snowman(m, at):
    """Built from cubes, like stacked snow blocks: a base, a body, a head, a cube top hat."""
    x0, z0 = at
    g = m.group("snowman", (x0, 0, z0))
    g.box("sm_base", (x0, 4.5, z0), (10, 9, 10), "snow")
    g.box("sm_body", (x0, 12.75, z0), (8, 7.5, 8), "snow")
    g.box("sm_head", (x0, 19.75, z0), (7, 6.5, 7), "snow")
    g.box("sm_scarf", (x0, 16.7, z0), (8.6, 1.8, 8.6), "scarf")
    g.box("sm_scarf_end", (x0 + 2.2, 13.6, z0 - 4.5), (1.8, 4.6, 0.8), "scarf")
    g.box("sm_brim", (x0, 23.35, z0), (9, 0.7, 9), "hat")
    g.box("sm_crown", (x0, 26.2, z0), (5.6, 5, 5.6), "hat")
    g.box("sm_band", (x0, 24.3, z0), (5.8, 1.1, 5.8), "hatband")
    g.box("sm_holly_a", (x0 - 1.0, 24.4, z0 - 2.95), (2.4, 1, 0.4), "holly", rotation=(0, 0, 22.5))
    g.box("sm_holly_b", (x0 + 0.9, 24.4, z0 - 2.95), (2.4, 1, 0.4), "holly", rotation=(0, 0, -22.5))
    g.box("sm_berry", (x0, 24.5, z0 - 3.2), (0.9, 0.9, 0.6), "berry")
    for sx in (-1, 1):
        g.box(f"sm_eye{sx}", (x0 + sx * 1.4, 20.9, z0 - 3.6), (1, 1, 0.4), "coal")
    for i, (dx, dy) in enumerate(((-1.8, 18.6), (-0.8, 18.0), (0.4, 17.95), (1.5, 18.4))):
        g.box(f"sm_mouth{i}", (x0 + dx, dy + 0.4, z0 - 3.6), (0.8, 0.8, 0.4), "coal")
    g.box("sm_nose", (x0, 19.9, z0 - 4.6), (1.2, 1.2, 2.4), "carrot")
    g.box("sm_nose_tip", (x0, 19.9, z0 - 6.2), (0.7, 0.7, 1.2), "carrot")
    for i, dy in enumerate((14.4, 12.4, 10.4)):
        g.box(f"sm_button{i}", (x0, dy, z0 - 4.1), (1.1, 1.1, 0.4), "coal")
    for i, dy in enumerate((6.4, 3.6)):
        g.box(f"sm_button_b{i}", (x0, dy, z0 - 5.1), (1.1, 1.1, 0.4), "coal")
    for sx in (-1, 1):
        g.box(f"sm_arm{sx}", (x0 + sx * 7.1, 15.0, z0), (7.6, 1.1, 1.1), "stick", rotation=(0, 0, 22.5 * sx))
        g.box(f"sm_twig{sx}", (x0 + sx * 9.7, 17.6, z0), (3.0, 0.8, 0.8), "stick", rotation=(0, 0, 67.5 * sx))
        g.box(f"sm_twig2{sx}", (x0 + sx * 10.3, 15.8, z0), (2.4, 0.7, 0.7), "stick", rotation=(0, 0, -22.5 * sx))


def snowballs(m, at):
    """A heap of small snow cubes, mixed sizes, a few turned 22.5 degrees; one tumbled away."""
    x0, z0 = at
    g = m.group("snowballs", (x0, 0, z0))
    cubes = [(-3.0, -2.0, 4.5, 0, 0), (2.2, -1.6, 4.0, 0, 22.5), (-0.6, 2.6, 4.5, 0, 0), (3.6, 3.0, 3.5, 0, -22.5),
             (-0.4, 0.3, 4.0, 4.5, 22.5), (2.0, 0.8, 3.0, 4.0, 0), (7.2, -5.0, 3.0, 0, 22.5)]
    for i, (dx, dz, sz, y, rot) in enumerate(cubes):
        g.box(f"sb{i}", (x0 + dx, y + sz / 2, z0 + dz), (sz, sz, sz), "snow", rotation=(0, rot, 0))


def candy_cane(m, at):
    x0, z0 = at
    g = m.group("candycane", (x0, 0, z0))
    g.box("cane_shaft", (x0, 12, z0), (3, 24, 3), "candy")
    r, cx, cy = 4.0, x0 + 4.0, 24.0
    seg = 2 * r * math.sin(math.radians(11.25)) + 0.9
    for k in range(9):                                       # the hook: mid angles 180 .. 0 in 22.5 degree steps
        m_ang = 180 - 22.5 * k
        t = math.radians(m_ang)
        g.box(f"cane_hook{k}", (cx + r * math.cos(t), cy + r * math.sin(t), z0), (3, seg, 3), "candy",
              rotation=(0, 0, m_ang - 90 + 90))
    g.box("cane_tip", (cx + r, cy - 1.6, z0), (3, 3.2, 3), "candy")
    g.box("cane_knot", (x0, 21.5, z0 - 1.9), (1.8, 1.8, 1), "ribbon")
    for s in (-1, 1):
        g.box(f"cane_loop{s}", (x0 + s * 1.9, 22.3, z0 - 1.9), (2.8, 1.9, 0.9), "ribbon", rotation=(0, 0, -22.5 * s))
        g.box(f"cane_tail{s}", (x0 + s * 0.9, 19.2, z0 - 1.8), (1.1, 3.2, 0.6), "ribbon", rotation=(0, 0, 22.5 * s))


def icicle_cap(m, at, top):
    """On top of a block whose top is at y = top: snow lumps over it, overhanging the front; icicles below."""
    x0, z0 = at
    g = m.group("icicles", (x0, top, z0))
    g.box("ice_snow", (x0, top + 1.2, z0 - 0.5), (16.4, 2.4, 17), "snow")
    for i, (dx, dz, w) in enumerate(((-4.5, -2, 5), (2.5, 1.5, 6), (5, -4.5, 4), (-3, 4.5, 5))):
        g.box(f"ice_lump{i}", (x0 + dx, top + 2.9, z0 + dz), (w, 1.2, w), "snow")
    g.box("ice_lip", (x0, top + 0.2, z0 - 8.6), (16.4, 1.4, 1.4), "snow")
    lengths = [5, 3, 8, 4, 6, 2.5, 7, 3.5, 5, 4]
    for i, L in enumerate(lengths):
        x = x0 - 7 + i * 1.55
        z = z0 - 8.6
        g.box(f"ice_icicle{i}", (x, top - L * 0.35, z), (1.3, L * 0.7, 1.1), "ice")
        g.box(f"ice_icicle{i}_tip", (x, top - L * 0.7 - L * 0.15, z), (0.7, L * 0.3, 0.7), "ice")


def stocking(m, x0, y0):
    g = m.group("stocking", (x0, y0, WALL_Z))
    z = WALL_Z - 1.1
    g.box("st_leg", (x0, y0 - 5, z), (5, 9, 2), "knit")
    g.box("st_foot", (x0 + 1.5, y0 - 10.5, z), (8, 4, 2), "knit")
    g.box("st_heel", (x0 - 1.9, y0 - 10.5, z - 0.05), (1.4, 4.2, 2.1), "knit_trim")
    g.box("st_toe", (x0 + 4.6, y0 - 10.5, z - 0.05), (2, 4.2, 2.1), "knit_trim")
    g.box("st_cuff", (x0, y0 + 1, z - 0.2), (6.2, 3.2, 2.6), "cuff")
    g.box("st_loop", (x0 - 2.2, y0 + 3.6, z), (1, 2.4, 0.6), "gold")


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (0, -2, 8), (120, 4, 88), "v_oak_planks")
    g.box("v_wall", (0, 28, WALL_Z + 2), (120, 56, 4), "v_spruce_planks")
    g.box("v_col_lo", (36, 8, 30), (16, 16, 16), "v_spruce_planks")
    g.box("v_col_hi", (36, 24, 30), (16, 16, 16), "v_spruce_planks")


def scene():
    m = Model("xmas_f4")
    room(m)
    snowman(m, (-22, 6))
    snowballs(m, (-4, -6))
    candy_cane(m, (12, 8))
    icicle_cap(m, (36, 30), 32)
    stocking(m, -2, 30)
    return m


# ==== paint ===============================================================================================================

def snow(c, f, p, n):
    """Packed snow, like a snow block: near white, soft blue-grey speckles, a lit bevel round the top, blue shadows
    low on the sides, a rare sparkle."""
    t = (math.floor(p[0]), math.floor(p[1]), math.floor(p[2]))
    if f == "down":
        return f1.rgba(f1.ramp("snow", 0.3))
    x = f1.light(n, 0.66, 0.26)
    if f in ("north", "south", "east", "west"):
        a, b = f1.local(c, f, p)
        w, h = f1.size(c, f)
        if b < 1:
            x += 0.12                                        # the lit top edge
        elif b > h - 1:
            x -= 0.12                                        # settled, shaded foot
        if a < 1:
            x += 0.05
        elif a > w - 1:
            x -= 0.06
        x -= 0.08 * (b / max(h, 1))                          # bluer towards the bottom
    else:
        a, b = f1.local(c, f, p)
        w, h = f1.size(c, f)
        if min(a, b, w - a, h - b) < 1:
            x += 0.06
    r = f1.hash01(*t, 31)
    if r < 0.14:
        x -= 0.12                                            # speckles
    elif r < 0.2:
        x += 0.05
    if f1.hash01(*t, 32) < 0.015:
        return f1.rgba((255, 255, 255))                      # a rare sparkle
    return f1.rgba(f1.ramp("snow", x))


def plain(ramp, base=0.5, amount=0.3, noise=0.05):
    def paint(c, f, p, n):
        x = f1.bevel(c, f, p, f1.light(n, base, amount)) + noise * (f1.hash01(p[0], p[1], p[2], 3) - 0.5)
        return f1.rgba(f1.ramp(ramp, x))
    return paint


def knit(ramp, stripe=None):
    """Knitting: rows two texels tall of little V stitches (a lit left half, a shaded right), a dark line between."""
    def paint(c, f, p, n):
        a, b = f1.local(c, f, p)
        x = f1.light(n, 0.5, 0.25)
        ai, bi = math.floor(a), math.floor(p[1] * 1.0)
        x += 0.1 if ai % 2 == 0 else -0.04
        if bi % 2 == 0:
            x -= 0.06
        r = ramp
        if stripe and math.floor(p[1]) % 4 in (0,):
            r = stripe
        return f1.rgba(f1.ramp(r, x))
    return paint


def hatband(c, f, p, n):
    return f1.rgba(f1.ramp("knit_red", f1.light(n, 0.55, 0.3)))


def ice(c, f, p, n):
    a, b = f1.local(c, f, p)
    w, h = f1.size(c, f)
    x = f1.light(n, 0.55, 0.3)
    if f in ("north", "south", "east", "west") and a < 0.6:
        x += 0.25                                            # a lit edge down the icicle
    return f1.rgba(f1.ramp("ice", x))


def candy(c, f, p, n):
    v = p[1] + 0.9 * (p[0] - p[2])                            # stripes spiralling round, continuous across faces
    red = math.floor(v / 2.5) % 2 == 0
    x = f1.light(n, 0.55, 0.3)
    if f in ("north", "south", "east", "west"):
        a, b = f1.local(c, f, p)
        w, h = f1.size(c, f)
        if a < 1:
            x += 0.12                                        # the lit edge, like a round stick
        elif a > w - 1:
            x -= 0.14
    return f1.rgba(f1.ramp("candy_red" if red else "candy_white", x))


PAINTERS = {
    "snow": snow, "coal": plain("coal", 0.45, 0.35, 0.08), "carrot": plain("carrot", 0.5, 0.3, 0.08),
    "stick": plain("stick", 0.45, 0.3, 0.1), "hat": plain("hat", 0.45, 0.35, 0.04), "hatband": hatband,
    "scarf": knit("knit_red", stripe="knit_green"), "knit": knit("knit_red", stripe="knit_white"), "knit_trim": knit("knit_green"),
    "cuff": knit("knit_white"), "ice": ice, "candy": candy, "ribbon": plain("ribbon", 0.5, 0.3, 0.04),
}
BASE_PAINT = f1.paint


def paint(c, f, p, n):
    if c.mat in PAINTERS:
        return PAINTERS[c.mat](c, f, p, n)
    return BASE_PAINT(c, f, p, n)


f1.paint = paint
f1.GLOWING = ()

VIEWS = [
    {"name": "room", "location": (0.4, 4.6, 2.3), "target": (0.4, -1.0, 0.9), "scale": 7, "player": False, "lens": 26},
    {"name": "snowman", "location": (-0.2, 1.8, 1.6), "target": (-1.37, -0.38, 0.95), "scale": 2.6, "player": False},
    {"name": "snowballs", "location": (0.7, 1.6, 0.9), "target": (-0.25, 0.37, 0.22), "scale": 1.2, "player": False},
    {"name": "candy_cane", "location": (1.9, 1.4, 1.5), "target": (0.85, -0.5, 0.95), "scale": 2.3, "player": False},
    {"name": "stocking", "location": (0.15, -1.6, 1.55), "target": (-0.08, -2.95, 1.45), "scale": 1.6, "player": False},
    {"name": "icicles", "location": (2.0, 0.5, 2.2), "target": (2.25, -1.45, 1.75), "scale": 1.7, "player": False},
]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    m = scene()
    atlas, keys, positions, height = f1.build_atlas(m)
    path = OUT / "f4_atlas.png"
    atlas.save(path)
    a4.GLOWING = ()
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
    f1.VIEWS = VIEWS
    f1.render(m, bb, path, OUT / "colour")
    gpath = OUT / "f4_atlas_grey.png"
    grey(atlas).save(gpath)
    f1.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Christmas set, F4: winter pieces", VIEWS, name="sheet.png")
    sizes = {}
    for prefix in ("sm_", "sb", "cane_", "ice_", "st_"):
        pts = np.vstack([c.corners() for c in m.cubes if c.name.startswith(prefix)])
        sizes[prefix] = [round(float(v) / 16, 2) for v in pts.max(0) - pts.min(0)]
    print("sizes (blocks)", sizes)


if __name__ == "__main__":
    main()
