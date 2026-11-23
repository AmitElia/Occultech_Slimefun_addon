"""GT convertible, session 1 take 2: take A with a curved hood and deck (plan: docs/art/mounts/gt/plan.md).

The user picked A and found it too blocky, the hood above all ("in the real car there is some curve"). So the top of
the front clip and of the deck is now a surface, not slabs:
- H(x, z): the hood line along the car, a crown across it (a raised centre dome), fenders swelling over the front
  wheels, and shoulders rolling off toward the sides;
- laid as a grid of small panels, each tilted to the plane through its four corners, so neighbours meet without
  steps (a faceted curve, like a low-poly surface);
- the volume under it filled to the shoulder line; the nose's leading edge and the tail's trailing edge curve down;
- the nose face and the bumper corners are three facets in plan, not a flat front.

Everything else (cabin, seats, details) is take A's (gt_concepts.py). The livery waits for the paint sessions.

Run from the repository root: python tools/art/mounts/gt_take2.py [quick]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import fbox  # noqa: E402
import gt_concepts as gc  # noqa: E402
import racer_concepts as rc  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s1_take2"
P, U = gc.P, gc.U
S = gc.SPECS["A"]
K = S["h"] / 1.353
WB, HW, R = S["wb"], S["hw"], S["dia"] / 2
ZF, ZR = -WB / 2, WB / 2
ZNOSE, ZTAIL = ZF - S["L_front"], ZR + S["L_rear"]
CAB0, CAB1 = -0.30, 1.50
BELT = 0.94 * K
DECK = BELT + 0.05
BOTTOM = 0.13
Y_ARCH = 2 * R + 0.025
ARCH = R + 0.035
ARCH_F = R + 0.07                              # the front arches: room for the tyres at full lock
WELL = 0.40                                    # the front wheel wells: the core is this narrow there (half width)


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def interp(pts, z):
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            return y0 + (y1 - y0) * smooth((z - z0) / (z1 - z0)) if z1 > z0 else y0
    return pts[0][1] if z < pts[0][0] else pts[-1][1]


HOOD_LINE = [(ZNOSE, 0.62 * K), (ZNOSE + 0.18, 0.72 * K), (ZF, 0.88 * K), (-0.9, 0.90 * K), (CAB0, BELT + 0.02)]
DECK_LINE = [(CAB1, DECK), (ZR, DECK + 0.012), (ZTAIL - 0.22, DECK - 0.015), (ZTAIL, DECK - 0.15)]


def crown(x, dome=True):
    """The cross-section added to the side line: a raised centre dome, ridges over the wheels, the shoulders rolling
    off. Only x: with the height = line(z) + crown(x), every grid panel is an exact plane and neighbours share edges."""
    ax = abs(x)
    h = 0.0
    if dome:
        h += 0.045 * max(0.0, 1 - (ax / 0.36) ** 2)                      # the power dome
    h += 0.035 * math.exp(-((ax - 0.70) / 0.12) ** 2)                    # the fender ridge
    h -= 0.06 * smooth((ax - 0.80) / (HW - 0.80))                       # the shoulder rolls off
    return h


def hood_h(x, z):
    return interp(HOOD_LINE, z) + crown(x)


def deck_h(x, z):
    return interp(DECK_LINE, z) + crown(x, dome=False)


XS = [-HW, -0.90, -0.82, -0.70, -0.56, -0.36, -0.18, 0.0, 0.18, 0.36, 0.56, 0.70, 0.82, 0.90, HW]


def surface(g, name, fn, zs, mat, t=0.07):
    """Panels over the grid XS x zs, each a box whose top is the (exact) plane through its four corners."""
    n = 0
    for j in range(len(zs) - 1):
        for i in range(len(XS) - 1):
            x0, x1, z0, z1 = XS[i], XS[i + 1], zs[j], zs[j + 1]
            c = [np.array([x, fn(x, z), z]) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            centre = sum(c) / 4
            e1 = c[3] - c[0]                                           # along the car
            e2 = c[1] - c[0]                                           # across
            length, width = np.linalg.norm(e1), np.linalg.norm(e2)
            e1, e2 = e1 / length, e2 / width
            up = np.cross(e1, e2)
            if up[1] < 0:
                up = -up
            fbox(g, f"{name}{n}", P(*(centre - up * t / 2)), e2, e1, (width * U + 0.05, length * U + 0.05, t * U), mat)
            n += 1


def body(g, s, k):
    paint = s["paint"]
    core_hw = s["track"] - s["tw"] / 2 - 0.03
    for nm, z0, z1, w in (("core_front", ZNOSE + 0.22, ZF - ARCH_F, core_hw), ("core_well", ZF - ARCH_F, ZF + ARCH_F, WELL),
                          ("core", ZF + ARCH_F, ZTAIL - 0.2, core_hw)):
        g.box(nm, tuple(P(0, (BOTTOM + Y_ARCH) / 2, (z0 + z1) / 2)), (2 * w * U, (Y_ARCH - BOTTOM) * U, (z1 - z0) * U),
              paint)
    for sd in (-1, 1):
        xo = sd * (core_hw + HW) / 2
        for nm, z0, z1 in (("mid", ZF + ARCH_F, ZR - ARCH),
                           ("rear", ZR + ARCH, ZTAIL - 0.26)):
            g.box(f"side_{nm}{sd}", tuple(P(xo, (BOTTOM + 0.06 + Y_ARCH) / 2, (z0 + z1) / 2)),
                  ((HW - core_hw) * U, (Y_ARCH - BOTTOM - 0.06) * U, (z1 - z0) * U), paint)
            g.box(f"sill_{nm}{sd}", tuple(P(sd * (HW - 0.05 + core_hw) / 2, BOTTOM + 0.03, (z0 + z1) / 2)),
                  ((HW - 0.05 - core_hw) * U, 0.06 * U, (z1 - z0) * U), "paint_dark")
        # the corners in plan: one 40-degree facet at each end
        for nm, zc, zs_ in (("tail", ZTAIL, -1),):
            a = math.radians(40)
            fbox(g, f"corner_{nm}{sd}", P(sd * (HW - 0.17), (BOTTOM + 0.1 + Y_ARCH) / 2, zc + zs_ * 0.19),
                 (math.cos(a) * sd, 0, zs_ * math.sin(a)), (0, 1, 0), (0.40 * U, (Y_ARCH - BOTTOM - 0.1) * U, 0.2 * U),
                 paint)
        g.box(f"scoop{sd}", tuple(P(sd * (HW + 0.005), 0.40 * k, 0.4)), (0.3, 0.05 * U, 1.6 * U), "trim")
    # under the surfaces: filled up to the shoulder line, full width
    zs_front = [ZNOSE + 0.02, ZNOSE + 0.10, ZNOSE + 0.20, ZNOSE + 0.30, ZNOSE + 0.44, ZF - ARCH_F, ZF + 0.10, -0.95, -0.62, CAB0]
    for j in range(len(zs_front) - 1):
        z0, z1 = zs_front[j], zs_front[j + 1]
        top = min(hood_h(HW, z0), hood_h(HW, z1)) - 0.02
        floor = BOTTOM + 0.06 if z1 <= ZF - ARCH_F + 0.01 else Y_ARCH
        # the overhang's sides follow the corner cut-back: narrower toward the nose
        hw = HW - max(0.0, 0.26 - (z0 - ZNOSE) * 0.9) if z1 <= ZF - ARCH_F + 0.01 else HW
        if top > floor:
            g.box(f"front_fill{j}", tuple(P(0, (floor + top) / 2, (z0 + z1) / 2)), (2 * hw * U, (top - floor) * U,
                  (z1 - z0) * U), paint)
    assert all(a < b for a, b in zip(zs_front, zs_front[1:])), zs_front
    surface(g, "hood", hood_h, zs_front, paint)
    zs_back = [CAB1, CAB1 + 0.4, ZR, ZR + 0.45, ZTAIL - 0.22, ZTAIL - 0.02]
    for j in range(len(zs_back) - 1):
        z0, z1 = zs_back[j], zs_back[j + 1]
        top = min(deck_h(HW, z0), deck_h(HW, z1)) - 0.02
        g.box(f"deck_fill{j}", tuple(P(0, (Y_ARCH + top) / 2, (z0 + z1) / 2)), (2 * HW * U, (top - Y_ARCH) * U,
              (z1 - z0) * U), paint)
    surface(g, "deck", deck_h, zs_back, paint)
    # hood vents along the dome's flanks
    for sd in (-1, 1):
        for i, z in enumerate((-1.25, -1.0)):
            g.box(f"hood_vent{sd}{i}", tuple(P(sd * 0.45, hood_h(0.45, z) + 0.004, z)),
                  (s["vent"] * U, 0.4, 0.18 * U), "grille")
    # the nose face, three facets, sloped back at the top
    for i, (x, yaw, w) in enumerate(((0.0, 0, 2 * (HW - 0.42)), (-(HW - 0.30), -25, 0.3), ((HW - 0.30), 25, 0.3))):
        a = math.radians(yaw)
        fbox(g, f"nose{i}", P(x, (BOTTOM + 0.08 + 0.62 * k) / 2, ZNOSE + 0.07 + abs(math.sin(a)) * 0.05),
             (math.cos(a), 0, math.sin(a)), (0, 1, 0.25), (w * U, (0.62 * k - BOTTOM - 0.06) * U, 0.18 * U), paint)
    # doors: walls up to the belt, their tops rounded with a bevel
    door = [(CAB0, BELT), (CAB1, BELT + 0.03)]
    for sd in (-1, 1):
        (z0, y0), (z1, y1) = door
        gc.cap(g, f"door{sd}", (0, y0 - gc.BEVEL, z0), (0, y1 - gc.BEVEL, z1), 0.08, y0 - gc.BEVEL - Y_ARCH + 0.02,
               paint, x=sd * (HW - 0.08))
        gc.cap(g, f"door_top{sd}", (0, y0, z0), (0, y1, z1), 0.08 - gc.BEVEL / 2, gc.BEVEL + 0.02, paint,
               x=sd * (HW - 0.08 - gc.BEVEL / 2))
        gc.bevel(g, f"door_edge{sd}", (0, y0, z0), (0, y1, z1), HW, sd, paint)
    fbox(g, "tail", P(0, (0.22 + DECK - 0.15) / 2, ZTAIL - 0.06), (1, 0, 0), (0, 1, -0.15),
         (2 * (HW - 0.36) * U, (DECK - 0.15 - 0.22) * U, 0.12 * U), paint)
    return dict(zf=ZF, zr=ZR, znose=ZNOSE, ztail=ZTAIL, cab0=CAB0, cab1=CAB1, belt=BELT, deck=DECK, bottom=BOTTOM,
                nose_top=0.62 * k, core_hw=core_hw)


def build(m, pose, steer=None):
    s = S
    g = m.group("gt", (0, 0, 0))
    d = body(g, s, K)
    seats = gc.cabin(g, s, d, K)
    gc.front(g, s, d, K)
    gc.rear(g, s, d, K)
    wh = g.group("wheels", (0, 0, 0))
    st = (14.0 if pose == gc.RIDE else 0.0) if steer is None else steer
    for sd in (-1, 1):
        for nm, z, a in (("f", ZF, st), ("r", ZR, 0.0)):
            rc.wheel(wh, f"wheel_{nm}{sd}", P(sd * s["track"], R, z), s["tw"], s["dia"], a)
    if pose == gc.RIDE:
        rg = g.group("riders", (0, 0, 0))
        for i, hips in enumerate(seats):
            sub = rg.group(f"rider{i}", tuple(hips))
            rc.rider(sub, hips)
            for c in [c for c in m.cubes if c.group is sub]:
                c.name = f"r{i}_" + c.name
    return P(0, 1.0, 0.5), seats


def main(args):
    quick = "quick" in args
    v2.PALETTE.update(gc.PALETTE)
    rows = []
    for pose in (gc.PARK,) if quick else (gc.PARK, gc.RIDE):
        m = Model(f"gt_A2_{pose}")
        focus, _ = build(m, pose)
        d = OUT / pose
        if d.exists():
            shutil.rmtree(d)
        vs = gc.views(focus, quick) + ([] if quick else [
            {"name": "hood", "mode": "clay", "camera": "persp", "yaw": 15, "height": 1.9, "dist": 4.2, "lens": 35,
             "target": [float(v) for v in P(0, 0.8, -1.6)], "player": False}])
        v2.run_blender(m.render_json(v2.PALETTE), d, vs)
        lo, hi = m.bounds()
        print(pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
        rows.append((pose, [v["name"] for v in vs]))
    labels = dict(gc.LABELS, hood="the hood, close (clay)")
    tw, th, pad, top = 400, 300, 10, 56
    ncol = max(len(r[1]) for r in rows)
    img = Image.new("RGB", (pad + ncol * (tw + pad), top + len(rows) * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "GT convertible, session 1 take 2: A with a curved hood and deck", font=sheet._font(26),
            fill=sheet.INK)
    for r, (pose, names) in enumerate(rows):
        for c, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            img.paste(sheet._tile(OUT / pose / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), f"{gc.POSE_NAMES[pose]}: {labels[name]}", font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / f"sheet{'_quick' if quick else ''}.png")


if __name__ == "__main__":
    main(sys.argv[1:])
