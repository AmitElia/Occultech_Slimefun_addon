"""Grand tourer convertible mount, session 1: three takes as cuboid blockouts (plan: docs/art/mounts/gt/plan.md).

A car that looks like the BMW M8 Competition Convertible (F91), built like the F1 racer: in code, at the real car's
measurements (car metres) times SCALE, fitted round four seated vanilla players. No BMW logo, name or badge.

- A, True to the car: the M8's proportions (4.87 x 1.91 x 1.35 m, wheelbase 2.83 m): a long hood with a raised dome,
  the cabin set far back, a short raked windscreen, a short flat tail; a wide twin grille, slim headlights, big
  intakes, a side gill, four seats with headrest humps behind, quad tailpipes. Grey paint, tan leather.
- B, The user's concept: matte black with red accent lines (splitter, intakes, sills, a line along the shoulder), a
  lower, steeper windscreen, a bigger hood vent, darker lights, red-and-black seats.
- C, Low GT: 6% wider, 8% lower, bigger wheels (0.76 m) and shorter overhangs: a squatter, tougher stance that reads
  from further off in Minecraft.

Both rows hold the same car: parked, then with four players in the riding pose (driver front left).

Model units: 16 = one block, y up, the car faces -z, its right side is +x. P() takes car metres.
Run from the repository root: python tools/art/mounts/gt_concepts.py [A] [B] [C] [quick]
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
from bosses.monarch_s1 import octo  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402
import racer_concepts as rc  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s1_concepts"
SCALE = 1.4
U = 16.0 * SCALE
rc.U = U                                     # the shared helpers (wheel, disc) measure in car metres too

PALETTE = {
    "paint": (128, 132, 140), "paint_dark": (92, 96, 104), "matte": (34, 34, 38), "trim": (28, 28, 32), "chrome": (190, 194, 200),
    "grille": (16, 16, 20), "glass": (150, 180, 200, 110), "head": (230, 240, 255), "tail": (210, 30, 30),
    "leather": (176, 120, 72), "leather_dark": (120, 80, 48), "cabin": (40, 38, 40), "accent": (214, 30, 36),
    "tyre": (30, 30, 34), "rim": (70, 70, 76), "rider": (96, 126, 170), "helmet": (200, 160, 120),
    "carbon": (36, 36, 40), "cover": (60, 60, 66), "light": (220, 40, 40),
}
PARK, RIDE = "park", "ride"


def P(x, y, z):
    return np.array([x, y, z], float) * U


SPECS = {
    "A": dict(title="True to the car", L_front=0.93, L_rear=1.11, wb=2.827, hw=0.955, h=1.353, dia=0.70, tw=0.28,
              track=0.81, paint="paint", leather="leather", accent=None, screen=1.00, vent=0.06, lights="head"),
    "B": dict(title="The matte concept", L_front=0.93, L_rear=1.11, wb=2.827, hw=0.955, h=1.30, dia=0.70, tw=0.28,
              track=0.81, paint="matte", leather="accent", accent="accent", screen=0.88, vent=0.10,
              lights="chrome"),
    "C": dict(title="Low GT", L_front=0.85, L_rear=0.98, wb=2.80, hw=1.01, h=1.25, dia=0.76, tw=0.32, track=0.85,
              paint="paint", leather="leather_dark", accent=None, screen=0.92, vent=0.08, lights="head"),
}


# ==== the body ===========================================================================================================

BEVEL = 0.12                                   # metres: the rounded-off upper edges (a 45-degree chamfer)


def cap(g, name, a, b, half, t, mat, x=0.0):
    """A sloped panel from point a to b (car metres, its top surface through them), half wide, t thick (m)."""
    a, b = P(*a), P(*b)
    d = b - a
    e1 = d / np.linalg.norm(d)
    up = np.cross(e1, [1.0, 0, 0])
    if up[1] < 0:
        up = -up
    centre = (a + b) / 2 - up * t * U / 2 + np.array([x * U, 0, 0])
    fbox(g, name, centre, e1, (1, 0, 0), (float(np.linalg.norm(d)) + 1, 2 * half * U, t * U), mat)
    return e1, up


def bevel(g, name, a, b, xedge, sd, mat, bv=BEVEL):
    """A 45-degree strip along the upper edge from a to b (the edge at x = sd * xedge, the top line through a, b):
    a square turned 45 degrees about the edge, its outer face the chamfer."""
    a, b = P(*a), P(*b)
    d = b - a
    e1 = d / np.linalg.norm(d)
    up = np.cross(e1, [1.0, 0, 0])
    if up[1] < 0:
        up = -up
    corner = (a + b) / 2 + np.array([sd * (xedge - bv) * U, 0, 0]) - up * bv * U
    e2 = np.array([sd, 0, 0]) + up
    fbox(g, name, corner, e1, e2, (float(np.linalg.norm(d)) + 1, bv * math.sqrt(2) * U, bv * math.sqrt(2) * U), mat)


def profile(g, name, pts, half, floor, mat):
    """A run of the body whose top follows pts [(z, y)]: a full-width block up to a bevel below the top line, a top
    layer inset by the bevel, and the 45-degree strips along both upper edges."""
    for i in range(len(pts) - 1):
        (z0, y0), (z1, y1) = pts[i], pts[i + 1]
        t = max(y0, y1) - floor
        cap(g, f"{name}{i}_body", (0, y0 - BEVEL, z0), (0, y1 - BEVEL, z1), half, t - BEVEL + 0.02, mat)
        cap(g, f"{name}{i}_top", (0, y0, z0), (0, y1, z1), half - BEVEL, BEVEL + 0.02, mat)
        for sd in (-1, 1):
            bevel(g, f"{name}{i}_edge{sd}", (0, y0, z0), (0, y1, z1), half, sd, mat)


def body(g, s, scale_h):
    """The shell: a core between the wheels, outer side panels outside the arches, the upper body above them (its
    top following the hood line in front and the deck line behind, the upper edges chamfered), the cabin open between
    two bevelled door tops."""
    k = scale_h
    zf, zr = -s["wb"] / 2, s["wb"] / 2
    znose, ztail = zf - s["L_front"], zr + s["L_rear"]
    hw, paint = s["hw"], s["paint"]
    r = s["dia"] / 2
    arch = r + 0.035                                    # the arches just clear the tyres
    y_arch = 2 * r + 0.025
    cab0, cab1 = -0.30, 1.50                            # windscreen base to the tonneau
    bottom = 0.13
    belt = 0.94 * k
    core_hw = s["track"] - s["tw"] / 2 - 0.03
    # the core, between the wheels, the full length
    g.box("core", tuple(P(0, (bottom + y_arch) / 2, (znose + 0.2 + ztail - 0.15) / 2)),
          (2 * core_hw * U, (y_arch - bottom) * U, (ztail - 0.15 - znose - 0.2) * U), paint)
    # outer side panels below the arch tops: bumper, between the arches, tail; tumblehome above
    for sd in (-1, 1):
        xo = sd * (core_hw + hw) / 2
        for nm, z0, z1 in (("front", znose + 0.25, zf - arch), ("mid", zf + arch, zr - arch),
                           ("rear", zr + arch, ztail - 0.18)):
            g.box(f"side_{nm}{sd}", tuple(P(xo, (bottom + 0.06 + y_arch) / 2, (z0 + z1) / 2)),
                  ((hw - core_hw) * U, (y_arch - bottom - 0.06) * U, (z1 - z0) * U), paint)
            # the sill tucked in under the side
            g.box(f"sill_{nm}{sd}", tuple(P(sd * (hw - 0.05 + core_hw) / 2, bottom + 0.03, (z0 + z1) / 2)),
                  ((hw - 0.05 - core_hw) * U, 0.06 * U, (z1 - z0) * U), "paint_dark")
        # the nose and tail corners, cut back at 45 degrees in plan
        for nm, z, zs in (("nose", znose + 0.21, 1), ("tail", ztail - 0.20, -1)):
            fbox(g, f"corner_{nm}{sd}", P(sd * (hw - 0.21), (bottom + 0.1 + y_arch) / 2, z),
                 (1, 0, sd * zs), (0, 1, 0), (0.30 * U, (y_arch - bottom - 0.1) * U, 0.30 * U), paint)
        g.box(f"scoop{sd}", tuple(P(sd * (hw + 0.005), 0.40 * k, 0.4)), (0.3, 0.05 * U, 1.6 * U), "trim")
    # the front: the top follows the hood line up to the cowl
    nose_top, cowl = 0.72 * k, belt + 0.02
    hood = [(znose + 0.06, nose_top - 0.05), (znose + 0.30, nose_top), (zf, 0.82 * k), (-0.9, 0.89 * k),
            (cab0, cowl)]
    profile(g, "hood", hood, hw, y_arch, paint)
    cap(g, "dome", (0, 0.85 * k, zf + 0.15), (0, cowl + 0.03, cab0 - 0.15), 0.22, 0.1, paint)
    for sd in (-1, 1):
        cap(g, f"hood_vent{sd}", (0, 0.875 * k + 0.012, -1.30), (0, 0.905 * k + 0.012, -0.75),
            s["vent"] / 2, 0.02, "grille", x=sd * 0.46)
    # the nose face, sloped back at the top
    fbox(g, "nose", P(0, (bottom + 0.1 + nose_top) / 2, znose + 0.10), (1, 0, 0), (0, 1, 0.25),
         (2 * (hw - 0.30) * U, (nose_top - bottom - 0.08) * U, 0.2 * U), paint)
    # the doors: walls up to the belt, their outer top edge bevelled
    door = [(cab0, belt), (cab1, belt + 0.03)]
    for sd in (-1, 1):
        for i in range(len(door) - 1):
            (z0, y0), (z1, y1) = door[i], door[i + 1]
            cap(g, f"door{sd}", (0, y0 - BEVEL, z0), (0, y1 - BEVEL, z1), 0.08, y0 - BEVEL - y_arch + 0.02, paint,
                x=sd * (hw - 0.08))
            cap(g, f"door_top{sd}", (0, y0, z0), (0, y1, z1), 0.08 - BEVEL / 2, BEVEL + 0.02, paint,
                x=sd * (hw - 0.08 - BEVEL / 2))
            bevel(g, f"door_edge{sd}", (0, y0, z0), (0, y1, z1), hw, sd, paint)
    # the deck: tonneau, flat deck, a drop to the tail
    deck = belt + 0.05
    back = [(cab1, deck), (zr, deck + 0.01), (ztail - 0.20, deck - 0.02), (ztail - 0.02, deck - 0.14)]
    profile(g, "deck", back, hw, y_arch, paint)
    fbox(g, "tail", P(0, (0.22 + deck - 0.14) / 2, ztail - 0.06), (1, 0, 0), (0, 1, -0.15),
         (2 * (hw - 0.22) * U, (deck - 0.14 - 0.22) * U, 0.12 * U), paint)
    return dict(zf=zf, zr=zr, znose=znose, ztail=ztail, cab0=cab0, cab1=cab1, belt=belt, deck=deck, bottom=bottom,
                nose_top=nose_top, core_hw=core_hw)


def cabin(g, s, d, k):
    """Floor, dash, console, four seats, the headrest humps, the windscreen frame and glass, the mirrors."""
    lea, hw = s["leather"], s["hw"]
    cab0, cab1, belt = d["cab0"], d["cab1"], d["belt"]
    g.box("floor", tuple(P(0, 0.22, (cab0 + cab1) / 2)), (2 * (hw - 0.16) * U, 0.1 * U, (cab1 - cab0) * U), "cabin")
    g.box("dash", tuple(P(0, belt - 0.12, cab0 + 0.14)), (2 * (hw - 0.16) * U, 0.24 * U, 0.3 * U), "cabin")
    g.box("console", tuple(P(0, 0.36, 0.45)), (0.2 * U, 0.2 * U, 1.1 * U), "cabin")
    seats = []
    for row, (zs, xs, ys) in enumerate(((0.32, 0.42, 0.30), (1.08, 0.40, 0.36))):
        for sd in (-1, 1):
            x = sd * xs
            g.box(f"cushion{row}{sd}", tuple(P(x, ys, zs)), (0.5 * U, 0.12 * U, 0.5 * U), lea)
            fbox(g, f"back{row}{sd}", P(x, ys + 0.32, zs + 0.27), (1, 0, 0), (0, 0.95, 0.3), (0.5 * U, 0.6 * U,
                 0.12 * U), lea)
            fbox(g, f"headrest{row}{sd}", P(x, ys + 0.7, zs + 0.38), (1, 0, 0), (0, 0.95, 0.3), (0.3 * U, 0.2 * U,
                 0.1 * U), lea)
            seats.append(P(x, ys + 0.07, zs))
    # the humps behind the rear headrests, over the folded roof
    for sd in (-1, 1):
        oseg(g, f"hump{sd}", P(sd * 0.40, belt + 0.06, cab1 - 0.05), P(sd * 0.40, belt + 0.02, cab1 + 0.55),
             0.42 * U, 0.16 * U, s["paint"], 0.35)
    # the windscreen: A-pillars, header, glass
    top = belt + (s["h"] - belt) * s["screen"]
    zt = cab0 + 0.48 * s["screen"]
    for sd in (-1, 1):
        limb(g, f"pillar{sd}", P(sd * (hw - 0.17), belt, cab0), P(sd * (hw - 0.27), top, zt), 1.2, 1.2, "trim",
             extra=1)
    limb(g, "header", P(-(hw - 0.27), top, zt), P(hw - 0.27, top, zt), 1.4, 1.4, "trim", side=(0, 1, 0), extra=1)
    a = math.atan2(top - belt, zt - cab0)
    fbox(g, "glass", P(0, (belt + top) / 2, (cab0 + zt) / 2), (1, 0, 0), (0, math.sin(a), math.cos(a)),
         (2 * (hw - 0.24) * U, math.hypot(top - belt, zt - cab0) * U, 0.6), "glass")
    for sd in (-1, 1):                                  # mirrors on the doors
        g.box(f"mirror{sd}", tuple(P(sd * (hw + 0.10), belt + 0.08, cab0 + 0.12)), (0.2 * U, 0.1 * U, 0.08 * U),
              s["paint"] if s["accent"] is None else "trim")
        limb(g, f"mirror_arm{sd}", P(sd * (hw - 0.02), belt + 0.02, cab0 + 0.14), P(sd * (hw + 0.04),
             belt + 0.07, cab0 + 0.12), 1, 1, "trim")
    return seats


def front(g, s, d, k):
    hw, zn = s["hw"], d["znose"]
    acc = s["accent"]
    # the twin grille, wide and low, split in the middle
    for sd in (-1, 1):
        g.box(f"grille{sd}", tuple(P(sd * 0.19, 0.55 * k, zn - 0.005)), (0.32 * U, 0.2 * U, 0.06 * U), "grille")
        g.box(f"grille_rim{sd}", tuple(P(sd * 0.19, 0.55 * k, zn + 0.01)), (0.36 * U, 0.24 * U, 0.05 * U),
              "chrome" if acc is None else "trim")
        # slim headlights angled up and out
        fbox(g, f"headlight{sd}", P(sd * (hw - 0.34), 0.62 * k, zn + 0.035), (1, 0.18 * sd, 0), (0, 0, 1),
             (0.36 * U, 0.07 * U, 0.1 * U), s["lights"])

        # the big outer intakes, a vertical blade in each
        g.box(f"intake{sd}", tuple(P(sd * (hw - 0.28), 0.32 * k, zn + 0.02)), (0.34 * U, 0.22 * U, 0.05 * U),
              "grille")
        g.box(f"blade{sd}", tuple(P(sd * (hw - 0.28), 0.32 * k, zn - 0.005)), (0.04 * U, 0.24 * U, 0.04 * U),
              acc or "paint_dark")
        # the side gill behind the front arch
        g.box(f"gill{sd}", tuple(P(sd * (hw + 0.004), 0.66 * k, d["zf"] + 0.52)), (0.4, 0.08 * U, 0.26 * U),
              "grille")
        g.box(f"gill_bar{sd}", tuple(P(sd * (hw + 0.012), 0.66 * k, d["zf"] + 0.52)), (0.4, 0.02 * U, 0.3 * U),
              "chrome" if acc is None else acc)
    g.box("lower_intake", tuple(P(0, 0.27 * k, zn + 0.02)), (0.7 * U, 0.12 * U, 0.05 * U), "grille")
    g.box("splitter", tuple(P(0, 0.15, zn + 0.04)), (2 * (hw - 0.1) * U, 0.03 * U + 0.4, 0.14 * U), acc or "trim")
    if acc:                                             # red sills and a shoulder line
        for sd in (-1, 1):
            g.box(f"sill{sd}", tuple(P(sd * (hw + 0.008), 0.16, 0.0)), (0.4, 0.03 * U + 0.4, 1.9 * U), acc)
            g.box(f"line{sd}", tuple(P(sd * (hw + 0.006), d["belt"] - 0.04, 0.5)), (0.4, 0.4, 3.2 * U), acc)


def rear(g, s, d, k):
    hw, zt, deck = s["hw"], d["ztail"], d["deck"]
    for sd in (-1, 1):
        # slim L-shaped taillights wrapping into the fenders
        g.box(f"tail_light{sd}", tuple(P(sd * (hw - 0.30), deck - 0.20, zt - 0.005)), (0.42 * U, 0.07 * U, 0.06 * U),
              "tail")
        g.box(f"tail_wrap{sd}", tuple(P(sd * (hw - 0.01), deck - 0.20, zt - 0.14)), (0.06 * U, 0.07 * U, 0.26 * U),
              "tail")
        # quad tailpipes, two each side
        for i, dx in enumerate((0.52, 0.70)):
            octo(g, f"pipe{sd}{i}", tuple(P(sd * dx, 0.24, zt + 0.02)), (0.1 * U, 0.1 * U, 0.14 * U), "chrome", 0.29)
    g.box("diffuser", tuple(P(0, 0.2, zt - 0.02)), (0.8 * U, 0.12 * U, 0.08 * U), "trim")
    g.box("spoiler", tuple(P(0, deck - 0.09, zt - 0.10)), (2 * (hw - 0.2) * U, 0.03 * U + 0.4, 0.1 * U),
          "trim" if s["accent"] else s["paint"])


def build(m, take, pose):
    s = SPECS[take]
    k = s["h"] / 1.353
    g = m.group("gt", (0, 0, 0))
    d = body(g, s, k)
    seats = cabin(g, s, d, k)
    front(g, s, d, k)
    rear(g, s, d, k)
    wh = g.group("wheels", (0, 0, 0))
    steer = 14.0 if pose == RIDE else 0.0
    r = s["dia"] / 2
    for sd in (-1, 1):
        for nm, z, st in (("f", d["zf"], steer), ("r", d["zr"], 0.0)):
            rc.wheel(wh, f"wheel_{nm}{sd}", P(sd * s["track"], r, z), s["tw"], s["dia"], st)
    if pose == RIDE:
        rg = g.group("riders", (0, 0, 0))
        for i, hips in enumerate(seats):
            sub = rg.group(f"rider{i}", tuple(hips))
            rc.rider(sub, hips)
            for c in [c for c in m.cubes if c.group is sub]:
                c.name = f"r{i}_" + c.name
    return P(0, 1.0, 0.5)


# ==== render =============================================================================================================

LABELS = {"hero": "three-quarter", "sil_side": "side, silhouette", "sil_front": "front, silhouette",
          "sil_top": "top, silhouette", "rear": "three-quarter rear", "low": "a player's eye", "cabin": "the cabin"}
POSE_NAMES = {PARK: "parked", RIDE: "four riders"}


def views(focus, quick):
    vs = [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 35, "height": 2.4, "dist": 8.0, "target_z": 0.6},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "sil_front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    ]
    if quick:
        return vs
    return vs + [
        {"name": "sil_top", "mode": "silhouette", "camera": "ortho_top", "player": False},
        {"name": "rear", "mode": "flat", "camera": "persp", "yaw": 150, "height": 2.2, "dist": 8.0, "target_z": 0.6,
         "player": False},
        {"name": "low", "mode": "clay", "camera": "persp", "yaw": -40, "height": 1.62, "dist": 8.5, "target_z": 0.6,
         "player": False},
        {"name": "cabin", "mode": "flat", "camera": "persp", "yaw": 160, "height": 2.6, "dist": 3.4, "lens": 32,
         "target": [float(v) for v in focus], "player": False},
    ]


def main(args):
    quick = "quick" in args
    takes = [t for t in "ABC" if t in args] or list("ABC")
    v2.PALETTE.update(PALETTE)
    for take in takes:
        rows = []
        for pose in (PARK,) if quick else (PARK, RIDE):
            m = Model(f"gt_{take}_{pose}")
            focus = build(m, take, pose)
            d = OUT / take / pose
            if d.exists():
                shutil.rmtree(d)
            vs = views(focus, quick)
            v2.run_blender(m.render_json(v2.PALETTE), d, vs)
            lo, hi = m.bounds()
            print(take, pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
            rows.append((pose, [v["name"] for v in vs]))
        tw, th, pad, top = 400, 300, 10, 56
        ncol = max(len(r[1]) for r in rows)
        img = Image.new("RGB", (pad + ncol * (tw + pad), top + len(rows) * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"GT convertible, session 1: take {take}, {SPECS[take]['title']}", font=sheet._font(26),
                fill=sheet.INK)
        for r, (pose, names) in enumerate(rows):
            for c, name in enumerate(names):
                x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
                img.paste(sheet._tile(OUT / take / pose / f"{name}.png", tw, th), (x, y))
                dr.text((x, y + th + 5), f"{POSE_NAMES[pose]}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{take}{'_quick' if quick else ''}.png")
    if not quick and len(takes) == 3:
        compare()


def compare():
    tw, th, pad, top = 560, 420, 12, 60
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "GT convertible, session 1: three takes side by side", font=sheet._font(28), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, pose in enumerate((PARK, RIDE)):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / pose / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {SPECS[take]['title']}: {POSE_NAMES[pose]}", font=sheet._font(17),
                    fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
