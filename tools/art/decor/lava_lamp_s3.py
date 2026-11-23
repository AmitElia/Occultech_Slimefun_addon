"""Lava lamp, session 3: rig and in-game spike (plan: docs/art/decor/lava_lamp/plan.md).

The table lamp from session 2 (approved at 1.14 blocks), rigged for BetterModel and loaded on test server b, to
answer what the renders can't:
- does the see-through glass work on item displays, with the wax inside it?
- does the wax look lit at night (bones tagged glow_)?
- does a light block placed by the Mythic skills light the room?
- how many displays does one lamp cost?

Findings (2026-11-23, real client on server b): one display per bone (8 a lamp; turns only add elements to a
bone's composite item); the half-clear glass reads clean, the dithered one reads as a checkerboard; glow_ bones keep
the wax lit in the dark, and the glass needs brightness{p=glass} or it goes grey at night; the light block lights the
floor around it. Mythic's command mechanic runs a tick late (after `remove @self`), so the light is placed and
removed with setblocktype at the lamp's own spot, never over a block that isn't air / light.

Two test models, the same rig with two glass textures:
- lava_lamp_t1: the liquid half-clear (alpha 110), the plain way;
- lava_lamp_t2: the liquid Bayer-dithered (texels either clear or solid, ~45% solid), the way that never writes
  depth for a half-clear texel (the boss ship checklist's rule).

Bones: base, glass, cap, and one glow_ bone per wax blob (each will move on its own in session 7). The model's origin
is the lamp's foot, on the block it stands on.

Writes docs/art/decor/lava_lamp/s3_rig/ (the models, atlases, a Mythic test pack) and, with `install`, copies them
into run-mythic-b. Run from the repository root: python tools/art/decor/lava_lamp_s3.py [install]
"""
import base64
import io
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit.bbmodel import Model, _uuid, add_hitbox  # noqa: E402
import lava_lamp_concepts as c1  # noqa: E402
import lava_lamp_s2 as s2  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s3_rig"
SERVER = ROOT / "run-mythic-b/plugins"
TEX = 256
DENSITY = 2                     # texels per model unit (32 a block)

COLOURS = {
    "copper": (184, 112, 70, 255), "copper_dark": (124, 70, 42, 255), "copper_lid": (100, 56, 34, 255),
    "wax_red": (240, 64, 30, 255), "liq_yellow": (250, 222, 120, 110),
}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def build():
    m = Model("lava_lamp")
    k = 1.0
    S = lambda *v: tuple(x * k for x in v)  # noqa: E731
    base = m.group("base", (0, 0, 0))
    y0, y1, a = S(*s2.FOOT)
    s2.square(base, "foot", y0 * 16, y1 * 16, a * 16, "copper_dark")
    s2.frustum4(base, "body", *S(*s2.BASE), "copper")
    y0, y1, a = S(*s2.COLLAR)
    s2.square(base, "collar", y0 * 16, y1 * 16, a * 16, "copper_dark")
    pts = [(y * k, r * k) for y, r in s2.GLASS]
    glass_r = c1.smooth_profile(pts)
    glass = m.group("glass", (0, pts[0][0] * 16, 0))
    s2.turned4(glass, "lo", pts[0][0], pts[1][0], glass_r, "liq_yellow", 1)
    s2.turned4(glass, "hi", pts[1][0], pts[2][0], glass_r, "liq_yellow", 2)
    cap = m.group("cap", (0, s2.CAP[0] * 16, 0))
    s2.frustum4(cap, "cap", *S(*s2.CAP), "copper")
    y0, y1, a = S(*s2.LID)
    s2.square(cap, "lid", y0 * 16, y1 * 16, a * 16, "copper_lid")
    for name, cy, rx, ry in s2.FRAMES["rising"]:
        bone = m.group(f"glow_wax_{name}", (0, cy * 16, 0))
        c1.wax(bone, name, cy, rx, ry, glass_r, "wax_red", inset=0.8)
    return m


# ---- UVs and the atlas -----------------------------------------------------------------------------------------------

FACE_DIMS = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}


def layout(m):
    """Every face its own island at DENSITY texels a unit (at least 1x1), shelf-packed. Returns {(cube, face): box}."""
    items = []
    for ci, c in enumerate(m.cubes):
        size = np.array(c.to) - np.array(c.frm)
        for f, (i, j) in FACE_DIMS.items():
            w = max(1, int(round(size[i] * DENSITY)))
            h = max(1, int(round(size[j] * DENSITY)))
            items.append((h, w, ci, f))
    items.sort(reverse=True)
    boxes, x, y, row = {}, 0, 0, 0
    for h, w, ci, f in items:
        if x + w > TEX:
            x, y, row = 0, y + row, 0
        boxes[(ci, f)] = (x, y, x + w, y + h)
        x, row = x + w, max(row, h)
    if y + row > TEX:
        raise SystemExit("atlas full")
    return boxes


def atlas(m, boxes, dither):
    img = np.zeros((TEX, TEX, 4), np.uint8)
    for (ci, f), (x0, y0, x1, y1) in boxes.items():
        col = COLOURS[m.cubes[ci].mat]
        cell = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        cell[:] = col
        if col[3] < 255:
            if dither:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                solid = BAYER[yy % 4, xx % 4] < 0.45
                cell[..., 3] = np.where(solid, 255, 0)
            if not dither:
                cell[..., 3] = col[3]
        else:
            shade = {"up": 1.0, "down": 0.7, "north": 0.88, "south": 0.88, "east": 0.8, "west": 0.8}[f]
            cell[..., :3] = (np.array(col[:3]) * shade).astype(np.uint8)
        img[y0:y1, x0:x1] = cell
    return Image.fromarray(img, "RGBA")


def to_bb(m, name, boxes, tex_img):
    bb = m.to_bbmodel(texture_size=(TEX, TEX))
    buf = io.BytesIO()
    tex_img.save(buf, "PNG")
    bb["textures"] = [{
        "name": f"{name}.png", "relative_path": f"{name}.png", "folder": "", "namespace": "", "id": "0",
        "group": "", "scope": 0, "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
        "use_as_default": False, "layers_enabled": False, "sync_to_project": "", "file_format": "png",
        "render_mode": "default", "render_sides": "auto", "wrap_mode": "limited", "pbr_channel": "color", "fps": 7,
        "force_translucent": False, "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
        "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": _uuid(f"{name}/texture"),
        "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}]
    for ci, el in enumerate(bb["elements"]):
        el["faces"] = {f: {"uv": list(boxes[(ci, f)]), "texture": 0} for f in FACE_DIMS}
    lo, hi = m.bounds()
    add_hitbox(bb, (float(lo[0]), 0.0, float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb["name"] = bb["model_identifier"] = name
    return bb


# ---- the Mythic test pack --------------------------------------------------------------------------------------------

def mythic(names):
    mobs, skills = [], []
    for n in names:
        M = n.upper()
        mobs.append(f"""{M}:
  Type: COW
  Display: '&6Lava lamp ({n})'
  Health: 20
  Options:
    NoAI: true
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    PreventRenaming: true
    PreventLeashing: true
    Collidable: false
    KnockbackResistance: 1
  Skills:
  - skill{{s={M}_PLACE}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad
  - skill{{s={M}_HURT}} @trigger ~onDamaged
  - skill{{s={M}_CLICKED}} @trigger ~onInteract
""")
        skills.append(f"""{M}_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s={M}_SETUP}}
{M}_SETUP:
  Skills:
  - model{{m={n};st=false}} @self
  - delay 2
  - brightness{{m={n};p=glass;b=15;s=15}} @self
  - setblocktype{{type="minecraft:light[level=12]"}} @selflocation ?blocktype{{t=AIR}}
{M}_CLICKED:
  Skills:
  - cancelevent
{M}_HURT:
  Skills:
  - cancelevent
  - skill{{s={M}_PICKUP}}
{M}_PICKUP:
  TargetConditions:
  - isplayer true
  Skills:
  - setblocktype{{type=AIR}} @selflocation ?blocktype{{t=LIGHT}}
  - command{{c="mm eggs give <target.name> {M} 1"}}
  - remove @self
""")
    return "\n".join(mobs), "\n".join(skills)


def main(args):
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "models").mkdir(parents=True)
    m = build()
    boxes = layout(m)
    names = []
    for name, dither in (("lava_lamp_t1", False), ("lava_lamp_t2", True)):
        img = atlas(m, boxes, dither)
        img.save(OUT / f"{name}_atlas.png")
        bb = to_bb(m, name, boxes, img)
        (OUT / "models" / f"{name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
        names.append(name)
    mobs, skills = mythic(names)
    pack = OUT / "MythicMobs/Packs/LavaLampTest"
    (pack / "Mobs").mkdir(parents=True)
    (pack / "Skills").mkdir(parents=True)
    (pack / "packinfo.yml").write_text("Name: LavaLampTest\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
    (pack / "Mobs/LavaLampTest.yml").write_text(mobs, encoding="utf-8")
    (pack / "Skills/LavaLampTest.yml").write_text(skills, encoding="utf-8")
    turns = {g.name: len({tuple(round(r, 2) for r in c.rotation) for c in g.children if hasattr(c, "rotation")})
             for g in m.groups}
    print("cubes", len(m.cubes), "bones", len(m.groups), "turns per bone", turns)
    if "install" in args:
        for f in (OUT / "models").iterdir():
            shutil.copy(f, SERVER / "BetterModel/models" / f.name)
        dst = SERVER / "MythicMobs/Packs/LavaLampTest"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(pack, dst)
        print("installed into", SERVER)


if __name__ == "__main__":
    main(sys.argv[1:])
