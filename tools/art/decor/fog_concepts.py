"""Fog machine, session 1: three takes as cuboid blockouts (plan: docs/art/decor/fog_machine/plan.md).

A moving decor block like the lava lamp and the strobe (an Occultech block drawn by BetterModel). What sells it is
the fog, so each take is shown with the shape of its fog, one still moment of it (the real effect is session 2's):

- A, Stage fogger: the classic DJ box. A carry handle, a front nozzle, a little lit panel. A jet billows out of the
  nozzle, rises a little, and settles into a low cloud ahead of it.
- B, Dry-ice chiller: a squat insulated cooler with a wide slot at its foot. Heavy fog pours out of the slot and
  rolls along the floor in a wide, flat fan (low fog).
- C, Cauldron fogger: the occult take. A black iron cauldron on three short legs, its brew glowing; fog spills over
  the rim, slides down the sides and pools in a ring round its feet.

Each take renders twice: the machine alone (lit, silhouette, clay with a player) and with its fog (lit, and at
night).

Model units: 16 = one block, y up, the front faces -z. Run from the repository root:
python tools/art/decor/fog_concepts.py [A] [B] [C]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
import strobe_concepts as sc  # noqa: E402
from lava_lamp_concepts import frustum, lathe  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s1_concepts"
Z = np.array([0.0, 0.0, 1.0])

PALETTE = {
    "body": (34, 34, 40), "body_hi": (66, 66, 76), "trim": (124, 124, 136), "chrome": (200, 204, 212),
    "led_red": (255, 60, 50), "led_green": (70, 255, 110), "panel": (60, 200, 255),
    "tank": (230, 200, 120, 140), "slot": (14, 14, 18),
    "cooler": (220, 224, 230), "cooler_lid": (80, 140, 210), "frost": (200, 230, 255),
    "iron": (46, 44, 50), "iron_hi": (78, 74, 84), "brew": (110, 255, 150),
    "fog": (236, 240, 246, 64), "fog_thin": (236, 240, 246, 34), "fog_green": (190, 255, 210, 52),
}


def puff(g, name, c, rx, ry, rz, mat="fog"):
    g.blob(name, tuple(c), (rx, ry, rz), mat, layers=5, axes=("y",))


# ==== the three takes ===================================================================================================

def take_a(m, fog):
    """Stage fogger: a box with a handle and a front nozzle; a jet that settles into a low cloud."""
    body = m.group("body", (0, 0, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            body.box(f"foot{sx}{sz}", (sx * 4.2, 0.3, sz * 5.6), (1.4, 0.6, 1.4), "trim")
    body.box("box", (0, 4.1, 0), (10, 7, 13), "body")
    body.box("lid", (0, 7.8, 0.3), (9.4, 0.4, 12.2), "body_hi")
    for sx in (-1, 1):
        body.box(f"post{sx}", (sx * 3.4, 9.2, 0.6), (0.9, 2.4, 0.9), "trim")
    body.box("handle", (0, 10.6, 0.6), (7.6, 0.9, 1.4), "trim")
    body.box("panel", (2.6, 4.6, -6.55), (3.0, 2.4, 0.15), "body_hi")
    body.box("led_r", (1.8, 5.2, -6.65), (0.6, 0.6, 0.1), "led_red")
    body.box("led_g", (3.4, 5.2, -6.65), (0.6, 0.6, 0.1), "led_green")
    body.box("screen", (2.6, 3.9, -6.65), (2.2, 0.8, 0.1), "panel")
    for i in range(5):
        body.box(f"vent{i}", (5.06, 2.2 + i * 0.9, 1.5), (0.15, 0.4, 6.0), "slot")
    body.box("tank", (-5.06, 3.8, 2.8), (0.2, 3.6, 4.0), "tank")
    sc.prism(body, "nozzle", (-2.2, 3.0, -7.3), -Z, 1.6, 1.25, "chrome")
    sc.prism(body, "nozzle_tip", (-2.2, 3.0, -8.2), -Z, 0.3, 0.8, "slot")
    if fog:
        f = m.group("fog", (0, 0, 0))
        jet = [(-9.5, 3.2, 1.2), (-12.5, 3.6, 2.0), (-16.5, 4.3, 3.0), (-21.5, 5.0, 4.2), (-27.5, 5.4, 5.6),
               (-34.0, 5.2, 7.0)]
        for i, (z, y, r) in enumerate(jet):
            puff(f, f"jet{i}", (-2.2 + 0.3 * i, y, z), r, r * 0.85, r)
        for i, (x, z, rx, rz) in enumerate([(-6, -40, 12, 9), (6, -44, 13, 10), (-1, -52, 15, 11), (-10, -56, 10, 9),
                                             (10, -58, 11, 9)]):
            puff(f, f"cloud{i}", (x, 2.6, z), rx, 2.8, rz, "fog_thin")


def take_b(m, fog):
    """Dry-ice chiller: a squat cooler, a slot at its foot, a wide flat fan of low fog."""
    body = m.group("body", (0, 0, 0))
    body.box("base", (0, 0.5, 0), (12.4, 1.0, 11.4), "body")
    body.box("tub", (0, 4.4, 0), (12, 6.8, 11), "cooler")
    body.box("band", (0, 2.2, 0), (12.2, 0.6, 11.2), "cooler_lid")
    body.box("lid", (0, 8.3, 0), (12.6, 1.2, 11.6), "cooler_lid")
    body.box("lid_top", (0, 9.1, 0), (10.4, 0.4, 9.4), "cooler_lid")
    for sx in (-1, 1):
        body.box(f"hinge{sx}", (sx * 3.5, 8.0, 5.9), (1.6, 0.8, 0.4), "trim")
    body.box("latch", (0, 7.4, -5.9), (2.0, 1.4, 0.5), "chrome")
    body.box("slot", (0, 1.6, -5.56), (9.0, 1.3, 0.2), "slot")
    body.box("frost_lip", (0, 2.4, -5.6), (9.6, 0.3, 0.25), "frost")
    for sx in (-1, 1):
        body.box(f"grip{sx}", (sx * 6.3, 6.0, 0), (0.6, 0.8, 5.0), "trim")
    body.box("dial", (3.8, 5.0, -5.6), (1.6, 1.6, 0.2), "chrome")
    body.box("led", (-3.8, 5.2, -5.6), (0.7, 0.7, 0.2), "led_green")
    if fog:
        f = m.group("fog", (0, 0, 0))
        puff(f, "pour", (0, 1.4, -7.5), 5.5, 1.3, 2.2)
        rows = [(-11, 0, 8, 6), (-18, -6, 9, 7), (-18, 7, 9, 7), (-26, 0, 12, 8), (-30, -14, 10, 8), (-30, 14, 10, 8),
                (-38, -4, 14, 9), (-40, 10, 12, 9), (-46, -16, 11, 9)]
        for i, (z, x, rx, rz) in enumerate(rows):
            puff(f, f"floor{i}", (x, 1.4, z), rx, 1.6, rz, "fog" if i < 3 else "fog_thin")


def take_c(m, fog):
    """Cauldron fogger: an iron cauldron on three legs, glowing brew, fog spilling over the rim and pooling."""
    body = m.group("body", (0, 0, 0))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        body.box(f"leg{k}", (math.cos(a) * 4.2, 1.0, -math.sin(a) * 4.2), (1.4, 2.0, 1.4), "iron")
    frustum(body, "belly_lo", 0.10, 0.30, 0.26, 0.38, "iron")
    lathe(body, "belly", 0.30, 0.44, lambda y: 0.385, "iron")
    frustum(body, "belly_hi", 0.44, 0.58, 0.38, 0.33, "iron")
    lathe(body, "rim", 0.58, 0.64, lambda y: 0.36, "iron_hi")
    lathe(body, "brew", 0.635, 0.65, lambda y: 0.30, "brew")          # a full cauldron: the brew just over the rim
    for sx in (-1, 1):
        body.box(f"ear{sx}", (sx * 6.2, 9.0, 0), (1.0, 1.6, 1.2), "iron_hi")
    if fog:
        f = m.group("fog", (0, 0, 0))
        puff(f, "crown", (0, 10.4, 0), 4.0, 1.0, 4.0, "fog_green")
        for k in range(6):
            a = math.radians(60 * k + 15)
            cx, cz = math.cos(a), -math.sin(a)
            if k % 2 == 0:                                   # three tongues over the rim, not a full wall
                puff(f, f"spill{k}", (cx * 6.6, 8.4, cz * 6.6), 1.8, 1.6, 1.8, "fog_green")
                puff(f, f"slide{k}", (cx * 7.4, 4.8, cz * 7.4), 1.8, 2.4, 1.8, "fog_thin")
            puff(f, f"pool{k}", (cx * 10.5, 1.4, cz * 10.5), 5.5, 1.5, 5.5, "fog_thin")


TAKES = {
    "A": ("Stage fogger", take_a),
    "B": ("Dry-ice chiller", take_b),
    "C": ("Cauldron fogger", take_c),
}


# ==== render =============================================================================================================

def fixture_views(size):
    t = (0, size[1] * 8, 0)
    return [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 32, "target": t, "dist": 0.9 + size[0] * 1.5,
         "height": 0.85, "lens": 45, "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.4, "lens": 40,
         "target_z": 0.4},
    ]


FOG_VIEWS = [{"name": "fog", "mode": "flat", "camera": "persp", "eye": (44, 26, 26), "look": (0, 4, -18), "lens": 24,
              "player": True}]
NIGHT_VIEWS = [{"name": "night", "mode": "flat", "camera": "persp", "eye": (44, 26, 26), "look": (0, 4, -18), "lens": 24,
                "player": True, "light": "FLAT"}]
LABELS = {"hero": "three-quarter", "sil_side": "side silhouette", "clay": "clay with a player",
          "fog": "with its fog", "night": "with its fog, at night"}
ORDER = ("hero", "sil_side", "clay", "fog", "night")


def main(args):
    takes = [t for t in "ABC" if t in args] or list("ABC")
    for take in takes:
        title, build = TAKES[take]
        bare = Model(f"fog_{take}")
        build(bare, False)
        lo, hi = bare.bounds()
        size = [round(float(v) / 16, 2) for v in hi - lo]
        show = Model(f"fog_{take}_show")
        build(show, True)
        d = OUT / take
        if d.exists():
            shutil.rmtree(d)
        sc.run_blender(bare.render_json(PALETTE), d, fixture_views(size))
        sc.run_blender(show.render_json(PALETTE), d, FOG_VIEWS, player_at=(-1.8, -0.4))
        sc.run_blender(show.render_json(PALETTE), d, NIGHT_VIEWS, night=True, player_at=(-1.8, -0.4))
        print(take, "size (blocks)", size, "cubes", len(bare.cubes), "with fog", len(show.cubes))
        tw, th, pad, top = 360, 280, 10, 56
        img = Image.new("RGB", (pad + len(ORDER) * (tw + pad), top + th + 30 + pad), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Fog machine, session 1: take {take}, {title} ({size[0]} x {size[1]} x {size[2]} blocks)",
                font=sheet._font(26), fill=sheet.INK)
        for c, name in enumerate(ORDER):
            x = pad + c * (tw + pad)
            img.paste(sheet._tile(d / f"{name}.png", tw, th), (x, top))
            dr.text((x, top + th + 5), LABELS[name], font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{take}.png")
    if len(takes) == 3:
        compare()


def compare():
    tw, th, pad, top = 520, 400, 12, 60
    names = ("hero", "fog", "night")
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + len(names) * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Fog machine, session 1: three takes side by side", font=sheet._font(28), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {TAKES[take][0]}: {LABELS[name]}", font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
