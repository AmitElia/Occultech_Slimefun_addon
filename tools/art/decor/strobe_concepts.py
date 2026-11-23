"""Strobe light, session 1: three takes as cuboid blockouts (plan: docs/art/decor/strobe/plan.md).

A moving decor block like the lava lamp (an Occultech block drawn by BetterModel): a party light that turns, throws
see-through, full-bright beams and flashes. It stands on a floor or hangs upside down from a ceiling. Session 1 decides
the silhouette and size only; beams and aim are one still frame.

- A, Moving head: the DJ fixture. A box base, a yoke that pans, a drum head that tilts in it, one tight beam.
- B, Rotating beacon: the party "police light". A squat drum with a coloured dome; inside, a bulb and two reflectors
  that spin, throwing two wide beams that sweep the room.
- C, Scanner bar: a bar on a U bracket that tilts, four small lens pods along it that fan out, four coloured beams,
  and a white strobe strip on top.

Each take renders twice: the fixture alone (lit, silhouette, clay with a player) and the show at night (beams on, on
the floor and hung upside down from a ceiling three blocks up).

Model units: 16 = one block, y up, the front faces -z. Run from the repository root:
python tools/art/decor/strobe_concepts.py [A] [B] [C]
"""
import json
import math
import shutil
import subprocess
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
from lava_lamp_concepts import frustum, lathe  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402


OUT = ROOT / "docs/art/decor/strobe/s1_concepts"
TAN = math.tan(math.radians(22.5))
CEILING = 48.0                                  # the ceiling's underside, units (three blocks up)

PALETTE = {
    "body": (34, 34, 40), "body_hi": (62, 62, 72), "trim": (96, 96, 108), "chrome": (196, 200, 208),
    "screen": (80, 220, 255), "lens": (236, 248, 255), "led": (255, 255, 255),
    "dome": (255, 140, 40, 110), "bulb": (255, 236, 190), "mirror": (214, 218, 226),
    "beam_white": (200, 236, 255, 52), "beam_amber": (255, 160, 50, 52),
    "beam_red": (255, 60, 60, 56), "beam_green": (70, 255, 110, 56), "beam_blue": (80, 120, 255, 60),
    "beam_magenta": (240, 70, 255, 56),
    "lens_red": (255, 90, 90), "lens_green": (110, 255, 140), "lens_blue": (120, 150, 255), "lens_magenta": (245, 110, 255),
    "ceiling": (7, 7, 9),
}


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def aim(pan, tilt):
    """The direction for a pan (degrees, + to the fixture's right) and tilt (degrees up from level), front = -z."""
    p, t = math.radians(pan), math.radians(tilt)
    return unit((math.sin(p) * math.cos(t), math.sin(t), -math.cos(p) * math.cos(t)))


def across(d):
    """Two directions square to d and to each other."""
    a = unit(np.cross(d, [0, 1, 0]) if abs(d[1]) < 0.95 else np.cross(d, [1, 0, 0]))
    return a, np.cross(d, a)


def prism(g, name, center, d, length, a, mat):
    """An octagonal bar along d: four bars at 45 degrees whose union is exactly the octagon of apothem a."""
    p, q = across(unit(d))
    s = 2 * a * TAN
    for k in range(4):
        ang = math.radians(45 * k)
        fbox(g, f"{name}_{k}", center, d, math.cos(ang) * p + math.sin(ang) * q, (length, 2 * a, s), mat)


def beam(g, name, start, d, length, r0, r1, mat, segments=10, plates=2):
    """A beam as crossed thin plates (the cheap game beam), widening in steps from r0 to r1 along d."""
    d = unit(d)
    p, q = across(d)
    start = np.array(start, float)
    for j in range(segments):
        fa, fb = j / segments, (j + 1) / segments
        w = 2 * (r0 + (r1 - r0) * (fa + fb) / 2)
        c = start + d * length * (fa + fb) / 2
        for k in range(plates):
            ang = math.pi * k / plates
            fbox(g, f"{name}_{j}_{k}", c, d, math.cos(ang) * p + math.sin(ang) * q, (length / segments, w, 0.15), mat)


# ==== the three takes ===================================================================================================

def take_a(m, beams):
    """Moving head: base box, a panning yoke, a tilting drum head, one tight beam."""
    pan, tilt = 22, 38
    base = m.group("base", (0, 0, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            base.box(f"foot{sx}{sz}", (sx * 3.6, 0.25, sz * 3.6), (1.4, 0.5, 1.4), "trim")
    base.box("body", (0, 2.25, 0), (9, 3.5, 9), "body")
    base.box("top", (0, 4.25, 0), (8, 0.5, 8), "body_hi")
    base.box("screen", (0, 2.4, -4.55), (3.2, 1.3, 0.2), "screen")
    base.box("vent", (0, 1.2, -4.55), (6, 0.5, 0.15), "trim")
    rot = math.radians(pan)
    right, front = np.array([math.cos(rot), 0, math.sin(rot)]), np.array([math.sin(rot), 0, -math.cos(rot)])
    yoke = m.group("yoke", (0, 4.5, 0))
    prism(yoke, "turret", (0, 5.1, 0), (0, 1, 0), 1.2, 2.6, "trim")
    fbox(yoke, "bar", (0, 6.3, 0), right, (0, 1, 0), (11.6, 1.2, 3.2), "body_hi")
    for sx in (-1, 1):
        fbox(yoke, f"arm{sx}", right * sx * 5.2 + [0, 9.6, 0], (0, 1, 0), right, (7.4, 1.2, 3.2), "body_hi")
    pivot = np.array([0, 11.2, 0])
    head = m.group("head", tuple(pivot))
    d = aim(pan, tilt)
    prism(head, "knobs", pivot, right, 9.4, 1.1, "chrome")
    prism(head, "drum", pivot + d * 0.6, d, 8.0, 3.5, "body")
    prism(head, "back", pivot - d * 4.0, d, 1.4, 2.6, "body_hi")
    prism(head, "bezel", pivot + d * 4.9, d, 1.0, 3.8, "trim")
    prism(head, "lens", pivot + d * 5.3, d, 0.4, 2.9, "lens")
    if beams:
        beam(m.group("beam", tuple(pivot)), "beam", pivot + d * 5.5, d, 84, 2.6, 11, "beam_white")


def take_b(m, beams):
    """Rotating beacon: a squat drum, a coloured dome, a bulb and two spinning reflectors, two wide sweeping beams."""
    turn = 62
    base = m.group("base", (0, 0, 0))
    lathe(base, "foot", 0.0, 0.06, lambda y: 0.29, "body")
    lathe(base, "drum", 0.06, 0.25, lambda y: 0.265, "body")
    lathe(base, "band", 0.25, 0.29, lambda y: 0.28, "chrome")
    base.box("switch", (0, 2.2, -4.35), (1.6, 1.0, 0.4), "trim")
    dome = m.group("dome", (0, 4.6, 0))
    frustum(dome, "wall", 0.29, 0.56, 0.255, 0.225, "dome", core=False)
    frustum(dome, "shoulder", 0.56, 0.66, 0.225, 0.13, "dome", core=False)
    lathe(dome, "top", 0.655, 0.675, lambda y: 0.13, "dome")
    lathe(dome, "knob", 0.675, 0.72, lambda y: 0.05, "chrome")
    spin = m.group("spinner", (0, 7, 0))
    prism(spin, "bulb", (0, 7.2, 0), (0, 1, 0), 4.4, 0.9, "bulb")
    prism(spin, "post", (0, 5.0, 0), (0, 1, 0), 0.8, 1.4, "trim")
    for side in (0, 180):
        d = aim(turn + side, 0)
        p, _ = across(d)
        for s in (-1, 1):                               # a reflector: two plates in a V behind the bulb, open to d
            along = unit(p * s * math.cos(math.radians(35)) + d * math.sin(math.radians(35)))
            fbox(spin, f"mirror{side}_{s}", -d * 1.3 + p * s * 1.2 + along * 0.4 + [0, 7.2, 0], along, (0, 1, 0),
                 (2.8, 4.0, 0.4), "mirror")
        if beams:
            beam(m.group(f"beam{side}", (0, 7, 0)), f"beam{side}", d * 3.9 + [0, 7.2, 0], d, 90, 1.6, 22, "beam_amber")


def take_c(m, beams):
    """Scanner bar: a U bracket, a tilting bar with four fanned lens pods, a white strobe strip on top."""
    tilt = 32
    bracket = m.group("bracket", (0, 0, 0))
    bracket.box("foot", (0, 0.5, 0), (22, 1.0, 5), "body_hi")
    for sx in (-1, 1):
        bracket.box(f"upright{sx}", (sx * 10.4, 4.0, 0), (1.0, 6.0, 3.0), "body_hi")
        prism(bracket, f"knob{sx}", (sx * 11.2, 6.2, 0), (1, 0, 0), 0.8, 1.2, "chrome")
    bar = m.group("bar", (0, 6.2, 0))
    up = aim(0, tilt + 90)                               # the bar's top face turns with the tilt
    fwd = aim(0, tilt)
    fbox(bar, "body", (0, 6.2, 0), (1, 0, 0), up, (19.4, 4.2, 4.2), "body")
    for sx in (-1, 1):
        fbox(bar, f"cap{sx}", (sx * 9.8, 6.2, 0), (1, 0, 0), up, (0.6, 4.6, 4.6), "chrome")
    fbox(bar, "strip", np.array([0, 6.2, 0]) + up * 2.2, (1, 0, 0), up, (16.0, 0.5, 1.4), "led")
    colours = ("red", "green", "blue", "magenta")
    for i, (x, fan) in enumerate(zip((-6.9, -2.3, 2.3, 6.9), (-28, -9, 9, 28))):
        d = aim(fan, tilt)
        root = np.array([x, 6.2, 0]) + fwd * 2.1
        pod = m.group(f"pod{i}", tuple(root))
        prism(pod, f"pod{i}", root + d * 1.3, d, 2.6, 1.8, "body_hi")
        prism(pod, f"lens{i}", root + d * 2.7, d, 0.3, 1.4, f"lens_{colours[i]}")
        if beams:
            beam(m.group(f"beam{i}", tuple(root)), f"beam{i}", root + d * 2.9, d, 80, 1.2, 8, f"beam_{colours[i]}")


TAKES = {
    "A": ("Moving head", take_a),
    "B": ("Rotating beacon", take_b),
    "C": ("Scanner bar", take_c),
}


# ==== render =============================================================================================================

def hung(boxes):
    """The fixture turned upside down (half a turn about z: the front stays at -z) and hung under the ceiling, plus
    the ceiling slab."""
    out = []
    for b in boxes:
        c = np.array(b["corners"])
        c = np.column_stack([-c[:, 0], CEILING - c[:, 1], c[:, 2]])
        out.append({**b, "corners": c.tolist()})
    slab = Model("ceiling")
    slab.root.box("slab", (0, CEILING + 1.5, -24), (160, 3, 160), "ceiling")
    return out + slab.render_json(PALETTE)


def run_blender(boxes, out, vs, night=False, player_at=(-0.95, 0.0)):
    out.mkdir(parents=True, exist_ok=True)
    job_file = out / "render_job.json"
    job = {"boxes": boxes, "out": out.as_posix(), "views": vs, "res": [900, 700], "player_at": player_at,
           "sky": (0.015, 0.015, 0.025) if night else (0.10, 0.09, 0.12),
           "ground": (0.045, 0.043, 0.05) if night else (0.22, 0.21, 0.23)}
    job_file.write_text(json.dumps(job), encoding="utf-8")
    result = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                             str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job_file)],
                            capture_output=True, text=True)
    if result.returncode or "RENDER_DONE" not in result.stdout:
        raise SystemExit(result.stdout[-3000:] + result.stderr[-3000:])
    job_file.unlink()


def fixture_views(size):
    t = (0, size[1] * 8, 0)
    return [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 32, "target": t, "dist": 0.9 + size[0] * 1.5,
         "height": 0.5, "lens": 45, "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.4, "lens": 40,
         "target_z": 0.6},
    ]


SHOW_VIEWS = {
    "floor": [{"name": "night_floor", "mode": "flat", "camera": "persp", "eye": (52, 30, -100), "look": (0, 20, -24),
               "lens": 22, "player": True, "light": "FLAT"}],
    "ceiling": [{"name": "night_ceiling", "mode": "flat", "camera": "persp", "eye": (52, 22, -100), "look": (0, 28, -24),
                 "lens": 22, "player": True, "light": "FLAT"}],
}

LABELS = {"hero": "three-quarter", "sil_side": "side silhouette", "clay": "clay with a player",
          "night_floor": "night, on the floor", "night_ceiling": "night, hung from a ceiling"}
ORDER = ("hero", "sil_side", "clay", "night_floor", "night_ceiling")


def main(args):
    takes = [t for t in "ABC" if t in args] or list("ABC")
    for take in takes:
        title, build = TAKES[take]
        bare = Model(f"strobe_{take}")
        build(bare, False)
        lo, hi = bare.bounds()
        size = [round(float(v) / 16, 2) for v in hi - lo]
        show = Model(f"strobe_{take}_show")
        build(show, True)
        d = OUT / take
        if d.exists():
            shutil.rmtree(d)
        run_blender(bare.render_json(PALETTE), d, fixture_views(size))
        run_blender(show.render_json(PALETTE), d, SHOW_VIEWS["floor"], night=True, player_at=(-1.4, 0.4))
        run_blender(hung(show.render_json(PALETTE)), d, SHOW_VIEWS["ceiling"], night=True, player_at=(-1.4, 0.4))
        print(take, "size (blocks)", size, "cubes", len(bare.cubes), "with beams", len(show.cubes))
        tw, th, pad, top = 360, 280, 10, 56
        img = Image.new("RGB", (pad + len(ORDER) * (tw + pad), top + th + 30 + pad), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Strobe, session 1: take {take}, {title} ({size[0]} x {size[1]} x {size[2]} blocks)",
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
    names = ("hero", "night_floor", "night_ceiling")
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + len(names) * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Strobe, session 1: three takes side by side", font=sheet._font(28), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {TAKES[take][0]}: {LABELS[name]}", font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
