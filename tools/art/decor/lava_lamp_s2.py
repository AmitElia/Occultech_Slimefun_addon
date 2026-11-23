"""Lava lamp, session 2: take A refined (plan: docs/art/decor/lava_lamp/plan.md).

The user's notes on take A (2026-11-22): the base is too big, the lamp (the glass) should be larger, and it may be
square rather than round so the see-through sides look better. So: a square lamp, every part a four-sided frustum,
a lower and narrower base, and a glass that is the widest and tallest part. Two sizes of the same design: table
(about 1.15 blocks) and tall (1.3x, about 1.5 blocks).

The wax is shown in three frames of its cycle (melting, rising, cooling) so the glass is judged with blobs in it.

Model units: 16 = one block, y up. Run from the repository root: python tools/art/decor/lava_lamp_s2.py
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses.dread_concepts import fbox, limb  # noqa: E402
import lava_lamp_concepts as c1  # noqa: E402


OUT = ROOT / "docs/art/decor/lava_lamp/s2_design"
PALETTE = dict(c1.PALETTE)
PALETTE.update({"copper_lid": (110, 62, 38), "glass_edge": (255, 246, 214, 150)})
OPAQUE = {k: v[:3] for k, v in PALETTE.items()}

# The profile, in blocks at the table size: (y, half-width) points; the glass is eased between its points.
FOOT = (0.0, 0.025, 0.165)
BASE = (0.025, 0.24, 0.158, 0.108)
COLLAR = (0.24, 0.285, 0.118)
GLASS = [(0.285, 0.108), (0.45, 0.19), (0.985, 0.098)]
CAP = (0.985, 1.12, 0.108, 0.072)
LID = (1.12, 1.14, 0.06)
SIZES = {"table": 1.0, "tall": 1.3}

# Wax frames: (name, centre y, half-width, half-height) in blocks at the table size. Blobs stay inside the glass.
FRAMES = {
    "melting": [("pool", 0.315, 0.16, 0.03), ("dome", 0.355, 0.08, 0.045), ("top", 0.955, 0.07, 0.018),
                ("sinker", 0.70, 0.05, 0.05)],
    "rising": [("pool", 0.31, 0.15, 0.025), ("neck", 0.375, 0.03, 0.045), ("rise", 0.47, 0.085, 0.075),
               ("high", 0.76, 0.06, 0.055), ("top", 0.955, 0.065, 0.018)],
    "cooling": [("pool", 0.31, 0.15, 0.022), ("rise", 0.62, 0.075, 0.09), ("top", 0.935, 0.085, 0.035),
                ("drip", 0.86, 0.025, 0.03)],
}


def square(g, name, y0, y1, a, mat):
    """A square slab, half-width a (units)."""
    g.box(name, (0, (y0 + y1) / 2, 0), (2 * a, y1 - y0, 2 * a), mat)


CORNER_OVERLAP = 0.03          # units (1/533 of a block)


def frustum4(g, name, y0, y1, r0, r1, mat, t=0.75):
    """A four-sided slanted band from y0 (half-width r0) to y1 (r1), blocks, built face by face: each face is a
    trapezoid made of a centre panel (its narrow width) and two strips turned in the face's own plane so their outer
    edges run exactly along the corner lines. The corners meet cleanly; nothing pokes out."""
    y0, y1, r0, r1 = y0 * 16, y1 * 16, r0 * 16, r1 * 16
    rn, dr = min(r0, r1), abs(r1 - r0)
    for k in range(4):
        ang = math.radians(90 * k)
        n = np.array([math.sin(ang), 0.0, math.cos(ang)])
        tan_h = np.array([math.cos(ang), 0.0, -math.sin(ang)])
        a, b = n * r0 + [0, y0, 0], n * r1 + [0, y1, 0]
        up = b - a
        L = float(np.linalg.norm(up))
        out = np.cross(tan_h, up / L)
        if out @ n < 0:
            out = -out
        # the centre panel sits 0.03 deeper than the strips, so their faces never share a plane (no flicker)
        fbox(g, f"{name}_{k}", (a + b) / 2 - out * (t / 2 + 0.03), tan_h, up, (2 * rn, L, t), mat)
        if dr < 0.05:
            continue
        # the triangle between the panel's edge and the corner line, covered by N narrow strips parallel to the
        # corner line (one turn per side): each strip starts where the triangle gets as wide as its outer edge and ends
        # with its outer corner on the band's wide edge, so a strip overshoots by only its own width x tan(phi)
        ln = math.hypot(L, dr)
        phi = math.atan2(dr, L)
        tphi = math.tan(phi)
        height = dr * math.cos(phi)                      # the triangle's height across the corner line
        n_strips = max(1, math.ceil(height / 0.4))
        h = height / n_strips
        for sd in (-1, 1):
            p0 = a + tan_h * sd * r0                     # the corner line, bottom to top
            p1 = b + tan_h * sd * r1
            e1 = (p1 - p0) / ln
            across = np.cross(e1, out)
            if across @ (tan_h * sd) > 0:                # inward, towards the face's centre
                across = -across
            narrow_at_p0 = r0 < r1
            for i in range(n_strips):
                oa, ob = i * h, (i + 1) * h + 0.05
                s0 = oa / tphi                           # from the narrow end
                s1 = ln - oa * tphi                      # to the wide end
                if not narrow_at_p0:
                    s0, s1 = ln - s1, ln - s0
                if s1 - s0 < 0.05:
                    continue
                # the corner strip reaches CORNER_OVERLAP past the corner line, so the two faces' strips overlap there
                # instead of meeting edge to edge (an edge-to-edge seam sparkles with pinholes in game, session 5)
                ca = oa - (CORNER_OVERLAP if i == 0 else 0.0)
                c = p0 + e1 * (s0 + s1) / 2 + across * (ca + ob) / 2 - out * t / 2
                fbox(g, f"{name}_{k}_s{sd}_{i}", c, e1, out, (s1 - s0, t, ob - ca), mat)


def turned4(g, name, y0, y1, radius, mat, bands):
    ys = [y0 + (y1 - y0) * i / bands for i in range(bands + 1)]
    for i in range(bands):
        frustum4(g, f"{name}{i}", ys[i], ys[i + 1], radius(ys[i]), radius(ys[i + 1]), mat, t=0.5)


def build(m, k, frame):
    """The lamp at scale k (1 = table), wax in the given frame."""
    S = lambda *v: tuple(x * k for x in v)  # noqa: E731
    base = m.group("base", (0, 0, 0))
    y0, y1, a = S(*FOOT)
    square(base, "foot", y0 * 16, y1 * 16, a * 16, "copper_dark")
    frustum4(base, "body", *S(*BASE), "copper")
    y0, y1, a = S(*COLLAR)
    square(base, "collar", y0 * 16, y1 * 16, a * 16, "copper_dark")
    pts = [(y * k, r * k) for y, r in GLASS]
    glass_r = c1.smooth_profile(pts)
    glass = m.group("glass", (0, pts[0][0] * 16, 0))
    turned4(glass, "lo", pts[0][0], pts[1][0], glass_r, "liq_yellow", 1)
    turned4(glass, "hi", pts[1][0], pts[2][0], glass_r, "liq_yellow", 2)
    cap = m.group("cap", (0, CAP[0] * k * 16, 0))
    frustum4(cap, "cap", *S(*CAP), "copper")
    y0, y1, a = S(*LID)
    square(cap, "lid", y0 * 16, y1 * 16, a * 16, "copper_lid")
    wax = m.group("wax", (0, pts[0][0] * 16, 0))
    for name, cy, rx, ry in FRAMES[frame]:
        c1.wax(wax, name, cy * k, rx * k, ry * k, glass_r, "wax_red", inset=0.8)
    return glass_r


def views(h):
    return [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 32, "height": h * 0.8, "dist": 1.0 + h * 1.6,
         "lens": 60, "target_z": h * 0.5, "player": False},
        {"name": "front", "mode": "flat", "camera": "persp", "yaw": 0, "height": h * 0.55, "dist": 1.0 + h * 1.6,
         "lens": 60, "target_z": h * 0.5, "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.6, "lens": 40,
         "target_z": 0.8},
        {"name": "night", "mode": "flat", "camera": "persp", "yaw": 32, "height": h * 0.8, "dist": 1.0 + h * 1.6,
         "lens": 60, "target_z": h * 0.5, "player": False, "light": "FLAT"},
    ]


LABELS = {"hero": "three-quarter", "front": "face on", "sil_side": "side silhouette", "clay": "clay with a player",
          "night": "unlit colours (glow)"}


def render(m, d, vs):
    """Clay views get opaque glass: the offline renderer mis-sorts see-through faces in clay shading."""
    if d.exists():
        shutil.rmtree(d)
    clay = [v for v in vs if v["mode"] == "clay"]
    rest = [v for v in vs if v["mode"] != "clay"]
    if rest:
        c1.run_blender(m.render_json(PALETTE), d, rest)
    if clay:
        c1.run_blender(m.render_json(OPAQUE), d, clay)


def main():
    rows = []
    for size, k in SIZES.items():
        m = Model(f"lava_lamp_{size}")
        build(m, k, "rising")
        lo, hi = m.bounds()
        dims = [round(float(v) / 16, 2) for v in hi - lo]
        vs = views(dims[1])
        render(m, OUT / size, vs)
        print(size, "size (blocks)", dims, "cubes", len(m.cubes), "bones", len(m.groups))
        rows.append((f"{size} ({dims[0]} x {dims[1]} blocks)", OUT / size, [v["name"] for v in vs]))
    frames = []
    for frame in FRAMES:
        m = Model(f"lava_lamp_{frame}")
        build(m, 1.0, frame)
        vs = [views(1.14)[1] | {"name": frame}, views(1.14)[4] | {"name": frame + "_night", "yaw": 0,
                                                                     "height": 1.14 * 0.55}]
        render(m, OUT / "frames" / frame, vs)
        frames.append(frame)

    tw, th, pad, top = 360, 280, 10, 56
    ncol = 5
    img = Image.new("RGB", (pad + ncol * (tw + pad), top + 3 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Lava lamp, session 2: take A, square, smaller base, bigger glass", font=sheet._font(26),
            fill=sheet.INK)
    for r, (label, d, names) in enumerate(rows):
        for c, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            img.paste(sheet._tile(d / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), f"{label.split(' ')[0]}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
    y = top + 2 * (th + 30 + pad)
    for c, frame in enumerate(frames[:3]):
        x = pad + c * (tw + pad)
        img.paste(sheet._tile(OUT / "frames" / frame / f"{frame}.png", tw, th), (x, y))
        dr.text((x, y + th + 5), f"wax: {frame}", font=sheet._font(16), fill=sheet.DIM)
    for c, frame in enumerate(frames[1:3]):
        x = pad + (3 + c) * (tw + pad)
        img.paste(sheet._tile(OUT / "frames" / frame / f"{frame}_night.png", tw, th), (x, y))
        dr.text((x, y + th + 5), f"wax: {frame}, unlit", font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / "sheet.png")


if __name__ == "__main__":
    main()
