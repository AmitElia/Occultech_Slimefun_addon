"""Christmas set, F5: the sleigh (plan: docs/art/furniture/christmas/plan.md).

On F1's approved look, at 16 texels a block, staged on a vanilla snow floor:
- gold runners along both sides, curling up at the front in a swan neck (segments turned about x in 22.5 degree
  steps), joined to the body by gold posts;
- a red lacquer body: a floor, side panels that step up towards the back, a back wall, and a dash rising straight
  then leaning forward (to 135 degrees; a flatter last step read as a plank) at the front; gold trim along the top edges, gold pinstripes and scrolls on the outer sides;
- two seats: green velvet benches, tufted with gold buttons, the front one with its own backrest, the back one
  against the back wall's tufted panel; a tartan blanket draped over the back seat and its side.

The front is -z (it faces the way the player places it). Seats for Nexo (F7): two, front and back.
Within Nexo's item model limits: -16..32 units each way (2.4 x 1.3 blocks here), single-axis turns in 22.5 steps.

Writes docs/art/furniture/christmas/f5_sled/. Run from the repository root: python tools/art/xmas/f5_sled.py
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

OUT = ROOT / "docs/art/furniture/christmas/f5_sled"
f1.RAMPS["velvet"] = [(10, 34, 34), (16, 56, 42), (24, 82, 52), (40, 108, 60), (72, 140, 76), (124, 174, 108)]
f1.RAMPS["lacquer"] = [(64, 8, 26), (112, 14, 32), (164, 24, 38), (208, 46, 48), (240, 104, 92), (255, 168, 150)]
SEATS = {"front": 8.5 / 16, "back": 9.5 / 16}


def plate_along(g, name, start, angle, length, width, thick, mat):
    """A plate in the y-z plane leaving `start` (z, y) at `angle` degrees from +z towards +y, `width` across x."""
    a = math.radians(angle)
    zc = start[0] + math.cos(a) * length / 2
    yc = start[1] + math.sin(a) * length / 2
    rx = -angle                                                # turns the plate's +z axis onto (cos a, sin a)
    g.box(name, (0, yc, zc), (width, thick, length), mat, rotation=(rx, 0, 0))
    return start[0] + math.cos(a) * length, start[1] + math.sin(a) * length


def sled(m):
    g = m.group("sled", (0, 0, 0))
    # runners, gold, one each side
    for sx in (-1, 1):
        x = sx * 8.5
        r = m.group(f"runner{sx}", (x, 0, 0))
        r.box(f"run_bar{sx}", (x, 0.9, 1.5), (1.6, 1.8, 31), "gold")
        cz, cy, rad = -14.0, 6.5, 5.6                          # the swan neck: an arc up from the bar's front end
        for k, mid in enumerate((270 - 22.5 * i for i in range(0, 9))):   # 270: on the bar; 90: back to the dash
            t = math.radians(mid)
            seg = 2 * rad * math.sin(math.radians(11.25)) + 0.9
            r.box(f"run_curl{sx}_{k}", (x, cy + rad * math.sin(t), cz + rad * math.cos(t)), (1.6, 1.6, seg), "gold",
                  rotation=(-(mid + 90), 0, 0))
        for i, z in enumerate((-10, 2, 13)):
            r.box(f"run_post{sx}_{i}", (x * 0.94, 3.0, z), (1.2, 2.6, 1.2), "gold")
    # the body
    g.box("body_floor", (0, 4.6, 2), (17.6, 1.6, 28), "lacquer")
    for sx in (-1, 1):
        g.box(f"body_side_front{sx}", (sx * 8.8, 8.4, -5), (1.6, 6, 14), "lacquer")
        g.box(f"body_side_back{sx}", (sx * 8.8, 10.0, 9), (1.6, 9.2, 14), "lacquer")
        g.box(f"body_trim_front{sx}", (sx * 8.8, 11.6, -5), (2.0, 0.8, 14.2), "gold")
        g.box(f"body_trim_back{sx}", (sx * 8.8, 15.0, 9), (2.0, 0.8, 14.2), "gold")
        g.box(f"body_trim_step{sx}", (sx * 8.8, 13.3, 2.1), (2.0, 4.2, 0.8), "gold")
    g.box("body_back", (0, 11.2, 16.4), (19.2, 13.6, 1.6), "lacquer")
    g.box("body_back_trim", (0, 18.3, 16.4), (19.6, 0.8, 2.0), "gold")
    # the dash: up from the floor's front, leaning forward and curling
    start = (-12.0, 5.2)
    for k, ang in enumerate((90, 90, 112.5, 135)):
        start = plate_along(g, f"body_dash{k}", start, ang, 4.2, 17.6, 1.6, "lacquer")
    g.box("body_dash_trim", (0, start[1], start[0]), (18.2, 0.9, 1.4), "gold")
    # seats: green velvet
    g.box("seat_front", (0, 7.0, -6.5), (15.6, 3, 7), "velvet_tuft")
    g.box("seat_front_back", (0, 10.4, -2.2), (15.6, 8.4, 1.8), "velvet_back")
    g.box("seat_rear", (0, 7.5, 11.0), (15.6, 4, 8), "velvet_tuft")
    g.box("seat_rear_back", (0, 12.6, 15.0), (15.6, 8.4, 1.0), "velvet_back")
    # a tartan blanket over the back seat and down its right side
    g.box("blanket_top", (1.5, 9.7, 9.5), (12.6, 0.5, 6.4), "tartan")
    g.box("blanket_drop", (8.1, 7.4, 9.5), (0.5, 5, 6.4), "tartan")
    # a holly sprig on the dash front
    g.box("dash_holly_a", (-1.4, 13.4, -16.1), (3, 1.2, 0.4), "holly", rotation=(0, 0, 22.5))
    g.box("dash_holly_b", (1.4, 13.4, -16.1), (3, 1.2, 0.4), "holly", rotation=(0, 0, -22.5))
    for i, (bx, by) in enumerate(((-0.6, 13.2), (0.6, 13.2), (0, 14.1))):
        g.box(f"dash_berry{i}", (bx, by, -16.4), (1, 1, 0.6), "berry")


def room(m):
    g = m.group("room", (0, 0, 0))
    g.box("v_floor", (0, -2, 0), (112, 4, 96), "v_snow")
    g.box("v_logs", (40, 8, 34), (16, 16, 16), "v_spruce_log")
    g.box("v_logs2", (40, 24, 34), (16, 16, 16), "v_spruce_log")


def scene():
    m = Model("xmas_f5")
    room(m)
    sled(m)
    return m


# ==== paint ===============================================================================================================

SCROLL = []


def lacquer(c, f, p, n):
    """Red lacquer: lit from above with a glossy band, gold pinstripes inset on the outer sides, a gold scroll pair."""
    a, b = f1.local(c, f, p)
    w, h = f1.size(c, f)
    x = f1.light(n, 0.5, 0.3)
    if f == "down":
        return f1.rgba(f1.ramp("lacquer", 0.2))
    side = f in ("north", "south", "east", "west")
    if side:
        x += 0.12 * (1 - b / max(h, 1))
        if 0.18 < b / max(h, 1) < 0.32:
            x += 0.12                                        # the gloss
        if b > h - 1:
            x -= 0.12
    centre = c.corners().mean(0)
    outer = side and ((f in ("east", "west") and n[0] * centre[0] > 0) or (f == "south" and centre[2] > 10)
                      or (f == "north" and "dash" in c.name))
    if outer and w > 6 and h > 4:
        ai, bi = math.floor(a), math.floor(b)
        inset = min(ai, bi, math.floor(w) - 1 - ai, math.floor(h) - 1 - bi)
        if inset == 1:
            return f1.rgba(f1.ramp("gold", 0.6 + 0.2 * float(n @ f1.LIGHT)))
        if w >= 12 and h >= 5:                              # two facing C-scrolls
            for cxf, s in ((0.32, 1), (0.68, -1)):
                cxp, cyp = w * cxf, h * 0.5
                rad = min(h * 0.28, 2.6)
                d = math.hypot(ai + 0.5 - cxp, bi + 0.5 - cyp)
                if abs(d - rad) < 0.55 and (ai + 0.5 - cxp) * s < rad * 0.4:
                    return f1.rgba(f1.ramp("gold", 0.66))
                if d < 0.7:
                    return f1.rgba(f1.ramp("gold", 0.8))
    x += 0.03 * (f1.hash01(p[0], p[1], p[2], 41) - 0.5)
    return f1.rgba(f1.ramp("lacquer", x))


BASE_PAINT = f1.paint
VANILLA_NAMES = {"v_snow": "snow", "v_spruce_log": "spruce_log"}


def paint(c, f, p, n):
    if c.mat == "lacquer":
        return lacquer(c, f, p, n)
    if c.mat in VANILLA_NAMES:
        u, v = f1.face_uv(f, p)
        name = VANILLA_NAMES[c.mat]
        if name == "spruce_log" and f in ("up", "down"):
            name = "spruce_log_top"
        return tuple(int(t) for t in f1.vanilla(name)[v, u])
    return BASE_PAINT(c, f, p, n)


f1.paint = paint
f1.GLOWING = ()

# Blender: (x, -z, y) / 16; the sleigh's front (-z) faces Blender +y.
VIEWS = [
    {"name": "hero", "location": (2.4, 3.2, 1.9), "target": (0, -0.1, 0.55), "scale": 3.0, "player": False},
    {"name": "side", "location": (6, 0.1, 0.7), "target": (0, 0.1, 0.6), "scale": 3.0, "player": False},
    {"name": "back", "location": (-2.4, -3.2, 2.1), "target": (0, -0.1, 0.55), "scale": 3.0, "player": False},
    {"name": "above", "location": (1.6, 1.4, 6), "target": (0, 0, 0.5), "scale": 3.0, "player": False},
    {"name": "seats", "location": (1.6, 1.4, 2.2), "target": (0, -0.25, 0.5), "scale": 1.8, "player": False},
    {"name": "scale", "location": (3.4, 4.2, 2.4), "target": (-0.4, -0.1, 0.7), "scale": 5.2, "player": True},
]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    m = scene()
    atlas, keys, positions, height = f1.build_atlas(m)
    path = OUT / "f5_atlas.png"
    atlas.save(path)
    a4.GLOWING = ()
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, 512, height, ((0, 0, 0), (1, 1, 1)))
    f1.VIEWS = VIEWS
    f1.render(m, bb, path, OUT / "colour")
    gpath = OUT / "f5_atlas_grey.png"
    grey(atlas).save(gpath)
    f1.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Christmas set, F5: the sleigh", VIEWS, name="sheet.png")
    pts = np.vstack([c.corners() for c in m.cubes if not c.mat.startswith("v_")])
    lo, hi = pts.min(0), pts.max(0)
    print("size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "bounds (units)", lo.round(1), hi.round(1),
          "cubes", sum(1 for c in m.cubes if not c.mat.startswith("v_")))


if __name__ == "__main__":
    main()
