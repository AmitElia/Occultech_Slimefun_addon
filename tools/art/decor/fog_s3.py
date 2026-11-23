"""Fog machine, session 3: the stage fogger locked and blocked out (plan: docs/art/decor/fog_machine/plan.md).

The user picked take A, the stage fogger (2026-11-23); session 2 chose fog sprites for its jet. This session sets:
- proportions that fit one block (the click box is one block, a barrier like the lamp's and the strobe's);
- the outlet: the nozzle low on the front (0.15 blocks up, left of centre), so the settled cloud hugs the floor.
  OUTLET is what the block code starts the jet from (model units, facing -z);
- the parts that move or light up, as their own bones for session 4: `fan` (spins behind the back grille),
  `glow_led` (the status light and the little screen), `glow_heater` (a ring round the nozzle that glows as it
  warms up), `body` (everything else);
- facing: the front (-z) points the way the player looks when placing, so the fog blows away from them.

The fog preview uses session 2's tested sprite path (FogSpike: reach, rise, growth), from the real outlet.

Model units: 16 = one block, y up, the front faces -z. Run from the repository root: python tools/art/decor/fog_s3.py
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
import fog_concepts as c1  # noqa: E402
import strobe_concepts as sc  # noqa: E402
import strobe_s2 as st2  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s3_design"
PALETTE = dict(c1.PALETTE)
PALETTE.update({"heater": (255, 140, 50), "fan": (90, 90, 100), "grille": (24, 24, 28), "pivot": (255, 40, 200),
                "wire": (255, 220, 60), "fog_lit": (236, 240, 246, 46)})
X, Y, Z = np.eye(3)

# ---- the locked numbers (units) ---------------------------------------------------------------------------------------
BODY_W, BODY_H, BODY_D = 9.6, 6.4, 11.2        # the box: 0.6 x 0.4 x 0.7 blocks
FEET = 0.6                                     # the box stands this high on its feet
TOP = FEET + BODY_H                            # 7.0
OUTLET = np.array([-2.2, 2.4, -(BODY_D / 2 + 1.7)])   # the nozzle's mouth: where the fog leaves (0.15 up)
NOZZLE_A = 1.15                                # the nozzle's apothem
FAN_C = np.array([1.6, FEET + BODY_H / 2, BODY_D / 2 + 0.2])  # the fan's centre: proud of the back, behind its bars
FAN_R = 2.3

# session 2's sprite path (debug/FogSpike): reach 3.4 blocks (x 0.75-1.25), rise, sink, growth 0.3 -> 2.7 blocks
REACH, LIFE = 3.4, 90


def prism(g, name, center, axis, length, a, mat):
    st2.prism(g, name, center, axis, X if abs(axis[0]) < 0.5 else Z, length, a, mat)


def one_axis_prism(g, name, center, axis, length, a, mat):
    """An octagonal bar along a world axis from four boxes turned about it alone (the strobe's session 3 lesson:
    no general frames, they fall into gimbal lock and BetterModel misplaces them)."""
    ax = int(np.argmax(np.abs(axis)))
    s = 2 * a * math.tan(math.radians(22.5))
    for k in range(4):
        size = [0.0, 0.0, 0.0]
        size[ax] = length
        size[(ax + 1) % 3], size[(ax + 2) % 3] = 2 * a, s
        rot = [0.0, 0.0, 0.0]
        rot[ax] = 45.0 * k
        g.box(f"{name}_{k}", tuple(center), tuple(size), mat, rotation=tuple(rot))


def build(m, fog=False, rig=False, fan_turn=0.0):
    body = m.group("body", (0, 0, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            body.box(f"foot{sx}{sz}", (sx * 3.8, FEET / 2, sz * 4.5), (1.4, FEET, 1.4), "trim")
    body.box("box", (0, FEET + BODY_H / 2, 0), (BODY_W, BODY_H, BODY_D), "body")
    body.box("lid", (0, TOP + 0.2, 0.3), (BODY_W - 0.6, 0.4, BODY_D - 0.9), "body_hi")
    for sx in (-1, 1):                                          # the carry handle
        body.box(f"post{sx}", (sx * 3.2, TOP + 1.3, 0.6), (0.9, 2.2, 1.0), "trim")
    body.box("handle", (0, TOP + 2.6, 0.6), (7.3, 0.9, 1.5), "trim")
    front = -BODY_D / 2
    body.box("panel", (2.4, FEET + 3.6, front - 0.08), (3.4, 3.0, 0.16), "body_hi")
    body.box("knob", (2.4, FEET + 1.4, front - 0.3), (1.0, 1.0, 0.6), "chrome")
    for i in range(5):                                          # side vents
        for sx in (-1, 1):
            if sx > 0 or i < 5:
                body.box(f"vent{sx}_{i}", (sx * (BODY_W / 2 + 0.05), FEET + 1.4 + i * 0.9, 2.0 if sx < 0 else 1.2),
                         (0.15, 0.4, 3.0 if sx < 0 else 6.2), "slot")
    body.box("tank", (-(BODY_W / 2 + 0.06), FEET + 3.0, -2.2), (0.2, 3.6, 3.4), "tank")      # the fluid window
    body.box("tank_frame", (-(BODY_W / 2 + 0.04), FEET + 3.0, -2.2), (0.12, 4.0, 3.8), "trim")
    back = BODY_D / 2
    one_axis_prism(body, "grille", FAN_C - [0, 0, 0.14], Z, 0.12, FAN_R + 0.3, "grille")       # the dark recess
    for i in range(-2, 3):                                      # the grille's bars, over the fan
        body.box(f"bar{i}", (FAN_C[0] + i * 0.95, FAN_C[1], back + 0.45), (0.25, 2 * FAN_R, 0.2), "trim")
    body.box("socket", (-2.6, FEET + 1.5, back + 0.1), (1.6, 1.2, 0.3), "body_hi")
    body.box("cable", (-2.6, FEET + 1.0, back + 0.55), (0.6, 0.6, 0.8), "slot")
    noz = body.group("nozzle", tuple(OUTLET)) if False else body
    one_axis_prism(noz, "nozzle", OUTLET + [0, 0, 0.85], Z, 1.7, NOZZLE_A, "chrome")
    one_axis_prism(noz, "nozzle_mouth", OUTLET + [0, 0, 0.1], Z, 0.25, NOZZLE_A * 0.68, "slot")
    one_axis_prism(noz, "nozzle_base", OUTLET + [0, 0, 1.55], Z, 0.5, NOZZLE_A + 0.45, "trim")

    heater = m.group("glow_heater", tuple(OUTLET))
    one_axis_prism(heater, "heater", OUTLET + [0, 0, 0.95], Z, 0.5, NOZZLE_A + 0.2, "heater")
    led = m.group("glow_led", (2.4, FEET + 3.6, front))
    led.box("led", (1.4, FEET + 4.6, front - 0.18), (0.7, 0.7, 0.1), "led_green")
    led.box("screen", (2.6, FEET + 3.1, front - 0.18), (2.6, 1.1, 0.1), "panel")
    fan = m.group("fan", tuple(FAN_C))
    one_axis_prism(fan, "hub", FAN_C, Z, 0.5, 0.6, "chrome")
    for k in range(5):                                          # five blades, turned about the fan's axis
        a = math.radians(72 * k + fan_turn)
        c = FAN_C + np.array([math.cos(a), math.sin(a), 0]) * (FAN_R * 0.52)
        fan.box(f"blade{k}", tuple(c), (FAN_R * 0.95, 0.9, 0.12), "chrome", rotation=(0, 0, 72 * k + fan_turn))

    if fog:
        fog_preview(m.group("fog", (0, 0, 0)))
    if rig:
        marks = m.group("rig", (0, 0, 0))
        marks.box("outlet", tuple(OUTLET), (0.6, 0.6, 0.6), "pivot")
        fbox(marks, "fan_axis", FAN_C, Z, Y, (6, 0.25, 0.25), "pivot")
        for (a, b) in st2.wire_edges():
            a, b = np.array(a, float), np.array(b, float)
            fbox(marks, f"wire{a}{b}", (a + b) / 2, b - a, (0, 1, 0) if abs((b - a)[1]) < 1 else (1, 0, 0),
                 (float(np.linalg.norm(b - a)) + 0.2, 0.2, 0.2), "wire")


def sprite_at(u, side, reach):
    """Session 2's path (FogSpike.place / scale), in units, from the outlet, front = -z."""
    out = reach * (1 - (1 - u) ** 2.2)
    rise = 0.38 * math.sin(math.pi * min(u * 1.6, 1.0)) + 0.11 * (u * u * (3 - 2 * u))
    p = OUTLET + np.array([side * u ** 1.3 * 1.6, rise, -out]) * 16
    return p, (0.3 + 2.4 * u ** 0.7) * 16


def fog_preview(g):
    rng = np.random.default_rng(3)
    for i in range(36):                                         # one moment: sprites of every age
        u = (i + rng.random()) / 36
        p, size = sprite_at(u, rng.normal() * 0.9, REACH * (0.75 + rng.random() * 0.5))
        r = size * 0.36                                         # the visible part of a soft puff
        g.blob(f"puff{i}", tuple(p), (r, r * 0.8, r), "fog_lit", layers=4, axes=("y",))


def checks():
    m = Model("size")
    build(m)
    lo, hi = m.bounds()
    out = {"size (blocks)": [round(float(v) / 16, 3) for v in hi - lo],
           "outlet (blocks, from the block's floor centre, front = -z)": [round(float(v) / 16, 3) for v in OUTLET],
           "inside one block": bool(np.all(lo >= [-8, 0, -8]) and np.all(hi <= [8, 16, 8])),
           "cubes": len(m.cubes), "bones": [g.name for g in m.groups if any(hasattr(c, "frm") for c in g.children)]}
    settled, _ = sprite_at(1.0, 0, REACH)
    out["settled cloud centre (blocks up)"] = round(float(settled[1]) / 16, 2)
    assert out["inside one block"], out
    return out


# ---- render --------------------------------------------------------------------------------------------------------------

DESIGN_VIEWS = [
    {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 32, "target": (0, 5, 0), "dist": 1.9, "height": 0.75,
     "lens": 45, "player": False},
    {"name": "back", "mode": "flat", "camera": "persp", "yaw": 212, "target": (0, 5, 0), "dist": 1.9, "height": 0.75,
     "lens": 45, "player": False},
    {"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
    {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.0, "lens": 40,
     "target_z": 0.35},
]
RIG_VIEWS = [
    {"name": "rig", "mode": "flat", "camera": "persp", "yaw": 35, "target": (0, 7, 0), "dist": 2.3, "height": 0.8,
     "lens": 45, "player": False},
    {"name": "fan", "mode": "flat", "camera": "persp", "yaw": 180, "target": (1.6, 3.8, 6.4), "dist": 1.0, "height": 0.1,
     "lens": 50, "player": False},
]
FOG_VIEWS = [{"name": "fog", "mode": "flat", "camera": "persp", "eye": (52, 22, 30), "look": (-4, 3, -24), "lens": 24,
              "player": True}]
NIGHT_VIEWS = [{"name": "night", "mode": "flat", "camera": "persp", "eye": (52, 22, 30), "look": (-4, 3, -24), "lens": 24,
                "player": True, "light": "FLAT"}]
LABELS = {"hero": "three-quarter", "back": "from behind: fan grille, socket", "front": "front", "side": "side",
          "clay": "clay with a player", "rig": "outlet, fan axis, click box", "fan": "the fan behind its grille",
          "fog": "the tested fog path, from the outlet", "night": "the same, at night"}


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
    m = Model("fogger")
    build(m)
    sc.run_blender(m.render_json(PALETTE), OUT / "design", DESIGN_VIEWS)
    strip("Fog machine, session 3: the stage fogger, locked",
          [(OUT / "design" / f"{v['name']}.png", LABELS[v["name"]]) for v in DESIGN_VIEWS], OUT / "design.png")
    m = Model("fogger_rig")
    build(m, rig=True, fan_turn=20)
    sc.run_blender(m.render_json(PALETTE), OUT / "rig", RIG_VIEWS)
    m = Model("fogger_fog")
    build(m, fog=True)
    sc.run_blender(m.render_json(PALETTE), OUT / "fog", FOG_VIEWS, player_at=(-1.8, -0.4))
    sc.run_blender(m.render_json(PALETTE), OUT / "fog", NIGHT_VIEWS, night=True, player_at=(-1.8, -0.4))
    strip("Fog machine, session 3: the rig and the fog from the real outlet",
          [(OUT / "rig" / "rig.png", LABELS["rig"]), (OUT / "rig" / "fan.png", LABELS["fan"]),
           (OUT / "fog" / "fog.png", LABELS["fog"]), (OUT / "fog" / "night.png", LABELS["night"])],
          OUT / "rig_and_fog.png", tw=440, th=330)
    (OUT / "checks.txt").write_text("\n".join(f"{k}: {v}" for k, v in info.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
