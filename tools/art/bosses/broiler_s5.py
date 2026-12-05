"""Gallus, the Broiler (model 3 of 4), session 5: texture painting (plan: docs/art/bosses/gallus/ancestor/plan.md).

On session 4's layout (one texel per model unit, a 1024 atlas), painted in continuous tone rather than flat steps:
every texel gets a value from 0 (the zone's cool shadow) to 1 (its warm light), built from the material's own detail,
the form (each bone lit from above, ambient occlusion from the real geometry) and soft 3D noise laid out in the bone's
frame, so the texture runs on across faces and across the cut pieces of a big mass.
- plumage: overlapping contour feathers, each with a rounded tip, a quill, angled barbs, a lit edge and a soft shadow
  cast on the feathers under it; sizes per body part (small on the head, big on the chest and back), soft down on the
  cream chest, long flight feathers with dark-tipped vanes on the fists and the tail;
- legs: big overlapping scutes down the front of the shank, small netted scales round the back, scutes across the toes,
  horn claws;
- comb and wattle: pored, bumpy red flesh; the beak horn yellow with a nostril; real eyes (pupil, amber iris, lid);
- the Rider: a rotting zombie face drawn over vanilla's baby zombie (the session 2 eye and mouth marks go: they doubled
  the eyes), green zombie hands at his sleeves, chambray shirt with pearl snaps, indigo jeans with orange stitching,
  grained leather with stitched edges, a braided straw hat, hair, a paisley bandana;
- the laid egg: a speckled brown farm egg.

Run from tools/art: python bosses/broiler_s5.py [--server]
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import _uuid  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa
from bosses import volley_crone_s3 as v3, volley_crone_s5 as v5  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import broiler_s2 as s2, broiler_s3 as s3, broiler_s4 as s4  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.ancestor_gameview import render_game  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s5_paint"
NAME = s4.NAME
MARKS = {("br_head", n) for n in s4.EYES} | {("rider_head", n) for n in ("reye-1", "reye1", "mouth")}

# zone -> (shadow, base, light, where the base sits on 0..1)
RAMPS = {
    "feather": ((100, 102, 138), (236, 233, 224), (255, 253, 246), 0.62),
    "belly": ((146, 114, 102), (232, 214, 178), (255, 248, 228), 0.60),
    "shade": ((54, 52, 66), (168, 158, 146), (238, 232, 220), 0.55),
    "leg": ((118, 50, 22), (232, 166, 50), (255, 228, 146), 0.55),
    "claw": ((20, 14, 12), (82, 64, 52), (214, 194, 164), 0.45),
    "beak": ((126, 68, 22), (230, 172, 62), (255, 238, 166), 0.55),
    "comb": ((66, 4, 16), (200, 34, 40), (255, 134, 122), 0.55),
    "wattle": ((66, 4, 16), (200, 34, 40), (255, 134, 122), 0.55),
    "pupil": ((4, 4, 6), (14, 12, 16), (90, 90, 104), 0.5),
    "iris": ((110, 44, 8), (220, 136, 36), (255, 212, 120), 0.5),
    "lid": ((120, 84, 84), (196, 150, 140), (244, 214, 204), 0.5),
    "glint": ((200, 200, 210), (250, 250, 255), (255, 255, 255), 0.5),
    "egg": ((92, 54, 32), (204, 152, 100), (250, 212, 170), 0.55),
    "zskin": ((24, 48, 22), (86, 132, 64), (176, 210, 134), 0.52),
    "zdark": ((4, 8, 6), (26, 36, 24), (74, 92, 62), 0.5),
    "zrot": ((26, 30, 14), (82, 96, 40), (150, 160, 90), 0.5),
    "shirt": ((38, 56, 94), (128, 164, 204), (228, 240, 252), 0.55),
    "jeans": ((16, 24, 56), (70, 98, 150), (188, 206, 234), 0.50),
    "stitch": ((120, 70, 20), (214, 152, 62), (255, 222, 142), 0.55),
    "snap": ((140, 140, 152), (222, 222, 228), (255, 255, 255), 0.5),
    "vest": ((14, 8, 6), (66, 40, 24), (164, 116, 76), 0.45),
    "boot": ((10, 6, 4), (48, 30, 20), (142, 102, 70), 0.45),
    "leather": ((30, 16, 10), (110, 64, 34), (198, 148, 98), 0.50),
    "bandana": ((60, 4, 12), (172, 30, 32), (252, 112, 98), 0.50),
    "motif": ((150, 130, 126), (236, 226, 214), (255, 252, 246), 0.5),
    "hat": ((108, 72, 34), (206, 162, 100), (255, 238, 186), 0.55),
    "hatband": ((16, 10, 8), (64, 42, 28), (152, 114, 82), 0.45),
    "hair": ((16, 9, 6), (72, 46, 26), (156, 110, 66), 0.5),
    "silver": ((70, 72, 84), (180, 182, 192), (255, 255, 255), 0.5),
    "zface": ((4, 8, 6), (26, 36, 24), (74, 92, 62), 0.5),
    "wood": ((40, 22, 14), (110, 74, 42), (192, 152, 102), 0.5),
    "sign": ((120, 90, 60), (222, 198, 150), (252, 240, 208), 0.5),
}


# ==== noise (3D, in the bone's frame, so it runs on across faces and cut pieces) =======================================

def _hash(ix, iy, iz, seed):
    u = lambda a: np.asarray(a).astype(np.int64).astype(np.uint64)  # noqa: E731
    h = (u(ix) * np.uint64(73856093)) ^ (u(iy) * np.uint64(19349663)) ^ (u(iz) * np.uint64(83492791)) \
        ^ np.uint64(seed * 2654435761 % 2 ** 32)
    h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177)
    h = h ^ (h >> np.uint64(16))
    return (h & np.uint64(0xFFFFFF)).astype(float) / float(0xFFFFFF)


def vnoise(p, scale, seed):
    q = p / scale
    i = np.floor(q)
    f = q - i
    u = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * \
                    (u[..., 2] if dz else 1 - u[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, scale, seed, octaves=3):
    total, amp, norm = 0, 1.0, 0
    for k in range(octaves):
        total = total + amp * vnoise(p, scale / 2 ** k, seed + k * 31)
        norm += amp
        amp *= 0.5
    return total / norm


def cells(p, scale, seed):
    """Cellular noise: distance to the nearest and second-nearest jittered point, and the nearest cell's id (0..1)."""
    q = p / scale
    base = np.floor(q)
    f1 = np.full(q.shape[:-1], 9.0)
    f2 = np.full(q.shape[:-1], 9.0)
    cid = np.zeros(q.shape[:-1])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                pt = c + 0.15 + 0.7 * np.stack([_hash(c[..., 0], c[..., 1], c[..., 2], seed + s) for s in (1, 2, 3)], -1)
                d = np.linalg.norm(q - pt, axis=-1)
                nearer = d < f1
                f2 = np.where(nearer, f1, np.minimum(f2, d))
                cid = np.where(nearer, _hash(c[..., 0], c[..., 1], c[..., 2], seed + 9), cid)
                f1 = np.minimum(f1, d)
    return f1, f2, cid


def h2(a, b, seed):
    a = np.asarray(a)
    return _hash(a, np.asarray(b) + np.zeros_like(a), np.zeros_like(a), seed)


def blur(a, s):
    return ndimage.gaussian_filter(a, s, mode="nearest")


# ==== one face being painted ============================================================================================

class Face:
    def __init__(self, model, i, face, w, h, bounds):
        c = self.cube = model.cubes[i]
        self.face, self.w, self.h = face, w, h
        pts, n, _, _ = v5.texel_points(c, face, w, h)
        M = v5.cube_matrix(c)
        flat = pts.reshape(-1, 3)
        self.p = (M @ np.c_[flat, np.ones(len(flat))].T).T[:, :3].reshape(h, w, 3)       # world, rest
        self.n = M[:3, :3] @ n
        G = np.linalg.inv(c.group.world_matrix())
        self.q = (G @ np.c_[self.p.reshape(-1, 3), np.ones(h * w)].T).T[:, :3].reshape(h, w, 3)   # bone frame
        self.nl = G[:3, :3] @ self.n
        self.cn = n                                                        # the normal in the cube's own axes
        self.cp = pts                                                      # texel centres in the cube's own axes
        self.v = np.zeros((h, w))
        self.zone = np.full((h, w), c.mat, object)
        lo, hi = bounds[c.group.name]
        self.hn = np.clip((self.p[..., 1] - lo) / max(1e-6, hi - lo), 0, 1)   # height within the bone, 0..1

    def axes(self, tilt=0.4):
        """(along, across) in the bone frame: `along` runs down and back (the way feathers lie), `across` sideways."""
        q, n = self.q, self.nl
        if abs(n[1]) > 0.7:
            return q[..., 2], q[..., 0]
        across = q[..., 2] if abs(n[0]) > abs(n[2]) else q[..., 0]
        return -q[..., 1] + tilt * q[..., 2], across

    def long_t(self):
        """0..1 along the cube's longest axis (its low end at 0), the across coordinate on this face and its span."""
        lo, hi = np.array(self.cube.frm), np.array(self.cube.to)
        ax = int(np.argmax(hi - lo))
        t = (self.cp[..., ax] - lo[ax]) / (hi[ax] - lo[ax])
        others = [a for a in range(3) if a != ax and abs(self.cn[a]) < 0.5]
        across = self.cp[..., others[0]] - lo[others[0]] if others else np.zeros_like(t)
        span = (hi[others[0]] - lo[others[0]]) if others else 1.0
        return t, across, span, ax


# ==== the bird ==========================================================================================================

FEATHER_SIZE = {"br_head": (7, 5), "jaw": (7, 5), "neck": (8, 6), "thigh_left": (9, 7), "thigh_right": (9, 7),
                "wing_left": (9, 7), "wing_right": (9, 7), "forearm_left": (8, 6), "forearm_right": (8, 6)}


def feathers(f, W, H, tipext=0.5, barb=0.05, seed=7, shade=1.0):
    """Overlapping contour feathers in the (along, across) plane: rows about H apart, each about W wide with a rounded
    tip that hangs over the row below; the feather from the row above lies on top. Every feather gets its own width,
    its own drop (so the rows never line up into tiles) and its own tone; the vane is fibrous along the barbs; the
    shadow it casts on the feather below is soft. Returns the value change."""
    a, c = f.axes()

    def feather(j, a, c):
        off = (j % 2) * W / 2 + (h2(j, 0, seed) - 0.5) * W * 0.6
        col = np.floor((c + off) / W)
        wf = 0.8 + 0.45 * h2(col, j, seed + 1)
        u = (c - (col + 0.5) * W + off) / (W * 0.5 * wf)
        drop = (h2(col, j, seed + 4) - 0.5) * H * 0.7
        tip = (j + 1) * H + drop + tipext * H * (0.7 + 0.6 * h2(col, j, seed + 2))
        edge = tip - tipext * H * 1.3 * np.clip(u, -1.2, 1.2) ** 2
        return u, edge, h2(col, j, seed + 3), (j * H + drop)

    row = np.floor(a / H)
    uu, eu, ru, bu = feather(row - 1, a, c)          # the row above, whose tips hang over this row
    on_top = (a < eu) & (np.abs(uu) < 1.05)
    u0, e0, r0, b0 = feather(row, a, c)
    u = np.where(on_top, uu, u0)
    edge = np.where(on_top, eu, e0)
    base = np.where(on_top, bu, b0)
    rnd = np.where(on_top, ru, r0)
    t = np.clip((a - base) / (edge - base + 1e-6), 0, 1)        # 0 at the feather's base, 1 at its tip
    out = 0.1 * t + (rnd - 0.5) * 0.08                           # bases sit under the row above: a touch darker
    out = out + 0.035 * (edge - a < 1.0)                         # the tip's edge catches the light
    gap = np.clip(1 - (a - eu) / 4.0, 0, 1) * (~on_top) * (np.abs(uu) < 1.05)
    out = out - 0.13 * shade * gap * (0.5 + 0.5 * ru)            # the soft shadow under the feather above
    out = out + 0.03 * ((np.abs(u) < 1.0 / (W * 0.5)) & (t < 0.8))     # the quill, faint
    fib = vnoise(np.stack([np.abs(u) * W * 0.9 + (a - base) * 0.35, (a - base) * 0.15, rnd * 50], -1), 1.0, seed + 5)
    out = out + barb * (fib - 0.5) * 2 * (t > 0.25)              # fibrous barbs toward the tip
    return out - 0.02 * (np.abs(u) > 0.9)


def paint_plumage(f):
    W, H = FEATHER_SIZE.get(f.cube.group.name, (12, 9))
    f.v += 0.5 + feathers(f, W, H, shade=0.8 if W < 8 else 1.0)
    f.v += (fbm(f.q, 30, 5) - 0.5) * 0.14                       # broad clumps and dips in the plumage
    if "_k" in f.cube.name:
        f.v += 0.06                                              # the bevel corners: fluff, not holes


def paint_down(f):
    """The cream chest: soft down, small fluffy feathers with fine barbs, lighter on its upper half."""
    f.v += 0.5 + feathers(f, 8, 6, tipext=0.6, barb=0.07, seed=17, shade=0.6)
    f.v += (fbm(f.q, 10, 6) - 0.5) * 0.14
    f.v += 0.08 * (f.hn > 0.45)


def flight(f, W=9.0, dark_tips=0.18):
    """Flight feathers along the cube's long axis, side by side: each one rounded across (lit in the middle), a faint
    quill, fibrous barbs swept toward the tip, a soft parting between them, the tips a little darker."""
    t, across, span, _ = f.long_t()
    k = np.floor(across / W)
    u = (across - (k + 0.5) * W) / (W / 2)
    f.v += 0.5 + 0.06 * (h2(k, 0, 3) - 0.5) + 0.06 * np.cos(np.clip(u, -1, 1) * np.pi / 2)
    f.v -= 0.07 * (np.abs(u) > 0.85)
    f.v += 0.03 * (np.abs(u) < 0.15)
    fib = vnoise(np.stack([np.abs(u) * 4 + t * 12, t * 2, k * 7], -1), 1.0, 33)
    f.v += 0.08 * (fib - 0.5)
    f.v -= dark_tips * np.clip((t - 0.75) / 0.25, 0, 1)


def paint_tailplane(f):
    if f.w < 3 or f.h < 3:
        f.v += 0.55
        return
    flight(f, 9.0, 0.06)
    f.v += (fbm(f.q, 20, 9) - 0.5) * 0.08


def paint_fist(f):
    lo, hi = np.array(f.cube.frm), np.array(f.cube.to)
    if min(hi - lo) <= 1.01:
        flight(f, 5.0, 0.16)
        return
    a, c = f.axes(0.0)
    k = c % 5
    f.v += 0.55 - 0.15 * (k < 0.9) + 0.06 * ((k > 2.2) & (k < 3.0))     # folded primaries side by side
    f.v += 0.03 * np.sign(np.sin(2 * np.pi * (a - np.abs(k - 2.5)) / 2.0))
    f.v -= 0.14 * np.clip((a - a.min()) / max(1, a.max() - a.min()) - 0.6, 0, 1)   # darker toward the tips
    f.v += (fbm(f.q, 8, 8) - 0.5) * 0.1


def paint_leg(f):
    """Shank and toes: big overlapping scutes on the front and top, small netted scales elsewhere."""
    nl = f.nl
    f.v += 0.55
    if nl[2] < -0.6 or nl[1] > 0.6:
        t, across, span, ax = f.long_t()
        L = (np.array(f.cube.to) - np.array(f.cube.frm))[ax]
        s = (t * L) % 4.0                                     # a scute every 4 texels
        f.v += 0.12 * (s > 3.0) - 0.22 * (s < 0.8) + 0.06 * (1 - s / 4)
        f.v -= 0.12 * (np.abs(across - span / 2) > span / 2 - 1)   # the scute's rounded sides
    else:
        f1, f2, cid = cells(f.q, 3.2, 11)
        f.v += 0.08 * (1 - np.clip(f1, 0, 1)) - 0.13 * blur(((f2 - f1) < 0.1).astype(float), 0.4) + (cid - 0.5) * 0.04
    f.v += (fbm(f.q, 14, 12) - 0.5) * 0.08
    if f.cube.name.startswith("hock"):
        f.v -= 0.05


def paint_claw(f):
    fwd = -f.q[..., 2]
    span = max(1e-6, fwd.max() - fwd.min()) if abs(f.nl[2]) < 0.7 else 0
    t = (fwd - fwd.min()) / span if span else np.full(fwd.shape, 1.0 if f.nl[2] < 0 else 0.0)
    f.v += 0.3 + 0.45 * t ** 1.5                               # dark at the root, pale horn at the tip
    f.v += 0.12 * (f.nl[1] > 0.6)
    f.v += (fbm(f.q, 3, 13) - 0.5) * 0.08


def paint_comb(f):
    """Bumpy, pored red flesh: each bump lit, the creases between them dark, pores, darker at the base."""
    f1, f2, _ = cells(f.q, 3.0, 21)
    f.v += 0.5 + 0.12 * (1 - np.clip(f1 * 1.2, 0, 1)) - 0.08 * blur(((f2 - f1) < 0.1).astype(float), 0.5)
    f.v += (fbm(f.q, 10, 22) - 0.5) * 0.1
    f.v += 0.12 * (f.hn - 0.5)
    f.v -= 0.08 * (vnoise(f.q, 1.1, 23) > 0.88)


def paint_wattle(f):
    paint_comb(f)
    f.v += 0.05 * np.sign(np.sin(f.p[..., 1] * 1.4 + fbm(f.q, 4, 24) * 3))   # soft folds


def paint_beak(f):
    fwd = -f.q[..., 2]
    fn = (fwd - fwd.min()) / max(1e-6, fwd.max() - fwd.min()) if abs(f.nl[2]) < 0.7 else np.ones_like(fwd)
    f.v += 0.44 + 0.2 * fn + (fbm(f.q, 5, 31) - 0.5) * 0.06
    f.v += 0.05 * (vnoise(np.stack([fwd * 0.2, f.q[..., 1] * 1.5, f.q[..., 0] * 1.5], -1), 1.0, 32) - 0.5)
    if f.cube.name != "bill_up":
        f.v -= 0.06
        return
    if f.nl[1] > 0.6:
        x = f.q[..., 0] - f.q[..., 0].mean()
        f.v += 0.08 + 0.08 * (np.abs(x) < 2.5) - 0.06 * (np.abs(x) > 8)   # the lit ridge down the middle
    if abs(f.nl[0]) > 0.6:
        y = f.q[..., 1]
        f.v -= 0.25 * (y < y.min() + 1.0)                         # the cutting edge between the bills
        nostril = (y > y.max() - 4) & (y < y.max() - 1.5) & (fwd > fwd.min() + 1.5) & (fwd < fwd.min() + 4.5)
        f.v -= 0.3 * nostril


def eye_spots(c, face):
    """Centres and sizes of vanilla's dark eye pixels on this face (texel coordinates), from session 4's patch."""
    g = s4.vanilla_patch(c, face)
    if g is None:
        return []
    lum = g[..., :3].astype(float).mean(-1)
    lab, n = ndimage.label(lum < 70)
    out = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        out.append((xs.mean() + 0.5, ys.mean() + 0.5, max(np.ptp(xs), np.ptp(ys)) + 1))
    return out


def paint_eye(f, cx, cy, size):
    yy, xx = np.mgrid[0:f.h, 0:f.w] + 0.5
    d = np.hypot(xx - cx, yy - cy)
    r = size * 0.8
    ring, iris, pupil = d < r, d < r * 0.78, d < r * 0.4
    f.zone[ring] = "lid"
    f.v[ring] = 0.5 - 0.15 * (yy[ring] < cy)
    f.zone[iris] = "iris"
    f.v[iris] = 0.62 - 0.3 * (d[iris] / (r * 0.78)) + 0.1 * (yy[iris] > cy)
    f.zone[pupil] = "pupil"
    f.v[pupil] = 0.45
    gl = (np.abs(xx - (cx - r * 0.3)) < 1) & (np.abs(yy - (cy - r * 0.3)) < 1) & ring
    f.zone[gl] = "glint"
    f.v[gl] = 0.6


def paint_head(f):
    paint_plumage(f)
    for cx, cy, size in eye_spots(f.cube, f.face):
        paint_eye(f, cx, cy, size)


def paint_egg(f):
    f.v += 0.5 + 0.16 * (f.hn - 0.4) + (fbm(f.q, 6, 41) - 0.5) * 0.12
    f.v -= 0.25 * (vnoise(f.q, 0.9, 42) > 0.84)
    f.v -= 0.12 * (fbm(f.q, 2.5, 43) > 0.68)


# ==== the Rider =========================================================================================================

def paint_zombie_face(f):
    """Vanilla's baby zombie, redrawn: its own light and dark kept as a soft guide, rotting green skin, sunken
    sockets with a dull glint, a dark mouth with a lit lower lip."""
    g = s4.vanilla_patch(f.cube, f.face)
    f.v += 0.5
    if g is not None and g.shape[:2] == (f.h, f.w):
        lum = g[..., :3].astype(float).mean(-1) / 255
        f.v += 0.9 * (blur(lum, 1.0) - lum.mean())
        dark = blur((lum < 0.2).astype(float), 0.8)
        hole = dark > 0.45
        f.zone[hole] = "zdark"
        f.v[hole] = 0.75 - 0.6 * dark[hole]
        f.v[(dark > 0.12) & ~hole] -= 0.18                    # the socket's shadowed rim
        upper = hole & (np.arange(f.h)[:, None] < f.h * 0.6)
        lab, n = ndimage.label(upper)
        for k in range(1, n + 1):
            yk, xk = np.nonzero(lab == k)
            gx, gy = int(xk.mean()), int(yk.mean())
            f.zone[gy, gx] = "glint"                            # a dull glint in each socket
            f.v[gy, gx] = 0.1
        mouth = hole & ~upper
        lip = np.roll(mouth, 1, axis=0) & ~mouth
        f.v[lip] += 0.14                                        # the lower lip catches the light
    f.v += (fbm(f.q, 5, 51) - 0.5) * 0.22
    rot = (fbm(f.q, 4, 52) > 0.66) & (f.zone == "zskin")
    f.zone[rot] = "zrot"
    f1, f2, _ = cells(f.q, 1.8, 53)
    f.v -= 0.08 * ((f2 - f1) < 0.08)
    f.v += 0.06 * (f.hn - 0.5)


def denim(f, wear=0.0):
    """Twill: fine diagonal ribs, slubby yarn, worn lighter in patches."""
    a, c = f.axes(0.0)
    rib = ((a + c) % 3.0) < 1.0
    f.v += 0.5 - 0.08 * rib + (vnoise(f.q * np.array([1, 4, 1]), 2.0, 71) - 0.5) * 0.1
    f.v += wear * np.clip(fbm(f.q, 9, 72) - 0.5, 0, 1) * 1.6


def paint_shirt(f):
    denim(f, 0.12)
    c = f.cube
    t, across, span, ax = f.long_t()
    if c.name.startswith("arm_"):
        left = c.name.startswith("arm_l")
        if abs(f.cn[ax]) > 0.5:                               # an end face: all hand or all shoulder
            hand = np.full(t.shape, bool((f.cn[ax] < 0) if left else (f.cn[ax] > 0)))
        else:
            hand = (t < 0.3) if left else (t > 0.7)
        cuff = ((t >= 0.3) & (t < 0.38)) if left else ((t <= 0.7) & (t > 0.62))
        f.v[cuff] -= 0.12
        f.zone[hand] = "zskin"                                 # a green zombie hand: fingers, knuckles
        fing = (across % 1.5) < 0.4
        f.v[hand] = 0.5 + (fbm(f.q, 3, 61)[hand] - 0.5) * 0.2 - 0.14 * fing[hand]
    elif c.name == "torso" and f.nl[2] < -0.6:                # the placket with pearl snaps down the front
        x = f.q[..., 0] - f.q[..., 0].mean()
        f.v -= 0.1 * (np.abs(x) < 1.0)
        snap = (np.abs(x) < 0.6) & (np.floor(f.q[..., 1]) % 5 == 0)
        f.zone[snap] = "snap"
        f.v[snap] = 0.6


def paint_jeans(f):
    denim(f, 0.2)
    if abs(f.nl[1]) > 0.6:
        return
    t, across, span, _ = f.long_t()
    st = (np.abs(across - 1.0) < 0.5) & ((np.round(t * 30) % 2) == 0)    # the orange outseam stitching
    f.zone[st] = "stitch"
    f.v[st] = 0.55


def leather(f, stitch=True):
    """Grained leather: fine pebbling, scuffs worn lighter, burnished darker edges, a stitched seam inside them."""
    f1, f2, _ = cells(f.q, 1.3, 81)
    f.v += 0.5 + 0.06 * (1 - np.clip(f1, 0, 1)) - 0.06 * ((f2 - f1) < 0.1)
    f.v += np.clip(fbm(f.q, 7, 82) - 0.55, 0, 1) * 0.9          # scuffs
    yy, xx = np.mgrid[0:f.h, 0:f.w]
    edge = np.minimum(np.minimum(xx, yy), np.minimum(f.w - 1 - xx, f.h - 1 - yy))
    if f.w >= 4 and f.h >= 4:
        f.v -= 0.1 * (edge == 0)
        if stitch and f.w >= 6 and f.h >= 6:
            f.v[(edge == 1) & (((xx + yy) % 3) != 0)] += 0.22


def paint_vest(f):
    leather(f)
    if f.nl[2] < -0.6 and f.w >= 4:                           # a pocket flap
        yy, xx = np.mgrid[0:f.h, 0:f.w]
        f.v -= 0.12 * ((yy == f.h // 3) & (xx > 0) & (xx < f.w - 1))


def paint_boot(f):
    leather(f)
    t, across, span, ax = f.long_t()
    if f.nl[1] < -0.6:
        f.v -= 0.15                                           # the sole
    else:
        f.v += 0.1 * (np.abs(np.sin(across * 1.6 + t * 9)) < 0.18)   # decorative shaft stitching


def paint_strap(f):
    leather(f, stitch=False)
    t, across, span, _ = f.long_t()
    if span >= 3:
        f.v += 0.14 * ((np.abs(across - span / 2) < 0.5) & ((np.round(t * 60) % 2) == 0))


def paint_straw(f):
    """A braided straw hat: rows of plaits, each a chevron of strands, sun-bleached on top."""
    a, c = f.axes(0.0)
    if abs(f.nl[1]) > 0.7:                                     # brim and crown tops: rings round the crown
        dx, dz = f.q[..., 0] - f.q[..., 0].mean(), f.q[..., 2] - f.q[..., 2].mean()
        a = np.hypot(dx, dz)
        c = np.arctan2(dz, dx) * np.maximum(a, 1)
    row = np.floor(a / 3.0)
    ra = a - row * 3.0
    sgn = np.where(row % 2 == 0, 1, -1)
    strand = ((c * sgn + ra) % 2.0) < 1.0
    f.v += 0.5 + 0.1 * strand - 0.18 * (ra < 0.7)
    f.v += (h2(np.floor(c / 2), row, 91) - 0.5) * 0.12
    f.v += (fbm(f.q, 6, 92) - 0.5) * 0.12
    f.v += 0.08 * (f.nl[1] > 0.7)


def paint_hair(f):
    """Messy hair: strands running back over the head, the underside dark."""
    f.v += 0.5 + (vnoise(f.q * np.array([3, 1, 0.4]), 1.5, 101) - 0.5) * 0.45
    f.v += 0.12 * (f.nl[1] > 0.7) - 0.12 * (f.nl[1] < -0.7)
    if abs(f.nl[1]) < 0.7:
        f.v -= 0.12 * (f.q[..., 1] < f.q[..., 1].min() + 1)


def paint_hatband(f):
    if f.cube.name == "hair":
        f.zone[:] = "hair"
        return paint_hair(f)
    leather(f, stitch=False)


def paint_bandana(f):
    """A red paisley bandana: white teardrops and dotted rings on a red ground, folds."""
    a, c = f.axes(0.0)
    f.v += 0.5 + 0.06 * np.sign(np.sin(a * 0.9 + fbm(f.q, 4, 111) * 4))
    cx, cy = np.floor(c / 5), np.floor(a / 5)
    lx, ly = c - (cx + 0.5) * 5, a - (cy + 0.5) * 5
    drop = (np.hypot(lx, ly + 0.6) < 1.3) | ((np.abs(lx) < 0.5) & (ly < -0.8) & (ly > -2.2))
    dots = (np.abs(np.hypot(lx, ly) - 2.2) < 0.35) & (((np.arctan2(ly, lx) * 4 / np.pi) % 1) < 0.4)
    m = (drop | dots) & ((cx + cy) % 2 == 0)
    f.zone[m] = "motif"
    f.v[m] = 0.55


def paint_wood(f):
    t, across, span, _ = f.long_t()
    g = np.stack([across * 2.5, t * 3, np.zeros_like(t)], -1)
    f.v += 0.5 + (vnoise(g, 1.0, 121) - 0.5) * 0.3


def paint_sign(f):
    yy, xx = np.mgrid[0:f.h, 0:f.w]
    f.v += 0.5 + (vnoise(np.stack([xx * 0.15, yy * 1.2, np.zeros(xx.shape)], -1), 1.0, 131) - 0.5) * 0.3
    f.v -= 0.25 * (yy % 5 == 4)
    if f.w >= 6 and f.h >= 6:
        nails = ((xx == 1) | (xx == f.w - 2)) & (yy % 5 == 2)
        f.zone[nails] = "silver"
        f.v[nails] = 0.4


PAINTERS = {"belly": paint_down, "shade": paint_fist, "leg": paint_leg, "claw": paint_claw, "comb": paint_comb,
            "wattle": paint_wattle, "beak": paint_beak, "egg": paint_egg, "zskin": paint_zombie_face,
            "shirt": paint_shirt, "jeans": paint_jeans, "vest": paint_vest, "boot": paint_boot,
            "leather": paint_strap, "hat": paint_straw, "hatband": paint_hatband, "bandana": paint_bandana,
            "wood": paint_wood, "sign": paint_sign}


def paint(model, i, face, w, h, solids, bounds):
    f = Face(model, i, face, w, h, bounds)
    c = f.cube
    if c.mat == "feather":
        if np.min(np.array(c.to) - np.array(c.frm)) <= 1.01 or c.group.name == "tail":
            paint_tailplane(f)
        elif c.group.name == "br_head" and c.name == "head":
            paint_head(f)
        else:
            paint_plumage(f)
    elif c.mat in PAINTERS:
        PAINTERS[c.mat](f)
    else:
        f.v += 0.5
    # form: each bone lit from above, sky faces a touch lighter, undersides darker, creases from the real geometry
    if abs(f.n[1]) < 0.7:
        f.v += 0.12 * (f.hn - 0.5)
    f.v += 0.04 * (f.n[1] > 0.7) - 0.08 * (f.n[1] < -0.7)
    ao = b5.occlusion(model, i, face, w, h, solids)
    f.v -= 0.35 * blur(ao, 0.7)
    out = np.zeros((h, w, 4), np.uint8)
    v = np.clip(f.v, 0, 1)
    for z in set(f.zone.ravel()):
        lo, mid, hi, at = RAMPS[z]
        m = f.zone == z
        x = v[m][:, None]
        lo, mid, hi = (np.array(k, float) for k in (lo, mid, hi))
        col = np.where(x < at, lo + (mid - lo) * (x / at), mid + (hi - mid) * ((x - at) / (1 - at)))
        out[m, :3] = np.clip(np.round(col), 0, 255)
    out[..., 3] = 255
    return out


def bone_bounds(model):
    out = {}
    for g in model.groups:
        ys = [c.corners()[:, 1] for c in model.cubes if c.group is g]
        out[g.name] = (min(y.min() for y in ys), max(y.max() for y in ys)) if ys else (0.0, 1.0)
    return out


def painted_atlas(model, keys):
    b4.SIZE = s4.SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    every = b5.solids_of(model)
    hidden = [as2.hidden(c.group) for c in model.cubes]
    solids = [s for s in every if not hidden[s[0]]]          # hidden props (the sign, the worn hat, the egg) shade nothing
    bounds = bone_bounds(model)
    atlas = Image.new("RGBA", (s4.SIZE, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        _, face, _, _, _, i = key
        patch = Image.fromarray(paint(model, i, face, w, h, solids, bounds), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def rig():
    """Session 4's rig without the session 2 eye and mouth marks (the paint draws the eyes and the zombie's face)."""
    m = s3.build()
    for c in [c for c in m.cubes if (c.group.name, c.name) in MARKS]:
        c.group.children.remove(c)
        m.cubes.remove(c)
    s3.legalize(m)
    _resolve(m, {})
    s3.split_whole(m)
    _resolve(m, {})
    return m


def main(argv):
    with zipfile.ZipFile(as4.VANILLA) as jar:
        s4.TEX["chicken"] = np.array(Image.open(jar.open(
            "assets/minecraft/textures/entity/chicken/chicken_temperate.png")).convert("RGBA"))
        s4.TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                                  .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    as2.PALETTE.update(s4.ZONES)
    a2.PALETTE = dict(as2.PALETTE)
    a4.GLOWING = ()
    m = rig()
    marks = [c for c in m.cubes if c.group.name == "rider_head" and c.mat == "zface"]
    assert not marks, [c.name for c in marks]
    poses = s3.pose_table(m)
    b4.hidden = s4.buried_in_union(m)
    keys = island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    m.name = NAME
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s2.hitbox_bounds(),
                                [(k, (r, p)) for k, (r, p, _) in poses.items()])
    for anim, (key, (_, _, scale)) in zip(bb["animations"], poses.items()):   # the squash and swell keys
        for name, (x, y, z) in scale.items():
            uid = _uuid(f"{m.name}/group/{name}")
            frames = [{"channel": "scale", "data_points": [{"x": x, "y": y, "z": z}], "time": t, "color": -1,
                       "uuid": _uuid(f"{m.name}/kfs/{key}/{name}/{t}"), "interpolation": "linear"} for t in (0, 0.5)]
            anim["animators"].setdefault(uid, {"name": name, "type": "bone", "keyframes": []})["keyframes"] += frames
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    vs = s4.views(m)
    vs.insert(1, {"name": "far", "location": (16, 18, 8.5), "target": (0, 0, 4.5), "scale": 30.0, "player": True})
    vs = [v for v in vs if v["name"] != "front"] + [
        {"name": "legs", "location": (6, 9, 2.2), "target": (0, 0, 1.4), "scale": 6.0, "player": False},
        {"name": "chest", "location": (3, 12, 7.5), "target": (0, -1, 6.4), "scale": 7.0, "player": False}]
    render_game(m, bb, path, OUT / "game", vs)
    paths = [OUT / "game" / f"{v['name']}.png" for v in vs]
    labels = [v["name"] + (" (about 10 blocks)" if v["name"] == "far" else "") for v in vs]
    a5.grid(paths, labels, OUT / "sheet.png", "Gallus, the Broiler, painted (session 5, game shading)",
            cols=4, tw=470, th=352)
    print("painted", NAME, atlas.size, "displays", v3.display_count(m)[0], "cubes", len(m.cubes))


if __name__ == "__main__":
    main(sys.argv[1:])
