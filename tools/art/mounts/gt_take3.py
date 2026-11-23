"""GT convertible, session 1 take 3: take A's body as a loft (plan: docs/art/mounts/gt/plan.md).

The user, after session 2: "the sides look a little funny (especially the front); the car is still too rectangular
from above". Take 2 was boxes with a curved lid. Take 3 skins the whole body from cross-sections:
- W(z), the half width in plan: a narrow nose (0.72), the front fenders swelling over the wheels (0.955), a waist at
  the doors (0.915), the rear haunches swelling again (0.955), a tapering tail (0.78);
- each section a rounded outline: the sill tucked in, the side bulging, the shoulder rolling over into the top, the
  fender ridge and the hood dome on top;
- the wheel arches are rounded openings: at the stations over a wheel the section starts at the arch line;
- the cabin opening: between the windscreen and the tonneau the section stops at the door tops and turns down into
  the cabin (the inner door walls);
- skinned with panels: one thin box per quad between neighbouring sections, fitted to its four corners.

The front and rear details sit on the narrow ends now; the cabin, seats and windscreen fit the waist.
Exposes the names gt_s2.py uses (build, S, K, P, U, R, ZF, ZR, ZNOSE, ZTAIL, HW, CAB0, CAB1, DECK, inner_hw).

Run from the repository root: python tools/art/mounts/gt_take3.py
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.monarch_s1 import octo  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402
import gt_concepts as gc  # noqa: E402
import racer_concepts as rc  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s1_take3"
P, U = gc.P, gc.U
S = gc.SPECS["A"]
K = S["h"] / 1.353
WB, R = S["wb"], S["dia"] / 2
ZF, ZR = -WB / 2, WB / 2
ZNOSE, ZTAIL = ZF - S["L_front"], ZR + S["L_rear"]
CAB0, CAB1 = -0.30, 1.50
BELT = 0.94 * K
DECK = BELT + 0.05
BOTTOM = 0.13
ARCH_F, ARCH_R = R + 0.10, R + 0.05            # the arches' half lengths (the front ones leave room to steer)
ARCH_TOP = 2 * R + 0.09                         # the skin above it is 0.06 thick: room for the steered tyre
T = 0.045                                      # skin thickness, metres


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def interp(pts, z):
    """A smooth curve through the points: monotone cubic (Fritsch-Carlson). Smoothstep per segment, used before, went
    flat at every point, so the hood and the plan rippled: rows of panels at alternating slopes."""
    if z <= pts[0][0]:
        return pts[0][1]
    if z >= pts[-1][0]:
        return pts[-1][1]
    zs, ys = [p[0] for p in pts], [p[1] for p in pts]
    d = [(ys[i + 1] - ys[i]) / (zs[i + 1] - zs[i]) for i in range(len(pts) - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else
                  3 * (zs[i + 1] - zs[i - 1]) / ((2 * zs[i + 1] - zs[i] - zs[i - 1]) / d[i - 1] +
                                                  (zs[i + 1] + zs[i] - 2 * zs[i - 1]) / d[i])
                  for i in range(1, len(pts) - 1)] + [d[-1]]
    i = max(k for k in range(len(pts) - 1) if zs[k] <= z)
    h = zs[i + 1] - zs[i]
    t = (z - zs[i]) / h
    return ((2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h * m[i] +
            (-2 * t ** 3 + 3 * t * t) * ys[i + 1] + (t ** 3 - t * t) * h * m[i + 1])


PLAN = [(ZNOSE, 0.70), (ZNOSE + 0.12, 0.80), (ZNOSE + 0.32, 0.90), (ZF, 0.955), (ZF + 0.55, 0.935),
        (0.35, 0.915), (ZR - 0.55, 0.935), (ZR, 0.958), (ZTAIL - 0.40, 0.93), (ZTAIL - 0.12, 0.85), (ZTAIL, 0.78)]
TOP = [(ZNOSE, 0.66 * K), (ZNOSE + 0.16, 0.745 * K), (ZF, 0.86 * K), (-0.9, 0.90 * K), (CAB0, BELT + 0.02),
       (CAB1, DECK), (ZR, DECK + 0.012), (ZTAIL - 0.22, DECK - 0.015), (ZTAIL, DECK - 0.15)]
HW = max(w for _, w in PLAN)


def W(z):
    return interp(PLAN, z)


def top(z):
    if CAB0 < z < CAB1:
        return BELT + 0.03 * (z - CAB0) / (CAB1 - CAB0)
    return interp(TOP, z)


def inner_hw(z):
    return W(z) - 0.15


def arch_y(z):
    """The arch opening's top at z, or None away from the wheels."""
    for zc, a in ((ZF, ARCH_F), (ZR, ARCH_R)):
        if abs(z - zc) < a:
            return R + math.sqrt(max(0.0, a * a - (z - zc) ** 2)) * (ARCH_TOP - R) / a
    return None


def section(z):
    """The right half of the section at z, sill to centre: [(x, y)]. In the cabin it ends inside the door."""
    w, h = W(z), top(z)
    in_cab = CAB0 < z < CAB1
    hood = z < CAB0
    ridge = 0.03 * math.exp(-((z - ZF) / 0.7) ** 2) + 0.025 * math.exp(-((z - ZR) / 0.7) ** 2)
    a = arch_y(z)
    pts = []
    if a is None:
        pts += [(w - 0.07, BOTTOM), (w - 0.01, 0.30)]
    else:
        pts += [(w - 0.005, max(0.30, a))]
    pts += [(w, min(0.52 * K, h - 0.19)), (w - 0.01, h - 0.13), (w - 0.06, h - 0.035)]
    if in_cab:
        pts += [(inner_hw(z) + 0.03, h), (inner_hw(z), h - 0.05), (inner_hw(z), 0.30)]
    else:
        pts += [(w - 0.12, h - 0.006 + ridge * 0.6),               # the shoulder's roll, rounder
                (w - 0.20, h + ridge), (0.40, h + (0.01 if hood else 0.0)),
                (0.0, h + (0.045 * smooth((z - ZF + 0.5) / 0.5) if hood else 0.0))]   # the power dome rises gently
    # drop points below the arch (the opening) and repeated heights
    if a is not None:
        pts = [pts[0]] + [p for p in pts[1:] if p[1] > a + 0.02]
    return pts


def stations():
    zs = [ZNOSE + d for d in (0.0, 0.03, 0.06, 0.10, 0.16, 0.22, 0.30, 0.39)]   # dense round the nose's corners
    for zc, a in ((ZF, ARCH_F), (ZR, ARCH_R)):
        pass
    zs += [ZF - ARCH_F - 0.001] + [ZF + ARCH_F * c for c in (-0.85, -0.55, -0.2, 0.2, 0.55, 0.85)] + \
          [ZF + ARCH_F + 0.001, -0.70, CAB0 - 0.001, CAB0 + 0.001, 0.30, 0.90, CAB1 - 0.001, CAB1 + 0.001, CAB1 + 0.25,
           ZR - ARCH_R - 0.001] + [ZR + ARCH_R * c for c in (-0.85, -0.55, -0.2, 0.2, 0.55, 0.85)] + \
          [ZR + ARCH_R + 0.001, ZTAIL - 0.40, ZTAIL - 0.22, ZTAIL - 0.10, ZTAIL]
    return sorted(set(round(z, 4) for z in zs))


# The ends in plan and side (the user, after take 3: "the front and back bumpers don't look like the M8 any more").
# The loft's stations are flat cross-sections; near the nose and the tail every point is pushed along the car by a
# smooth offset, so the ends curve in plan (the corners pulled back, the centre forward), the M8's chin juts out under
# a grille that leans back, and the rear bumper tucks under the boot lid. The fascias below use the same offset, so
# they meet the side skin edge to edge.
FB, FE = 0.12, 0.05            # front: the corners back in plan; the top (grille, hood edge) leaning back
RB, RD = 0.12, 0.06            # rear: the corners forward in plan; the lower bumper tucked under the boot lid
FADE = 0.60                    # how far along the car the offset fades out


def dz(x, y, z):
    u = min(abs(x) / W(z), 1.0)
    v = min(max((y - BOTTOM) / (top(z) - BOTTOM), 0.0), 1.0)
    f = 1 - smooth((z - ZNOSE) / FADE)
    r = 1 - smooth((ZTAIL - z) / FADE)
    return f * (FB * u * u + FE * v ** 1.5) - r * (RB * u * u + RD * (1 - v) ** 2)


def wp(x, y, z):
    return (x, y, z + dz(x, y, z))


END_Z = {"f": ZNOSE, "r": ZTAIL}
END_OUT = {"f": (0.0, 0.0, -1.0), "r": (0.0, 0.0, 1.0)}


def fp(end, x, y):
    """A point on the front ('f') or rear ('r') fascia."""
    return np.array(wp(x, y, END_Z[end]), float)


def fnorm(end, x, y):
    e = 0.01
    n = np.cross(fp(end, x + e, y) - fp(end, x - e, y), fp(end, x, y + e) - fp(end, x, y - e))
    n /= np.linalg.norm(n)
    return n if n @ np.array(END_OUT[end]) > 0 else -n


def fo(end, x, y, off):
    return fp(end, x, y) + fnorm(end, x, y) * off


# Details lie flat. BetterModel draws one display per distinct cube turn in a bone, so a detail whose panels each
# follow the curved face costs one display per panel. Inside `with flat(...)` every panel lies on the face's tangent
# plane at the detail's centre, as an upright rectangle in that plane: one turn for the whole detail. The ends are
# convex, so a tangent plane never dips into the skin; across a detail the size of a kidney it floats a few
# millimetres off it at most. Slanted edges become small steps, as pixel art draws them.
_FRAME = []
LIFT = 0.010            # every flat detail this much further out: the texel snap and the flicker nudges move
                        # parts by a few millimetres, enough to sink a mesh sitting 4 mm off the face


class flat:
    def __init__(self, end, sd, x, y):
        self.end, self.sd = end, sd
        self.p0 = fp(end, sd * x, y)
        n = fnorm(end, sd * x, y)
        e1 = np.array([1.0, 0, 0]) - n * n[0]
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        if e2[1] < 0:
            e2 = -e2
        self.n, self.e1, self.e2 = n, e1, e2

    def __enter__(self):
        _FRAME.append(self)
        return self

    def __exit__(self, *exc):
        _FRAME.pop()

    def uv(self, x, y):
        d = fp(self.end, self.sd * x, y) - self.p0
        return np.array([d @ self.e1, d @ self.e2])

    def plate(self, g, name, uvs, mat, off, t, pad):
        uvs = np.array(uvs)
        lo, hi = uvs.min(0), uvs.max(0)
        mid = (lo + hi) / 2
        c = self.p0 + self.n * (off + LIFT - t / 2) + self.e1 * mid[0] + self.e2 * mid[1]
        fbox(g, name, P(*c), self.e1, self.e2, ((hi[0] - lo[0]) * U + pad, (hi[1] - lo[1]) * U + pad, t * U), mat)


def grid(g, name, end, sd, pts, mat, off, t=0.02, pad=0.04, split=None):
    """Panels on the fascia through a grid of (x, y) points (right half; sd mirrors), `off` out from the face. Inside
    `flat` they lie on its plane; `split` (an x step) gives each column of that width a plane of its own instead."""
    k = 0
    for i in range(len(pts) - 1):
        for j in range(len(pts[i]) - 1):
            c = [pts[i][j], pts[i][j + 1], pts[i + 1][j + 1], pts[i + 1][j]]
            if split:
                xm = (math.floor((c[0][0] + c[1][0]) / 2 / split) + 0.5) * split
                ym = (pts[0][0][1] + pts[-1][0][1]) / 2
                with flat(end, sd, xm, ym) as f:
                    f.plate(g, f"{name}{k}", [f.uv(x, y) for x, y in c], mat, off, t, pad)
            elif _FRAME:
                f = _FRAME[-1]
                f.plate(g, f"{name}{k}", [f.uv(x, y) for x, y in c], mat, off, t, pad)
            else:
                quad(g, f"{name}{k}", *[fo(end, sd * x, y, off) for x, y in c], mat, t, END_OUT[end], pad)
            k += 1


def rows(spec, ncol=1):
    """[(y, x_left, x_right)] bottom to top -> a grid."""
    return [[(xl + (xr - xl) * j / ncol, y) for j in range(ncol + 1)] for y, xl, xr in spec]


def cols(spec, nrow=1):
    """[(x, y_bottom, y_top)] left to right -> a grid."""
    return [[(x, yb + (yt - yb) * i / nrow) for x, yb, yt in spec] for i in range(nrow + 1)]


def ring(g, name, end, sd, spec, width, mat, off, t=0.03):
    """A frame round a rows() shape: one strip per edge, `width` wide inside it (edges on the centre line skipped)."""
    poly = [(xr, y) for y, xl, xr in spec] + [(xl, y) for y, xl, xr in reversed(spec)]
    for i in range(len(poly)):
        p, q = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
        if p[0] < 0.001 and q[0] < 0.001:
            continue
        d = (q - p) / np.linalg.norm(q - p)
        inn = np.array([-d[1], d[0]]) * width
        c = [p - d * width / 2, q + d * width / 2, q + d * width / 2 + inn, p - d * width / 2 + inn]
        if not _FRAME:
            quad(g, f"{name}{i}", *[fo(end, sd * x, y, off) for x, y in c], mat, t, END_OUT[end], 0.02)
            continue
        f = _FRAME[-1]
        ends = [f.uv(*v) for v in (p, q)]
        slant = min(abs(ends[1] - ends[0]))
        steps = 1 if slant < 0.004 else max(2, int(math.ceil(slant / 0.012)))
        for k in range(steps):
            a, b = p + (q - p) * k / steps, p + (q - p) * (k + 1) / steps
            f.plate(g, f"{name}{i}_{k}", [f.uv(*v) for v in (a, b, b + inn, a + inn)], mat, off, t, 0.02)


def lerp_cols(spec, x, k):
    """y_bottom (k=1) or y_top (k=2) of a cols() shape at x."""
    for a, b in zip(spec, spec[1:]):
        if a[0] <= x <= b[0]:
            return a[k] + (b[k] - a[k]) * (x - a[0]) / (b[0] - a[0])
    return spec[-1][k] if x > spec[-1][0] else spec[0][k]


CUT_SPLIT, CUT_DEPTH = 2, 2          # cells along a detail's edge: halved, twice
RECESS = 0.03                    # the face skin round a detail's edge sits this far back, so it can't poke through it


def _outline(spec, kind):
    """A detail's outline in the face's (x, y) parameters, right half: from a rows() or cols() spec."""
    if kind == "rows":
        return [(xr, y) for y, xl, xr in spec] + [(xl, y) for y, xl, xr in reversed(spec)]
    return [(x, yb) for x, yb, yt in spec] + [(x, yt) for x, yb, yt in reversed(spec)]


def _inside(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def detail_outlines(end):
    """Where the flat details sit on each face: the skin under them is cut away."""
    if end == "f":
        lower = [(y, -0.01, xr) for y, xl, xr in LOWER]
        return [_outline(KIDNEY, "rows"), head_face_outline(), _outline(INTAKE, "rows"),
                _outline(CURTAIN, "rows"), _outline(lower, "rows")]
    diff = [(y, -0.01, xr) for y, xl, xr in DIFFUSER]
    plate = [(y, -0.01, xr) for y, xl, xr in PLATE]
    return [_outline(TAIL, "cols"), _outline(plate, "rows"), _outline(diff, "rows"), _outline(REFLECTOR, "rows")]


def _cover(polys, c, n=4):
    """How much of a quad (four (x, y) corners) lies under details: 'none', 'some' or 'all' (n x n samples)."""
    hits = 0
    for i in range(n):
        for j in range(n):
            u, v = (i + 0.5) / n, (j + 0.5) / n
            a = [c[0][k] + (c[1][k] - c[0][k]) * u for k in (0, 1)]
            b = [c[3][k] + (c[2][k] - c[3][k]) * u for k in (0, 1)]
            x, y = a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v
            hits += any(_inside(p, x, y) for p in polys)
    return "none" if hits == 0 else ("all" if hits == n * n else "some")


def _split(c, n):
    """A quad's corners split into n x n smaller quads (bilinear)."""
    def at(u, v):
        dims = range(len(c[0]))
        a = [c[0][k] + (c[1][k] - c[0][k]) * u for k in dims]
        b = [c[3][k] + (c[2][k] - c[3][k]) * u for k in dims]
        return tuple(a[k] + (b[k] - a[k]) * v for k in dims)
    return [[at(i / n, j / n), at((i + 1) / n, j / n), at((i + 1) / n, (j + 1) / n), at(i / n, (j + 1) / n)]
            for i in range(n) for j in range(n)]


def fascia(g, end, paint):
    """The nose or tail face: a grid inside the end station's outline, curved like the warp. Where a detail lies the
    skin is cut: a cell wholly under one is left out (the detail covers the hole), a cell along a detail's edge is
    split finer, and the pieces that still touch the detail sit RECESS back."""
    sec = section(END_Z[end])
    side, topc = sec[:5], sec[4:]
    ys = []
    for (x0, y0), (x1, y1) in zip(side, side[1:]):
        k = max(1, round((y1 - y0) / 0.11))
        ys += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(k)]
    ys.append(side[-1])
    fr = (0.0, 0.3, 0.55, 0.78, 1.0)
    pts = [[(xo * f, y) for f in fr] for xo, y in ys]
    yb = side[-1][1]
    band = [[(x, yb) for x, _ in topc][::-1], [p for p in topc][::-1]]
    polys = detail_outlines(end)
    cells = []
    for grid_pts in (pts, band):
        for i in range(len(grid_pts) - 1):
            for j in range(len(grid_pts[i]) - 1):
                cells.append([grid_pts[i][j], grid_pts[i][j + 1], grid_pts[i + 1][j + 1], grid_pts[i + 1][j]])
    out = []                                         # (corners, recessed)
    for c in cells:
        todo = [(c, 0)]
        while todo:
            q, depth = todo.pop()
            cov = _cover(polys, q)
            if cov == "none":
                out.append((q, False))
            elif cov == "some" and depth < CUT_DEPTH:
                todo += [(s, depth + 1) for s in _split(q, CUT_SPLIT)]
            elif cov == "some":
                out.append((q, True))
    for sd in (-1, 1):
        for k, (q, recessed) in enumerate(out):
            off = -RECESS if recessed else 0.0
            quad(g, f"{end}_face{sd}_{k}", *[fo(end, sd * x, y, off) for x, y in q], paint, T, END_OUT[end],
                 0.04 if recessed else 0.12)


def quad(g, name, a, b, c, d, mat, t=T, out=None, pad=0.12):
    """A thin panel through four corners (metres, roughly planar), its thickness inward (away from `out`, by default
    away from the car's long axis)."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    centre = (a + b + c + d) / 4
    along = ((d + c) - (a + b)) / 2
    across = ((b + c) - (a + d)) / 2
    # a skewed quad (the warped ends) gets a rectangle of its own area, laid along `across` (the same way as its row's
    # neighbours, so their overhangs and gaps tile evenly); along its other edge only when `across` is a thin sliver
    if np.linalg.norm(across) < 0.4 * np.linalg.norm(along):
        e1, e2 = along, across
    else:
        e1, e2 = across, along
    l1 = np.linalg.norm(e1)
    if l1 < 1e-4:
        return
    l2 = np.linalg.norm(e2 - e1 * (e2 @ e1) / (l1 * l1))
    if l2 < 1e-4:
        return
    n = np.cross(along, across)
    n /= np.linalg.norm(n)
    out = centre - np.array([0.0, 0.45, centre[2]]) if out is None else np.array(out, float)
    if n @ out < 0:
        n = -n
    fbox(g, name, P(*(centre - n * t / 2)), e1, e2, (l1 * U + pad, l2 * U + pad, t * U), mat)


def head_wrap_y(z):
    """The headlight's wrap along the fender: its bottom and top at z (metres), tapering to a point."""
    t = min(max((z - ZNOSE) / HEAD_WRAP, 0.0), 1.0)
    b0, t0 = HEAD_CORNER
    top_ = min(top(z) - 0.036, t0 + 0.06 * t)
    return b0 + (top_ - 0.010 - b0) * t ** 1.25, top_


def head_face_outline(margin=0.006, above=0.016):
    """The face part of the lamp in the face's (x, y), out past the corner: the face skin under it is cut."""
    b0, t0 = HEAD_CORNER
    xb, xt = side_x(ZNOSE, b0) + 0.03, side_x(ZNOSE, t0) + 0.03
    bottom = [(x - (margin if i == 0 else 0), yb - margin) for i, (x, yb, _) in enumerate(HEAD)] + [(xb, b0 - margin)]
    top_ = [(xt, t0 + above)] + [(x - (margin if i == 0 else 0), yt + above)
                                  for i, (x, _, yt) in reversed(list(enumerate(HEAD)))]
    return bottom + top_


def wrap_outline(margin=0.006, above=0.022):
    """The wrap in the side's (z, y): the side skin under it is cut like the face's, further above its top edge (the
    shoulder's panels overhung it)."""
    zs = np.linspace(ZNOSE - 0.02, ZNOSE + HEAD_WRAP + 0.01, 9)
    ys = [head_wrap_y(min(max(z, ZNOSE), ZNOSE + HEAD_WRAP)) for z in zs]
    return [(z, b - margin) for z, (b, _) in zip(zs, ys)] + [(z, t + above) for z, (_, t) in zip(zs[::-1], ys[::-1])]


CUT_SIDE = False        # the lamp follows the side's own surface, so the side skin needn't be cut under it


def skin_cells(c):
    """A side skin quad (pre-warp corners) cut round the headlight's wrap: [(corners, recessed)]."""
    if not CUT_SIDE or min(p[2] for p in c) > ZNOSE + HEAD_WRAP + 0.03:
        return [(c, False)]
    polys = [wrap_outline()]
    proj = lambda q: [(v[2], v[1]) for v in q]
    out, todo = [], [(c, 0)]
    while todo:
        q, depth = todo.pop()
        cov = _cover(polys, proj(q))
        if cov == "none":
            out.append((q, False))
        elif cov == "some" and depth < CUT_DEPTH + 1:
            todo += [(sq, depth + 1) for sq in _split(q, CUT_SPLIT)]
        elif cov == "some":
            out.append((q, True))
    return out


def skin(g, paint):
    zs = stations()
    n = 0
    for i in range(len(zs) - 1):
        z0, z1 = zs[i], zs[i + 1]
        s0, s1 = section(z0), section(z1)
        if (CAB0 < z0 < CAB1) != (CAB0 < z1 < CAB1):
            continue                                      # the step into the cabin: closed by the cowl and tonneau
        # match the two sections from the top down (the arch stations have fewer side points)
        m = min(len(s0), len(s1))
        s0, s1 = s0[len(s0) - m:], s1[len(s1) - m:]
        for sd in (-1, 1):
            for j in range(m - 1):
                (x0, y0), (x1, y1) = s0[j], s0[j + 1]
                (x2, y2), (x3, y3) = s1[j + 1], s1[j]
                c = [(sd * x0, y0, z0), (sd * x1, y1, z0), (sd * x2, y2, z1), (sd * x3, y3, z1)]
                for q, recessed in skin_cells(c):
                    w = [np.array(wp(*v)) for v in q]
                    if recessed:                          # set back under the wrap's edge, so it can't poke through
                        nrm = np.cross(w[1] - w[0], w[3] - w[0])
                        nrm /= max(np.linalg.norm(nrm), 1e-9)
                        ctr = sum(w) / 4
                        if nrm @ np.array([ctr[0], ctr[1] - 0.45, 0.0]) < 0:
                            nrm = -nrm
                        w = [v - nrm * RECESS for v in w]
                    quad(g, f"skin{n}", *w, paint, T, None, 0.04 if recessed else 0.12)
                    n += 1
    return n


def body(g, s):
    paint = s["paint"]
    n = skin(g, paint)
    # the cowl and the tonneau: the walls between the hood / deck and the cabin
    for nm, z in (("cowl", CAB0), ("tonneau_wall", CAB1)):
        g.box(nm, tuple(P(0, (0.30 + top(z - 0.01 if nm == "cowl" else z + 0.01)) / 2, z)),
              (2 * inner_hw(z) * U, (top(z - 0.01 if nm == "cowl" else z + 0.01) - 0.30) * U, 0.05 * U), paint)
    # the nose and tail faces: curved fascias meeting the warped skin
    fascia(g, "f", paint)
    fascia(g, "r", paint)
    # the underside and the inner wheel wells (dark)
    for nm, z0, z1, w in (("floor_front", ZNOSE + 0.15, ZF - ARCH_F, 0.6), ("floor_well", ZF - ARCH_F, ZF + ARCH_F, 0.36),
                          ("floor_pan", ZF + ARCH_F, ZTAIL - 0.15, 0.6)):
        g.box(nm, tuple(P(0, BOTTOM + 0.02, (z0 + z1) / 2)), (2 * w * U, 0.04 * U, (z1 - z0) * U), "trim")
    for zc, a, inner in ((ZF, ARCH_F, 0.36), (ZR, ARCH_R, 0.58)):
        for sd in (-1, 1):
            g.box(f"well{zc:+.0f}{sd}", tuple(P(sd * inner, (BOTTOM + ARCH_TOP) / 2, zc)),
                  (0.04 * U, (ARCH_TOP - BOTTOM) * U, 2 * a * U), "trim")
        # the well's ceiling follows the arch (a flat plate at the arch's top poked out of the fenders' sides)
        zs = [zc + a * c for c in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0)]
        for sd in (-1, 1):
            for i, (za, zb) in enumerate(zip(zs, zs[1:])):
                ya, yb = (arch_y(min(max(z, zc - a + 0.001), zc + a - 0.001)) + 0.012 for z in (za, zb))
                c = [(sd * inner, ya, za), (sd * (W(za) - 0.05), ya, za), (sd * (W(zb) - 0.05), yb, zb),
                     (sd * inner, yb, zb)]
                quad(g, f"well_top{zc:+.0f}{sd}{i}", *c, "trim", 0.02, (0, -1, 0))
    # the low door scoop and the side gill
    for sd in (-1, 1):
        g.box(f"scoop{sd}", tuple(P(sd * (W(0.4) + 0.006), 0.40 * K, 0.4)), (0.3, 0.05 * U, 1.5 * U), "trim")
        zg = ZF + ARCH_F + 0.12
        g.box(f"gill{sd}", tuple(P(sd * (W(zg) + 0.004), 0.66 * K, zg)), (0.4, 0.08 * U, 0.24 * U), "grille")
        g.box(f"gill_bar{sd}", tuple(P(sd * (W(zg) + 0.012), 0.66 * K, zg)), (0.4, 0.02 * U, 0.28 * U), "chrome")
        for i, z in enumerate((-1.25, -1.0)):                            # the hood vents
            g.box(f"hood_vent{sd}{i}", tuple(P(sd * 0.47, top(z) + 0.012, z)), (s["vent"] * U, 0.4, 0.18 * U), "grille")
    return n


# The M8 Competition's front, on the curved fascia (right half; every piece mirrored). Heights are metres above the
# road, x is the distance from the centre line.
def _kidney():
    """The kidney's outline (the user: "the iconic kidney shape"): a rounded trapezoid, wider at the bottom, its
    outer corners rounded hard (the bottom one hardest, the bean's belly), the inner edge straight and close to its
    twin, its corners rounded small."""
    y0, y1 = 0.398, 0.616
    xi, rb, rt, ri = 0.022, 0.07, 0.05, 0.026
    ys = sorted({round(v, 4) for v in [y0, y1, 0.47, 0.54] + list(np.linspace(y0, y0 + rb, 6)) +
                 list(np.linspace(y1 - rt, y1, 6)) + list(np.linspace(y0, y0 + ri, 3)) + list(np.linspace(y1 - ri, y1, 3))})
    ys = [y for i, y in enumerate(ys) if i == 0 or y - ys[i - 1] > 0.006 or y == y1]
    ys = [y for i, y in enumerate(ys) if i == len(ys) - 1 or ys[i + 1] - y > 0.004]
    out = []
    for y in ys:
        xo = 0.342 - 0.044 * (y - y0) / (y1 - y0)
        if y < y0 + rb:
            xo -= rb - math.sqrt(max(0.0, rb * rb - (y0 + rb - y) ** 2))
        if y > y1 - rt:
            xo -= rt - math.sqrt(max(0.0, rt * rt - (y - y1 + rt) ** 2))
        xl = xi
        if y < y0 + ri:
            xl += ri - math.sqrt(max(0.0, ri * ri - (y0 + ri - y) ** 2))
        if y > y1 - ri:
            xl += ri - math.sqrt(max(0.0, ri * ri - (y - y1 + ri) ** 2))
        out.append((y, xl, xo))
    return out


KIDNEY = _kidney()


def kidney_span(x, inset=0.008):
    """The kidney's height range at x (for the slats)."""
    inside = [y for y, xl, xr in KIDNEY if xl + inset < x < xr - inset]
    return min(inside) + inset, max(inside) - inset
# The headlight is one continuous lamp (the user: the pieces didn't join): a ribbon of segments laid on the body
# itself, from beside the kidney across the face, round the corner and back along the fender (HEAD_WRAP metres) to a
# point under the shoulder. Each segment shares its edges with the next; the day-light brow and the blue accent ride
# on the segments' own planes.
HEAD = [(0.345, 0.495, 0.645), (0.40, 0.500, 0.654), (0.47, 0.508, 0.657), (0.54, 0.520, 0.652),
        (0.60, 0.534, 0.640)]                   # the face part: (x, bottom, top)
HEAD_CORNER = (0.556, 0.626)                     # bottom and top where the face meets the side
HEAD_WRAP = 0.34
HEAD_SIDE = (0.08, 0.17, 0.26, 0.34)            # the side part: stations back from the nose
INTAKE = [(0.200, 0.470, 0.630), (0.300, 0.448, 0.636), (0.400, 0.428, 0.636), (0.462, 0.412, 0.622)]
CURTAIN = [(0.270, 0.650, 0.672), (0.440, 0.652, 0.676)]
LOWER = [(0.190, 0.0, 0.300), (0.345, 0.0, 0.345)]
# the rear
TAIL_SPLIT = 0.50
TAIL = [(0.29, 0.752, 0.785), (0.40, 0.742, 0.786), (0.52, 0.730, 0.787), (0.63, 0.718, 0.787), (0.725, 0.708, 0.786)]
PLATE = [(0.470, 0.0, 0.250), (0.610, 0.0, 0.250)]
DIFFUSER = [(0.130, 0.0, 0.620), (0.310, 0.0, 0.660)]
REFLECTOR = [(0.300, 0.680, 0.710), (0.440, 0.680, 0.715)]
PIPES = (0.44, 0.56)
PIPE_Y = 0.225
gc.PALETTE.update(lens=(38, 42, 50), laser=(70, 130, 255), tail_dark=(110, 18, 22))


def _side_point(sd, z, y):
    return np.array(wp(sd * side_x(z, y), y, z))


def _side_normal(sd, z, y):
    e = 0.01
    n = np.cross(_side_point(sd, z + e, y) - _side_point(sd, z - e, y),
                 _side_point(sd, z, y + e) - _side_point(sd, z, y - e))
    n /= np.linalg.norm(n)
    return n if n[0] * sd > 0 else -n


def head_ribbon(sd, lift):
    """The lamp's samples along its length: [(bottom, top)] as points on the body, `lift` out from it. The corner
    sample is the one point where the face's outline meets the side, so the two parts join exactly."""
    out = []
    for x, yb, yt in HEAD:
        out.append(tuple(fo("f", sd * x, y, lift) for y in (yb, yt)))
    pts = []
    for y in HEAD_CORNER:                         # the corner: on both surfaces at once; its normal halfway between
        x = side_x(ZNOSE, y)
        n = fnorm("f", sd * (x - 0.002), y) + _side_normal(sd, ZNOSE + 0.002, y)
        pts.append(fp("f", sd * x, y) + n / np.linalg.norm(n) * lift)
    out.append(tuple(pts))
    for d in HEAD_SIDE:
        z = ZNOSE + d
        yb, yt = head_wrap_y(z)
        out.append(tuple(_side_point(sd, z, y) + _side_normal(sd, z, y) * lift for y in (yb, yt)))
    return out


def headlight(g, s, sd, k):
    """The lens ribbon, one segment per pair of samples. In each segment's own plane (one turn a segment): the lens,
    the white day-light brow along its top, a leg down the inner end and at the module break, the blue accent."""
    rib = head_ribbon(sd, LIFT + 0.004)
    t = 0.02
    for i in range(len(rib) - 1):
        (b0, t0), (b1, t1) = rib[i], rib[i + 1]
        along = (b1 + t1 - b0 - t0) / 2
        up = (t0 - b0 + t1 - b1) / 2
        e1 = along / np.linalg.norm(along)
        n = np.cross(e1, up)
        n /= np.linalg.norm(n)
        if n @ (np.array([sd, 0.0, -1.0])) < 0:
            n = -n
        e2 = np.cross(n, e1)
        if e2[1] < 0:
            e2 = -e2
        o = (b0 + t0 + b1 + t1) / 4
        uv = np.array([[(q - o) @ e1, (q - o) @ e2] for q in (b0, b1, t1, t0)])
        u0, u1 = uv[:, 0].min(), uv[:, 0].max()
        vb = (uv[0, 1] + uv[1, 1]) / 2                # the segment's bottom and top: its edges' mean heights
        vt = (uv[2, 1] + uv[3, 1]) / 2
        last = i == len(rib) - 2

        def plate(name, ua, ub, va, vb_, off, mat, pad=0.03):
            c = o + e1 * (ua + ub) / 2 + e2 * (va + vb_) / 2 + n * (off - t / 2)
            fbox(g, name, P(*c), e1, e2, ((ub - ua) * U + pad, (vb_ - va) * U + pad, t * U), mat)

        plate(f"headlight{k}_{i}", u0, u1, vb, vt, 0.0, "lens", 0.06)
        if not last:                                   # the brow: one white line along the top, to the wrap's tip
            plate(f"headlight_drl{k}_{i}", u0, u1, vt - 0.021, vt - 0.008, 0.005, s["lights"])
        else:
            plate(f"headlight_drl{k}_{i}", u0, u0 + (u1 - u0) * 0.7, vt - 0.016, vt - 0.006, 0.005, s["lights"])
        if i in (0, 2):                                # legs: the inner end, and the second module's inner end
            ua = u0 + 0.012
            plate(f"headlight_leg{k}_{i}", ua, ua + 0.015, vb + 0.012, vt - 0.012, 0.005, s["lights"])
        if i == 0:
            plate(f"headlight_laser{k}", u0 + 0.040, u1 - 0.004, vb + 0.009, vb + 0.020, 0.005, "laser")


def refine(spec, n):
    """A rows() spec with n rows between each pair (the slanted edges' steps stay small)."""
    out = []
    for (y0, a0, b0), (y1, a1, b1) in zip(spec, spec[1:]):
        out += [(y0 + (y1 - y0) * i / n, a0 + (a1 - a0) * i / n, b0 + (b1 - b0) * i / n) for i in range(n)]
    return out + [spec[-1]]


def front(g, s):
    """The twin kidney grille, the wedge headlights with two L-shaped day lights, the outer intakes with their blade and
    air curtain, the lower intake and the splitter. Each detail lies flat (one turn each)."""
    for sd in (-1, 1):
        k = f"{sd:+d}"
        # the kidney: a dark mesh, a chrome frame proud of it, double vertical slats
        with flat("f", sd, 0.18, 0.506):
            grid(g, f"kidney{k}_", "f", sd, rows(KIDNEY, 3), "grille", 0.004)
            ring(g, f"kidney_frame{k}_", "f", sd, KIDNEY, 0.018, "chrome", 0.016)
            for i, xc in enumerate((0.065, 0.125, 0.185, 0.245, 0.295)):
                for j, dx in enumerate((-0.011, 0.011)):
                    x = xc + dx
                    ya, yb = kidney_span(x)
                    grid(g, f"slat{k}{i}{j}_", "f", sd,
                         rows([(ya, x - 0.006, x + 0.006), (yb, x - 0.006, x + 0.006)]), "rim", 0.010)
        headlight(g, s, sd, k)
        # the outer intake, its blade, the air curtain beside it
        with flat("f", sd, 0.545, 0.33):
            grid(g, f"intake{k}_", "f", sd, rows(refine(INTAKE, 2), 2), "grille", 0.004)
            ring(g, f"intake_frame{k}_", "f", sd, INTAKE, 0.016, "trim", 0.012)
            grid(g, f"blade{k}_", "f", sd, rows([(0.205, 0.522, 0.546), (0.457, 0.515, 0.539)]), s["paint"], 0.018)
            grid(g, f"curtain{k}_", "f", sd, rows(CURTAIN), "grille", 0.006)
        # the wide lower intake under the grille
        with flat("f", sd, 0.17, 0.27):
            grid(g, f"lower_intake{k}_", "f", sd, rows(LOWER, 3), "grille", 0.006)
            ring(g, f"lower_frame{k}_", "f", sd, LOWER, 0.016, "trim", 0.014)
        # the splitter: a plate under the chin, jutting out past the bumper
        xs = [section(ZNOSE)[0][0] * f for f in (0.0, 0.5, 0.95)]
        for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
            c = [fp("f", sd * x, 0.15) + np.array([0, 0, dzz]) for x, dzz in ((xa, 0.04), (xb, 0.04), (xb, -0.06),
                                                                                 (xa, -0.06))]
            quad(g, f"splitter{k}{i}", *c, "carbon", 0.025, (0, 1, 0), 0.04)


def side_x(z, y):
    """The side skin's half width at height y on the station z (between the sill and the shoulder)."""
    side = section(z)[:5]
    for (x0, y0), (x1, y1) in zip(side, side[1:]):
        if y0 <= y <= y1:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return side[-1][0]


DIFF_COL = 0.155                 # the diffuser's columns: each its own plane, the fins on their column's


def rear(g, s):
    """The slim L-shaped taillights wrapping into the fenders, the boot lid's spoiler lip and shut line, the plate
    recess, the diffuser with its fins, four round pipes and the corner reflectors. Each detail lies flat."""
    for sd in (-1, 1):
        k = f"{sd:+d}"
        # two halves, each flat on its own plane (one plane across the whole lamp let the skin cover its inner end)
        def clip(spec, x0, x1):
            xs = [x0] + [c[0] for c in spec if x0 < c[0] < x1] + [x1]
            return [(x, lerp_cols(spec, x, 1), lerp_cols(spec, x, 2)) for x in xs]
        top_bar = [(x, yt - 0.016, yt - 0.006) for x, _, yt in TAIL[:-1]] + [(0.715, 0.770, 0.780)]
        top_bar[0] = (0.31, top_bar[0][1], top_bar[0][2])
        low_bar = [(x, lerp_cols(TAIL, x, 1) + 0.006, lerp_cols(TAIL, x, 1) + 0.016) for x in (0.42, 0.52, 0.63, 0.70)]
        for i, (x0, x1) in enumerate(((TAIL[0][0], TAIL_SPLIT), (TAIL_SPLIT, TAIL[-1][0]))):
            xc = (x0 + x1) / 2
            with flat("r", sd, xc, (lerp_cols(TAIL, xc, 1) + lerp_cols(TAIL, xc, 2)) / 2):
                grid(g, f"tail_light{k}{i}_", "r", sd, cols(clip(TAIL, x0, x1), 2), "tail_dark", 0.008)
                grid(g, f"tail_light_bar{k}{i}_", "r", sd,
                     cols(clip(top_bar, max(x0, top_bar[0][0]), min(x1, top_bar[-1][0])), 1), "tail", 0.014)
                lo0, lo1 = max(x0, low_bar[0][0]), min(x1, low_bar[-1][0])
                if lo1 > lo0:
                    grid(g, f"tail_light_low{k}{i}_", "r", sd, cols(clip(low_bar, lo0, lo1), 1), "tail", 0.014)
                if i == 0:
                    grid(g, f"tail_light_leg{k}_", "r", sd,
                         rows([(lerp_cols(TAIL, 0.42, 1) + 0.006, 0.42, 0.434),
                               (lerp_cols(TAIL, 0.42, 2) - 0.010, 0.42, 0.434)]), "tail", 0.014)
        # the wrap: the lamp continues round the corner onto the fender; the light bar shares the lens's turn
        za, zb = ZTAIL - 0.22, ZTAIL - 0.005
        pa, pb = (np.array(wp(sd * side_x(z, 0.747), 0.747, z)) for z in (za, zb))
        e1 = pb - pa
        nrm = np.cross(e1, [0, 1.0, 0])
        nrm = nrm / np.linalg.norm(nrm) * (1 if nrm[0] * sd > 0 else -1)
        e2 = np.cross(nrm, e1)
        e2 = e2 if e2[1] > 0 else -e2
        length = float(np.linalg.norm(e1)) * U + 0.04
        fbox(g, f"tail_wrap{k}", P(*((pa + pb) / 2 + nrm * (0.006 - 0.01))), e1, e2, (length, 0.075 * U, 0.02 * U),
             "tail_dark")
        fbox(g, f"tail_wrap_bar{k}", P(*((pa + pb) / 2 + e2 * 0.028 / np.linalg.norm(e2) + nrm * (0.010 - 0.01))),
             e1, e2, (length - 0.2, 0.01 * U + 0.04, 0.02 * U), "tail")
        # the boot lid: the spoiler lip along its trailing edge, the shut line under the lights
        topc = section(ZTAIL)[4:]
        xs = [0.0, 0.3, 0.6]
        for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
            ha, hb = (np.interp(x, [p[0] for p in topc[::-1]], [p[1] for p in topc[::-1]]) for x in (xa, xb))
            c = [fp("r", sd * xa, ha) + np.array([0, 0.004, -0.07]), fp("r", sd * xb, hb) + np.array([0, 0.004, -0.07]),
                 fp("r", sd * xb, hb) + np.array([0, 0.024, 0.03]), fp("r", sd * xa, ha) + np.array([0, 0.024, 0.03])]
            quad(g, f"spoiler{k}{i}", *c, "carbon", 0.02, (0, 1, 0), 0.04)
        grid(g, f"shut_line{k}_", "r", sd, rows([(0.676, 0.0, 0.62), (0.684, 0.0, 0.62)], 2), "trim", 0.004,
             split=0.31)
        with flat("r", sd, 0.125, 0.54):
            grid(g, f"plate{k}_", "r", sd, rows(PLATE, 2), "cover", 0.010)
        # the lower bumper: the diffuser, its fins, the pipes, the reflectors
        grid(g, f"diffuser{k}_", "r", sd, rows([(0.13, 0.0, 0.62), (0.31, 0.0, 0.62)], 4), "carbon", 0.005,
             split=DIFF_COL)
        for i, x in enumerate((0.06, 0.18, 0.30)):
            with flat("r", sd, (math.floor(x / DIFF_COL) + 0.5) * DIFF_COL, 0.22):
                grid(g, f"fin{k}{i}_", "r", sd, rows([(0.135, x - 0.008, x + 0.008), (0.29, x - 0.008, x + 0.008)]),
                     "trim", 0.035, 0.05)
        for i, x in enumerate(PIPES):
            c = fo("r", sd * x, PIPE_Y, -0.03)
            octo(g, f"pipe{k}{i}", tuple(P(*c)), (0.10 * U, 0.10 * U, 0.12 * U), "chrome", 0.29)
            octo(g, f"pipe_bore{k}{i}", tuple(P(*(c + np.array([0, 0, 0.006])))), (0.075 * U, 0.075 * U, 0.12 * U),
                 "grille", 0.29)
        with flat("r", sd, 0.697, 0.37):
            grid(g, f"reflector{k}_", "r", sd, rows(REFLECTOR), "tail_dark", 0.006)


def cabin(g, s):
    """take A's cabin (gt_concepts.cabin), fitted to the waist."""
    sw = dict(s, hw=W(CAB0) - 0.02)
    d = dict(cab0=CAB0, cab1=CAB1, belt=BELT)
    return gc.cabin(g, sw, d, K)


def build(m, pose, steer=None):
    s = S
    g = m.group("gt", (0, 0, 0))
    body(g, s)
    seats = cabin(g, s)
    front(g, s)
    rear(g, s)
    wh = g.group("wheels", (0, 0, 0))
    st = (14.0 if pose == gc.RIDE else 0.0) if steer is None else steer
    for sd in (-1, 1):
        for nm, z, a in (("f", ZF, st), ("r", ZR, 0.0)):
            rc.wheel(wh, f"wheel_{nm}{sd}", P(sd * s["track"], R, z), s["tw"], s["dia"], a)
    if pose == gc.RIDE:
        rg = g.group("riders", (0, 0, 0))
        for i, hips in enumerate(seats):
            sub = rg.group(f"rider{i}", tuple(hips))
            rc.rider(sub, hips)
            for c in [c for c in m.cubes if c.group is sub]:
                c.name = f"r{i}_" + c.name
    return P(0, 1.0, 0.5), seats


def main(args):
    v2.PALETTE.update(gc.PALETTE)
    rows = []
    for pose in (gc.PARK, gc.RIDE):
        m = Model(f"gt_A3_{pose}")
        focus, _ = build(m, pose)
        d = OUT / pose
        if d.exists():
            shutil.rmtree(d)
        vs = gc.views(focus, False) + [
            {"name": "hood", "mode": "clay", "camera": "persp", "yaw": 15, "height": 1.9, "dist": 4.2, "lens": 35,
             "target": [float(v) for v in P(0, 0.8, -1.6)], "player": False},
            {"name": "front", "mode": "clay", "camera": "persp", "yaw": 30, "height": 1.0, "dist": 4.6, "lens": 35,
             "target": [float(v) for v in P(0, 0.5, ZNOSE + 0.3)], "player": False}]
        v2.run_blender(m.render_json(v2.PALETTE), d, vs)
        lo, hi = m.bounds()
        print(pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
        rows.append((pose, [v["name"] for v in vs]))
    labels = dict(gc.LABELS, hood="the hood (clay)", front="the front (clay)")
    tw, th, pad, top_ = 400, 300, 10, 56
    ncol = max(len(r[1]) for r in rows)
    img = Image.new("RGB", (pad + ncol * (tw + pad), top_ + len(rows) * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "GT convertible, take 3: the body lofted (plan taper, rounded sections, arches)",
            font=sheet._font(26), fill=sheet.INK)
    for r, (pose, names) in enumerate(rows):
        for c, name in enumerate(names):
            x, y = pad + c * (tw + pad), top_ + r * (th + 30 + pad)
            img.paste(sheet._tile(OUT / pose / f"{name}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), f"{gc.POSE_NAMES[pose]}: {labels[name]}", font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / "sheet.png")


if __name__ == "__main__":
    main(sys.argv[1:])
