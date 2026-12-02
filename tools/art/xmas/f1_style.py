"""Christmas set, F1: the style lock (plan: docs/art/furniture/christmas/plan.md).

Three hero pieces, modelled and painted at vanilla density (16 texels a block, one texel a model unit), rendered in a
little vanilla room (oak plank floor, spruce plank wall, a bookshelf for scale) textured with the real 26.2 block
textures, so the set's look can be judged beside vanilla.

Round 2 (the user, 2026-11-23: "the tree and the present look really nice; the armchair's back needs to be taller and
more festive; all three textures more refined and detailed, with depth; the tree more leaf-like"):
- the armchair is a tall wingback: red velvet in diamond tufting with gold buttons, wings, a white faux-fur trim along
  the arched crest and the wings, a holly sprig on the crest, gold rosettes on the arm ends, a snowflake cushion
  leaning on the back, dark wood rail and legs;
- the present: printed paper (little star motifs), a three-texel ribbon with a lit centre line, a shadow under the lid,
  a shaded bow;
- the tree: needle sprigs (small drooping chevrons, dark gaps between them, lit tips), shaded 2x2 baubles, bulbs on a
  dark wire that droops round each tier, a faceted star.

Painting follows docs/art/STYLE.md: light from the top-left front, hue-shifted ramps (cool shadows, warm highlights),
bevelled edges, no flat fills; this round adds texel-level form (puffs and creases, grain, sprigs) and a little ambient
shadow where parts meet. Models and textures are our own; the user's references set only the mood and detail level.

Writes docs/art/furniture/christmas/f1_style/. Run from the repository root: python tools/art/xmas/f1_style.py
"""
import io
import json
import math
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit.bbmodel import FACES, Model  # noqa: E402
from bosses import archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_s5 as l5  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f1_style"
CLIENT = Path(r"C:/Users/eliaa/curseforge/minecraft/Install/versions/26.2/26.2.jar")
LIGHT = np.array([-0.45, 0.8, -0.4]) / np.linalg.norm([-0.45, 0.8, -0.4])   # top-left front (front = -z)
GLOWING = ("star",)

# ---- ramps (dark -> light), hue-shifted: shadows cooler, highlights warmer ---------------------------------------------
RAMPS = {
    "velvet": [(62, 12, 38), (100, 20, 42), (138, 28, 42), (172, 44, 46), (206, 76, 64), (232, 122, 98)],
    "wood": [(34, 22, 26), (52, 32, 28), (72, 46, 34), (96, 64, 44), (122, 86, 58), (148, 110, 76)],
    "paper": [(84, 14, 40), (120, 22, 42), (158, 34, 46), (192, 54, 52), (222, 96, 80), (240, 140, 112)],
    "gold": [(92, 52, 30), (140, 92, 32), (188, 138, 42), (224, 180, 64), (246, 216, 112), (255, 244, 186)],
    "pine": [(10, 30, 36), (16, 46, 40), (24, 66, 46), (36, 90, 52), (58, 116, 60), (98, 146, 72)],
    "fur": [(132, 140, 162), (176, 184, 200), (212, 216, 226), (236, 236, 238), (252, 250, 244)],
    "holly": [(14, 44, 34), (24, 74, 42), (42, 108, 52), (78, 140, 66)],
    "berry": [(110, 10, 30), (176, 24, 34), (236, 70, 64)],
    "linen": [(150, 150, 168), (196, 194, 204), (230, 226, 228), (248, 246, 240)],
}


def ramp(name, x):
    r = RAMPS[name]
    x = min(max(x, 0.0), 0.999) * (len(r) - 1)
    i = int(x)
    f = x - i
    return tuple(int(a + (b - a) * f) for a, b in zip(r[i], r[min(i + 1, len(r) - 1)]))


def light(n, base=0.5, amount=0.3):
    return base + amount * float(n @ LIGHT)


def rgba(c, a=255):
    return tuple(int(np.clip(v, 0, 255)) for v in c) + (a,)


def hash01(*v):
    h = 2166136261
    for k in v:
        h = ((h ^ (int(math.floor(k * 997)) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 2654435761) & 0xFFFFFFFF
    return (h & 0xFFFFFF) / 0xFFFFFF


def local(c, f, p):
    """(a, b): texel position across the face (a, left to right seen from outside) and down it (b, from the top);
    for up/down faces b runs front to back."""
    if f in ("up", "down"):
        return p[0] - c.frm[0], c.to[2] - p[2]
    if f in ("north", "south"):
        return (p[0] - c.frm[0]) if f == "south" else (c.to[0] - p[0]), c.to[1] - p[1]
    return (p[2] - c.frm[2]) if f == "west" else (c.to[2] - p[2]), c.to[1] - p[1]


def size(c, f):
    d = [c.to[j] - c.frm[j] for j in range(3)]
    return (d[0], d[2]) if f in ("up", "down") else ((d[0], d[1]) if f in ("north", "south") else (d[2], d[1]))


def bevel(c, f, p, x, top=0.12, bottom=0.14):
    if f in ("up", "down"):
        a, b = local(c, f, p)
        w, h = size(c, f)
        if min(a, b, w - a, h - b) < 1:
            x += top * 0.6
        return x
    if p[1] > c.to[1] - 1:
        return x + top
    if p[1] < c.frm[1] + 1:
        return x - bottom
    return x


# ==== the pieces ==========================================================================================================

def armchair(m, at):
    x0, z0 = at
    g = m.group("armchair", (x0, 0, z0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box(f"chair_leg{sx}{sz}", (x0 + sx * 6.5, 1.5, z0 + sz * 6.5), (2, 3, 2), "wood")
    g.box("chair_rail", (x0, 3.5, z0), (16, 1, 15), "wood")
    g.box("chair_base", (x0, 6, z0 - 0.5), (10, 4, 13), "velvet_plain")
    g.box("chair_cushion", (x0, 9, z0 - 1.5), (10, 2, 11), "velvet_tuft")
    for sx in (-1, 1):
        g.box(f"chair_arm{sx}", (x0 + sx * 6.5, 7.5, z0), (3, 7, 15), "velvet_plain")
        g.box(f"chair_armroll{sx}", (x0 + sx * 6.5, 11.5, z0 - 0.25), (3.6, 1.8, 15.5), "velvet_roll")
        g.box(f"chair_wing{sx}", (x0 + sx * 6.25, 17.5, z0 + 4.5), (2.5, 10, 6), "velvet_wing")
    g.box("chair_back", (x0, 15, z0 + 6), (10, 20, 3), "velvet_back")
    g.box("chair_holly_a", (x0 - 1.4, 23.2, z0 + 4.2), (3, 1.2, 0.4), "holly", rotation=(0, 0, 22.5))
    g.box("chair_holly_b", (x0 + 1.4, 23.2, z0 + 4.2), (3, 1.2, 0.4), "holly", rotation=(0, 0, -22.5))
    for i, (bx, by) in enumerate(((-0.6, 23.0), (0.6, 23.0), (0, 23.9))):
        g.box(f"chair_berry{i}", (x0 + bx, by, z0 + 3.9), (1, 1, 0.6), "berry")
    rot, centre = pillow_pose(x0, z0)
    g.box("chair_pillow", centre, PILLOW, "tartan", rotation=rot)


PILLOW = (7, 6, 2)


def pillow_pose(x0, z0):
    """The cushion resting on the seat (its lowest corner on the seat's top, y 10) and leaning flat back against the
    back's front face (z0 + 4.5): turned 22.5 degrees about x, its top towards the back."""
    from bosskit.bbmodel import rotation_matrix
    half = np.array(PILLOW, float) / 2
    corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * half
    for angle in (-22.5, 22.5):
        r = rotation_matrix((angle, 0, 0))
        c = corners @ r.T
        top, bottom = c[c[:, 1] > 0], c[c[:, 1] < 0]
        if top[:, 2].mean() > bottom[:, 2].mean():               # leaning back (towards +z)
            return (angle, 0, 0), (x0, 10 - c[:, 1].min() + 0.02, z0 + 4.5 - c[:, 2].max() - 0.02)
    raise SystemExit("no lean")


def present(m, at):
    x0, z0 = at
    g = m.group("present", (x0, 0, z0))
    g.box("gift_box", (x0, 4.5, z0), (12, 9, 12), "paper")
    g.box("gift_lid", (x0, 10, z0), (14, 2, 14), "paper_lid")
    g.box("gift_knot", (x0, 12, z0), (2, 2, 2), "gold")
    for s in (-1, 1):
        g.box(f"gift_loop{s}", (x0 + s * 2.6, 12.6, z0), (4, 2.6, 1.6), "gold", rotation=(0, 0, -22.5 * s))
    for s in (-1, 1):
        g.box(f"gift_tail{s}", (x0 + s * 1.6, 11.2, z0 - s * 2.2), (1.6, 0.4, 4), "gold", rotation=(0, 22.5 * s, 0))


TIERS = [(13, 5, 11), (12, 9, 15), (10.5, 13, 19), (9, 17, 23), (7.5, 21, 27), (6, 25, 31), (4.5, 29, 35),
         (3, 33, 38), (1.75, 36, 41)]


def tree(m, at):
    x0, z0 = at
    g = m.group("tree", (x0, 0, z0))
    g.box("tree_tub", (x0, 2.5, z0), (10, 5, 10), "tub")
    g.box("tree_tubrim", (x0, 5.2, z0), (11, 1, 11), "gold")
    g.box("tree_trunk", (x0, 6.5, z0), (3, 3, 3), "wood")
    core = g.group("tree_core", (x0, 0, z0))           # its own bone, so its faces aren't culled as buried
    for i, (hw, y0, y1) in enumerate(TIERS):
        g.box(f"tree_tier{i}", (x0, (y0 + y1) / 2, z0), (2 * hw, y1 - y0, 2 * hw), "pine",
              rotation=(0, 45 * (i % 2), 0))
        if hw > 3.5:
            core.box(f"tree_core{i}", (x0, (y0 + y1) / 2 + 0.5, z0), (2 * hw - 6, y1 - y0 - 1.5, 2 * hw - 6),
                     "pine_core", rotation=(0, 45 * (i % 2), 0))
    g.box("tree_star_a", (x0, 43, z0), (4.6, 4.6, 1), "star", rotation=(0, 0, 45))
    g.box("tree_star_b", (x0, 43, z0), (1, 4.6, 4.6), "star", rotation=(45, 0, 0))
    g.box("tree_star_core", (x0, 43, z0), (2, 2, 2), "star")


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (0, -2, 0), (112, 4, 96), "v_oak_planks")
    g.box("v_wall", (0, 24, 50), (112, 48, 4), "v_spruce_planks")
    g.box("v_shelf", (40, 8, 40), (16, 16, 16), "v_bookshelf")
    g.box("v_shelf2", (40, 24, 40), (16, 16, 16), "v_bookshelf")


def scene():
    m = Model("xmas_f1")
    room(m)
    armchair(m, (0, 8))
    present(m, (22, -4))
    tree(m, (-30, 16))
    return m


# ==== paint ===============================================================================================================

VANILLA = {}


def vanilla(name):
    if name not in VANILLA:
        with zipfile.ZipFile(CLIENT) as z:
            raw = z.read(f"assets/minecraft/textures/block/{name}.png")
        VANILLA[name] = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))
    return VANILLA[name]


def face_uv(f, p):
    if f in ("up", "down"):
        return math.floor(p[0]) % 16, math.floor(p[2]) % 16
    a = p[0] if f in ("north", "south") else p[2]
    return math.floor(a) % 16, 15 - math.floor(p[1]) % 16


def velvet(c, f, p, n, tuft):
    x = light(n, 0.5, 0.28)
    x += 0.05 * (hash01(p[0], p[1], p[2], 7) - 0.5)            # the nap
    if f == "down":
        return rgba(ramp("velvet", 0.18))
    a, b = local(c, f, p)
    if tuft and (f == "up" or (f == "north" and size(c, f)[1] > 4)):
        # diamond tufting: puffed diamonds, deep creases on their edges, an antique gold button where four meet
        s = getattr(c, "tuft", 4.0)                              # the tufting's spacing (wider on big flat tops)
        ai, bi = math.floor(a), math.floor(b)                    # whole texels: half-texel centres never meet the grid
        d1, d2 = (ai + bi) / s, (ai - bi) / s
        f1, f2 = d1 - math.floor(d1), d2 - math.floor(d2)
        edge = min(f1, 1 - f1, f2, 1 - f2)
        if f1 == 0 and f2 == 0:
            return rgba(ramp("gold", 0.3))                       # the button, antique gold sunk in its dimple
        if (f1, f2) in ((0.25, 0.75), (0.75, 0.25)) and (ai + bi) % 4 == 1:
            x -= 0.2                                             # the dimple shadow below-right of a button
        x += 0.42 * (edge - 0.25)                                # puffs up, creases down
        x += 0.1 * ((0.5 - f1) + (0.5 - f2)) * 0.6               # each puff lit on its top-left side
    else:
        x = bevel(c, f, p, x)
        w, h = size(c, f)
        if f not in ("up", "down") and b > h - 1.5:              # ambient shadow where it meets the rail
            x -= 0.08
    return rgba(ramp("velvet", x))


def velvet_back(c, f, p, n):
    """The back: tufted, its top edge piped in gold (flush: nothing sticks out at the sides)."""
    a, b = local(c, f, p)
    if f == "up" or (f in ("north", "south", "east", "west") and b < 1):
        return rgba(ramp("gold", 0.52 + 0.3 * float(n @ LIGHT) + (0.1 if f == "up" else 0)))
    return velvet(c, f, p, n, True)


def velvet_wing(c, f, p, n):
    """A wing: velvet, a thin gold piping along its top edge."""
    a, b = local(c, f, p)
    if f == "up" or (f not in ("down",) and b < 1):
        return rgba(ramp("gold", 0.52 + 0.3 * float(n @ LIGHT) + (0.1 if f == "up" else 0)))
    return velvet(c, f, p, n, False)


TARTAN = {"g": (40, 120, 70), "r": (210, 52, 56), "k": (34, 46, 50), "y": (246, 206, 96)}


def tartan(c, f, p, n):
    """A red-and-green tartan: wide green and red bands, a dark line through each, a thin gold line."""
    a, b = local(c, f, p)
    def band(v):
        v = math.floor(v) % 6
        return "g" if v < 3 else "r"
    ca, cb = band(a), band(b)
    col = np.array(TARTAN[ca], float) * 0.5 + np.array(TARTAN[cb], float) * 0.5
    if math.floor(a) % 6 == 1 or math.floor(b) % 6 == 1:
        col = col * 0.6 + np.array(TARTAN["k"]) * 0.4
    if math.floor(a) % 6 == 4 and math.floor(b) % 2 == 0:
        col = col * 0.5 + np.array(TARTAN["y"]) * 0.5
    k = 1.0 + 0.25 * float(n @ LIGHT)
    if f not in ("up", "down"):
        w, h = size(c, f)
        if min(a, b, w - a, h - b) < 0.8:
            k -= 0.15
    return rgba(col * k)


def velvet_roll(c, f, p, n):
    if f == "down":
        return rgba(ramp("velvet", 0.2))
    if f in ("north", "south") and abs(c.to[0] - c.frm[0]) < 5:   # the arm's front end: a gold rosette
        a, b = local(c, f, p)
        w, h = size(c, f)
        r = math.hypot(a - w / 2, b - h / 2)
        if r < 0.7:
            return rgba(ramp("gold", 0.8))
        if r < 1.3:
            return rgba(ramp("gold", 0.45))
    across = (p[1] - c.frm[1]) / (c.to[1] - c.frm[1]) if f not in ("up", "down") else 0.75
    x = 0.42 + 0.34 * math.sin(math.pi * across) + 0.12 * float(n @ LIGHT)
    x += 0.05 * (hash01(p[0], p[1], p[2], 9) - 0.5)
    return rgba(ramp("velvet", x))


def wood(c, f, p, n):
    x = light(n, 0.45, 0.28)
    if f in ("up", "down"):
        ring = math.hypot(p[0] - round(p[0] / 4) * 4, p[2] - round(p[2] / 4) * 4)
        x += 0.08 * math.cos(ring * 2.2)                         # end grain rings
    else:
        along = p[2] if f in ("east", "west") else p[0]
        wave = p[1] + 0.9 * math.sin(along * 0.7 + p[1] * 0.3)
        x += 0.1 * math.cos(wave * 2.1) - 0.04                   # flowing grain lines
        if hash01(math.floor(along / 3), math.floor(p[1] / 3), 5) < 0.04:
            x -= 0.16                                            # a knot
    return rgba(ramp("wood", bevel(c, f, p, x, 0.14, 0.18)))


STAR_MOTIF = {(0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)}


def paper(c, f, p, n, lid):
    """Wrapping paper with depth: each face lit from its top-left, lit and shaded vertical edges, a raised ribbon (four
    texels, a lit centre) that casts a shadow on the paper beside it, embossed stars (a lit five-texel star with a
    shadow below-right), fold creases at the ends, the lid's shadow on the box. Ribbon and stars sit on whole texels in
    world space, so box and lid line up."""
    a, b = local(c, f, p)
    w, h = size(c, f)
    cx, cz = (c.frm[0] + c.to[0]) / 2, (c.frm[2] + c.to[2]) / 2
    if f == "down":
        return rgba(ramp("paper", 0.22))
    side = f not in ("up", "down")
    # the ribbon: distance (in whole texels) from the centre line, across this face; on the top, either band
    dx = math.floor(p[0]) + 0.5 - cx
    dz = math.floor(p[2]) + 0.5 - cz
    across = dx if f in ("north", "south") else dz
    if side:
        d, d2 = across, None
    else:
        d, d2 = dx, dz
    ribbon = abs(d) < 2 or (d2 is not None and abs(d2) < 2)
    if ribbon:
        x = light(n, 0.52, 0.3)
        centre = abs(d) < 1 or (d2 is not None and abs(d2) < 1)
        x += 0.18 if centre else -0.06
        if side:
            x += 0.08 * (1 - b / h)
            if not lid and b < 1:
                x -= 0.24
        elif abs(d) < 2 and d2 is not None and abs(d2) < 2:
            x += 0.08
        return rgba(ramp("gold", x))
    x = light(n, 0.48, 0.28)
    shadow_side = (d > 0) if side else (d > 0 or (d2 is not None and d2 > 0))
    near = abs(d) < 3 or (d2 is not None and abs(d2) < 3)
    if near:
        x += -0.16 if (abs(d) < 3 and d > 0) or (d2 is not None and abs(d2) < 3 and d2 > 0) else 0.03
    if side:
        x += 0.1 * (1 - b / h) - 0.06 * (a / w)
        if a < 1:
            x += 0.08
        elif a > w - 1:
            x -= 0.12
        if not lid:
            if b < 1:
                x -= 0.26
            elif b > h - 1:
                x -= 0.12
            if f in ("east", "west"):
                up = h - b
                if (abs(up - a) < 0.5 or abs(up - (w - a)) < 0.5) and up < 4:
                    x -= 0.14
                elif (abs(up - a - 1) < 0.5 or abs(up - (w - a) - 1) < 0.5) and up < 5:
                    x += 0.06
    else:
        x += 0.08 * (1 - b / h) - 0.06 * (a / w)
        if min(a, b, w - a, h - b) < 1:
            x += 0.08
    if not (lid and side) and not near:
        ai, bi = math.floor(a), math.floor(b)
        row = (bi - 1) // 5
        col = ai + (3 if row % 2 else 0)
        la, lb = col % 6 - 2, (bi - 1) % 5 - 2                     # a star on a 6 x 5 staggered grid
        if bi >= 1 and (la, lb) in STAR_MOTIF:
            x += 0.34 if (la, lb) == (0, 0) else 0.22              # the embossed star, clearly lighter
        elif bi >= 1 and (la, lb) in ((1, 1), (2, 0), (0, 2), (-1, 1), (1, -1)):
            x -= 0.12                                              # its shadow below-right
    x += 0.03 * (hash01(p[0], p[1], p[2], 4) - 0.5)
    return rgba(ramp("paper", x))


def gold(c, f, p, n):
    x = light(n, 0.58, 0.32) + 0.05 * (hash01(p[0], p[1], p[2], 2) - 0.5)
    return rgba(ramp("gold", bevel(c, f, p, x, 0.1, 0.14)))


BAUBLES = ["berry", "gold", "blue", "silver"]
BAUBLE_RAMPS = {"berry": [(90, 10, 30), (178, 26, 36), (232, 92, 84)], "gold": [(140, 92, 32), (224, 180, 64), (255, 240, 170)],
                "blue": [(24, 40, 110), (52, 98, 200), (150, 196, 255)], "silver": [(130, 136, 156), (200, 204, 216), (250, 250, 252)]}
BULBS = [(255, 80, 72), (255, 214, 90), (100, 214, 255), (130, 255, 130), (255, 130, 220)]


def pine_core(c, f, p, n):
    """The inside of a tier, seen through the leaves' holes: dark needle clumps."""
    a, b = local(c, f, p)
    i, j = math.floor(a) % 3, math.floor(b) % 3
    x = 0.16 + 0.1 * float(n @ LIGHT) + (0.1 if (i, j) == (0, 0) else (-0.06 if (i, j) == (2, 2) else 0))
    return rgba(ramp("pine", x))


def holey(col, cut):
    return (0, 0, 0, 0) if cut else col


def pine(c, f, p, n):
    """Needle clumps, like a fir branch seen side on: rows of 3 x 3 clumps, staggered, each lit on its top-left and
    shaded bottom-right, dark gaps between them; tips lighter at the hem."""
    tier = int(c.name[len("tree_tier"):])
    if f == "down":
        return rgba(ramp("pine", 0.1))
    tangent = np.cross(n, [0.0, 1.0, 0.0])
    along = float(p @ tangent) if np.linalg.norm(tangent) > 0.5 else p[0] + p[2]
    face = 0.08 * float(n @ LIGHT)
    if f == "up":
        u, v = math.floor(p[0]), math.floor(p[2])
        x = 0.34 + face + 0.05 * (hash01(u // 2, v // 2, tier) - 0.5)
        lit = (u + v) % 3 == 0
        cut = not lit and hash01(u, v, tier, 21) < 0.22
        return holey(rgba(ramp("pine", x + (0.1 if lit else 0))), cut)
    rows = p[1] - c.frm[1]
    height = c.to[1] - c.frm[1]
    down = height - rows                                         # texels down from the tier's top
    cj = math.floor(down / 3)
    a = along + (1.5 if cj % 2 else 0) + tier
    i, j = math.floor(a) % 3, math.floor(down) % 3
    x = 0.42 + 0.24 * float(n @ LIGHT)
    if (i, j) == (0, 0):
        x += 0.24                                                # the clump's lit top-left
    elif (i, j) in ((1, 0), (0, 1)):
        x += 0.12
    elif (i, j) == (2, 2):
        x -= 0.24                                                # the gap at its bottom-right
    elif i == 2 or j == 2:
        x -= 0.1
    x += 0.05 * (hash01(math.floor(a / 3), cj, tier) - 0.5)      # clump to clump
    x -= 0.12 * max(0.0, (rows - (height - 2)) / 2)              # in the shade of the tier above
    if rows < 1:
        x += 0.04 if i == 0 else -0.12                           # the hem's needle tips
    col = ramp("pine", x)
    gap = (i, j) == (2, 2)
    edge = (i == 2 or j == 2) and not gap
    ai, di = math.floor(along), math.floor(down)
    w_face = size(c, f)[0]
    fa = local(c, f, p)[0]
    lit = (i, j) == (0, 0)
    cut = (not lit and hash01(ai, di, tier, 5) < 0.2) or \
          (rows < 1 and not lit and hash01(ai, tier, 7) < 0.7) or \
          (1 <= rows < 2 and hash01(ai, tier, 8) < 0.25) or \
          ((fa < 1 or fa > w_face - 1) and hash01(ai, di, tier, 9) < 0.45)        # ragged hem and side edges
    u = math.floor(along)
    bu = (u + tier * 3) % 7
    if rows < 2 and bu in (0, 1):                                # baubles, 2 x 2, lit top-left
        r = BAUBLE_RAMPS[BAUBLES[((u + tier * 3) // 7 + tier) % len(BAUBLES)]]
        top_left = bu == 0 and rows >= 1
        bottom_right = bu == 1 and rows < 1
        col = r[2] if top_left else (r[0] if bottom_right else r[1])
    else:
        droop = 2.6 + 1.8 * abs(math.sin((along + tier) * math.pi / 8))     # swags between the bulbs
        if abs(rows - droop) < 0.5:                              # the light string, a bulb every 4 texels
            col = ramp("pine", 0.18)                            # the string: a dark green wire
            if (u + tier) % 4 == 0:
                col = BULBS[((u + tier) // 4) % len(BULBS)]
            return rgba(col)                                     # the string and bulbs are never cut
        return holey(rgba(col), cut)
    return rgba(col)                                             # baubles are never cut


def star(c, f, p, n):
    x = 0.78 + 0.2 * float(n @ LIGHT) + 0.06 * (hash01(p[0], p[1], p[2]) - 0.5)
    return rgba(ramp("gold", x))


def tub(c, f, p, n):
    x = bevel(c, f, p, light(n, 0.45, 0.28))
    if f not in ("up", "down"):
        a, b = local(c, f, p)
        if math.floor(a) % 3 == 0:
            x -= 0.14                                            # staves
        if 1 <= b < 2 or 3 <= b < 4:
            return rgba(ramp("gold", 0.42 + 0.22 * float(n @ LIGHT) + (0.12 if b < 2 else 0)))   # two hoops
        if f in ("up",):
            x -= 0.2
    return rgba(ramp("wood", x))


def fur(c, f, p, n):
    x = light(n, 0.62, 0.22) + 0.22 * (hash01(p[0], p[1], p[2], 11) - 0.5)   # fluffy: lots of texel noise
    if f not in ("up", "down"):
        a, b = local(c, f, p)
        w, h = size(c, f)
        if b > h - 1:
            x -= 0.16
    if f == "down":
        x = 0.2
    return rgba(ramp("fur", x))


def holly(c, f, p, n):
    a, b = local(c, f, p)
    w, h = size(c, f)
    x = light(n, 0.55, 0.25) + (0.2 if abs(b - h / 2) < 0.3 else 0)   # a lit midrib
    if a < 0.6 or a > w - 0.6:
        x -= 0.2
    return rgba(ramp("holly", x))


def berry(c, f, p, n):
    return rgba(ramp("berry", light(n, 0.55, 0.45)))


SNOWFLAKE = {(0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-2, 0), (-1, 0), (1, 0), (2, 0), (-1, -1), (1, 1),
             (-1, 1), (1, -1)}


def linen(c, f, p, n):
    x = light(n, 0.6, 0.22) + 0.04 * (hash01(p[0], p[1], p[2], 13) - 0.5)
    a, b = local(c, f, p)
    w, h = size(c, f)
    if f in ("north", "south") and f == "north":
        cx, cy = math.floor(a) - math.floor(w / 2), math.floor(b) - math.floor(h / 2)
        if (cx, cy) in SNOWFLAKE:
            return rgba(ramp("berry", 0.55 + (0.2 if (cx, cy) == (0, 0) else 0)))
        if min(a, b, w - a, h - b) < 0.8:
            x -= 0.12                                            # piped edge
    return rgba(ramp("linen", bevel(c, f, p, x, 0.08, 0.12)))


def paint(c, f, p, n):
    z = c.mat
    if z.startswith("v_"):
        u, v = face_uv(f, p)
        return tuple(int(t) for t in vanilla(z[2:])[v, u])
    return {"velvet_plain": lambda: velvet(c, f, p, n, False), "velvet_tuft": lambda: velvet(c, f, p, n, True),
            "velvet_roll": lambda: velvet_roll(c, f, p, n), "wood": lambda: wood(c, f, p, n),
            "paper": lambda: paper(c, f, p, n, False), "paper_lid": lambda: paper(c, f, p, n, True),
            "gold": lambda: gold(c, f, p, n), "pine": lambda: pine(c, f, p, n), "star": lambda: star(c, f, p, n),
            "tub": lambda: tub(c, f, p, n), "fur": lambda: fur(c, f, p, n), "holly": lambda: holly(c, f, p, n),
            "berry": lambda: berry(c, f, p, n), "linen": lambda: linen(c, f, p, n),
            "velvet_wing": lambda: velvet_wing(c, f, p, n), "tartan": lambda: tartan(c, f, p, n),
            "velvet_back": lambda: velvet_back(c, f, p, n), "pine_core": lambda: pine_core(c, f, p, n)}[z]()


def face_dims(c, f):
    d = [c.to[j] - c.frm[j] for j in range(3)]
    return (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))


def build_atlas(m):
    keys = {}
    for i, c in enumerate(m.cubes):
        for f in FACES:
            w, h = face_dims(c, f)
            if w < 1e-6 or h < 1e-6 or b4.hidden(c, f):
                continue
            keys[(i, f)] = (c.name, f, max(1, round(w)), max(1, round(h)), c.mat)
    b4.SIZE = 512
    positions, used, height = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    img = np.zeros((height, 512, 4), np.uint8)
    filled = np.zeros((height, 512), bool)
    for (ci, f), key in keys.items():
        x, y, w, h = positions[key]
        cube = m.cubes[ci]
        point, n = l5.face_frame(cube, f)
        patch = np.zeros((h, w, 4), np.uint8)
        for ty in range(h):
            for tx in range(w):
                patch[ty, tx] = paint(cube, f, point((tx + 0.5) / w, (ty + 0.5) / h), n)
        img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(patch, ((1, 1), (1, 1), (0, 0)), mode="edge")
        filled[y - 1:y + h + 1, x - 1:x + w + 1] = True
    return Image.fromarray(l5.bleed(img, filled), "RGBA"), keys, positions, height


# ==== render ==============================================================================================================

VIEWS = [
    {"name": "room", "location": (3.6, 4.6, 2.6), "target": (-0.4, -0.6, 0.9), "scale": 7.2, "player": False,
     "lens": 32},
    {"name": "room_eye", "location": (1.4, 3.8, 1.62), "target": (-0.4, -0.6, 0.8), "scale": 6, "player": False,
     "lens": 28},
    {"name": "armchair", "location": (1.9, 2.4, 1.9), "target": (0, -0.5, 0.95), "scale": 2.6, "player": False},
    {"name": "present", "location": (2.3, 1.3, 1.0), "target": (1.38, 0.25, 0.4), "scale": 1.15, "player": False},
    {"name": "tree", "location": (0.4, 4.2, 2.3), "target": (-1.87, -1.0, 1.45), "scale": 3.6, "player": False},
    {"name": "tree_close", "location": (-0.6, 1.6, 1.3), "target": (-1.87, -1.0, 1.1), "scale": 1.6, "player": False},
]


def render(m, bb, atlas_path, out):
    out.mkdir(parents=True, exist_ok=True)
    boxes = [{"corners": c.corners().tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING,
              "uv": bb["elements"][i]["faces"]} for i, c in enumerate(m.cubes)]
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes, "views": VIEWS,
                               "player_at": (2.4, -1.2)}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = scene()
    atlas, keys, positions, height = build_atlas(m)
    path = OUT / "f1_atlas.png"
    atlas.save(path)
    gpath = OUT / "f1_atlas_grey.png"
    grey(atlas).save(gpath)
    a4.GLOWING = GLOWING
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
    render(m, bb, path, OUT / "colour")
    render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Christmas set, F1 (round 3): the style lock (three hero pieces beside vanilla)", VIEWS,
                    name="sheet.png")
    sizes = {}
    for prefix in ("chair_", "gift_", "tree_"):
        pts = np.vstack([c.corners() for c in m.cubes if c.name.startswith(prefix)])
        sizes[prefix[:-1]] = [round(float(v) / 16, 2) for v in pts.max(0) - pts.min(0)]
    print("sizes (blocks)", sizes, "cubes", {k: sum(1 for c in m.cubes if c.name.startswith(k)) for k in
                                             ("chair_", "gift_", "tree_")})


if __name__ == "__main__":
    main()
