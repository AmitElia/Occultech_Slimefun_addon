"""F1 racer mount, session 5: texture painting (plan: docs/art/mounts/racer/plan.md).

Round 2 (the user: keep all three as separate paint jobs of the same car, more detail, closer to real liveries with
sponsors and logos, and the server's logo). Paints session 4's layout (same islands, one 512 x 256 atlas) three ways,
each its own review model. No real brand: the sponsors are the server (Adults Night Out: its beer mug and "ANO"),
Occultech, and invented names; no real team's scheme or number style.

- Eclipse (13): deep violet fading through a dithered blend into exposed carbon low down, gold accents (a chevron on
  the cover, a line along each ramp, the nose's lettering, rim lips).
- Sunset (21): warm cream with a dithered magenta-to-orange sweep raking back across the sidepods and cover, exposed
  carbon below, magenta lettering.
- Arcane (66): charcoal over exposed carbon, cyan accents (a ring on the cover, a line along each ramp, the lettering).

Decals (racer_decals.py), placed like a real car's, each tilted to its panel so its letters land on the texel rows:
- the server's beer mug (12 x 12) on both rear wing endplates; "ANO" on the sidepods (with an orange drop shadow, as
  in the server's wordmark), on the rear wing's main plane (outlined) and on the front wing;
- "OCCULTECH" along the nose's top; the Occultech emblem (a summoning circle) on the airbox's sides;
- the race number on a plate on the engine cover's sides; an invented sponsor on the cover's tail;
- rim lips, mirrors and wheel nuts in the livery's accent.

Shared paint, as round 1: form only (the game shades by face direction), baked ambient occlusion, carbon twill,
slicks with a compound ring and lettering, five-spoke rims, panel lines, the plank's grain, a segmented rain light.
Every texel is fully opaque.

Run from the repository root: python tools/art/mounts/racer_s5.py [eclipse] [sunset] [arcane] [--no-server]
"""
import json
import math
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, brood_s4 as b4, brood_s5 as b5  # noqa: E402
from bosses import volley_crone_s5 as v5  # noqa: E402
from bosses.coven_s5 import make_ramp  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
import racer_decals as dc  # noqa: E402
import racer_s2 as s2  # noqa: E402
import racer_s3 as s3  # noqa: E402
import racer_s4 as s4  # noqa: E402
import racer_take2 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s5_paint"
U = t2.U
LIFT = s2.RIDE_LIFT
noise = v5.noise
K = 3                                          # texels a model unit: 48 a block (the user: higher resolution)
ATLAS_W = 1024


def ramp(rgb, n=9, dark=None, light=None):
    """Hue-shifted: shadows toward a cool violet, lights toward a warm white."""
    r = np.array(rgb, float)
    d = np.array(dark, float) if dark is not None else r * 0.34 + np.array([6, 4, 18])
    li = np.array(light, float) if light is not None else r + (np.array([255, 246, 228]) - r) * 0.5
    return make_ramp(tuple(d), tuple(r), tuple(li), n)


SHARED = {
    "carbon": ramp((40, 40, 46), light=(96, 96, 104)), "wing": ramp((54, 54, 62), light=(112, 112, 120)),
    "susp": ramp((28, 28, 32), light=(70, 70, 76)),
    "inlet": ramp((10, 10, 13), 5), "plank": ramp((150, 118, 80)), "tyre": ramp((32, 32, 36)),
    "rim": ramp((156, 158, 166), light=(236, 238, 242)), "seat": ramp((92, 84, 76)),
    "light": [(120, 10, 10), (180, 20, 18), (236, 42, 40), (255, 110, 96), (255, 196, 186)],
    "compound": ramp((236, 200, 40)), "letter": ramp((200, 200, 204)),
    "w": ramp((240, 240, 236), light=(255, 255, 252)), "k": ramp((18, 16, 22), light=(60, 58, 66)),
    # the server's colours (its wordmark and mug)
    "y": ramp((246, 190, 0)), "o": ramp((232, 124, 0)),
    "foam": ramp((250, 240, 214), light=(255, 252, 240)), "foam_dark": ramp((247, 214, 140)),
    "beer": ramp((246, 190, 0)), "beer_mid": ramp((232, 124, 0)), "beer_dark": ramp((198, 98, 0)),
    "beer_deep": ramp((140, 40, 0)), "glass": ramp((196, 190, 166)), "glass_dark": ramp((148, 138, 152)),
}
MUG_ROWS, MUG_ZONES, MUG_COLOURS = dc.mug_art(ROOT / "tools/art/mounts/source/ano_mug.png")
for _name, _rgb in MUG_COLOURS.items():
    SHARED[_name] = ramp(_rgb)

LIVERIES = {
    "eclipse": {"title": "Eclipse", "number": "13", "sponsor": "NOVA", "wing": "ZEN", "small": "VYNE", "sp2": "w", "ramp": "a",
                "p": ramp((74, 44, 118)), "s": ramp((24, 18, 34)), "a": ramp((228, 178, 70)),
                "halo": ramp((74, 44, 118)), "plate": "a", "digit": "k", "nose": "a", "sp": "a", "fw": "w"},
    "sunset": {"title": "Sunset", "number": "21", "sponsor": "VEXO", "wing": "KOI", "small": "SOLA", "sp2": "k", "ramp": "k", "ramp_halo": "w",
               "p": ramp((238, 228, 208)), "s": ramp((204, 40, 114)), "a": ramp((244, 124, 38)),
               "halo": ramp((204, 40, 114)), "plate": "s", "digit": "w", "nose": "s", "sp": "s", "fw": "s"},
    "arcane": {"title": "Arcane", "number": "66", "sponsor": "QORA", "wing": "ORB", "small": "SYLQ", "sp2": "w", "ramp": "a",
               "p": ramp((46, 48, 60)), "s": ramp((96, 100, 116)), "a": ramp((56, 214, 226)),
               "halo": ramp((56, 214, 226)), "plate": "a", "digit": "k", "nose": "a", "sp": "a", "fw": "a"},
}
COCK_HALF = t2.COCK_IN * U
COCK_Z = (t2.COCK_Z0 * U - 1.0, t2.COCK_Z1 * U + 1.0)


# ==== the decals, placed on this car =====================================================================================

def shadow(rows, ch):
    """A drop shadow one texel down and right (the server wordmark's style)."""
    H, W = len(rows) + 1, len(rows[0]) + 1
    grid = [["."] * W for _ in range(H)]
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v != ".":
                grid[r + 1][c + 1] = ch
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v != ".":
                grid[r][c] = v
    return ["".join(r) for r in grid]


def decals(model, L):
    cover1, cover2, ramp_t = dc.slope(model, "cover1_h"), dc.slope(model, "cover2_h"), dc.slope(model, "ramp1_h")
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    c1a, c1b = (14.3, 21.2), (26.9, 14.0)                 # the cover's axis, (z, y) at each end (racer_take2)
    c2a, c2b = (25.8, 14.0), (41.4, 10.0)
    ra, rb = (5.6, 10.6), (30.2, 7.3)                     # the ramp's axis
    T = 1.0 / K                                            # one texel
    number = dc.plate(dc.text57(L["number"], "d", bold=True, scale=2), "b", margin=3, margin_y=1)
    logo = dc.text57("ANO", "y", bold=True, scale=2, outline="k", lower="o")
    out = [
        {"kind": "side", "rows": logo, "at": (0.0, 11.3), "cubes": ("pod",), "min_n": 0.9, "px": T},
        {"kind": "side", "rows": number, "at": mid(c1a, c1b), "theta": cover1, "cubes": ("cover1",),
         "min_n": 0.9, "px": T, "zones": {"b": L["plate"], "d": L["digit"]}},
        {"kind": "side", "rows": dc.text57(L["small"], "t", bold=True), "at": mid(c2a, c2b), "theta": cover2,
         "cubes": ("cover2",), "min_n": 0.9, "px": T, "zones": {"t": L["sp2"]}},
        {"kind": "side", "rows": dc.text57("OCCULTECH", "n", bold=True, outline="h" if L.get("ramp_halo") else None),
         "at": (ra[0] + (rb[0] - ra[0]) * 0.55, ra[1] + (rb[1] - ra[1]) * 0.55), "theta": ramp_t,
         "cubes": ("ramp",), "min_n": 0.9, "px": T, "zones": {"n": L["ramp"], "h": L.get("ramp_halo", "w")}},
        {"kind": "side", "rows": dc.emblem(19), "at": (11.4, 19.8), "cubes": ("airbox",), "px": T},
        {"kind": "side", "rows": MUG_ROWS, "at": (48.6, 16.6), "cubes": ("rw_end-1", "rw_end1"), "px": T,
         "zones": MUG_ZONES},
        {"kind": "side", "rows": dc.text57("ANO", "y", bold=True, outline="k", lower="o"), "at": (-55.3, 4.8),
         "cubes": ("fw_end",), "min_n": 0.8, "px": T},
        {"kind": "top", "rows": dc.text57("ADULTS NIGHT OUT", "n", bold=True), "at": (0.0, -38.8), "theta": -90,
         "cubes": ("nose", "footwell"), "px": T, "zones": {"n": L["nose"]}},
        {"kind": "top", "rows": dc.text57(L["sponsor"], "t", bold=True, scale=2), "at": (0.0, 48.6),
         "cubes": ("rw_main",), "px": T, "zones": {"t": L["sp"]}},
    ]
    for side in (-1, 1):
        out.append({"kind": "front", "rows": dc.text57(L["wing"], "t", bold=True), "at": (side * 12.0, -57.9),
                    "cubes": ("fw0",), "half": side, "px": T, "zones": {"t": L["fw"]}})
    return out


# ==== painting ============================================================================================================

def texel_points(cube, face, w, h, k):
    """Like volley_crone_s5.texel_points, at k texels a model unit: texel centres of a w x h (unit) face."""
    au, su, av, sv = v5.FACE_UV[face]
    lo, hi = np.array(cube.frm), np.array(cube.to)
    normal_axis = ({0, 1, 2} - {au, av}).pop()
    outward = 1 if face in ("east", "up", "south") else -1
    us, vs = np.meshgrid((np.arange(w * k) + 0.5) / k, (np.arange(h * k) + 0.5) / k)
    pts = np.zeros((h * k, w * k, 3))
    pts[..., au] = lo[au] + us if su > 0 else hi[au] - us
    pts[..., av] = lo[av] + vs if sv > 0 else hi[av] - vs
    pts[..., normal_axis] = hi[normal_axis] if outward > 0 else lo[normal_axis]
    n = np.zeros(3)
    n[normal_axis] = outward
    return pts, n


class Face:
    def __init__(self, cube, face, w, h):
        pts, n = texel_points(cube, face, w, h, K)
        w, h = w * K, h * K
        self.cube, self.face, self.w, self.h = cube, face, w, h
        m = v5.cube_matrix(cube)
        flat = pts.reshape(-1, 3)
        self.p = (m @ np.c_[flat, np.ones(len(flat))].T).T[:, :3].reshape(h, w, 3)
        self.n = m[:3, :3] @ n
        self.seed = zlib.crc32(f"{cube.name}/{face}".encode())
        self.zone = np.full((h, w), cube.mat, object)
        self.lv = np.zeros((h, w), int)                 # steps from the zone colour
        self.decal = np.zeros((h, w), bool)
        self.xs, self.ys = np.meshgrid(np.arange(w), np.arange(h))

    def plane(self):
        """The two world coordinates across this face (for dithering in world space)."""
        k = int(np.argmax(np.abs(self.n)))
        a, b = [i for i in range(3) if i != k]
        return self.p[..., a], self.p[..., b]


def form(f, edges=True):
    n = f.n
    if n[1] > 0.7:
        f.lv += 1
    elif n[1] < -0.7:
        f.lv -= 2
    else:
        ys = f.p[..., 1]
        lo, hi = ys.min(), ys.max()
        if hi - lo > 4:
            t = (ys - lo) / (hi - lo)
            f.lv += (t > 0.8).astype(int) - (t < 0.22).astype(int)
    if edges and f.w >= 4 and f.h >= 4:
        f.lv[0, :] += 1                                  # a lit plate edge along the face's top and left
        f.lv[:, 0] += (f.h >= 6)


def weave_mask(f):
    return ((f.xs + f.ys) // 2) % 2 == 0


def mottle(f, amount=1, cell=2, lo=150, hi=860, seed=0):
    r = np.vectorize(lambda x, y: noise(f.seed + seed, x, y, cell))(f.xs, f.ys)
    f.lv += np.where(r < lo, -amount, np.where(r > hi, amount, 0))


def blend(f, zone, t, into):
    """Where a 0..1 blend `t` passes an ordered dither (2-texel cells, in world space), the texel becomes `into`."""
    a, b = f.plane()
    hit = dc.dither(np.clip(t, 0, 1), a, b, cell=2.0 / K)
    zone[hit] = into


def livery(f, L, key):
    """The body's ground: p primary, s secondary, a accent, carbon (exposed, low down), by where each texel sits."""
    x, y, z = f.p[..., 0], f.p[..., 1], f.p[..., 2]
    top = f.n[1] > 0.55
    zone = np.full(x.shape, "p", object)
    if key == "eclipse":
        blend(f, zone, (10.5 - y) / 3.0, "carbon")                    # violet fading into carbon low down
        if top:
            chevron = (z - 22) - np.abs(x) * 1.6
            zone[(chevron >= 0) & (chevron < 2.2)] = "a"
        zone[z < -54] = "a"
    elif key == "sunset":
        d = z + 1.6 * (y - 10)                                        # the sweep, raking back
        sweep = np.full(x.shape, "s", object)
        blend(f, sweep, (d - 4) / 6.0, "a")                           # magenta into orange
        inside = np.zeros(x.shape, object)
        inside[:] = "out"
        blend(f, inside, (d + 14) / 6.0, "in")                        # the sweep's leading edge
        after = np.full(x.shape, "in", object)
        blend(f, after, (d - 16) / 6.0, "out")                        # and its trailing edge
        on = (inside == "in") & (after == "in")
        zone[on] = sweep[on]
        blend(f, zone, (8.5 - y) / 2.5, "carbon")
        zone[z < -54] = "s"
    else:
        blend(f, zone, (9.5 - y) / 3.0, "carbon")
        if top:
            r = np.hypot(x, z - 21.0)
            zone[(r >= 2.6) & (r < 3.6)] = "a"                        # the arcane ring on the cover
        zone[z < -54] = "a"
    f.zone = zone


def wheel_paint(f, model):
    """Sidewall and rim faces: rings by radius from the wheel's axle, spokes by angle."""
    centre = np.array(f.cube.group.origin)
    dy, dz = f.p[..., 1] - centre[1], f.p[..., 2] - centre[2]
    r = np.hypot(dy, dz)
    ang = np.arctan2(dy, dz)
    on_side = abs(f.n[0]) > 0.8
    if "_tyre" in f.cube.name:
        mottle(f, 1, 2, 120, 920)
        if on_side:
            f.zone[(r >= 6.0) & (r < 7.0)] = "compound"
            letters = (r >= 5.0) & (r < 6.0) & (((ang + math.pi) * 4 / (2 * math.pi)) % 1 < 0.38)
            f.zone[letters] = "letter"
            f.lv[letters] = -1
    elif "_rim" in f.cube.name and on_side:
        rr = r.max()
        lip = r > rr - 0.7
        f.zone[lip] = "a"                               # the rim lip in the livery's accent
        spoke = (((ang + math.pi) * 5 / (2 * math.pi)) % 1) < 0.5
        f.lv[(r < rr - 0.7) & (r > 2.0) & ~spoke] -= 3  # the windows between five spokes


def paint_plane(f):
    """Session 6's wheel planes, clear except their pattern: `ring`, the tyre's compound ring (white, tinted per
    compound at runtime); `brake`, the windows between the rim's five spokes (hot orange, tinted cold to hot)."""
    centre = np.array(f.cube.group.origin)
    dy, dz = f.p[..., 1] - centre[1], f.p[..., 2] - centre[2]
    r = np.hypot(dy, dz)
    ang = np.arctan2(dy, dz)
    out = np.zeros((f.h, f.w, 4), np.uint8)
    if f.cube.mat == "ring":
        on = (r >= 6.0) & (r < 7.0)
        colours = SHARED["w"]
        lv = np.where(((ang + math.pi) * 8 / (2 * math.pi)) % 1 < 0.5, 4, 5)
    else:
        spoke = (((ang + math.pi) * 5 / (2 * math.pi)) % 1) < 0.5
        on = (r < 5.0 - 0.7) & (r > 2.0) & ~spoke
        colours = [(110, 30, 10), (170, 54, 14), (226, 96, 24), (252, 150, 48), (255, 214, 120)]
        lv = np.clip(np.round(4 - (r - 2.0) / 0.8), 0, 4).astype(int)    # hottest toward the hub
    for yy, xx in zip(*np.nonzero(on)):
        out[yy, xx, :3] = colours[int(lv[yy, xx])]
        out[yy, xx, 3] = 255
    return out


def paint_face(model, i, face, w, h, solids, key, L, decal_list):
    cube = model.cubes[i]
    f = Face(cube, face, w, h)
    mat = cube.mat
    if mat in ("ring", "brake"):
        return paint_plane(f)
    if mat == "light":
        f.zone[:] = "light"
        seg = (f.xs % 3 == 2) | (f.ys % 3 == 2)
        f.lv = np.where(seg, -1, 1)
    elif mat == "body":
        livery(f, L, key)
        x, y, z = f.p[..., 0], f.p[..., 1], f.p[..., 2]
        inner = (np.abs(x) < COCK_HALF + 0.6) & (z > COCK_Z[0]) & (z < COCK_Z[1]) & (f.n[0] * x < -0.1) & (y > 4)
        if cube.name == "seat_back" and f.n[2] < -0.5:
            inner[:] = True
        form(f)
        for zl in (-30.0, -2.0, 30.0):                  # panel lines across the body
            f.lv[np.abs(z - zl) < 0.5 / K] -= 1
        f.zone[inner] = "carbon"
    elif mat in ("carbon", "wing", "susp"):
        f.lv += weave_mask(f)
        form(f, edges=mat != "susp")
        if "_hub" in cube.name:
            f.zone[:] = "a"                             # the wheel nut in the livery's accent
            f.lv[:] = 0
        elif cube.name.startswith("mirror") and not cube.name.startswith("mirror_stalk"):
            f.zone[:] = "p"
        elif mat == "wing" and cube.name.startswith(("fw_end", "rw_end")) and abs(f.n[0]) > 0.8:
            f.zone[:] = "p"                             # endplates' faces in the livery
            f.lv[:] = 0
            form(f)
            if cube.name.startswith("rw_end_top"):
                f.zone[:] = "a"
            elif cube.name.startswith("rw_end"):
                f.zone[f.p[..., 1] < f.p[..., 1].min() + 1.5] = "a"
            else:
                f.zone[f.p[..., 1] > f.p[..., 1].max() - 2.0] = "a"
        elif mat == "wing" and cube.name == "rw_flap" and f.n[1] > 0.3:
            f.zone[f.p[..., 2] > f.p[..., 2].max() - 1.5] = "a"
    elif mat == "halo":
        f.zone[:] = "halo"
        form(f)
    elif mat == "body_dark":
        f.zone[:] = "plank"
        grain = np.vectorize(lambda a: noise(f.seed, 0, int(a), 1))(f.p[..., 0] + 40)
        f.lv += np.where(grain < 300, -1, np.where(grain > 800, 1, 0))
    elif mat in ("tyre", "rim"):
        form(f, edges=False)
        wheel_paint(f, model)
    elif mat == "inlet":
        f.lv -= 1
    elif mat == "seat":
        mottle(f)
    if mat in ("body", "wing", "carbon") and not cube.name.startswith("wheel_"):
        for d in decal_list:
            dc.project(f, d)
        if mat == "body":                               # the exposed carbon keeps its weave
            f.lv += (f.zone == "carbon") & weave_mask(f) & ~f.decal
    if mat != "light":
        ao = b5.occlusion(model, i, face, w, h, solids)                 # per unit, spread over its K x K texels
        ao = np.repeat(np.repeat(ao, K, axis=0), K, axis=1)
        f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
    out = np.zeros((f.h, f.w, 4), np.uint8)
    for yy in range(f.h):
        for xx in range(f.w):
            zname = f.zone[yy, xx]
            r = L[zname] if zname in ("p", "s", "a", "halo") else SHARED[zname]
            mid = (len(r) - 1) // 2
            out[yy, xx, :3] = r[int(np.clip(mid + f.lv[yy, xx], 0, len(r) - 1))]
            out[yy, xx, 3] = 255
    return out


def painted_atlas(model, keys, key):
    L = LIVERIES[key]
    decal_list = decals(model, L)
    b4.SIZE = ATLAS_W
    positions, used, _ = b4.pack({k: (k[2] * K, k[3] * K) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    solids = b5.solids_of(model)
    atlas = Image.new("RGBA", (ATLAS_W, height), (0, 0, 0, 0))
    for k, (x, y, w, h) in positions.items():
        _, face, uw, uh, _, i = k
        patch = Image.fromarray(paint_face(model, i, face, uw, uh, solids, key, L, decal_list), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def to_blender(p):
    return (float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16)


VIEWS = [
    {"name": "hero", "location": (6.5, 8.0, 3.6), "target": (0, 0.2, 0.5), "scale": 8.4, "player": True},
    {"name": "side", "location": (14, 0, 0.8), "target": (0, 0, 0.8), "scale": 7.9, "player": False},
    {"name": "left", "location": (-14, 0, 0.8), "target": (0, 0, 0.8), "scale": 7.9, "player": False},
    {"name": "top", "location": (0, 0.6, 14), "target": (0, 0, 0), "scale": 10.4, "player": False},
    {"name": "rear", "location": (-5.5, -7.5, 3.2), "target": (0, -0.4, 0.6), "scale": 7.6, "player": False},
    {"name": "flank", "location": (6.0, -1.0, 1.6), "target": to_blender((10, 13, 12)), "scale": 3.6,
     "player": False},
    {"name": "nose", "location": (2.5, 7.0, 4.0), "target": to_blender((0, 8, -42)), "scale": 2.6,
     "player": False},
    {"name": "wing", "location": (3.0, -6.0, 3.0), "target": to_blender((0, 18, 48)), "scale": 2.6,
     "player": False},
    {"name": "front_wing", "location": (0.0, 8.0, 4.0), "target": to_blender((0, 3, -56)), "scale": 2.8,
     "player": False},
]


def main(argv):
    wanted = [k for k in LIVERIES if k in argv] or list(LIVERIES)
    OUT.mkdir(parents=True, exist_ok=True)
    a4.GLOWING = s4.GLOWING
    a2.PALETTE = dict(s2.PALETTE, **s4.ZONES)
    m = s4.build_rig()
    m.name = s4.NAME
    keys = island_keys(m)
    report = {}
    for key in wanted:
        name = f"racer_mount_rig_{key}"
        atlas, positions, height = painted_atlas(m, keys, key)
        path = OUT / f"{name}.png"
        atlas.save(path)
        m.name = name
        bb, _ = a4.textured_bbmodel(m, keys, positions, path, ATLAS_W, height, s2.HITBOX, s3.pose_animations(m))
        bb["animations"].append(s3.roll_clip(m))
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--no-server" not in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(p, folder / p.name)
        d = OUT / key
        a4.render(m, bb, path, d, VIEWS)
        a4.review_sheet(d, f"F1 racer, session 5: {LIVERIES[key]['title']} (#{LIVERIES[key]['number']})", VIEWS,
                        rows=((".", "colour"),), name="sheet.png")
        shutil.copyfile(d / "sheet.png", OUT / f"livery_{key}.png")
        colours = len({tuple(c) for c in np.array(atlas)[..., :3].reshape(-1, 3)})
        report[key] = {"atlas": [ATLAS_W, height], "texels_per_block": 16 * K, "colours": colours}
    if len(wanted) == 3:
        compare()
    (OUT / "paint_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


def compare():
    from PIL import ImageDraw
    from bosskit import sheet
    tw, th, pad, top = 560, 420, 12, 60
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "F1 racer, session 5 (round 3, 48 texels a block): three paint jobs of the same car", font=sheet._font(28),
            fill=sheet.INK)
    for c, key in enumerate(LIVERIES):
        for r, view in enumerate(("hero", "side")):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / key / f"{view}.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{LIVERIES[key]['title']} (#{LIVERIES[key]['number']}): {view}",
                    font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
