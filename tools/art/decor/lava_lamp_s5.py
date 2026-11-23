"""Lava lamp, session 5: paint (plan: docs/art/decor/lava_lamp/plan.md).

The session 4 UVs and zones, painted in model space: every texel of every island is mapped back to the point of
the lamp it shows (its centre, through the cube's own transform) and given the colour of that point. So a highlight
crosses a pane and its corner strips without a seam, whatever their islands' sizes.

- wax (full-bright, so the game adds no shading: the paint is all of it): each blob is shaded as seen from its side,
  by how far a point is from the blob's centre across the view (`q`, 0 at the centre, 1 at the silhouette):
  a hot orange core a little low (the bulb is below), then red, then deep red, then a dark-red rim at the
  silhouette. The rim carries the read in value (session 4: the red wax alone vanishes behind the glass in grey).
- glass (alpha 110): the liquid a shade brighter near the bulb and deeper toward the cap; on each pane's outer face
  a straight reflection streak (two texels) and a fainter one beside it, both inside
  the centre panels, so they stay on the texel grid; the inner faces (seen through the front) plain.
- glass_edge (the corner strips) is painted by the same function as the panes, so the two never show apart; the
  thick-glass edge is a one-texel paler, denser line along the true corner.
- copper: a soft gleam, brightest where the base meets the collar and where the cap meets the glass (brushed rows and
  a bright rim line were tried and dropped: they step where the slanted corner strips cross the texel grid); the
  rings and the lid darker, with a one-texel highlight on top.

Writes docs/art/decor/lava_lamp/s5_paint/. With `install`, copies the model into run-mythic-b's BetterModel.
Run from the repository root: python tools/art/decor/lava_lamp_s5.py [install]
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
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosses import archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_concepts as c1  # noqa: E402
import lava_lamp_s2 as s2  # noqa: E402
import lava_lamp_s4 as s4  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s5_paint"
K = s4.K

# FACE_UV as in bosskit (Minecraft's face orientation): (u axis, u sign, v axis, v sign)
FACE_UV = {"north": (0, -1, 1, -1), "south": (0, 1, 1, -1), "east": (2, -1, 1, -1), "west": (2, 1, 1, -1),
           "up": (0, 1, 2, 1), "down": (0, 1, 2, -1)}
FACE_FIXED = {"north": (2, 0), "south": (2, 1), "east": (0, 1), "west": (0, 0), "up": (1, 1), "down": (1, 0)}

# ---- the colours -----------------------------------------------------------------------------------------------------

WAX_RAMP = [            # (q up to, colour): core to rim
    (0.48, (255, 146, 56)),
    (0.74, (240, 82, 32)),
    (0.88, (196, 42, 22)),
    (9.00, (128, 22, 14)),
]
LIQUID_LOW, LIQUID_HIGH = np.array((255, 234, 140)), np.array((238, 192, 92))
GLASS_A, EDGE_A, STREAK_A = 110, 150, 175
EDGE = (255, 246, 200)
STREAK = (255, 252, 226)
COPPER = np.array((214, 150, 104))
RING, RING_HI = (124, 70, 42), (176, 112, 72)
LID, LID_HI = (96, 54, 32), (150, 92, 58)

GLASS_PTS = [(y, r) for y, r in s2.GLASS]
GLASS_R = c1.smooth_profile(GLASS_PTS)          # blocks -> blocks


# ---- texel -> point --------------------------------------------------------------------------------------------------

def face_frame(cube, face):
    """(point(du, dv) -> world point in units, the face's outward world normal)."""
    C = np.array(cube.corners())                  # index = ix*4 + iy*2 + iz
    au, su, av, sv = FACE_UV[face]
    fa, fs = FACE_FIXED[face]

    def point(du, dv):
        f = [0.0, 0.0, 0.0]
        f[au] = du if su > 0 else 1 - du
        f[av] = dv if sv > 0 else 1 - dv
        f[fa] = float(fs)
        fx, fy, fz = f
        p = np.zeros(3)
        for ix in (0, 1):
            for iy in (0, 1):
                for iz in (0, 1):
                    w = (fx if ix else 1 - fx) * (fy if iy else 1 - fy) * (fz if iz else 1 - fz)
                    p += w * C[ix * 4 + iy * 2 + iz]
        return p

    # the normal: from the opposite face's centre through this face's centre
    a = point(0.5, 0.5)
    opposite = sum(C[ix * 4 + iy * 2 + iz] for ix in (0, 1) for iy in (0, 1) for iz in (0, 1)
                   if (ix, iy, iz)[fa] == 1 - fs) / 4
    n = a - opposite
    n /= max(1e-9, np.linalg.norm(n))
    return point, n


# ---- the paint per zone ----------------------------------------------------------------------------------------------

def blob_params(m):
    out = {}
    for g in m.groups:
        if not g.name.startswith("glow_wax_"):
            continue
        cubes = [c for c in g.children if hasattr(c, "frm")]
        ys = [c.frm[1] for c in cubes] + [c.to[1] for c in cubes]
        r = max((c.to[0] - c.frm[0]) / 2 for c in cubes)
        out[g.name] = ((min(ys) + max(ys)) / 2, (max(ys) - min(ys)) / 2, r)
    return out


def wax(p, n, face, blob):
    cy, ry, r = blob
    dy = (p[1] - (cy - 0.18 * ry)) / (ry * 1.18)     # the hot centre sits a little low (the bulb is below)
    if face in ("up", "down"):
        q = math.hypot(p[0], p[2]) / r
        if face == "down":
            q = max(q, 0.7)                          # undersides never show the core
    else:
        lateral = p[2] if abs(n[0]) > abs(n[2]) else p[0]
        q = math.hypot(lateral / r, dy)
    for limit, col in WAX_RAMP:
        if q <= limit:
            return col + (255,)
    return WAX_RAMP[-1][1] + (255,)


def liquid(p):
    t = np.clip((p[1] / 16 - GLASS_PTS[0][0]) / (GLASS_PTS[-1][0] - GLASS_PTS[0][0]), 0, 1)
    return LIQUID_LOW + (LIQUID_HIGH - LIQUID_LOW) * t


def glass(p, n, face):
    col = liquid(p)
    radial = np.array([p[0], 0, p[2]])
    rl = np.linalg.norm(radial)
    outer = rl > 1e-6 and n @ radial / rl > 0.3
    if not outer or face in ("up", "down"):
        return tuple(int(v) for v in col) + (GLASS_A,)
    d = np.array([n[0], 0, n[2]])
    d = d / np.linalg.norm(d)
    if abs(d[0]) > abs(d[2]):
        d = np.array([np.sign(d[0]), 0, 0])
    else:
        d = np.array([0, 0, np.sign(d[2])])
    t = np.array([d[2], 0, -d[0]])                    # across the pane, the same way round on every side
    half = GLASS_R(p[1] / 16) * 16
    s = (p @ t) / half
    if abs(s) >= 1 - 1.1 / (K * half):                # the last texel before the true corner line
        return tuple(int(v) for v in (col + np.array(EDGE)) / 2) + (EDGE_A,)
    u = p @ t                                         # units across the pane; the streaks run straight up, inside
    if -1.34 <= u <= -0.66:                           # the narrowest centre panel (half-width 1.57), on the grid
        return STREAK + (STREAK_A,)
    if -0.33 <= u <= 0.0:
        return tuple(int((a + b) / 2) for a, b in zip(STREAK, col)) + (135,)
    return tuple(int(v) for v in col) + (GLASS_A,)


def shell(p, n, face, name):
    """A soft gleam: the base brightest at its top (under the collar), the cap at its foot (over the glass). Any
    texel-sized feature (brushed rows, a bright rim line) steps where the slanted corner strips cross the texel grid,
    so the copper changes only slowly."""
    y = p[1] / 16
    if name.startswith("body"):
        t = (y - s2.BASE[0]) / (s2.BASE[1] - s2.BASE[0])
    else:
        t = 1 - (y - s2.CAP[0]) / (s2.CAP[1] - s2.CAP[0])
    col = COPPER * (0.9 + 0.14 * np.clip(t, 0, 1) ** 1.5)
    return tuple(int(np.clip(v, 0, 255)) for v in col) + (255,)


def ring(p, n, face, cube, low, high):
    if face == "up":
        return high + (255,)
    if face != "down" and p[1] > cube.to[1] - 1.0 / K:   # the top texel row of the sides
        return high + (255,)
    return low + (255,)


def paint(cube, face, p, n, blobs):
    z = cube.mat
    if z == "wax":
        return wax(p, n, face, blobs[cube.group.name])
    if z in ("glass", "glass_edge"):       # one paint for panes and strips, so nothing shows where they meet
        return glass(p, n, face)
    if z == "shell":
        return shell(p, n, face, cube.name)
    if z == "ring":
        return ring(p, n, face, cube, RING, RING_HI)
    if z == "lid":
        return ring(p, n, face, cube, LID, LID_HI)
    raise ValueError(z)


def build_atlas(m, keys):
    s4.b4.SIZE = s4.ATLAS_W
    positions, used, _ = s4.b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    img = np.zeros((height, s4.ATLAS_W, 4), np.uint8)
    filled = np.zeros((height, s4.ATLAS_W), bool)
    blobs = blob_params(m)
    done = set()
    for (ci, f), key in keys.items():
        if key in done:
            continue
        done.add(key)
        x, y, w, h = positions[key]
        cube = m.cubes[ci]
        point, n = face_frame(cube, f)
        patch = np.zeros((h, w, 4), np.uint8)
        for ty in range(h):
            for tx in range(w):
                p = point((tx + 0.5) / w, (ty + 0.5) / h)
                patch[ty, tx] = paint(cube, f, p, n, blobs)
        img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(patch, ((1, 1), (1, 1), (0, 0)), mode="edge")
        filled[y - 1:y + h + 1, x - 1:x + w + 1] = True
    return Image.fromarray(bleed(img, filled), "RGBA"), positions, used, height


def bleed(img, filled):
    """Every empty texel takes its nearest painted texel's colour (and alpha). The client blurs the atlas at a
    distance (mipmaps); with empty, clear space around them the thin corner-strip islands picked up dark specks."""
    from scipy.ndimage import distance_transform_edt
    _, (iy, ix) = distance_transform_edt(~filled, return_indices=True)
    return img[iy, ix]


def see_through(wax_col):
    """Session 4's check, for one wax colour, with this session's liquid (at mid height) and alpha."""
    s4.ZONES["wax"] = wax_col
    mid = liquid(np.array([0, 16 * (GLASS_PTS[0][0] + GLASS_PTS[-1][0]) / 2, 0]))
    s4.ZONES["glass"] = tuple(int(v) for v in mid) + (GLASS_A,)
    return {k: v["apart"] for k, v in s4.see_through_check().items()}


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = s4.rig()
    keys, _ = s4.island_keys(m)
    atlas, positions, used, height = build_atlas(m, keys)
    path = OUT / f"{s4.NAME}.png"
    atlas.save(path)
    atlas.resize((atlas.width * 4, atlas.height * 4), Image.NEAREST).save(OUT / "atlas_x4.png")
    gpath = OUT / f"{s4.NAME}_grey.png"
    grey(atlas).save(gpath)

    a4.GLOWING = s4.GLOWING
    lo, hi = m.bounds()
    hitbox = ((float(lo[0]), 0.0, float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height, hitbox)
    bb["name"] = bb["model_identifier"] = s4.NAME
    p = OUT / f"{s4.NAME}.bbmodel"
    p.write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    if "install" in argv and s4.SERVER_MODELS.is_dir():
        shutil.copyfile(p, s4.SERVER_MODELS / p.name)

    s4.render(m, bb, path, OUT / "colour")
    s4.render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Lava lamp: paint (session 5)", s4.VIEWS, name="sheet.png")

    report = {"see_through_apart_by_wall_L30_50_70": {f"wax {i} {c}": list(see_through(c).values())
                                                       for i, (_, c) in enumerate(WAX_RAMP)},
              "values": {f"wax {i}": round(v4.luminance(c)) for i, (_, c) in enumerate(WAX_RAMP)}}
    (OUT / "paint_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
