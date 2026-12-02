"""Christmas set, F3: greenery and lights (plan: docs/art/furniture/christmas/plan.md).

On F1's approved look (its painters, ramps and leaf style), at 16 texels a block:
- garland, modular, for the top of a wall: straight (one block, tiles end to end), corner (an L round a wall corner),
  end (half a block, finished with a red velvet bow); each plain or lit (bulbs along its front);
- wreath: a ring of pine on the wall with a red velvet bow, holly berries and gold baubles;
- string lights: two blocks of dark wire swagging (one-axis 22.5 degree segments) with a bulb every 4 texels;
- the tree (F1's) with its lights twinkling.

Leaves are needle clumps lit top-left with see-through holes and ragged edges over a dark core, like F1's tree. The
garland's ends stay solid along its length so straight pieces tile without gaps.

The twinkle: in the pack every lit piece's texture is an animated texture (three frames stacked, `.mcmeta`
frametime 8): the bulb colours take turns dimming. The client draws it, at no server cost. Here the three frames are
rendered and made into GIFs.

Writes docs/art/furniture/christmas/f3_greenery/. Run from the repository root: python tools/art/xmas/f3_greenery.py
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import Model  # noqa: E402
from bosses import archevoker_s4 as a4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import f1_style as f1  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f3_greenery"
WALL_Z = 48.0                                   # the back wall's front face
SIDE_X = -56.0                                  # the side wall's face (for the corner piece)
FRAMES = 3
FRAME = 0
BULB_COLOURS = [(255, 80, 72), (255, 214, 90), (100, 214, 255), (130, 255, 130), (255, 130, 220)]
F1_BULBS = list(f1.BULBS)


def dim(col):
    return tuple(int(v * 0.28 + 18) for v in col)


def bulb_colour(k):
    return dim(BULB_COLOURS[k]) if (k + FRAME) % FRAMES == 0 else BULB_COLOURS[k]


# ==== the pieces =========================================================================================================

def leafy(g, core, name, centre, size, rot=(0, 0, 0)):
    g.box(name, centre, size, "garland", rotation=rot)
    inner = tuple(max(0.5, s - 1.6) for s in size)
    long_axis = int(np.argmax(size))
    inner = list(inner)
    inner[long_axis] = size[long_axis]                     # the core runs the whole length, so joints stay closed
    core.box(name + "_core", centre, tuple(inner), "pine_core", rotation=rot)


def bulbs_along(g, name, x0, x1, y, z, start=0):
    k = start
    x = x0
    while x <= x1 + 1e-6:
        g.box(f"{name}_cap{k}", (x, y + 0.2, z), (0.9, 0.6, 0.9), "cap")
        g.box(f"{name}_bulb{k}", (x, y - 0.8, z), (1.1, 1.6, 1.1), f"bulb{k % len(BULB_COLOURS)}")
        x += 4
        k += 1


def garland_straight(m, x0, y, lit):
    g = m.group(f"garland_{x0}", (x0, y, WALL_Z))
    core = g.group(f"garland_{x0}_core", (x0, y, WALL_Z))
    z = WALL_Z - 2.2
    leafy(g, core, f"garland{x0}", (x0, y, z), (16, 6, 5))
    for i, dx in enumerate((-5.5, -1.5, 2.5, 6)):          # sprigs hanging below, and a few standing proud of the front
        leafy(g, core, f"garland{x0}_sprig{i}", (x0 + dx, y - 3.6, z - 0.6), (3, 2.4, 3))
    for i, dx in enumerate((-4, 3)):
        leafy(g, core, f"garland{x0}_tuft{i}", (x0 + dx, y + 0.6, z - 2.6), (4, 3.6, 1.6))
    if lit:
        bulbs_along(g, f"garland{x0}", x0 - 6, x0 + 6, y - 3.0, z - 2.9, start=x0 // 4)


def garland_end(m, x0, y, lit, side=1):
    """A block of garland ending in a red velvet bow. `x0` is the block's centre; the leaves run from the block's edge
    at -side*x (where it joins the next piece) to the bow at +side*x, so a run closes with no gap. side=1 puts the bow
    at +x (the viewer's left on a wall piece: the run's left end), side=-1 at -x (the right end)."""
    g = m.group(f"garlandend_{x0}_{side}", (x0, y, WALL_Z))
    core = g.group(f"garlandend_{x0}_{side}_core", (x0, y, WALL_Z))
    z = WALL_Z - 2.2
    leafy(g, core, f"gend{x0}", (x0 - side * 2.5, y, z), (11, 6, 5))
    for i, dx in enumerate((-5.5, -1.5)):                  # the straight piece's sprigs and a tuft, so the join matches
        leafy(g, core, f"gend{x0}_sprig{i}", (x0 + side * dx, y - 3.6, z - 0.6), (3, 2.4, 3))
    leafy(g, core, f"gend{x0}_tuft0", (x0 - side * 4, y + 0.6, z - 2.6), (4, 3.6, 1.6))
    bx = x0 + side * 4.5
    g.box(f"gend{x0}_knot", (bx, y, z - 2.4), (2, 2, 1.4), "velvet_plain")
    for s in (-1, 1):
        g.box(f"gend{x0}_loop{s}", (bx + s * 1.9, y + 0.9, z - 2.4), (3, 2.2, 1.2), "velvet_plain",
              rotation=(0, 0, -22.5 * s))
        g.box(f"gend{x0}_tail{s}", (bx + s * 1.0, y - 2.6, z - 2.3), (1.4, 3.4, 0.8), "velvet_plain",
              rotation=(0, 0, 22.5 * s))
    if lit:                                                # same 4-texel spacing as the straight piece, across the join
        for k, dx in enumerate((-6, -2)):
            bulbs_along(g, f"gend{x0}_{k}", x0 + side * dx, x0 + side * dx, y - 3.0, z - 2.9, start=3 + k)


def garland_corner(m, y, lit, side=1, side_x=SIDE_X):
    """An inside corner: an arm along the back wall and one along the side wall, each filling its half of the block to
    the edge where the next piece joins. side=1: the side wall at -x (the viewer's right on a wall piece); side=-1: at
    +x (the viewer's left). `side_x` is the side wall's face."""
    cx = side_x + side * 8                                 # the corner block's centre
    z = WALL_Z - 2.2
    g = m.group(f"garlandcorner_{side}", (cx, y, WALL_Z))
    core = g.group(f"garlandcorner_{side}_core", (cx, y, WALL_Z))
    leafy(g, core, "gcorner_x", (cx, y, z), (16, 6, 5))                          # along the back wall, edge to edge
    ax = side_x + side * 2.2                                                     # along the side wall, to the front
    leafy(g, core, "gcorner_z", (ax, y, WALL_Z - 4.7 - 5.65), (5, 6, 11.3))
    for i, dx in enumerate((-1.5, 2.5, 6)):
        leafy(g, core, f"gcorner_sprig{i}", (cx + side * dx, y - 3.6, z - 0.6), (3, 2.4, 3))
    for i, dz in enumerate((-9, -13.5)):
        leafy(g, core, f"gcorner_zsprig{i}", (ax + side * 0.6, y - 3.6, WALL_Z + dz), (3, 2.4, 3))
    if lit:
        for k, dx in enumerate((-2, 2, 6)):
            bulbs_along(g, f"gcorner{k}", cx + side * dx, cx + side * dx, y - 3.0, z - 2.9, start=k)
        for k, dz in enumerate((-10, -14)):                                      # down the side wall arm
            g.box(f"gcorner_zcap{k}", (side_x + side * 5.1, y - 2.8, WALL_Z + dz), (0.9, 0.6, 0.9), "cap")
            g.box(f"gcorner_zbulb{k}", (side_x + side * 5.1, y - 3.8, WALL_Z + dz), (1.1, 1.6, 1.1),
                  f"bulb{(k + 3) % len(BULB_COLOURS)}")


def wreath(m, x0, y):
    g = m.group("wreath", (x0, y, WALL_Z))
    core = g.group("wreath_core", (x0, y, WALL_Z))
    z = WALL_Z - 1.6
    for k in range(16):                                    # 16 pieces in 22.5 degree steps: a round ring, no notches
        th = math.radians(22.5 * k)
        c = (x0 + 6 * math.cos(th), y + 6 * math.sin(th), z)
        leafy(g, core, f"wreath{k}", c, (3.0, 3.6, 3.2), rot=(0, 0, 22.5 * k + 90))
    for k, th in enumerate((40, 100, 160, 210, 330)):        # berries and gold baubles round the ring
        t = math.radians(th)
        cx, cy = x0 + 6 * math.cos(t), y + 6 * math.sin(t)
        if k % 2 == 0:
            for i, (dx, dy) in enumerate(((-0.6, 0), (0.6, 0), (0, 0.9))):
                g.box(f"wreath_berry{k}_{i}", (cx + dx, cy + dy, z - 1.9), (1, 1, 1), "berry")
        else:
            g.box(f"wreath_bauble{k}", (cx, cy, z - 1.9), (1.6, 1.6, 1.6), "gold")
    by = y - 6
    g.box("wreath_knot", (x0, by, z - 2.2), (2, 2, 1.6), "velvet_plain")
    for s in (-1, 1):
        g.box(f"wreath_loop{s}", (x0 + s * 2.0, by + 0.8, z - 2.2), (3.2, 2.4, 1.3), "velvet_plain",
              rotation=(0, 0, -22.5 * s))
        g.box(f"wreath_tail{s}", (x0 + s * 1.1, by - 2.8, z - 2.1), (1.4, 3.8, 0.8), "velvet_plain",
              rotation=(0, 0, 22.5 * s))


def string_lights(m, x0, y):
    """Two blocks of wire: down 22.5 degrees, level, level, up 22.5 degrees; a bulb every 4 texels."""
    g = m.group("string", (x0, y, WALL_Z))
    z = WALL_Z - 0.6
    drop = 8 * math.tan(math.radians(22.5))
    pts = [(x0, y), (x0 + 8, y - drop), (x0 + 24, y - drop), (x0 + 32, y)]
    for i, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
        length = math.hypot(xb - xa, yb - ya)
        ang = math.degrees(math.atan2(yb - ya, xb - xa))
        g.box(f"string_wire{i}", ((xa + xb) / 2, (ya + yb) / 2, z), (length + 0.4, 0.4, 0.4), "wire", rotation=(0, 0, ang))
    for k, x in enumerate(range(int(x0) + 2, int(x0) + 31, 4)):
        if x < x0 + 8:
            wy = y - drop * (x - x0) / 8
        elif x > x0 + 24:
            wy = y - drop * (x0 + 32 - x) / 8
        else:
            wy = y - drop
        g.box(f"string_cap{k}", (x, wy - 0.5, z), (0.9, 0.6, 0.9), "cap")
        g.box(f"string_bulb{k}", (x, wy - 1.5, z), (1.1, 1.6, 1.1), f"bulb{k % len(BULB_COLOURS)}")


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (-4, -2, 8), (120, 4, 88), "v_oak_planks")
    g.box("v_wall", (-4, 28, WALL_Z + 2), (120, 56, 4), "v_spruce_planks")
    g.box("v_side", (SIDE_X - 2, 28, 8), (4, 56, 84), "v_spruce_planks")


def scene():
    m = Model("xmas_f3")
    room(m)
    garland_corner(m, 44, lit=True)
    garland_straight(m, -32, 44, lit=True)
    garland_straight(m, -16, 44, lit=False)
    garland_straight(m, 0, 44, lit=True)
    garland_end(m, 16, 44, lit=False)
    wreath(m, -24, 26)
    string_lights(m, 0, 24)
    f1.tree(m, (38, 20))
    return m


# ==== paint ===============================================================================================================

def garland_leaves(c, f, p, n):
    """Needle clumps (3 x 3, staggered, lit top-left), see-through holes, ragged top and bottom edges. Along the length
    the ends stay solid, so straight pieces tile."""
    a, b = f1.local(c, f, p)
    w, h = f1.size(c, f)
    ai, bi = math.floor(a), math.floor(b)
    j = bi % 3
    i = (ai + (1 if (bi // 3) % 2 else 0)) % 3
    x = 0.42 + 0.24 * float(n @ f1.LIGHT)
    if (i, j) == (0, 0):
        x += 0.24
    elif (i, j) in ((1, 0), (0, 1)):
        x += 0.12
    elif (i, j) == (2, 2):
        x -= 0.24
    elif i == 2 or j == 2:
        x -= 0.1
    x += 0.05 * (f1.hash01(ai // 3, bi // 3, len(c.name)) - 0.5)
    if f == "down":
        x -= 0.12
    t = (math.floor(p[0]), math.floor(p[1]), math.floor(p[2]), len(f))
    lit = (i, j) == (0, 0)
    cut = (not lit and f1.hash01(*t) < 0.2) or ((b < 1 or b > h - 1) and f1.hash01(*t, 3) < 0.45)
    if f in ("east", "west") and "sprig" not in c.name and "wreath" not in c.name:
        cut = cut and not (a < 1 or a > w - 1)
    return (0, 0, 0, 0) if cut else f1.rgba(f1.ramp("pine", x))


def wire(c, f, p, n):
    return f1.rgba(f1.ramp("pine", 0.14 + 0.1 * float(n @ f1.LIGHT)))


def cap(c, f, p, n):
    return f1.rgba(f1.ramp("pine", 0.2 + 0.12 * float(n @ f1.LIGHT)))


def bulb(c, f, p, n, k):
    col = np.array(bulb_colour(k), float)
    a, b = f1.local(c, f, p)
    if b < 0.8 and a < 0.8:
        col = col * 0.6 + 255 * 0.4                         # a glint
    return f1.rgba(col)


BASE_PAINT = f1.paint


def paint(c, f, p, n):
    if c.mat == "garland":
        return garland_leaves(c, f, p, n)
    if c.mat == "wire":
        return wire(c, f, p, n)
    if c.mat == "cap":
        return cap(c, f, p, n)
    if c.mat.startswith("bulb"):
        return bulb(c, f, p, n, int(c.mat[4:]))
    return BASE_PAINT(c, f, p, n)


f1.paint = paint
f1.GLOWING = ("star",) + tuple(f"bulb{k}" for k in range(len(BULB_COLOURS)))


# ==== render ==============================================================================================================

# Blender coordinates (blocks, z up): Blockbench (x, y, z) -> (x, -z, y) / 16; the back wall is at Blender y -3.
VIEWS = [
    {"name": "wall", "location": (0.4, 4.6, 2.0), "target": (-0.4, -2.6, 1.9), "scale": 7, "player": False, "lens": 24},
    {"name": "garland", "location": (-1.0, 0.7, 2.7), "target": (-1.5, -2.85, 2.7), "scale": 2.8, "player": False},
    {"name": "corner", "location": (-1.6, 0.3, 2.6), "target": (-3.2, -2.75, 2.7), "scale": 2.0, "player": False},
    {"name": "wreath", "location": (-1.1, -0.4, 1.7), "target": (-1.5, -2.85, 1.55), "scale": 1.5, "player": False},
    {"name": "string", "location": (1.5, -0.3, 1.5), "target": (1.0, -2.9, 1.35), "scale": 2.5, "player": False},
    {"name": "tree", "location": (0.9, 2.7, 1.9), "target": (2.4, -1.25, 1.45), "scale": 3.4, "player": False},
]
GIF_VIEWS = [v for v in VIEWS if v["name"] in ("wall", "tree", "string")]


def render_frame(frame, views, out, grey_too=False):
    global FRAME
    FRAME = frame
    f1.BULBS = [dim(c) if (k + frame) % FRAMES == 0 else c for k, c in enumerate(F1_BULBS)]
    m = scene()
    atlas, keys, positions, height = f1.build_atlas(m)
    path = out / f"atlas_{frame}.png"
    atlas.save(path)
    a4.GLOWING = f1.GLOWING
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
    f1.VIEWS = views
    f1.render(m, bb, path, out / f"frame{frame}")
    if grey_too:
        gpath = out / "atlas_grey.png"
        grey(atlas).save(gpath)
        f1.render(m, bb, gpath, out / "grey")
    return m


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    m = render_frame(0, VIEWS, OUT, grey_too=True)
    for k in range(1, FRAMES):
        render_frame(k, GIF_VIEWS, OUT)
    shutil.copytree(OUT / "frame0", OUT / "colour")
    a4.review_sheet(OUT, "Christmas set, F3: greenery and lights", VIEWS, rows=(("colour", "colour"), ("grey", "grey")),
                    name="sheet.png")
    for v in GIF_VIEWS:
        frames = [Image.open(OUT / f"frame{k}" / f"{v['name']}.png").convert("RGB").resize((800, 600), Image.LANCZOS)
                  for k in range(FRAMES)]
        pal = [fr.quantize(colors=200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
        pal[0].save(OUT / f"twinkle_{v['name']}.gif", save_all=True, append_images=pal[1:], duration=400, loop=0)
    for k in range(FRAMES):
        (OUT / f"atlas_{k}.png").unlink()
    sizes = {}
    for prefix in ("garland-6", "gend", "gcorner", "wreath", "string"):
        pts = np.vstack([c.corners() for c in m.cubes if c.name.startswith(prefix)])
        sizes[prefix] = [round(float(v) / 16, 2) for v in pts.max(0) - pts.min(0)]
    print("sizes (blocks)", sizes)


if __name__ == "__main__":
    main()
