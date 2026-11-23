"""Fog machine, session 5: paint (plan: docs/art/decor/fog_machine/plan.md).

Session 4's UVs and zones, painted in model space (as the lava lamp's and the strobe's session 5): every texel is
mapped back to the point of the fogger it shows and given that point's colour.

- casing: near-black, a one-texel highlight round the top edges, a darker foot row, a little shading from above;
- casing_hi: the lid lighter on top with a rim; the front panel with a bevel; the socket with its three pins;
- trim and chrome: lit from above (chrome with a gleam); the handle's top bright; rubber feet;
- slot: the vents black, the grille's recess black, the nozzle's mouth sooty (dark grey to black inside);
- glass: the fluid window: dense amber fog fluid up to a level with a light meniscus line, two bubbles, clear glass
  above with a straight highlight streak (a diagonal one stepped on the texel grid);
- heater: the ring hot at the front (yellow-orange) cooling to deep orange at the back;
- led: green with a bright core; screen: a dark panel with a fluid-level bar and a row of status dots.

Writes docs/art/decor/fog_machine/s5_paint/. With `install`, copies the painted model (with session 4's `spin` clip)
and a small Mythic test pack (one mob, FOGGER_PAINT) into run-mythic-b.
Run from the repository root: python tools/art/decor/fog_s5.py [install]
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosses import archevoker_s4 as a4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_s5 as l5  # noqa: E402
import fog_s3 as s3  # noqa: E402
import fog_s4 as s4  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s5_paint"
SERVER = ROOT / "run-mythic-b/plugins"
K = s4.K
LIGHT = np.array([0.35, 0.85, -0.4]) / np.linalg.norm([0.35, 0.85, -0.4])
LEVEL = s3.FEET + 2.4                           # the fluid's level in the window (units up)


def rgb(*v, a=255):
    return tuple(int(np.clip(x, 0, 255)) for x in v) + (a,)


def lit(col, n, amount=0.2):
    return np.array(col, float) * (1 - amount + 2 * amount * max(0.0, float(n @ LIGHT)))


def near_top(c, p, texels=1.0):
    return p[1] > c.to[1] - texels / K


def casing(c, f, p, n):
    base = np.array((40, 40, 46))
    if f == "up":
        edge = abs(p[0]) > s3.BODY_W / 2 - 1.0 / K or abs(p[2]) > s3.BODY_D / 2 - 1.0 / K
        return rgb(*(np.array((74, 74, 84)) if edge else base * 1.2))
    if f == "down":
        return rgb(*(base * 0.6))
    if near_top(c, p):
        return rgb(70, 70, 80)
    if p[1] < c.frm[1] + 1.0 / K:
        return rgb(*(base * 0.62))
    t = (p[1] - c.frm[1]) / (c.to[1] - c.frm[1])
    return rgb(*lit(base * (0.92 + 0.16 * t), n, 0.15))


def casing_hi(c, f, p, n):
    base = np.array((70, 70, 80))
    if c.name.startswith("socket"):
        if f == "south":
            for px in (-0.35, 0.0, 0.35):
                if abs(p[0] - (-2.6 + px)) < 0.17 and abs(p[1] - (s3.FEET + 1.5)) < 0.25:
                    return rgb(18, 18, 20)                       # the three pins' holes
        return rgb(*lit(base * 0.85, n))
    if c.name.startswith("panel") and f == "north":
        u, v = abs(p[0] - 2.4), abs(p[1] - (s3.FEET + 3.6))
        if u > 1.7 - 1.0 / K or v > 1.5 - 1.0 / K:
            return rgb(96, 96, 108)                              # the bevel
        return rgb(*(base * 0.8))
    if f == "up":
        rim = abs(p[0]) > (s3.BODY_W - 0.6) / 2 - 1.0 / K or abs(p[2] - 0.3) > (s3.BODY_D - 0.9) / 2 - 1.0 / K
        return rgb(*(base * (1.35 if rim else 1.15)))
    return rgb(*lit(base, n))


def trim(c, f, p, n):
    base = np.array((118, 118, 130))
    if c.name.startswith("foot"):
        return rgb(34, 34, 38)                                    # rubber
    if c.name.startswith("handle") and f == "up":
        return rgb(160, 160, 172)
    if c.name.startswith("nozzle_base") and f == "north":
        return rgb(*(base * 0.8))
    return rgb(*lit(base, n, 0.25))


def chrome(c, f, p, n):
    g = max(0.0, float(n @ LIGHT))
    col = np.array((146, 150, 160)) + np.array((104, 100, 94)) * g ** 1.6
    if c.name.startswith("nozzle") and f == "north":
        r = math.hypot(p[0] - s3.OUTLET[0], p[1] - s3.OUTLET[1])
        soot = np.clip((s3.NOZZLE_A - r) / s3.NOZZLE_A * 1.6, 0, 1)   # darker towards the mouth
        col = col * (1 - 0.55 * soot)
    if c.name.startswith("knob") and f == "north":
        if abs(p[0] - 2.4) < 0.17 and p[1] > s3.FEET + 1.4:
            return rgb(40, 40, 44)                                # the dial's pointer
    if c.name.startswith("blade"):
        col = col * 0.9
    return rgb(*col)


def slot(c, f, p, n):
    if c.name.startswith("nozzle_mouth"):
        r = math.hypot(p[0] - s3.OUTLET[0], p[1] - s3.OUTLET[1])
        k = np.clip(r / (s3.NOZZLE_A * 0.68), 0, 1)
        return rgb(*(np.array((8, 8, 9)) * (1 - k) + np.array((46, 42, 40)) * k))   # soot ring to black
    if c.name.startswith("cable"):
        return rgb(*lit(np.array((26, 26, 30)), n, 0.3))
    return rgb(8, 8, 10)


def glass(c, f, p, n):
    """The fluid window (faces -x outwards): fluid up to LEVEL, then clear glass with a highlight."""
    y, z = p[1], p[2]
    if f != "west":
        return rgb(120, 96, 60, a=140)
    if abs(y - LEVEL) < 0.5 / K:
        return rgb(255, 232, 170, a=230)                          # the meniscus
    if y < LEVEL:
        for by, bz in ((s3.FEET + 1.5, -1.6), (s3.FEET + 2.0, -3.0)):
            if math.hypot(y - by, z - bz) < 0.3:
                return rgb(255, 240, 200, a=220)                  # bubbles
        t = (LEVEL - y) / 2.4
        return rgb(*(np.array((252, 200, 100)) * (1 - 0.22 * t)), a=238)
    if -3.4 < z < -2.75:                                          # a straight streak down the empty glass (a slanted
        return rgb(240, 248, 255, a=170)                          # one steps on the texel grid, the lamp's lesson)
    return rgb(200, 214, 224, a=70)


def heater(c, f, p, n):
    t = np.clip((p[2] - (s3.OUTLET[2] + 0.7)) / 0.5, 0, 1)        # 0 at its front, 1 at its back
    col = np.array((255, 210, 96)) * (1 - t) + np.array((232, 92, 28)) * t
    if f == "north":
        col = np.array((255, 222, 120))
    return rgb(*col)


def led(c, f, p, n):
    if c.name.startswith("screen"):
        if f != "north":
            return rgb(10, 40, 48)
        tx = int((p[0] - 1.3) * K)                                # 0..7
        ty = int((s3.FEET + 3.65 - p[1]) * K)                     # 0..3
        if ty == 1 and 1 <= tx <= 6:
            return rgb(240, 200, 90) if tx <= 4 else rgb(70, 60, 40)    # the fluid level bar
        if ty == 2 and tx in (1, 3, 5):
            return rgb(80, 230, 255)
        return rgb(8, 30, 40)
    r = math.hypot(p[0] - 1.4, p[1] - (s3.FEET + 4.6))
    return rgb(190, 255, 200) if r < 0.2 and f == "north" else rgb(60, 235, 100)


PAINT = {"casing": casing, "casing_hi": casing_hi, "trim": trim, "chrome": chrome, "slot": slot, "glass": glass,
         "heater": heater, "led": led, "screen": led}


def build_atlas(m, keys):
    s4.b4.SIZE = s4.ATLAS_W
    positions, used, height = s4.b4.pack({k: (k[2], k[3]) for k in keys.values()})
    img = np.zeros((height, s4.ATLAS_W, 4), np.uint8)
    filled = np.zeros((height, s4.ATLAS_W), bool)
    done = set()
    for (ci, f), key in keys.items():
        if key in done:
            continue
        done.add(key)
        x, y, w, h = positions[key]
        cube = m.cubes[ci]
        point, n = l5.face_frame(cube, f)
        patch = np.zeros((h, w, 4), np.uint8)
        for ty in range(h):
            for tx in range(w):
                patch[ty, tx] = PAINT[cube.mat](cube, f, point((tx + 0.5) / w, (ty + 0.5) / h), n)
        img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(patch, ((1, 1), (1, 1), (0, 0)), mode="edge")
        filled[y - 1:y + h + 1, x - 1:x + w + 1] = True
    return Image.fromarray(l5.bleed(img, filled), "RGBA"), positions, used, height


def model(name, m, keys, positions, path, height):
    a4.GLOWING = s4.GLOWING
    lo, hi = m.bounds()
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height,
                                ((float(lo[0]), float(lo[1]), float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2]))))
    bb["name"] = bb["model_identifier"] = name
    bb["animations"] = [s4.spin_clip(name)]
    bb["animations"][0]["name"] = "idle"                          # the review mob plays it by itself
    return bb


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md" and not old.name.startswith("ingame"):
            old.unlink()
    m = s4.rig()
    keys, _ = s4.island_keys(m)
    atlas, positions, used, height = build_atlas(m, keys)
    path = OUT / f"{s4.NAME}.png"
    atlas.save(path)
    atlas.resize((atlas.width * 3, atlas.height * 3), Image.NEAREST).crop((0, 0, atlas.width * 3, used * 3)).save(
        OUT / "atlas_x3.png")
    gpath = OUT / f"{s4.NAME}_grey.png"
    grey(atlas).save(gpath)
    bb = model(s4.NAME, m, keys, positions, path, height)
    (OUT / f"{s4.NAME}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    s4.render(m, bb, path, OUT / "colour")
    s4.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Fog machine: paint (session 5)", s4.VIEWS, name="sheet.png")
    alpha = np.array(atlas)[..., 3]
    print("half-clear texels", int(((alpha > 0) & (alpha < 255)).sum()))

    if "install" in argv:
        name = "fog_machine_paint"
        b = model(name, s4.rig(name), keys, positions, path, height)
        (SERVER / "BetterModel/models" / f"{name}.bbmodel").write_text(json.dumps(b, separators=(",", ":")) + "\n",
                                                                       encoding="utf-8")
        pack = SERVER / "MythicMobs/Packs/FogTest"
        if pack.exists():
            shutil.rmtree(pack)
        (pack / "Mobs").mkdir(parents=True)
        (pack / "Skills").mkdir(parents=True)
        (pack / "packinfo.yml").write_text("Name: FogTest\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
        (pack / "Mobs/FogTest.yml").write_text("""FOGGER_PAINT:
  Type: COW
  Display: '&7Fog machine (paint)'
  Health: 20
  Options:
    NoAI: true
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
  Skills:
  - skill{s=FOGGER_PAINT_PLACE} @self ~onSpawn
  - skill{s=FOGGER_PAINT_SETUP} @self ~onLoad
""", encoding="utf-8")
        (pack / "Skills/FogTest.yml").write_text(f"""FOGGER_PAINT_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s=FOGGER_PAINT_SETUP}}
FOGGER_PAINT_SETUP:
  Skills:
  - model{{m={name};st=false}} @self
""", encoding="utf-8")
        print("installed", name)


if __name__ == "__main__":
    main(sys.argv[1:])
