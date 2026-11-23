"""Strobe, session 2: take A (moving head) locked and blocked out (plan: docs/art/decor/strobe/plan.md).

The user picked take A on 2026-11-23. This session sets:
- proportions that fit one block at rest (the click box is one block);
- real pivots: `yoke` pans about the vertical axis through the turret, `head` tilts about the axis through the arm
  hubs, `beam` rides on the head;
- a head that swings all the way round without touching the yoke's crossbar (its swing radius is measured from the
  cubes and checked here);
- the beam: where it starts, how long it is and how fast it spreads.

Model units: 16 = one block, y up, the front faces -z. Run from the repository root: python tools/art/decor/strobe_s2.py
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
from bosses.dread_concepts import fbox  # noqa: E402
import strobe_concepts as c1  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s2_design"
TAN = math.tan(math.radians(22.5))
PALETTE = dict(c1.PALETTE)
PALETTE.update({"pivot": (255, 40, 200), "wire": (255, 220, 60), "swing": (60, 220, 255)})

# ---- the locked numbers (units) ---------------------------------------------------------------------------------------
BASE_W, BASE_TOP = 10.0, 3.8          # base box: 0.625 wide, top 0.24 up (feet 0.4, body 3.0, bevel 0.4)
TURRET = (3.8, 4.4, 2.4)              # y0, y1, apothem: the pan bearing
BAR = (4.4, 5.2)                      # the yoke crossbar, y0..y1
ARM_X, ARM_W, ARM_D = 5.4, 1.2, 3.4   # arm centre from the axis, thickness, depth
PIVOT_Y = 10.6                        # the tilt axis height (0.66 blocks)
DRUM_A, DRUM_L, DRUM_OFF = 2.9, 5.8, 0.2   # head drum apothem, length, its centre ahead of the pivot
LENS_A = 2.4
BEAM_LEN, BEAM_SPREAD = 96.0, 4.0     # six blocks; half-angle in degrees
MARGIN = 0.3                          # the swing must clear the crossbar by this much


def prism(g, name, center, d, p, length, a, mat):
    """An octagonal bar along d, its flat faces square to p and to d x p (four bars at 45 degrees: exactly the
    octagon of apothem a)."""
    d, p = c1.unit(d), c1.unit(p)
    q = np.cross(d, p)
    s = 2 * a * TAN
    for k in range(4):
        ang = math.radians(45 * k)
        fbox(g, f"{name}_{k}", center, d, math.cos(ang) * p + math.sin(ang) * q, (length, 2 * a, s), mat)


def frame(pan, tilt):
    """right (the tilt axis), forward (the lens), up (the head's top) for a pan and tilt in degrees."""
    r = math.radians(pan)
    right = np.array([math.cos(r), 0.0, math.sin(r)])
    fwd = c1.aim(pan, tilt)
    return right, fwd, np.cross(right, fwd)


def build(m, pan=0.0, tilt=0.0, beam=False, rig=False):
    base = m.group("base", (0, 0, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            base.box(f"foot{sx}{sz}", (sx * 4.0, 0.2, sz * 4.0), (1.6, 0.4, 1.6), "trim")
    base.box("body", (0, 1.9, 0), (BASE_W, 3.0, BASE_W), "body")
    base.box("bevel", (0, 3.6, 0), (BASE_W - 0.8, 0.4, BASE_W - 0.8), "body_hi")
    base.box("screen", (0, 2.2, -5.05), (3.4, 1.3, 0.2), "screen")
    for i in range(4):
        base.box(f"button{i}", (-1.65 + i * 1.1, 1.0, -5.05), (0.6, 0.5, 0.2), "trim")
    for sx in (-1, 1):
        base.box(f"handle{sx}", (sx * 5.05, 2.3, 0), (0.2, 0.8, 4.4), "trim")
    for sx in (-1, 1):
        base.box(f"plug{sx}", (sx * 2.0, 1.6, 5.1), (1.2, 1.0, 0.3), "chrome")

    right, fwd, up = frame(pan, tilt)
    r = math.radians(pan)
    deep = np.array([-math.sin(r), 0.0, math.cos(r)])      # the yoke's own back direction
    yoke = m.group("yoke", (0, TURRET[0], 0))
    prism(yoke, "turret", (0, (TURRET[0] + TURRET[1]) / 2, 0), (0, 1, 0), right, TURRET[1] - TURRET[0], TURRET[2], "chrome")
    fbox(yoke, "bar", (0, (BAR[0] + BAR[1]) / 2, 0), right, (0, 1, 0), (2 * ARM_X + ARM_W, BAR[1] - BAR[0], ARM_D), "body_hi")
    for sx in (-1, 1):
        arm_lo, arm_hi = BAR[0], PIVOT_Y
        fbox(yoke, f"arm{sx}", right * sx * ARM_X + [0, (arm_lo + arm_hi) / 2, 0], (0, 1, 0), right,
             (arm_hi - arm_lo, ARM_W, ARM_D), "body_hi")
        hub = right * sx * ARM_X + [0, PIVOT_Y, 0]
        prism(yoke, f"hub{sx}", hub, right, deep, ARM_W, ARM_D / 2, "body_hi")          # rounds the arm's top
        prism(yoke, f"knob{sx}", hub + right * sx * (ARM_W / 2 + 0.3), right, deep, 0.6, 1.1, "chrome")

    pivot = np.array([0.0, PIVOT_Y, 0.0])
    head = m.group("head", tuple(pivot))
    prism(head, "drum", pivot + fwd * DRUM_OFF, fwd, right, DRUM_L, DRUM_A, "body")
    for i, at in enumerate((-1.9, -1.0)):
        prism(head, f"rib{i}", pivot + fwd * at, fwd, right, 0.35, DRUM_A + 0.2, "body_hi")
    back = DRUM_OFF - DRUM_L / 2
    prism(head, "back", pivot + fwd * (back - 0.4), fwd, right, 0.8, DRUM_A - 0.6, "body_hi")
    front = DRUM_OFF + DRUM_L / 2
    prism(head, "bezel", pivot + fwd * (front + 0.3), fwd, right, 0.7, DRUM_A + 0.2, "trim")
    prism(head, "lens", pivot + fwd * (front + 0.75), fwd, right, 0.3, LENS_A, "lens")
    for sx in (-1, 1):                                      # tilt motors: fill the gap from the drum to the arms
        gap0, gap1 = DRUM_A, ARM_X - ARM_W / 2
        prism(head, f"motor{sx}", pivot + right * sx * (gap0 + gap1) / 2, right, up, gap1 - gap0, 1.6, "trim")
    lens_face = pivot + fwd * (front + 0.9)
    if beam:
        c1.beam(m.group("beam", tuple(pivot)), "beam", lens_face, fwd, BEAM_LEN, LENS_A,
                LENS_A + BEAM_LEN * math.tan(math.radians(BEAM_SPREAD)), "beam_white", segments=16)
    if rig:
        marks = m.group("rig", (0, 0, 0))
        marks.box("pan_axis", (0, 9, 0), (0.25, 18, 0.25), "pivot")
        fbox(marks, "tilt_axis", pivot, right, (0, 1, 0), (16, 0.25, 0.25), "pivot")
        R = swing_radius()
        for k in range(32):                                 # the head's swing circle, in the tilt plane
            a0 = 2 * math.pi * k / 32
            p = pivot + (math.cos(a0) * fwd + math.sin(a0) * up) * R
            tangent = -math.sin(a0) * fwd + math.cos(a0) * up
            fbox(marks, f"swing{k}", p, tangent, right, (2 * math.pi * R / 32, 0.2, 0.2), "swing")
        for (a, b) in wire_edges():                         # the one-block click box
            a, b = np.array(a, float), np.array(b, float)
            fbox(marks, f"wire{a}{b}", (a + b) / 2, b - a, (0, 1, 0) if abs((b - a)[1]) < 1 else (1, 0, 0),
                 (float(np.linalg.norm(b - a)) + 0.2, 0.2, 0.2), "wire")
    return lens_face


def wire_edges():
    lo, hi = (-8, 0, -8), (8, 16, 8)
    pts = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [(a, b) for i, a in enumerate(pts) for b in pts[i + 1:] if sum(u != v for u, v in zip(a, b)) == 1]


def swing_radius():
    """How far the head reaches from the tilt axis (measured square to it, from the cubes)."""
    m = Model("probe")
    build(m)
    head = [c for c in m.cubes if c.name.split("_")[0] in ("drum", "rib0", "rib1", "back", "bezel", "lens")]
    pts = np.vstack([c.corners() for c in head]) - [0, PIVOT_Y, 0]
    return float(np.max(np.hypot(pts[:, 1], pts[:, 2])))


def checks():
    R = swing_radius()
    out = {
        "swing radius (blocks)": round(R / 16, 3),
        "clears the crossbar by (units)": round(PIVOT_Y - R - BAR[1], 2),
        "top of the swing (blocks)": round((PIVOT_Y + R) / 16, 3),
        "arm gap to the drum (units)": round(ARM_X - ARM_W / 2 - DRUM_A, 2),
    }
    assert PIVOT_Y - R - BAR[1] >= MARGIN, out
    assert PIVOT_Y + R <= 16, out
    m = Model("size")
    build(m)
    lo, hi = m.bounds()
    out["size at rest (blocks)"] = [round(float(v) / 16, 3) for v in hi - lo]
    assert np.all(lo >= [-8, 0, -8]) and np.all(hi <= [8, 16, 8]), out
    sweep = []
    for tilt in range(-180, 181, 15):
        for pan in (0, 45):
            mm = Model("sweep")
            build(mm, pan, tilt)
            l2, h2 = mm.bounds()
            sweep.append(np.all(l2 >= [-8.01, -0.01, -8.01]) and np.all(h2 <= [8.01, 16.01, 8.01]))
    out["every pose inside the block"] = all(sweep)
    out["cubes"] = len(m.cubes)
    return out


# ---- render --------------------------------------------------------------------------------------------------------------

DESIGN_VIEWS = [
    {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 30, "target": (0, 8, 0), "dist": 2.0, "height": 0.55,
     "lens": 45, "player": False},
    {"name": "back", "mode": "flat", "camera": "persp", "yaw": 210, "target": (0, 8, 0), "dist": 2.0, "height": 0.55,
     "lens": 45, "player": False},
    {"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
    {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.0, "lens": 40,
     "target_z": 0.5},
]
RIG_VIEWS = [
    {"name": "rig_side", "mode": "flat", "camera": "persp", "yaw": 90, "target": (0, 8, 0), "dist": 2.2, "height": 0.0,
     "lens": 50, "player": False},
    {"name": "rig_three", "mode": "flat", "camera": "persp", "yaw": 35, "target": (0, 8, 0), "dist": 2.4, "height": 0.7,
     "lens": 45, "player": False},
]
POSES = [("level", 0, 0), ("up 45", 0, 45), ("straight up", 0, 90), ("down 30", 0, -30), ("panned 60, up 30", 60, 30),
         ("over the top", 0, 150)]
LABELS = {"hero": "three-quarter, at rest", "back": "from behind", "front": "front", "side": "side",
          "clay": "clay with a player", "rig_side": "pivots, swing circle, click box", "rig_three": "the same, 3/4",
          "night_floor": "night, on the floor", "night_ceiling": "night, hung from a ceiling"}


def strip(title, tiles, path, tw=360, th=280):
    pad, top = 10, 56
    img = Image.new("RGB", (pad + len(tiles) * (tw + pad), top + th + 30 + pad), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), title, font=sheet._font(26), fill=sheet.INK)
    for c, (png, label) in enumerate(tiles):
        x = pad + c * (tw + pad)
        img.paste(sheet._tile(png, tw, th), (x, top))
        dr.text((x, top + th + 5), label, font=sheet._font(16), fill=sheet.DIM)
    img.save(path)


def main():
    info = checks()
    for k, v in info.items():
        print(k, v)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    m = Model("strobe")
    build(m, 0, 20)
    c1.run_blender(m.render_json(PALETTE), OUT / "design", DESIGN_VIEWS)
    strip("Strobe, session 2: the moving head, locked", [(OUT / "design" / f"{v['name']}.png", LABELS[v["name"]])
                                                         for v in DESIGN_VIEWS], OUT / "design.png")
    m = Model("strobe_rig")
    build(m, 25, 20, rig=True)
    c1.run_blender(m.render_json(PALETTE), OUT / "rig", RIG_VIEWS)
    tiles = [(OUT / "rig" / f"{v['name']}.png", LABELS[v["name"]]) for v in RIG_VIEWS]
    for i, (label, pan, tilt) in enumerate(POSES):
        m = Model(f"pose{i}")
        build(m, pan, tilt)
        c1.run_blender(m.render_json(PALETTE), OUT / "poses" / str(i), [dict(DESIGN_VIEWS[0], name="pose")])
        tiles.append((OUT / "poses" / str(i) / "pose.png", f"{label} (pan {pan}, tilt {tilt})"))
    strip("Strobe, session 2: pivots, the head's swing and the click box", tiles[:2], OUT / "rig.png", tw=540, th=420)
    strip("Strobe, session 2: poses", tiles[2:], OUT / "poses.png", tw=300, th=240)
    m = Model("strobe_show")
    build(m, 25, 38, beam=True)
    d = OUT / "show"
    c1.run_blender(m.render_json(PALETTE), d, c1.SHOW_VIEWS["floor"], night=True, player_at=(-1.4, 0.4))
    c1.run_blender(c1.hung(m.render_json(PALETTE)), d, c1.SHOW_VIEWS["ceiling"], night=True, player_at=(-1.4, 0.4))
    strip("Strobe, session 2: the beam (6 blocks, 4 degree spread)",
          [(d / "night_floor.png", LABELS["night_floor"]), (d / "night_ceiling.png", LABELS["night_ceiling"])],
          OUT / "show.png", tw=540, th=420)
    (OUT / "checks.txt").write_text("\n".join(f"{k}: {v}" for k, v in info.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
