"""Strobe, session 5: paint (plan: docs/art/decor/strobe/plan.md).

The session 4 UVs and zones, painted in model space (as the lava lamp's session 5): every texel of every island is
mapped back to the point of the strobe it shows and given the colour of that point.

The user's direction (2026-11-23): the strobe's variants are different coloured LIGHTS. So everything that carries the
light (the lens, the beam, the new glare) is painted white and grey only, and the game tints it per variant; the
casing stays one look.

- the beam: the core raised (alpha up to 235, was 170) with a hotter centre line, and a slower fade over the first two
  blocks (session 4's value check: the tinted beams faded too soon);
- the glare: a new flat disc in front of the lens, facing along the beam, with a soft round glow and a faint cross
  glint. Looking straight down the beam its crossed plates are edge-on and vanish (session 3); the glare fills that
  view. It lives in the beam's bone, so it tints and flashes with the beam;
- the lens: fresnel rings, white to light grey, with a hot centre;
- the casing: near-black with one-texel edge highlights, vent slots in the base's sides and back and in the drum's
  back plate, coloured buttons, a little pixel display on the screen, chrome with a gleam from above.

Checks: the beam against the room (session 4's table) for the old tints and a lighter set proposed for the colour
variants; no half-clear texels outside the beam and glare.

Writes docs/art/decor/strobe/s5_paint/. With `install`, copies a floor and a hung model (with session 3's test clip)
and a Mythic test pack into run-mythic-b.
Run from the repository root: python tools/art/decor/strobe_s5.py [install]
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
from bosskit.bbmodel import FACES  # noqa: E402
from bosses import archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_s5 as l5  # noqa: E402
import strobe_s3 as s3  # noqa: E402
import strobe_s4 as s4  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s5_paint"
SERVER = ROOT / "run-mythic-b/plugins"
K = s4.K
GLARE_R = 4.6                         # the glare disc's half-width, units (the lens is 2.4)
GLARE_W = 32                          # its texture, texels a side
LIGHT = np.array([0.35, 0.85, 0.4]) / np.linalg.norm([0.35, 0.85, 0.4])

# a lighter tint set for the colour variants (a tint can only darken the white beam), checked beside the old one
VARIANT_TINTS = {"white": (255, 255, 255), "red": (255, 92, 92), "orange": (255, 150, 60), "amber": (255, 200, 80),
                 "green": (90, 255, 120), "cyan": (70, 230, 255), "blue": (110, 150, 255), "violet": (190, 120, 255),
                 "pink": (255, 110, 220)}


# ---- the rig: session 3's, plus the glare --------------------------------------------------------------------------

def rig(name=s4.NAME, ceiling=False):
    m = s3.build(name, ceiling)
    beam = next(g for g in m.groups if g.name == "glow_beam")
    centre = (0.0, s3.s2.PIVOT_Y, s3.LENS_Z - 0.06)
    beam.box("glare", centre, (2 * GLARE_R, 2 * GLARE_R, 0.02), "glare")
    for c in m.cubes:
        c.mat = "glare" if c.mat == "glare" else s4.zone(c)
    return m


# ---- textures for the light (white; the game tints them) -------------------------------------------------------------

def wedge():
    """The beam: half-width R0 -> R1 along the plate; alpha = a soft body plus a hot centre line, times a fade that
    stays high over the first two blocks. Rows: 0 = the lens."""
    v = (np.arange(s3.BEAM_L) + 0.5) / s3.BEAM_L
    u = (np.arange(s3.BEAM_W) + 0.5) / s3.BEAM_W * 2 - 1
    half = (s3.R0 + (s3.R1 - s3.R0) * v) / s3.R1
    x = np.abs(u)[None, :] / half[:, None]
    body = np.clip(1 - x * x, 0, 1) ** 1.2
    line = np.exp(-(x / 0.22) ** 2)
    across = 0.62 * body + 0.38 * line
    knee = 2 / 6                                         # the first two of the six blocks
    along = np.where(v < knee, 1 - 0.28 * v / knee, 0.72 * ((1 - v) / (1 - knee)) ** 1.5)
    a = np.clip(across * along[:, None] * 235, 0, 235)
    img = np.zeros((s3.BEAM_L, s3.BEAM_W, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = a.astype(np.uint8)
    return img


def glare():
    """A soft round glow with a faint four-point glint, white."""
    c = (np.arange(GLARE_W) + 0.5) / GLARE_W * 2 - 1
    X, Y = np.meshgrid(c, c)
    r = np.hypot(X, Y)
    glow = np.exp(-(r / 0.42) ** 2)
    cross = (np.exp(-(Y / 0.05) ** 2) + np.exp(-(X / 0.05) ** 2)) * np.clip(1 - r, 0, 1) ** 1.5
    a = np.clip(220 * glow + 110 * cross, 0, 235) * (r < 1)
    img = np.zeros((GLARE_W, GLARE_W, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = a.astype(np.uint8)
    return img


# ---- the paint per zone ----------------------------------------------------------------------------------------------

def rgb(*v):
    return tuple(int(np.clip(x, 0, 255)) for x in v) + (255,)


def lit(col, n, amount=0.18):
    """A little shading from above, on top of the game's own, so facets read as forms."""
    k = 1 - amount + 2 * amount * max(0.0, float(n @ LIGHT))
    return np.array(col, float) * k


def near_top(c, p):
    return p[1] > c.to[1] - 1.0 / K


def casing(c, f, p, n):
    base = np.array((34, 34, 40))
    key = c.name.split("_")[0]
    if key == "body":
        if f == "up":
            edge = max(abs(p[0]), abs(p[2])) > s3.s2.BASE_W / 2 - 1.0 / K
            return rgb(*(np.array((76, 76, 86)) if edge else lit(base * 1.25, n)))
        if f == "down":
            return rgb(*(base * 0.6))
        if near_top(c, p):
            return rgb(70, 70, 80)                              # the rim under the bevel
        if p[1] < c.frm[1] + 1.0 / K:
            return rgb(*(base * 0.65))
        if f in ("east", "west", "south") and 1.0 < p[1] < 2.9:
            across = p[2] if f in ("east", "west") else p[0]
            if abs(across) < 3.3 and int((p[1] - 1.0) * K) % 2 == 0:
                return rgb(14, 14, 17)                          # vent slots
        return rgb(*lit(base, n))
    # the drum: facets shaded, a bright edge round the front, a panel line ahead of the ribs
    front = s3.LENS_Z + 0.9
    if f in ("north", "south"):
        return rgb(*lit(base * 1.15, n))
    if p[2] < front + 1.0 / K:
        return rgb(*lit(np.array((78, 78, 90)), n))
    if abs(p[2] - 0.2) < 0.5 / K:
        return rgb(*(base * 0.55))
    return rgb(*lit(base, n, 0.3))


def casing_hi(c, f, p, n):
    base = np.array((72, 72, 82))
    key = c.name.split("_")[0]
    if key == "back" and f == "south":
        r = math.hypot(p[0], p[1] - s3.s2.PIVOT_Y)
        if r < 1.9 and int((p[1] - s3.s2.PIVOT_Y + 2) * K) % 2 == 0:
            return rgb(26, 26, 30)                              # the fan grille
        return rgb(*lit(base * 0.9, n))
    if key in ("arm1", "arm-1") and f in ("east", "west") and abs(p[2]) < 0.5 / K + 0.2:
        return rgb(*(base * 0.6))                               # a groove down the arm
    if f == "up" or (f not in ("down",) and hasattr(c, "to") and near_top(c, p) and key in ("bevel", "bar")):
        return rgb(*lit(base * 1.22, n))
    if f == "down":
        return rgb(*(base * 0.7))
    return rgb(*lit(base, n, 0.25))


BUTTONS = [(220, 64, 52), (245, 180, 48), (76, 200, 96), (150, 150, 162)]


def trim(c, f, p, n):
    key = c.name.split("_")[0]
    base = np.array((124, 124, 136))
    if key.startswith("button"):
        col = np.array(BUTTONS[int(key[-1])])
        return rgb(*(col * (1.0 if f in ("north", "up") else 0.7)))
    if key.startswith("foot"):
        return rgb(40, 40, 44)
    if key.startswith("handle"):
        return rgb(30, 30, 34) if not near_top(c, p) else rgb(96, 96, 106)
    if key == "bezel":
        if f == "north":
            r = math.hypot(p[0], p[1] - s3.s2.PIVOT_Y)
            if r > s3.s2.DRUM_A + 0.2 - 1.2 / K:
                return rgb(196, 196, 208)                       # the outer rim
            if r < s3.s2.LENS_A + 1.0 / K:
                return rgb(70, 70, 80)                          # the dark ring round the lens
            return rgb(150, 150, 162)
        return rgb(*lit(base, n, 0.3))
    return rgb(*lit(base * 0.9, n, 0.3))                         # the tilt motors


def chrome(c, f, p, n):
    key = c.name.split("_")[0]
    g = max(0.0, float(n @ LIGHT))
    col = np.array((150, 154, 164)) + np.array((100, 98, 92)) * g ** 2
    if key.startswith("knob") and f in ("east", "west"):
        cx = p[1] - s3.s2.PIVOT_Y
        if math.hypot(cx, p[2]) < 0.45:
            return rgb(60, 62, 70)                              # the screw head
    return rgb(*col)


def screen(c, f, p, n):
    """A tiny lit display: a dark blue panel, a row of readout dots and a level meter."""
    if f != "north":
        return rgb(10, 40, 60)
    tx = int((p[0] + 1.7) * K)                                  # 0..9 across
    ty = int((2.85 - p[1]) * K)                                 # 0..3 down
    if ty == 1 and tx in (1, 2, 3, 5, 6, 7):
        return rgb(150, 245, 255)
    if ty == 2 and 1 <= tx <= 7:
        return rgb(60, 230, 160) if tx <= 5 else rgb(30, 90, 90)
    return rgb(8, 34, 52)


def lens(c, f, p, n):
    """Fresnel rings, white to light grey (the game tints them with the light)."""
    if f != "north":
        return rgb(210, 210, 210)
    r = math.hypot(p[0], p[1] - s3.s2.PIVOT_Y)
    if r < 0.55:
        return rgb(255, 255, 255)
    if r > s3.s2.LENS_A - 0.9 / K:
        return rgb(196, 196, 196)
    return rgb(255, 255, 255) if int(r / 0.5) % 2 else rgb(222, 222, 222)


PAINT = {"casing": casing, "casing_hi": casing_hi, "trim": trim, "chrome": chrome, "screen": screen, "lens": lens}


def casing_keys(m):
    """Session 4's islands, without the glare (it has its own texture, like the beam)."""
    keys, _ = s4.island_keys(m)
    return {k: v for k, v in keys.items() if m.cubes[k[0]].mat != "glare"}


# ---- the atlas -------------------------------------------------------------------------------------------------------

def build_atlas(m, keys):
    s4.b4.SIZE = s4.ATLAS_W
    strips = {"VL": (s3.BEAM_W, s3.BEAM_L), "HL": (s3.BEAM_L, s3.BEAM_W), "GLARE": (GLARE_W, GLARE_W), "CLEAR": (4, 4)}
    sizes = {k: (k[2], k[3]) for k in keys.values()}
    sizes.update({("strip", name): wh for name, wh in strips.items()})
    positions, used, height = s4.b4.pack(sizes)
    img = np.zeros((height, s4.ATLAS_W, 4), np.uint8)
    filled = np.zeros((height, s4.ATLAS_W), bool)
    w_ = wedge()
    art = {"VL": w_, "HL": np.ascontiguousarray(np.transpose(w_, (1, 0, 2))), "GLARE": glare(),
           "CLEAR": np.zeros((4, 4, 4), np.uint8)}
    where = {}
    for key in [k for k in positions if k[0] == "strip"]:
        x, y, w, h = positions.pop(key)
        where[key[1]] = (x, y)
        img[y:y + h, x:x + w] = art[key[1]]
        filled[y - 1:y + h + 1, x - 1:x + w + 1] = True          # light strips keep their clear surroundings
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
    out = l5.bleed(img, filled)
    for name in ("VL", "HL", "GLARE", "CLEAR"):                 # the bleed must not tint the light strips' alpha
        x, y = where[name]
        h, w = art[name].shape[:2]
        out[y:y + h, x:x + w] = art[name]
    return Image.fromarray(out, "RGBA"), positions, used, height, where


def light_faces(bb, m, where):
    """The beam's and the glare's faces (the session 3 layout for the beam; the glare's front face only)."""
    s3.VL, s3.HL, s3.CLEAR = where["VL"], where["HL"], where["CLEAR"]
    x, y = where["CLEAR"]
    clear = [x, y, x + 4, y + 4]
    gx, gy = where["GLARE"]
    for i, c in enumerate(m.cubes):
        if c.mat.startswith("beam"):
            bb["elements"][i]["faces"] = {f: {"uv": s3.beam_uv(f, c.mat), "texture": 0} for f in FACES}
        elif c.mat == "glare":
            bb["elements"][i]["faces"] = {f: {"uv": [gx, gy, gx + GLARE_W, gy + GLARE_W] if f == "north" else clear,
                                              "texture": 0} for f in FACES}
        else:
            continue
        bb["elements"][i]["light_emission"] = 15


def to_bb(m, name, keys, positions, path, height, where, clip=True):
    a4.GLOWING = s4.GLOWING + ("glare",)
    body = [c for c in m.cubes if not (c.mat.startswith("beam") or c.mat == "glare")]
    pts = np.vstack([c.corners() for c in body])
    lo, hi = pts.min(0), pts.max(0)
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height,
                                ((float(lo[0]), float(lo[1]), float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2]))))
    light_faces(bb, m, where)
    bb["name"] = bb["model_identifier"] = name
    if clip:
        bb["animations"] = [s3.clip(name)]
    return bb


# ---- checks ----------------------------------------------------------------------------------------------------------

def beam_table(tints):
    core = wedge()[:, s3.BEAM_W // 2, 3].astype(float) / 255
    rows = {}
    for tname, tint in tints.items():
        for rname, room_l in s4.ROOMS.items():
            room = np.full(3, s4.srgb_of(room_l))
            seen = core[:, None] * np.array(tint, float) + (1 - core[:, None]) * room
            apart = np.array([abs(v4.luminance(c) - room_l) for c in seen])
            ok = np.nonzero(apart >= s4.READABLE)[0]
            reach = (ok.max() + 1) / len(core) if len(ok) else 0.0
            rows.setdefault(tname, {})[rname] = [round(reach * s3.s2.BEAM_LEN / 16, 1), round(float(apart[0]))]
    return rows


# ---- the Mythic test pack ------------------------------------------------------------------------------------------------

def mythic(names):
    mobs, skills = [], []
    for n in names:
        M = n.upper()
        hung = n.endswith("_ceiling")
        mobs.append(f"""{M}:
  Type: {'CHICKEN' if hung else 'COW'}
  Display: '&bStrobe ({n})'
  Health: 20
  Options:
    NoAI: true
    Invincible: false
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
  Skills:
  - skill{{s={M}_PLACE}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad
  - skill{{s={M}_COLOURS}} @self ~onInteract
""")
        tints = "\n".join(f"  - tint{{m={n};p=glow_beam;color={c}}} @self\n  - tint{{m={n};p=glow_lens;color={c}}} @self\n"
                          f"  - delay 40" for c in ("%02X%02X%02X" % t for t in VARIANT_TINTS.values()))
        skills.append(f"""{M}_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s={M}_SETUP}}
{M}_SETUP:
  Skills:
  - model{{m={n};st=false}} @self
{M}_COLOURS:
  Cooldown: 20
  Skills:
  - cancelevent
{tints}
  - tint{{m={n};p=glow_beam;color=FFFFFF}} @self
  - tint{{m={n};p=glow_lens;color=FFFFFF}} @self
""")
    return "\n".join(mobs), "\n".join(skills)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = rig()
    keys = casing_keys(m)
    atlas, positions, used, height, where = build_atlas(m, keys)
    path = OUT / f"{s4.NAME}.png"
    atlas.save(path)
    atlas.resize((atlas.width * 3, atlas.height * 3), Image.NEAREST).save(OUT / "atlas_x3.png")
    gpath = OUT / f"{s4.NAME}_grey.png"
    grey(atlas).save(gpath)

    bb = to_bb(m, s4.NAME, keys, positions, path, height, where, clip=False)
    (OUT / f"{s4.NAME}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    s4.GLOWING = s4.GLOWING + ("glare",) if "glare" not in s4.GLOWING else s4.GLOWING
    s4.render(m, bb, path, OUT / "colour")
    s4.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Strobe: paint (session 5)", s4.VIEWS, name="sheet.png")

    alpha = np.array(atlas)[..., 3]
    half = (alpha > 0) & (alpha < 255)
    light = np.zeros_like(half)
    for name, (w, h) in {"VL": (s3.BEAM_W, s3.BEAM_L), "HL": (s3.BEAM_L, s3.BEAM_W), "GLARE": (GLARE_W, GLARE_W)}.items():
        x, y = where[name]
        light[y:y + h, x:x + w] = True
    report = {"half_clear_texels_outside_the_light": int((half & ~light).sum()),
              "beam_core_alpha_at_lens": int(wedge()[0, s3.BEAM_W // 2, 3]),
              "beam_against_the_room_old_tints [blocks readable, L* apart at the lens]": beam_table(s4.TINTS),
              "beam_against_the_room_variant_tints": beam_table(VARIANT_TINTS)}
    (OUT / "paint_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))

    if "install" in argv:
        names = []
        models = SERVER / "BetterModel/models"
        for hung in (False, True):
            name = "strobe_paint" + ("_ceiling" if hung else "")
            mm = rig(name, hung)
            b = to_bb(mm, name, keys, positions, path, height, where)
            (models / f"{name}.bbmodel").write_text(json.dumps(b, separators=(",", ":")) + "\n", encoding="utf-8")
            names.append(name)
        mobs, skills = mythic(names)
        pack = SERVER / "MythicMobs/Packs/StrobePaint"
        (pack / "Mobs").mkdir(parents=True, exist_ok=True)
        (pack / "Skills").mkdir(parents=True, exist_ok=True)
        (pack / "packinfo.yml").write_text("Name: StrobePaint\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
        (pack / "Mobs/StrobePaint.yml").write_text(mobs, encoding="utf-8")
        (pack / "Skills/StrobePaint.yml").write_text(skills, encoding="utf-8")
        print("installed", names)


if __name__ == "__main__":
    main(sys.argv[1:])
