"""Lava lamp, session 1: three takes as cuboid blockouts (plan: docs/art/decor/lava_lamp/plan.md).

A decoration block shipped with MythicMobs + BetterModel (like the Orrery): glass full of liquid with wax blobs that
rise, stretch, pinch off and sink. Session 1 decides the silhouette and size only; the blobs are one still frame.

- A, Classic rocket: the 1960s shape, about one block tall (fits on a table): a metal cone base narrowing to a
  collar, a glass bottle that bulges low and tapers up, a small cone cap. Red wax in yellow liquid, copper metal.
- B, Floor column: a two-block floor lamp: a disc foot, a short cone, a tall gently tapering glass column, chrome
  bands. More glass means more blobs at once. Magenta wax in violet liquid, black metal.
- C, Globe: a glass ball on a squat drum, one block tall: the wax tumbles round a sphere instead of a column. Lime
  wax in blue liquid, silver metal.

Round forms are octagonal: straight-sided parts are octagonal rings; slanted and curved parts are frustums of eight
tilted plates (one band per change of slope), so cones and bulges read as true slopes, never as terraces.

Model units: 16 = one block, y up. Run from the repository root: python tools/art/decor/lava_lamp_concepts.py [A] [B] [C]
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import fbox  # noqa: E402
import numpy as np  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s1_concepts"
T = 0.5                                     # one texel at 32 texels a block, in model units
TAN = math.tan(math.radians(22.5))

PALETTE = {
    "copper": (184, 112, 70), "copper_dark": (132, 76, 46),
    "black": (36, 34, 40), "chrome": (196, 200, 208),
    "silver": (200, 202, 210), "silver_dark": (150, 152, 162),
    "liq_yellow": (250, 226, 130, 70), "liq_violet": (176, 120, 230, 70), "liq_blue": (110, 170, 245, 70),
    "wax_red": (236, 40, 24), "wax_magenta": (246, 40, 170), "wax_lime": (140, 240, 40),
}


def snap(v):
    return round(v / T) * T


def oct_ring(g, name, y0, y1, a, mat):
    """An octagonal slab from y0 to y1 (units), apothem a: a cross of two bars plus four 45-degree corner plates."""
    h, ym = y1 - y0, (y0 + y1) / 2
    if a < 1.0:
        return [g.box(name, (0, ym, 0), (2 * a, h, 2 * a), mat)]
    s = 2 * a * TAN
    out = [g.box(name + "_x", (0, ym, 0), (2 * a, h, s), mat), g.box(name + "_z", (0, ym, 0), (s, h, 2 * a), mat)]
    t = 0.45 * a
    for sx in (-1, 1):
        for sz in (-1, 1):
            d = (a - t / 2) / math.sqrt(2)
            out.append(g.box(f"{name}_d{sx}{sz}", (sx * d, ym, sz * d), (s, h, t), mat, rotation=(0, 45 * sx * sz, 0)))
    return out


def lathe(g, name, y0, y1, radius, mat):
    """A turned form from y0 to y1 (blocks); radius(y in blocks) -> apothem in blocks. One ring per texel row, rows of
    equal radius merged."""
    rows, y = [], snap(y0 * 16)
    top = snap(y1 * 16)
    while y < top - 1e-6:
        a = max(T, snap(radius((y + T / 2) / 16) * 16))
        if rows and abs(rows[-1][2] - a) < 1e-6:
            rows[-1][1] = y + T
        else:
            rows.append([y, y + T, a])
        y += T
    for i, (a0, a1, a) in enumerate(rows):
        oct_ring(g, f"{name}{i}", a0, a1, a, mat)
    return rows


def frustum(g, name, y0, y1, r0, r1, mat, t=0.75, core=True):
    """An eight-sided slanted band from y0 (apothem r0) to y1 (apothem r1), blocks; plates t units thick, each as wide
    as its side halfway up, so no corner pokes out at the narrow end. The small notches left at the wide end are
    backed by a core of rings just inside (opaque parts only; glass stays a single shell)."""
    if core:
        lathe(g, name + "_core", y0, y1, lambda y: r0 + (r1 - r0) * (y - y0) / (y1 - y0) - t / 16, mat)
    y0, y1, r0, r1 = y0 * 16, y1 * 16, r0 * 16, r1 * 16
    n_sub = max(1, math.ceil(math.hypot(y1 - y0, r1 - r0) / 1.5)) if abs(r1 - r0) > 0.3 else 1
    for k in range(8):
        ang = math.radians(45 * k)
        n = np.array([math.sin(ang), 0.0, math.cos(ang)])
        tan_h = np.array([math.cos(ang), 0.0, -math.sin(ang)])
        for j in range(n_sub):
            fa, fb = j / n_sub, (j + 1) / n_sub
            ra, rb = r0 + (r1 - r0) * fa, r0 + (r1 - r0) * fb
            a, b = n * ra + [0, y0 + (y1 - y0) * fa, 0], n * rb + [0, y0 + (y1 - y0) * fb, 0]
            up = b - a
            L = float(np.linalg.norm(up))
            out = np.cross(tan_h, up / L)
            if out @ n < 0:
                out = -out
            w = (ra + rb) * TAN + 0.1           # its side halfway up this sub-plate; all sub-plates share one turn
            fbox(g, f"{name}_{k}_{j}", (a + b) / 2 - out * t / 2, tan_h, up, (w, L + 0.1, t), mat)


def turned(g, name, y0, y1, radius, mat, bands=3):
    """A curved form as `bands` frustums stacked along y, radius(y) in blocks."""
    ys = [y0 + (y1 - y0) * i / bands for i in range(bands + 1)]
    for i in range(bands):
        frustum(g, f"{name}{i}", ys[i], ys[i + 1], radius(ys[i]), radius(ys[i + 1]), mat, core=False)


def lerp_profile(points):
    """radius(y) from (y, r) points in blocks, straight between them."""
    def f(y):
        for (ya, ra), (yb, rb) in zip(points, points[1:]):
            if ya <= y <= yb:
                return ra + (rb - ra) * (y - ya) / (yb - ya)
        return points[0][1] if y < points[0][0] else points[-1][1]
    return f


def smooth_profile(points):
    """Like lerp_profile, but eased between the points (a cosine blend), so bulges read round."""
    def f(y):
        for (ya, ra), (yb, rb) in zip(points, points[1:]):
            if ya <= y <= yb:
                t = (y - ya) / (yb - ya)
                return ra + (rb - ra) * (1 - math.cos(math.pi * t)) / 2
        return points[0][1] if y < points[0][0] else points[-1][1]
    return f


def wax(g, name, cy, rx, ry, glass_r, mat, inset=1.2):
    """One wax blob centred at cy (blocks), kept inside the glass (radius function, blocks)."""
    cyu = cy * 16
    lim = min(glass_r(cy - ry * 0.6), glass_r(cy), glass_r(cy + ry * 0.6)) * 16 - inset
    r = min(rx * 16, lim)
    g.blob(name, (0.0, cyu, 0.0), (r, ry * 16, r), mat, layers=6, axes=("y",))


# ==== the three takes ===================================================================================================

def take_a(m):
    """Classic rocket: copper cone base, bulging bottle, cone cap. About one block tall."""
    base = m.group("base", (0, 0, 0))
    lathe(base, "foot", 0.0, 0.03, lambda y: 0.255, "copper_dark")
    frustum(base, "cone", 0.03, 0.36, 0.245, 0.118, "copper")
    lathe(base, "collar", 0.345, 0.405, lambda y: 0.135, "copper_dark")
    glass_r = smooth_profile([(0.40, 0.12), (0.52, 0.19), (0.86, 0.095)])
    glass = m.group("glass", (0, 6.5, 0))
    turned(glass, "lo", 0.40, 0.52, glass_r, "liq_yellow", 2)
    turned(glass, "hi", 0.52, 0.86, glass_r, "liq_yellow", 3)
    cap = m.group("cap", (0, 14, 0))
    frustum(cap, "cap", 0.86, 0.99, 0.105, 0.07, "copper")
    lathe(cap, "lid", 0.985, 1.0, lambda y: 0.07, "copper_dark")
    blobs = m.group("wax", (0, 6.5, 0))
    wax(blobs, "pool", 0.415, 0.13, 0.025, glass_r, "wax_red")
    wax(blobs, "rise", 0.53, 0.07, 0.065, glass_r, "wax_red")
    wax(blobs, "neck", 0.465, 0.03, 0.03, glass_r, "wax_red")
    wax(blobs, "high", 0.73, 0.055, 0.05, glass_r, "wax_red")
    wax(blobs, "top", 0.825, 0.06, 0.022, glass_r, "wax_red")


def take_b(m):
    """Floor column: disc foot, cone, tall glass column, chrome bands. About two blocks tall."""
    base = m.group("base", (0, 0, 0))
    lathe(base, "foot", 0.0, 0.06, lambda y: 0.36, "black")
    lathe(base, "foot_lip", 0.06, 0.08, lambda y: 0.33, "chrome")
    frustum(base, "cone", 0.08, 0.32, 0.30, 0.19, "black")
    lathe(base, "band", 0.31, 0.36, lambda y: 0.205, "chrome")
    glass_r = smooth_profile([(0.35, 0.185), (0.62, 0.235), (1.20, 0.215), (1.76, 0.165)])
    glass = m.group("glass", (0, 5.6, 0))
    turned(glass, "lo", 0.35, 0.62, glass_r, "liq_violet", 2)
    turned(glass, "mid", 0.62, 1.20, glass_r, "liq_violet", 1)
    turned(glass, "hi", 1.20, 1.76, glass_r, "liq_violet", 2)
    cap = m.group("cap", (0, 28, 0))
    lathe(cap, "band", 1.755, 1.80, lambda y: 0.18, "chrome")
    frustum(cap, "cap", 1.79, 1.95, 0.175, 0.13, "black")
    lathe(cap, "lid", 1.95, 1.97, lambda y: 0.10, "chrome")
    blobs = m.group("wax", (0, 5.6, 0))
    wax(blobs, "pool", 0.38, 0.2, 0.03, glass_r, "wax_magenta")
    wax(blobs, "rise", 0.56, 0.09, 0.09, glass_r, "wax_magenta")
    wax(blobs, "neck", 0.45, 0.035, 0.05, glass_r, "wax_magenta")
    wax(blobs, "mid", 0.98, 0.10, 0.12, glass_r, "wax_magenta")
    wax(blobs, "drop", 1.34, 0.06, 0.06, glass_r, "wax_magenta")
    wax(blobs, "top", 1.68, 0.11, 0.035, glass_r, "wax_magenta")


def take_c(m):
    """Globe: a glass ball on a squat drum. About one block tall."""
    base = m.group("base", (0, 0, 0))
    frustum(base, "drum_lo", 0.0, 0.04, 0.27, 0.30, "silver")
    lathe(base, "drum", 0.04, 0.17, lambda y: 0.30, "silver")
    frustum(base, "drum_hi", 0.17, 0.23, 0.30, 0.20, "silver")
    frustum(base, "neck", 0.23, 0.30, 0.17, 0.12, "silver_dark")
    c, R = 0.61, 0.33
    glass_r = lambda y: math.sqrt(max(0.0, R * R - (y - c) ** 2)) * 0.97  # noqa: E731
    glass = m.group("glass", (0, 9.8, 0))
    turned(glass, "ball", 0.30, 0.93, lambda y: max(0.11, glass_r(y)), "liq_blue", 6)
    cap = m.group("cap", (0, 15, 0))
    lathe(cap, "finial", 0.93, 0.97, lambda y: 0.10, "silver_dark")
    lathe(cap, "knob", 0.97, 1.02, lambda y: 0.05, "silver")
    blobs = m.group("wax", (0, 9.8, 0))
    wax(blobs, "pool", 0.335, 0.16, 0.03, glass_r, "wax_lime")
    wax(blobs, "rise", 0.50, 0.11, 0.08, glass_r, "wax_lime")
    wax(blobs, "neck", 0.39, 0.04, 0.04, glass_r, "wax_lime")
    wax(blobs, "high", 0.74, 0.09, 0.06, glass_r, "wax_lime")
    wax(blobs, "top", 0.875, 0.10, 0.02, glass_r, "wax_lime")


TAKES = {
    "A": ("Classic rocket", take_a),
    "B": ("Floor column", take_b),
    "C": ("Globe", take_c),
}


# ==== render =============================================================================================================

def views(h):
    """h: the lamp's height in blocks."""
    return [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 32, "height": h * 0.78, "dist": 0.9 + h * 1.5,
         "lens": 60 if h < 1.5 else 36, "target_z": h * 0.5, "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "clay", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 3.6, "lens": 40,
         "target_z": 0.8},
        {"name": "night", "mode": "flat", "camera": "persp", "yaw": 32, "height": h * 0.78, "dist": 0.9 + h * 1.5,
         "lens": 60 if h < 1.5 else 36, "target_z": h * 0.5, "player": False, "light": "FLAT"},
        {"name": "eye", "mode": "flat", "camera": "persp", "yaw": 10, "height": 1.62, "dist": 3.0, "lens": 40,
         "target_z": h * 0.5, "player": False},
    ]


LABELS = {"hero": "three-quarter", "sil_side": "side silhouette", "clay": "clay with a player",
          "night": "unlit colours (glow)", "eye": "standing 3 blocks away"}


def run_blender(boxes, out, vs):
    out.mkdir(parents=True, exist_ok=True)
    job_file = out / "render_job.json"
    job = {"boxes": boxes, "out": out.as_posix(), "views": vs, "res": [900, 700], "player_at": (-0.95, 0.0),
           "sky": (0.10, 0.09, 0.12), "ground": (0.22, 0.21, 0.23)}
    job_file.write_text(json.dumps(job), encoding="utf-8")
    result = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                             str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job_file)],
                            capture_output=True, text=True)
    if result.returncode or "RENDER_DONE" not in result.stdout:
        raise SystemExit(result.stdout[-3000:] + result.stderr[-3000:])
    job_file.unlink()


def main(args):
    takes = [t for t in "ABC" if t in args] or list("ABC")
    for take in takes:
        title, build = TAKES[take]
        m = Model(f"lava_lamp_{take}")
        build(m)
        lo, hi = m.bounds()
        size = [round(float(v) / 16, 2) for v in hi - lo]
        d = OUT / take
        if d.exists():
            shutil.rmtree(d)
        vs = views(size[1])
        run_blender(m.render_json(PALETTE), d, vs)
        print(take, "size (blocks)", size, "cubes", len(m.cubes))
        tw, th, pad, top = 360, 280, 10, 56
        img = Image.new("RGB", (pad + len(vs) * (tw + pad), top + th + 30 + pad), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Lava lamp, session 1: take {take}, {title} ({size[0]} x {size[1]} blocks)",
                font=sheet._font(26), fill=sheet.INK)
        for c, v in enumerate(vs):
            x = pad + c * (tw + pad)
            img.paste(sheet._tile(d / f"{v['name']}.png", tw, th), (x, top))
            dr.text((x, top + th + 5), LABELS[v["name"]], font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{take}.png")
    if len(takes) == 3:
        compare()


def compare():
    tw, th, pad, top = 520, 400, 12, 60
    names = ("hero", "night")
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + len(names) * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Lava lamp, session 1: three takes side by side", font=sheet._font(28), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {TAKES[take][0]}: {LABELS[name]}", font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
