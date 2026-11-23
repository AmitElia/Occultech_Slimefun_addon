"""GT convertible, session 5: texture painting (plan: docs/art/mounts/gt/plan.md).

The user's colour: the green of their reference photo (an M8 Competition in Isle of Man Green, a deep metallic green),
with that car's details: a gloss black kidney surround and slats, black mirror caps, gill and trim, black intakes with
a honeycomb, dark pipes and bronze star-spoke wheels. No BMW marks: the only badge is our own, a small summoning-circle
emblem on the nose and the boot.

Paints session 4's islands (same layout, one 1024 x 1024 atlas at 48 texels a block):
- form only (the game shades by face direction): lit tops, a darker sill, a lit edge along panel tops;
- the green's metallic flake (sparse lighter and darker texels);
- panel lines: the doors, the clamshell hood's shut lines along the fenders, the boot lid;
- carbon twill on the splitter, spoiler lip and diffuser; honeycomb in the intakes;
- the wheels: bronze star spokes (five double spokes), a lip, a centre cap; tyres with a sidewall band;
- the lights: the day lights' segments, the lens's reflector bowls, the taillights' bars;
- the seats' stitching, the dash and tonneau in black.
Every texel is fully opaque but the glass.

Run from the repository root: python tools/art/mounts/gt_s5.py [--no-server]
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
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, brood_s4 as b4  # noqa: E402
from bosses import volley_crone_s3 as v3, volley_crone_s5 as v5  # noqa: E402
from bosses.coven_s5 import make_ramp  # noqa: E402
import gt_s3 as s3  # noqa: E402
import gt_s4 as s4  # noqa: E402
import gt_take3 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s5_paint"
NAME = "gt_mount_rig"
K = s4.K
U = t2.U
noise = v5.noise


def ramp(rgb, n=9, dark=None, light=None):
    """Hue-shifted: shadows toward a cool blue-violet, lights toward a warm white."""
    r = np.array(rgb, float)
    d = np.array(dark, float) if dark is not None else r * 0.34 + np.array([4, 4, 14])
    li = np.array(light, float) if light is not None else r + (np.array([255, 248, 232]) - r) * 0.5
    return make_ramp(tuple(d), tuple(r), tuple(li), n)


RAMPS = {
    # the photo's green: deep in the shade, a clean jade where the light hits
    "green": ramp((14, 116, 84), dark=(2, 40, 36), light=(132, 214, 172)),
    "gloss": ramp((22, 22, 27), light=(118, 120, 130)), "trim": ramp((34, 34, 39), light=(84, 84, 92)),
    "carbon": ramp((38, 38, 44), light=(96, 96, 104)), "grille": ramp((12, 12, 15), 7, light=(70, 70, 78)),
    "bronze": ramp((146, 108, 60), dark=(58, 38, 22), light=(232, 202, 142)), "tyre": ramp((32, 32, 36)),
    "dchrome": ramp((92, 92, 100), light=(226, 228, 236)), "chrome": ramp((176, 178, 186), light=(250, 250, 252)),
    "lens": ramp((30, 34, 44), light=(150, 160, 182)), "head": ramp((226, 234, 248), light=(255, 255, 255)),
    "laser": ramp((60, 120, 255), light=(170, 210, 255)), "tail": ramp((214, 34, 30), light=(255, 150, 120)),
    "tail_dark": ramp((86, 12, 16), light=(170, 40, 40)), "leather": ramp((170, 112, 64)),
    "stitch": ramp((226, 206, 170)), "seat": ramp((70, 62, 56)), "cabin": ramp((30, 29, 32), light=(80, 78, 84)),
    "steering": ramp((24, 24, 28)), "cover": ramp((28, 28, 32)), "gold": ramp((222, 176, 70)),
    "silver": ramp((196, 198, 206), light=(250, 250, 252)),
}
GLASS = ((150, 180, 200, 100), (60, 74, 86, 170))
FLAKE = True           # metallic flake in the body paint (session 6's matte black turns it off)
ACCENT = None          # a ramp for accent lines on the sills and the splitter's lip (session 6's matte black: red)          # the glass, and its tinted band along the top
DOOR_Z = ((t2.ZF + t2.ARCH_F + 0.10) * U, (t2.CAB1 - 0.18) * U)
BOOT_Z = (t2.ZR - 0.30) * U


def texel_points(cube, face, w, h):
    """Texel centres (model units) of a face w x h texels, at K texels a unit; and its outward normal."""
    au, su, av, sv = v5.FACE_UV[face]
    lo, hi = np.array(cube.frm), np.array(cube.to)
    normal_axis = ({0, 1, 2} - {au, av}).pop()
    outward = 1 if face in ("east", "up", "south") else -1
    us, vs = np.meshgrid((np.arange(w) + 0.5) / K, (np.arange(h) + 0.5) / K)
    pts = np.zeros((h, w, 3))
    pts[..., au] = lo[au] + us if su > 0 else hi[au] - us
    pts[..., av] = lo[av] + vs if sv > 0 else hi[av] - vs
    pts[..., normal_axis] = hi[normal_axis] if outward > 0 else lo[normal_axis]
    n = np.zeros(3)
    n[normal_axis] = outward
    return pts, n


class Face:
    def __init__(self, cube, face, w, h):
        pts, n = texel_points(cube, face, w, h)
        self.cube, self.face, self.w, self.h = cube, face, w, h
        m = v5.cube_matrix(cube)
        flat = pts.reshape(-1, 3)
        self.p = (m @ np.c_[flat, np.ones(len(flat))].T).T[:, :3].reshape(h, w, 3)
        self.n = m[:3, :3] @ n
        self.seed = zlib.crc32(f"{cube.name}/{face}".encode())
        self.zone = np.full((h, w), "green", object)
        self.lv = np.zeros((h, w), int)
        self.xs, self.ys = np.meshgrid(np.arange(w), np.arange(h))


def form(f, edges=True):
    """Lit tops, a darker underside, the sill a step darker, a lit edge along a panel's top."""
    n, y = f.n, f.p[..., 1]
    if n[1] > 0.6:
        f.lv += 1
    elif n[1] < -0.3:
        f.lv -= 2
    else:
        f.lv -= (y < 0.36 * U).astype(int)
        f.lv += (y > 0.80 * U).astype(int) * (n[1] > 0.15)
    if edges and f.w >= 6 and f.h >= 6 and n[1] < 0.6:
        f.lv[0, :] += 1


def flake(f, lo=0.012, hi=0.992):
    r = np.vectorize(lambda x, y: noise(f.seed, x, y, 1))(f.xs, f.ys) / 1000.0
    f.lv += (r < lo).astype(int) - (r > hi).astype(int)


def weave(f):
    f.lv += (((f.xs + f.ys) // 2) % 2 == 0).astype(int)


def honeycomb(f):
    """Hexagon cells about 3 texels across, in the face's own texels: the cells' rims a step lighter."""
    row = f.ys // 2
    x = f.xs + (row % 2) * 2
    rim = (f.ys % 2 == 0) & (x % 4 != 1) | (x % 4 == 0)
    f.lv += rim.astype(int)


def mottle(f, amount=1, cell=2, lo=150, hi=860, seed=0):
    r = np.vectorize(lambda x, y: noise(f.seed + seed, x, y, cell))(f.xs, f.ys)
    f.lv += np.where(r < lo, -amount, np.where(r > hi, amount, 0))


def panel_lines(f):
    x, y, z = f.p[..., 0], f.p[..., 1], f.p[..., 2]
    half = 0.5 / K
    line = np.zeros(x.shape, bool)
    if abs(f.n[0]) > 0.55:                                    # the doors' front and rear cuts
        for zl in DOOR_Z:
            line |= (np.abs(z - zl) < half) & (y > 0.30 * U) & (y < t2.BELT * U)
    if f.n[1] > 0.45:
        # the clamshell hood's shut lines along the fender tops, and the boot lid
        hood = z < t2.CAB0 * U
        line |= hood & (np.abs(np.abs(x) - (np.vectorize(t2.W)(z / U) - 0.17) * U) < half)
        line |= (z > BOOT_Z) & (np.abs(np.abs(x) - (np.vectorize(t2.W)(z / U) - 0.16) * U) < half)
        line |= (np.abs(z - BOOT_Z) < half) & (np.abs(x) < (t2.W(t2.ZR) - 0.16) * U)
    f.lv[line] -= 3


def badge(f, centre, r=0.042):
    """Our emblem: a silver ring round a dark disc with a gold point in the middle (a summoning circle)."""
    d = np.linalg.norm(f.p - np.array(centre) * U, axis=-1) / U
    f.zone[d < r] = "gloss"
    f.zone[(d >= r - 0.012) & (d < r)] = "silver"
    f.zone[d < 0.012] = "gold"


BADGES = (t2.fp("f", 0, 0.636), t2.fp("r", 0, 0.716))


def wheel(f):
    centre = np.array(f.cube.group.origin)
    dy, dz = f.p[..., 1] - centre[1], f.p[..., 2] - centre[2]
    r = np.hypot(dy, dz)
    ang = np.arctan2(dy, dz)
    side = abs(f.n[0]) > 0.8
    if "_tyre" in f.cube.name:
        f.zone[:] = "tyre"
        mottle(f, 1, 2, 120, 920)
        if side:
            f.lv[(r > 6.6) & (r < 7.1)] += 1                   # the sidewall's band
    elif "_rim" in f.cube.name:
        f.zone[:] = "bronze"
        if side:
            rr = max(f.w, f.h) / K / 2                 # the rim: an octagon of four bars; drawn round at its radius
            f.zone[r > rr] = "tyre"
            a = ((ang + math.pi) * 10 / (2 * math.pi)) % 1
            spoke = a < 0.42                                                     # ten even spokes
            window = (r < rr - 1.1) & (r > 1.5) & ~spoke
            f.zone[window] = "trim"
            f.lv[window] = -2
            f.lv[r >= rr - 1.1] += 1                                            # the lip
            f.lv[spoke & (a < 0.14) & (r < rr - 1.1)] += 1                      # each spoke's lit edge
            f.zone[r < 1.0] = "gloss"                                            # the centre cap
            f.zone[r < 0.4] = "gold"
    else:                                                                         # the hub
        f.zone[:] = "bronze"
        f.lv -= 1


def paint_face(model, i, face, w, h):
    cube = model.cubes[i]
    f = Face(cube, face, w, h)
    mat, name = cube.mat, cube.name
    if mat == "glass":
        out = np.zeros((h, w, 4), np.uint8)
        out[...] = GLASS[0]
        top = f.p[..., 1] > f.p[..., 1].max() - 0.16 * U
        out[top] = GLASS[1]
        return out
    if name.startswith("wheel_"):
        wheel(f)
    elif mat == "paint" and name.startswith("mirror"):
        f.zone[:] = "gloss"
        form(f)
    elif mat == "paint":
        f.zone[:] = "green"
        form(f, edges=False)                       # no lit edges: on the curved skin they streak
        if FLAKE:
            flake(f)
        if ACCENT is not None and abs(f.n[0]) > 0.55:                             # a pinstripe along the sill
            y = f.p[..., 1]
            f.zone[(y > 0.335 * U) & (y < 0.335 * U + 1.0 / K)] = "accent"
        if name.startswith("blade"):
            f.zone[:] = "gloss"
        panel_lines(f)
        for c in BADGES:
            badge(f, c)
    elif mat == "chrome":
        if name.startswith("pipe"):
            f.zone[:] = "dchrome"
            f.lv += 1
        else:                                                                     # kidney surround, gill bar
            f.zone[:] = "gloss"
            f.lv += 1 if f.n[1] > 0.2 or f.n[2] < -0.7 else 0
    elif mat == "rim":                                                            # the kidney slats
        f.zone[:] = "gloss"
        f.lv[:, 0] += 2
    elif mat == "grille":
        f.zone[:] = "grille"
        if name.startswith(("intake", "lower_intake")):
            honeycomb(f)
    elif mat == "trim":
        f.zone[:] = "trim"
        form(f, edges=False)
    elif mat == "carbon":
        f.zone[:] = "carbon"
        weave(f)
        if ACCENT is not None and name.startswith("splitter") and f.n[2] < -0.6:  # the splitter's lip
            f.zone[:] = "accent"
    elif mat == "lens":
        f.zone[:] = "lens"
        # two reflector bowls per module: lighter rings
        a, b = (f.xs % 12) - 6, (f.ys % 12) - 6
        ring = np.hypot(a, b).round() == 4                                        # sparse round reflector bowls
        f.lv += ring.astype(int)
        f.lv[0, :] += 1
    elif mat == "head":
        f.zone[:] = "head"
        f.lv -= ((f.xs + f.ys) % 4 == 3).astype(int)                             # the light guide's segments
    elif mat == "laser":
        f.zone[:] = "laser"
    elif mat == "tail":
        f.zone[:] = "tail"
        f.lv += ((f.xs // 2) % 2 == 0).astype(int)
    elif mat == "tail_dark":
        f.zone[:] = "tail_dark"
        f.lv += (f.ys % 3 == 0).astype(int)
    elif mat == "leather":
        f.zone[:] = "leather"
        mottle(f)
        stitch = (f.xs % 9 == 4) & (f.ys % 3 != 0) & (f.w > 9)                 # dashed seams down the panels
        f.zone[stitch] = "stitch"
    elif mat == "seat":
        f.zone[:] = "seat"
    elif mat == "cabin":
        f.zone[:] = "cabin"
        form(f, edges=False)
    elif mat == "steering":
        f.zone[:] = "steering"
    elif mat == "cover":
        f.zone[:] = "cover"
        mottle(f)
    out = np.zeros((h, w, 4), np.uint8)
    for yy in range(h):
        for xx in range(w):
            r = RAMPS[f.zone[yy, xx]]
            mid = (len(r) - 1) // 2
            out[yy, xx, :3] = r[int(np.clip(mid + f.lv[yy, xx], 0, len(r) - 1))]
            out[yy, xx, 3] = 255
    return out


def painted_atlas(model, keys):
    b4.SIZE = s4.ATLAS_W
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (s4.ATLAS_W, height), (0, 0, 0, 0))
    for k, (x, y, w, h) in positions.items():
        _, face, _, _, _, i = k
        patch = Image.fromarray(paint_face(model, i, face, w, h), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    return atlas, positions, height


VIEWS = s4.VIEWS + [
    {"name": "wheel", "location": (5.5, 3.0, 1.2), "target": s4.to_blender((t2.S["track"] * U, t2.R * U, t2.ZF * U)),
     "scale": 2.0, "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a4.GLOWING = s4.GLOWING
    a2.PALETTE = dict(s4.ZONES)
    m = s4.build_rig()
    m.name = NAME
    keys = s4.island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height, s3.HITBOX, s3.pose_animations())
    bb["animations"].append(s3.roll_clip(m))
    for a in bb["animations"]:
        a["override"] = True
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--no-server" not in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    a4.render(m, bb, path, OUT / "colour", VIEWS)
    a4.review_sheet(OUT, "GT convertible, session 5: Isle of Man-style green", VIEWS, rows=(("colour", "colour"),),
                    name="sheet.png")
    alpha = np.array(atlas)[..., 3]
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [s4.ATLAS_W, height],
              "texels_per_block": 16 * K, "islands": len(positions),
              "colours": len({tuple(c) for c in np.array(atlas)[..., :3].reshape(-1, 3)}),
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum())}
    (OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
