"""Gallus restart, session 2: design lock (docs/art/bosses/gallus/overhaul/restart/design_brief.md).

The takes picked from session 1 (gallus_r1.py), rebuilt as rigs BetterModel can draw:
- `occultech_gallus_hen`: hen take A, vanilla's chicken at 5x (one vanilla pixel = 5 texels), the face exact.
- `occultech_gallus_rooster`: rooster take C, heavy.
- `occultech_gallus_hollow`: rotted take B, the half-skeleton, now built on rooster C's body so the two phases match.
  It uses the rooster's bone names, so the clips carry over.
- `occultech_gallus_rider`: unchanged from the first attempt (gallus_s2.rider()).
- `occultech_gallus_egg`, `occultech_gallus_hollow_egg`: rebuilt as chamfered eggs, no stacked slabs.

Rules of the lock:
- **Every angle lives on a bone** (its rest rotation). Inside a bone a cube is axis-aligned or turned about one axis by a
  multiple of 22.5 degrees, which BetterModel keeps in the bone's one item model. So a sickle is one bone whose
  segments step round in 22.5-degree turns, and a rib is a chain of bars in one plane.
- **Whole-texel sizes.** Positions may sit on half units.
- **Feathers are true planes:** zero thickness, two pieces (body and narrower tip) until the texture cuts the point.
- **Round masses are chamfered prisms** (two crossed boxes plus four 45-degree plates) inside one bone.
- Face patterns (eyes, the red face, the earlobes) are texture: drawn in the previews, left out of the .bbmodel files.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from the repository root: python tools/art/bosses/gallus_r2.py
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import rotation_matrix, pivot_matrix  # noqa: E402
from bosses import gallus_s2 as s2  # noqa: E402
from bosses import gallus_r1 as r1  # noqa: E402
from bosses import archevoker_s3 as a3  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses.gallus_s2 import Rig, SIDE  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/restart/s2_design"
s2.PALETTE.update(r1.PALETTE)
s2.PALETTE.update({"hitbox": (220, 60, 60), "egg_white": (236, 230, 214), "egg_void": (34, 28, 46)})
I3 = np.eye(3)


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def euler(R):
    """Blockbench angles (degrees) for R = Rz Ry Rx."""
    y = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    x = math.atan2(R[2, 1], R[2, 2])
    z = math.atan2(R[1, 0], R[0, 0])
    e = tuple(round(math.degrees(a), 3) for a in (x, y, z))
    assert np.allclose(rotation_matrix(e), R, atol=1e-3), (R, e)
    return e


def Rx(a):
    return rotation_matrix((a, 0, 0))


def Ry(a):
    return rotation_matrix((0, a, 0))


def aim_y(d, xref=(1, 0, 0)):
    """A frame whose +y runs along d (up a limb), its x as close to xref as it can be."""
    y = _n(d)
    x = _n(np.asarray(xref, float) - y * (y @ xref))
    return np.column_stack([x, y, np.cross(x, y)])


def aim_yz(d, zref):
    y = _n(d)
    z = _n(np.asarray(zref, float) - y * (y @ zref))
    return np.column_stack([np.cross(y, z), y, z])


def aim_z(d, yref=(0, 1, 0)):
    z = _n(d)
    y = _n(np.asarray(yref, float) - z * (z @ yref))
    return np.column_stack([np.cross(y, z), y, z])


def aim_x(d, yref=(0, 1, 0)):
    x = _n(d)
    y = _n(np.asarray(yref, float) - x * (x @ yref))
    return np.column_stack([x, y, np.cross(x, y)])


def snap(a):
    return 22.5 * round(a / 22.5)


class Bn:
    """A bone and its rest frame in the world: P its pivot, R its rotation. Cubes are given in the bone's own frame,
    offsets from the pivot."""

    def __init__(self, rig, g, P, R):
        self.rig, self.g, self.P, self.R = rig, g, np.asarray(P, float), np.asarray(R, float)

    @staticmethod
    def root(rig):
        return Bn(rig, rig.m.root, (0, 0, 0), I3)

    def child(self, name, P, R=None, visible=True):
        R = self.R if R is None else np.asarray(R, float)
        o = np.linalg.inv(self.g.world_matrix()) @ np.array([*np.asarray(P, float), 1.0])
        g = self.rig.bone(self.g if self.g is not self.rig.m.root else None, name, o[:3], euler(self.R.T @ R), visible)
        return Bn(self.rig, g, P, R)

    def world(self, p):
        return self.P + self.R @ np.asarray(p, float)

    def local(self, w):
        return self.R.T @ (np.asarray(w, float) - self.P)

    def box(self, name, c, size, mat, rot=(0, 0, 0), origin=None, decal=False):
        size = np.round(np.asarray(size, float))
        zero = int((size == 0).sum())
        assert zero <= 1 and (size >= 0).all(), (name, size)
        size = np.where(size == 0, 0, np.maximum(size, 1))
        rot = tuple(float(v) for v in rot)
        turned = [v for v in rot if abs(v) > 1e-6]
        assert len(turned) <= 1 and all(abs(v / 22.5 - round(v / 22.5)) < 1e-6 for v in turned), (name, rot)
        o = np.array(self.g.origin)
        c = o + np.asarray(c, float)
        org = c if origin is None else o + np.asarray(origin, float)
        cube = self.g.cube(name, c - size / 2, c + size / 2, mat, rot, org)
        if decal:
            self.rig.decals.add(id(cube))
        return cube

    def lohi(self, name, lo, hi, mat, **kw):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        return self.box(name, (lo + hi) / 2, np.abs(hi - lo), mat, **kw)


# ==== shape tools (bone-local) =========================================================================================

AX = {"x": 0, "y": 1, "z": 2}
CROSS = {"z": (0, 1), "y": (0, 2), "x": (2, 1)}       # the axes the width and the height run along


def prism(b, name, axis, a0, a1, w, h, mat, cham=0.3, off=(0, 0, 0)):
    """A chamfered mass along one axis: two crossed boxes and four 45-degree corner plates."""
    i = AX[axis]
    j, k = CROSS[axis]
    off = np.asarray(off, float)
    L = abs(a1 - a0)
    mid = off.copy()
    mid[i] += (a0 + a1) / 2
    c = cham * min(w, h)
    for tag, sw, sh in (("a", w, h - 2 * c), ("b", w - 2 * c, h)):
        s = np.zeros(3)
        s[i], s[j], s[k] = L, sw, sh
        b.box(f"{name}_{tag}", mid, s, mat)
    t = max(1.0, round(c * 0.72))
    width = max(1.0, round(c * 1.42))
    for sj in (-1, 1):
        for sk in (-1, 1):
            p = mid.copy()
            p[j] += sj * (w / 2 - c / 2 - t / (2 * math.sqrt(2)))
            p[k] += sk * (h / 2 - c / 2 - t / (2 * math.sqrt(2)))
            s = np.zeros(3)
            s[i], s[j], s[k] = L, width, t
            diag = np.zeros(3)
            diag[j], diag[k] = sj, sk
            best = None
            for ang in (45.0, -45.0):
                rot = [0.0, 0.0, 0.0]
                rot[i] = ang
                thin = np.zeros(3)
                thin[k] = 1
                score = abs((rotation_matrix(rot) @ thin) @ _n(diag))
                if best is None or score > best[0]:
                    best = (score, rot)
            b.box(f"{name}_c{'n' if sj < 0 else 'p'}{'n' if sk < 0 else 'p'}", p, s, mat, rot=best[1])


def egg(b, name, axis, a0, a1, w, h, mat, near=0.72, far=0.55, off=(0, 0, 0)):
    """A tapered egg from a0 (the near end) to a1: a chamfered middle, two shorter caps at each end."""
    d = a1 - a0
    prism(b, name + "_mid", axis, a0 + d * 0.2, a1 - d * 0.2, w, h, mat, 0.34, off)
    prism(b, name + "_n1", axis, a0 + d * 0.06, a0 + d * 0.24, w * 0.88, h * 0.88, mat, 0.34, off)
    prism(b, name + "_n2", axis, a0, a0 + d * 0.08, w * near, h * near, mat, 0.34, off)
    prism(b, name + "_f1", axis, a1 - d * 0.24, a1 - d * 0.06, w * 0.86, h * 0.86, mat, 0.34, off)
    prism(b, name + "_f2", axis, a1 - d * 0.08, a1, w * far, h * far, mat, 0.34, off)


def _axis(s):
    v = np.zeros(3)
    v[AX[s[1]]] = 1.0 if s[0] == "+" else -1.0
    return v


def feather(b, name, base, along, across, L, W, mat, tip=None, rot=(0, 0, 0)):
    """A true plane from base: full width for two thirds, then a narrower tip (the texture cuts the point)."""
    base = np.asarray(base, float)
    ua, uc = _axis(along), _axis(across)
    L1 = round(L * 0.64)
    L2 = max(2, round(L) - L1)
    d = b.R @ rotation_matrix(rot) @ ua
    for tag, start, length, width, m in (("", 0, L1, W, mat), ("_tip", L1, L2, max(1, round(W / 2)), tip or mat)):
        c = base + ua * (start + length / 2)
        s = np.abs(ua) * length + np.abs(uc) * width
        cube = b.box(name + tag, c, s, m, rot=rot, origin=base)
        # for the painter (session 5): where the whole feather starts, which way it runs, how long and wide it is
        cube.fe = {"role": "tip" if tag else "body", "base": b.world(base), "d": d, "L": float(L1 + L2), "W": float(W)}


def sickle_arc(b, name, start, angles, seg, widths, mat, tip, end="point"):
    """Plane segments in the bone's y-z plane, each a turn about x (angles from straight back, toward up). Returns the
    joint points. end: how the last segment finishes (point, broken, or none when the arc goes on in another bone)."""
    p = np.asarray(start, float)
    joints = [p.copy()]
    for k, a in enumerate(angles):
        d = np.array([0, math.sin(math.radians(a)), math.cos(math.radians(a))])
        c = p + np.array([0, 0, (seg + 1) / 2])
        last = k == len(angles) - 1
        cube = b.box(f"{name}_{k}", c, (0, widths[k], seg + 1), tip if last and end != "none" else mat,
                     rot=(-a, 0, 0), origin=p)
        cube.fe = {"role": ("seg" if not last or end == "none" else end), "base": b.world(p), "d": b.R @ d,
                   "L": float(seg + 1), "W": float(round(widths[k]))}
        p = p + d * seg
        joints.append(p.copy())
    return joints


def rib(b, name, start, angles, seg, mat, t=2):
    """Bars in the bone's x-y plane, each a turn about z (angles from +x toward +y)."""
    p = np.asarray(start, float)
    for k, a in enumerate(angles):
        c = p + np.array([(seg + 1) / 2, 0, 0])
        b.box(f"{name}_{k}", c, (seg + 1, t, t), mat, rot=(0, 0, a), origin=p)
        p = p + seg * np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0])


def bar(b, name, a, z, t, mat):
    """A bone (the anatomical kind) from local point a straight along +z or -z by z."""
    a = np.asarray(a, float)
    b.box(name, a + np.array([0, 0, z / 2]), (t, t, abs(z)), mat)


# ==== the hen (phase 1): take A ========================================================================================

def hen():
    r = Rig("occultech_gallus_hen", hitbox=((-16, 0, -24), (16, 58, 24)))
    root = Bn.root(r)
    base = root.child("base", (0, 25, 0))
    # vanilla's body box (6 x 6 x 8 pixels at 5x), its long edges softened
    prism(base, "body", "z", -20, 20, 30, 30, "feather", cham=0.1, off=(0, 15, 0))
    base.lohi("cloth", (-16, 30, -8), (16, 31, 10), "cloth")
    base.lohi("saddle", (-12, 31, -6), (12, 33, 8), "leather")
    # a tail tuft rising off the rump: Mojang's cold-chicken tail fin, made three feathers
    tail = base.child("tail", (0, 51, 17), Rx(-48))
    for k, (x, a) in enumerate(((-5, -22.5), (0, 0), (5, 22.5))):
        feather(tail, f"tail_{k}", (x, 0, 0), "+z", "+y", 16 if k == 1 else 13, 6, "feather", "feather2",
                rot=(0, a, 0))
    # the head: vanilla's, exact; the cold chicken's ruff; the binding; the bill split so it can open
    head = base.child("h_head", (0, 45, -17.5))
    head.lohi("head", (-10, 0, -12.5), (10, 30, 2.5), "feather")
    head.lohi("ruff", (-15, -2.5, -11), (15, 12.5, 9), "feather3")
    head.lohi("binding", (-11, 5, -13.5), (11, 7, 3.5), "bind")
    for sd in (-1, 1):
        head.lohi(f"eye_{SIDE[sd]}", (sd * 5, 20, -12.8), (sd * 10, 25, -12.5), "eye", decal=True)
    beak = head.child("beak", (0, 62, -30))
    beak.lohi("bill", (-10, -2, -10), (10, 3, 0), "beak")
    jaw = head.child("jaw", (0, 60, -30))
    jaw.lohi("bill_lower", (-10, -5, -10), (10, 0, 0), "beak")
    jaw.lohi("wattle", (-5, -15, -5), (5, -5, 0), "wattle")
    for k, h in enumerate((7, 10, 7)):
        t = head.child(f"comb_{k + 1}", (0, 75, -27 + 4.5 * k))
        t.lohi("tooth", (-2, 0, -2), (2, h, 2), "comb")
    # wings: vanilla's box, three layered primaries (planes) fanning back past it
    for sd in (-1, 1):
        w = base.child(f"wing_{SIDE[sd]}", (sd * 15, 55, -15))
        w.lohi("wing", (0 if sd > 0 else -5, -20, 0), (5 if sd > 0 else 0, 0, 30), "feather")
        for k in range(3):
            feather(w, f"primary_{k}", (sd * (5.4 + 0.4 * k), -9 - 4.5 * k, 15), "+z", "+y", 26 - 3 * k, 6,
                    "feather2", "feather3")
    # legs: vanilla's leg made a real one: a feathered thigh, a thick shank, three toes and a back toe
    for sd in (-1, 1):
        leg = root.child(f"leg_{SIDE[sd]}", (sd * 7.5, 25, -2.5))
        leg.lohi("thigh", (-9, -3, -5.5), (9, 3, 5.5), "feather3")
        leg.lohi("shank", (-4, -23, -4), (4, 0, 4), "leg")
        for t, a in enumerate((-22.5, 0, 22.5)):
            leg.box(f"toe_{t}", (0, -23.5, -11.5), (5, 3, 25), "leg", rot=(0, a * sd, 0), origin=(0, -23.5, 0))
        leg.lohi("toe_back", (-1.5, -25, 0), (1.5, -23, 6), "leg")
    return r


# ==== the rooster (phase 2, take C) and the hollow (phase 3, take B on the same body) ================================

TAKE = r1.ROOSTER_TAKES["C"]
ROLL = 30
COLOURS, BLACK = r1.COLOURS, r1.BLACK


def rooster(hollow=False):
    """hollow: the half-skeleton. The right side is bone (ribs over the fire, the wing's bones, a bare femur, half the
    skull), the neck bare vertebrae with a strip of mane on the left; it glides with its wings spread."""
    P = TAKE
    C = BLACK if hollow else COLOURS
    O = np.array([0, 18 if hollow else 0, 0.0])
    name = "occultech_gallus_hollow" if hollow else "occultech_gallus_rooster"
    hb = ((-20, 20, -24), (20, 70, 30)) if hollow else ((-18, 0, -24), (18, 70, 30))
    r = Rig(name, hitbox=hb)
    root = Bn.root(r)
    bw, bh, bl = P["body"]
    ll = P["leg_len"]
    hip_y = 20 * ll + 8
    Rb = Rx(P["tilt"])
    cen = O + np.array([0, hip_y + bh * 0.42, 4])
    ax, up = Rb @ np.array([0, 0, -1.0]), Rb @ np.array([0, 1.0, 0])
    front, back = cen + ax * bl / 2, cen - ax * bl / 2
    base = root.child("base", cen, Rb)
    h = bl / 2
    # --- the body: one egg, tilted up at the front; the hollow is open on the right ------------------------------
    if not hollow:
        egg(base, "body", "z", -h, h, bw, bh, C["body"], near=0.72, far=0.53)
    else:
        egg(base, "back", "z", -h, h, bw, bh * 0.5, C["body"], near=0.72, far=0.53, off=(0, bh * 0.22, 0))
        egg(base, "flank_left", "z", -h, h, bw * 0.55, bh * 0.9, C["body"], near=0.72, far=0.53,
            off=(-bw * 0.22, 0, 0))
        prism(base, "cavity", "z", -h * 0.5, h * 0.6, bw * 0.62, bh * 0.62, "cavity", 0.3, (bw * 0.1, -2, 0))
        core = base.child("glow_core", cen)
        prism(core, "core", "z", -h * 0.4, h * 0.4, bw * 0.4, bh * 0.4, "void_core", 0.3, (bw * 0.08, -2, 0))
        # ribs: each an arc of four bars across the body, spine to keel, over the fire
        for i in range(6):
            z = -h + bl * (0.22 + 0.56 * i / 5)
            rib(base, f"rib_{i}", (3.6, 10, z), (-22.5, -67.5, -112.5, -157.5), 9.5, "bone")
        base.lohi("keel", (-1.5, -16, -h * 0.7), (1.5, -13, h * 0.5), "bone_dark")
    # --- legs: a feathered drumstick, a thick scaled shank, a spur, three toes forward and one back -------------
    lw = 6 * P["leg"]
    for sd in (-1, 1):
        s = SIDE[sd]
        hip = O + np.array([sd * bw * 0.3, hip_y + 8, 6])
        hock = O + np.array([sd * bw * 0.33, hip_y - 6 * ll, 10])
        foot = O + np.array([sd * bw * 0.34, 2, 6])
        bare = hollow and sd > 0
        thigh = root.child(f"thigh_{s}", hip, aim_y(hip - hock))
        Lt = float(np.linalg.norm(hip - hock))
        if bare:
            thigh.box("femur", (0, -Lt / 2, 0), (3, Lt + 1, 3), "bone")
        else:
            prism(thigh, "thigh", "y", -(Lt - 2), 2, 12 * P["leg"], 13 * P["leg"], C["thigh"])
        shank = thigh.child(f"shank_{s}", hock, aim_y(hock - foot))
        Ls = float(np.linalg.norm(hock - foot))
        t = lw * 0.6 if bare else lw
        shank.box("shank", (0, -Ls / 2 + 0.5, 0), (t, Ls + 1, t), "bone" if bare else C["leg"])
        shank.box("spur", (0, -0.7 * Ls, 3.5), (2, 2, 7), "bone", rot=(22.5, 0, 0), origin=(0, -0.7 * Ls, 0))
        ft = shank.child(f"foot_{s}", foot, I3)
        for k, a in enumerate((-22.5, 0, 22.5)):
            L = round(14 * P["leg"] * (1.0 if k == 1 else 0.85))
            ft.box(f"toe_{k}", (0, 0, -L / 2), (4, 4, L), C["leg"], rot=(0, a * sd, 0), origin=(0, 0, 0))
        ft.box("toe_back", (0, -0.5, 3.5), (3, 3, 7), C["leg"])
    # --- wings ---------------------------------------------------------------------------------------------------
    shoulder = front + up * bh * 0.28 - ax * 6
    for sd in (-1, 1):
        s = SIDE[sd]
        sh = shoulder + np.array([sd * bw * 0.45, 0, 0])
        if not hollow:
            # folded: the wing a chamfered slab along the flank, the bow over it, three primaries past the tip
            tipw = back + up * 2 + np.array([sd * bw * 0.46, 0, 6])
            w = base.child(f"wing_{s}", sh, aim_z(tipw - sh, up))
            L = float(np.linalg.norm(tipw - sh))
            prism(w, "wing", "z", 0, L, 5, bh * 0.62, C["wing"], 0.3)
            prism(w, "bow", "z", 0, L * 0.5, 6, 8, C["bow"], 0.3, (0, 3.5, 0))
            for k in range(3):
                feather(w, f"primary_{k}", (sd * (3.0 + 0.4 * k), -3.5 * k - 2, L * 0.8), "+z", "+y", 16, 6,
                        C["primary"], C["bar"])
            continue
        # spread to glide: arm, forearm and hand
        el = sh + np.array([sd * 22, 4, 2])
        wr = el + np.array([sd * 24, 2, -4])
        hand = wr + np.array([sd * 18, -3, 2])
        # each part rolled 30 degrees, trailing edge down, so the feathers show from below and from the side
        arm = base.child(f"wing_{s}", sh, aim_x((el - sh) * sd) @ Rx(ROLL))
        fore = arm.child(f"wing_{s}_fore", el, aim_x((wr - el) * sd) @ Rx(ROLL))
        tip = fore.child(f"wing_{s}_tip", wr, aim_x((hand - wr) * sd) @ Rx(ROLL))
        La, Lf, Lh = (float(np.linalg.norm(v)) for v in (el - sh, wr - el, hand - wr))
        stripped = sd > 0
        if stripped:
            arm.box("humerus", (sd * La / 2, 0, 0), (La + 1, 3, 3), "bone")
            fore.box("ulna", (sd * Lf / 2, 0, 0), (Lf + 1, 3, 3), "bone")
            fore.box("radius", (sd * Lf / 2, -2, 1), (Lf - 2, 2, 2), "bone_dark")
            tip.box("hand", (sd * Lh / 2, 0, 0), (Lh + 1, 3, 3), "bone")
            fore.box("elbow", (0, -0.5, 0.5), (5, 5, 5), "bone")
            tip.box("wrist", (0, -0.5, 0), (4, 4, 4), "bone")
            for k, t in enumerate((0.3, 0.8)):
                feather(tip, f"left_{k}", (sd * Lh * t, -0.4 * k, 1), "+z", "+x", 23, 6, C["primary"],
                        rot=(0, sd * 22.5, 0))
            continue
        prism(arm, "arm", "x", 0, sd * La, 4, 8, C["wing"], 0.3)
        prism(fore, "forearm", "x", 0, sd * Lf, 4, 7, C["wing"], 0.3)
        for k in range(7):
            if k in (1, 4):
                continue                                          # ragged: two secondaries gone
            t = k / 6
            bone, frac, Lseg = (arm, t * 2, La) if t < 0.5 else (fore, (t - 0.5) * 2, Lf)
            feather(bone, f"secondary_{k}", (sd * frac * Lseg, -0.5 - 0.4 * (k % 2), 1.5), "+z", "+x",
                    18 + 6 * t, 7, C["wing"], C["bar"])
        for k in range(5):
            if k == 2:
                continue
            t = k / 4
            feather(tip, f"primary_{k}", (sd * Lh * t, -0.4 * k, 0), "+z", "+x", 24 + 8 * t, 6, C["primary"],
                    C["bar"], rot=(0, sd * snap(40 + 50 * t), 0))
    # --- the neck: an S of two masses (the hollow's bare vertebrae), the hackle cape ------------------------------
    nk = P["neck"]
    n0 = shoulder + ax * 2 + up * 2
    n1 = n0 + np.array([0, 14, -3]) * nk
    n2 = n1 + np.array([0, 9, -6]) * nk
    hb_ = n2 + np.array([0, 3, -5])
    neck = base.child("neck", n0, aim_y(n1 - n0))
    neck2 = neck.child("neck_2", n1, aim_y(n2 - n1))
    L1, L2 = float(np.linalg.norm(n1 - n0)), float(np.linalg.norm(n2 - n1))
    if hollow:
        for bone, L, tag in ((neck, L1, "a"), (neck2, L2, "b")):
            for j in range(3):
                bone.box(f"vertebra_{tag}{j}", (0, L * (j + 0.5) / 3, 0), (5, 3, 5), "bone")
        d = neck2.local(hb_)
        phi = snap(math.degrees(math.atan2(d[2] - 0, d[1] - L2)))
        for j in range(2):
            c = np.array([0, L2, 0]) + (d - np.array([0, L2, 0])) * (j + 0.5) / 2
            neck2.box(f"vertebra_c{j}", c, (5, 3, 5), "bone", rot=(phi if abs(phi) <= 45 else 0, 0, 0))
        prism(neck, "mane", "y", 0, L1, 8, 12, C["hackle"], 0.3, (-3, 0, 0))
    else:
        prism(neck, "neck", "y", 0, L1, 13 * nk, 14 * nk, C["hackle"], 0.3)
        prism(neck2, "neck", "y", -2, L2, 11 * nk, 12 * nk, C["hackle"], 0.3)
    # the cape: pointed planes from high on the neck, flaring over the shoulders; one bone per pair of feathers
    cape = P["cape"]
    ring = n1 * 0.6 + n2 * 0.4
    for layer, (rb, rt, drop, width, yoff, count) in enumerate(((5, 17, 24, 11, 4, 12), (4, 11, 15, 8, 9, 10))):
        angles = [math.radians(-160 + k * 320 / (count - 1)) for k in range(count)]
        for p in range(0, count, 2):
            pair = [a for a in angles[p:p + 2] if not (hollow and math.sin(a) > 0.1)]
            if not pair:
                continue
            ac = sum(angles[p:p + 2]) / len(angles[p:p + 2])
            out = np.array([math.sin(ac), 0, math.cos(ac)])
            b0 = ring + out * rb + np.array([0, yoff, 0])
            tp = ring + out * (rt * cape) + np.array([0, yoff - drop * cape, 3 * cape])
            sec = neck.child(f"hackle_{layer}_{p // 2}", b0, aim_yz(b0 - tp, out))
            L = float(np.linalg.norm(tp - b0))
            for j, a in enumerate(pair):
                o = np.array([math.sin(a), 0, math.cos(a)])
                loc = sec.local(ring + o * rb + np.array([0, yoff, 0]))
                feather(sec, f"feather_{j}", (loc[0], 0, 0.6 * j), "-y", "+x", L, width * cape, C["hackle"])
    # --- the head: small, the hooked beak, wattles, the three-tooth comb (the countdown) --------------------------
    head = neck2.child("h_head", hb_ + np.array([0, 4, -3]), Rx(8))
    if hollow:
        head.lohi("head_left", (-5, -5, -6), (0, 5, 6), C["hackle"])
        head.box("skull", (2.5, -0.5, 0), (5, 9, 11), "bone")
        eyes = head.child("glow_eyes", head.P)
        for sd in (-1, 1):
            x0 = sd * 5 if sd < 0 else 2.5 + 2.5
            eyes.box(f"eye_{SIDE[sd]}", (x0 + sd * 0.5, 1, -3.5), (1, 2, 2), "voidglow")
    else:
        head.box("head", (0, 0, 0), (10, 10, 12), C["hackle"])
    for sd in (-1, 1):
        if hollow and sd > 0:
            continue
        head.box(f"face_{SIDE[sd]}", (sd * 5.1, -0.5, -3), (0, 5, 6), C["wattle"], decal=True)
        head.box(f"lobe_{SIDE[sd]}", (sd * 5.15, -3.5, 1), (0, 3, 3), "earlobe", decal=True)
        if not hollow:
            head.box(f"eye_{SIDE[sd]}", (sd * 5.2, 1, -3.5), (0, 2, 2), "eye", decal=True)
        head.box(f"wattle_{SIDE[sd]}", (sd * 1.5, -8.5, -6), (2, 8, 4), C["wattle"])
    beak = head.child("beak", head.world((0, -0.5, -6)), head.R @ Rx(-12))
    beak.box("beak", (0, 0.8, -3.5), (5, 3, 7), C["beak"])
    beak.box("hook", (0, -0.3, -7.4), (3, 3, 2), C["beak"], rot=(-22.5, 0, 0))
    jaw = beak.child("jaw", beak.world((0, -0.6, 0)))
    jaw.box("beak_lower", (0, -0.8, -2.8), (4, 2, 5), C["beak"])
    head.box("comb_base", (0, 7.5, 0.5), (3, 5, 14), C["comb"])
    for k, (z, hh, ww) in enumerate(((-4.6, 6, 5), (0, 8, 6), (4.6, 5, 5))):
        t = head.child(f"comb_{k + 1}", head.world((0, 8.6, z)), head.R @ Rx(-14 + 14 * k))
        t.box("tooth", (0, hh / 2, 0), (3, hh, ww), C["comb"])
    # --- the saddle, the tail fan, the sickles and lesser sickles -----------------------------------------------
    rump = back + up * bh * 0.32
    sb = rump - ax * 10 + np.array([0, 4, 0])
    st = rump + np.array([0, -12, 10])
    sad = base.child("saddle", sb, aim_yz(sb - st, (0, 0.4, 1)))
    Ls = float(np.linalg.norm(st - sb))
    for k in range(5):
        if hollow and k in (1, 4):
            continue
        feather(sad, f"saddle_{k}", ((k - 2) * 4.5, 0, 0.5 * (k % 2)), "-y", "+x", Ls, 7, C["saddle"])
    T, rise = P["tail"], P["tail_rise"]
    tb = rump + up * 2
    tail = base.child("tail", tb, I3)
    for k in range(5):
        L = (38 - abs(k - 2) * 3) * T
        feather(tail, f"fan_{k}", ((k - 2) * 3.5, 0, 0), "+z", "+y", L, 11, C["tail"], rot=(-45, 0, 0))
    n_s = P["sickles"]
    for side in (-1, 1):
        sname = SIDE[side]
        for k in range(n_s):
            x = side * (1.5 + 3 * k)
            L = (66 - 12 * k) * T
            start = (80 - 12 * k) * rise + 6
            end = -80 + 8 * k
            angs = []
            a = snap(start)
            while a >= end:
                angs.append(a)
                a -= 22.5
            seg = L / len(angs)
            if hollow and k == n_s - 1:
                angs = angs[:max(2, round(len(angs) * 0.35))]   # snapped short
            widths = list(np.linspace(10, 6, len(angs)))
            yaw = math.degrees(math.atan2(side * (2 + 4 * k), L * 0.6))
            p0 = tb + np.array([x, 4 - 3 * k, -2 + 2 * k])
            sk = tail.child(f"sickle_{sname}_{k}", p0, Ry(yaw))
            cut = len(angs) // 2 if len(angs) > 3 else len(angs)
            end = "broken" if hollow and k == n_s - 1 else "point"
            joints = sickle_arc(sk, "a", (0, 0, 0), angs[:cut], seg, widths[:cut], C["sickle"],
                                C["tip"] if cut == len(angs) else C["sickle"], end if cut == len(angs) else "none")
            if cut < len(angs):
                tk = sk.child(f"sickle_{sname}_{k}_tip", sk.world(joints[-1]))
                sickle_arc(tk, "b", (0, 0, 0), angs[cut:], seg, widths[cut:], C["sickle"], C["tip"], end)
        for k in range(3):
            x = side * (3 + 3 * k)
            L = (40 - 5 * k) * T
            angs = []
            a = snap(46 - 8 * k)
            while a >= -76:
                angs.append(a)
                a -= 22.5
            yaw = math.degrees(math.atan2(side * (2 + 3 * k), L * 0.6))
            ls = tail.child(f"lesser_{sname}_{k}", tb + np.array([x, -2 - 2 * k, 2]), Ry(yaw))
            sickle_arc(ls, "a", (0, 0, 0), angs, L / len(angs), list(np.linspace(9, 6, len(angs))), C["sickle"],
                       C["tip"])
    return r


# ==== eggs =============================================================================================================

EGG = [(0, 1.5, 0.62), (0.8, 3.6, 0.9), (2.6, 8, 1.0), (7.2, 10, 0.84), (9.4, 11.4, 0.62), (11, 12, 0.36)]


def egg_shell(g, w, H, mat):
    """An egg standing on its broad end: chamfered sections, each overlapping the next, narrowing to the top."""
    for k, (y0, y1, s) in enumerate(EGG):
        prism(g, f"shell_{k}", "y", y0 * H / 12, y1 * H / 12, w * s, w * s, mat, 0.3)


def eggs():
    e = Rig("occultech_gallus_egg", hitbox=((-5, 0, -5), (5, 12, 5)))
    egg_shell(Bn.root(e).child("egg", (0, 0, 0)), 10, 12, "egg_white")
    h = Rig("occultech_gallus_hollow_egg", hitbox=((-8, 0, -8), (8, 24, 8)))
    g = Bn.root(h).child("egg", (0, 0, 0))
    egg_shell(g, 16, 24, "egg_void")
    # one face per earlier gate boss, never two at once; each a texel deeper than the last so no two share a plane
    for k, (nm, mat) in enumerate((("ash", "comb_lit"), ("archevoker", "gold"), ("drowned", "hollow_eye"))):
        f = g.child(f"glow_face_{nm}", (0, 12, -8), visible=False)
        f.lohi("face", (-4 + k, -4 + k, -1.5 - k), (4 - k, 3 - k, 0.5 + k), mat)
    return e, h


# ==== previews ========================================================================================================

def boxes(r, M=np.eye(4), bonemap=False):
    """Like Rig.boxes, with planes drawn half a texel thick and, for the bone map, one colour per bone."""
    out = []
    hidden = {g.name for g in r.m.groups if not g.visible}
    for c in r.m.cubes:
        g, skip = c.group, False
        while g is not None and g.name != "root":
            skip |= g.name in hidden
            g = g.parent
        if skip or (bonemap and id(c) in r.decals):
            continue
        mat = c.mat
        if c.group.name.startswith("comb_") and int(c.group.name[-1]) <= getattr(r, "lit", 0):
            mat = "comb_lit" if r.m.name != "occultech_gallus_hollow" else "voidglow"
        lo, hi = np.array(c.frm), np.array(c.to)
        thin = (hi - lo) < 1e-6
        lo, hi = lo - thin * 0.25, hi + thin * 0.25
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        W = M @ c.group.world_matrix() @ pivot_matrix(c.origin, c.rotation)
        col = [v / 255 for v in s2.PALETTE[mat][:3]]
        if bonemap:
            hsh = sum(ord(ch) * (k + 1) * 7919 for k, ch in enumerate(c.group.name))
            col = list(np.array([(hsh % 255), (hsh // 255) % 255, (hsh // 65025) % 255]) / 255 * 0.75 + 0.2)
        out.append({"name": c.name, "mat": mat, "color": col, "corners": (W @ pts)[:3].T.tolist()})
    return out


def check(r):
    for c in r.m.cubes:
        if id(c) in r.decals:
            continue
        size = np.array(c.to) - np.array(c.frm)
        assert np.allclose(size, np.round(size)) and (size == 0).sum() <= 1, (r.m.name, c.name, size)


def displays(builder):
    r = builder()
    for c in [c for c in r.m.cubes if id(c) in r.decals]:
        c.group.children.remove(c)
        r.m.cubes.remove(c)
    a3.fold_quarter_turns(r.m)
    return v3.display_count(r.m)


def pose(r, spec):
    """Each turn is applied in the bone's own rest frame (rest, then the turn), so a wing whose rest is pitched still
    swings about its own axes."""
    Rig.pose(r, {k: v for k, v in spec.items() if k.startswith("_")})
    b = r.bones()
    for n, d in spec.items():
        if not n.startswith("_"):
            b[n].rotation = list(euler(rotation_matrix(r.rest[n]) @ rotation_matrix(d)))


HEN_POSES = s2.HEN_POSES
ROOSTER_POSES = [p if p[0] != "buffet" else
                 ("buffet", "wing buffet", {"wing_left": (-30, -70, 0), "wing_right": (-30, 70, 0), "base": (6, 0, 0),
                                            "neck": (-10, 0, 0)}) for p in s2.ROOSTER_POSES]
GLIDE = {"thigh_left": (-70, 0, 0), "thigh_right": (-70, 0, 0), "foot_left": (40, 0, 0), "foot_right": (40, 0, 0)}
HOLLOW_POSES = [
    ("bind", "bind pose (session 1's look)", {}),
    ("glide", "gliding: legs trailing", dict(GLIDE)),
    ("dive", "the dive at an egg breaker", dict(GLIDE, base=(-40, 0, 0), wing_right=(0, -45, 0), wing_left=(0, 45, 0),
                                                 neck=(-15, 0, 0), h_head=(-15, 0, 0))),
    ("crow", "the third crow (the False Dawn)", dict(GLIDE, neck=(-6, 0, 0), h_head=(40, 0, 0), beak=(25, 0, 0),
                                                      jaw=(-15, 0, 0), base=(10, 0, 0), wing_right=(0, 0, 25),
                                                      wing_left=(0, 0, -25), _lit=3)),
    ("lay", "laying a Hollow Egg", {"base": (14, 0, 0), "tail": (20, 0, 0), "thigh_left": (45, 0, 0),
                                    "thigh_right": (45, 0, 0), "wing_right": (0, 0, -15), "wing_left": (0, 0, 15)}),
    ("flap", "a wingbeat", dict(GLIDE, wing_right=(0, 0, 35), wing_left=(0, 0, -35), wing_right_tip=(0, 0, -25),
                                wing_left_tip=(0, 0, 25))),
]


def view(name, target, yaw, dist, height, mode="flat", player=False):
    return {"name": name, "mode": mode, "camera": "persp", "target": [float(v) for v in target], "player": player,
            "yaw": yaw, "dist": dist, "height": height, "lens": 30}


CAM = {"hen": ((0, 44, 0), 8.2, 0.9), "rooster": ((0, 52, 0), 9.6, 1.0), "hollow": ((0, 58, 0), 12.5, 1.4)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "design").mkdir(exist_ok=True)
    egg_r, hegg_r = eggs()
    rigs = {"hen": hen(), "rooster": rooster(), "hollow": rooster(True), "rider": s2.rider(), "egg": egg_r,
            "hollow_egg": hegg_r}
    builders = {"hen": hen, "rooster": rooster, "hollow": lambda: rooster(True), "rider": s2.rider,
                "egg": lambda: eggs()[0], "hollow_egg": lambda: eggs()[1]}
    stats, parts = {}, []
    for key, r in rigs.items():
        if key != "rider":
            check(r)
        cubes, nbones = r.export(OUT / "design" / f"{r.m.name}.bbmodel")
        lo, hi = r.m.bounds()
        total, per_bone = displays(builders[key])
        stats[r.m.name] = {"cubes": cubes, "bones": nbones, "displays": total,
                           "size_blocks": [round(float(v) / 16, 2) for v in hi - lo], "hitbox": r.hitbox}
        parts.append(f"\n## `{r.m.name}`\n\n{cubes} cubes, {nbones} bones, {total} displays.\n\n"
                     "| Bone | Parent | Pivot | Rest rotation | Cubes |\n|---|---|---|---|---|")
        for g in r.m.groups:
            n = sum(1 for ch in g.children if hasattr(ch, "frm") and id(ch) not in r.decals)
            parts.append(f"| `{g.name}`{'' if g.start_visible else ' (hidden)'} | {g.parent.name} | "
                         f"{tuple(round(v, 1) for v in g.origin)} | {tuple(round(v, 1) for v in r.rest[g.name])} | "
                         f"{n} |")
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text("# Gallus restart, session 2: bone by bone\n" + "\n".join(parts) + "\n",
                                  encoding="utf-8")

    jobs = []
    rider = rigs["rider"]
    for key in ("hen", "rooster", "hollow"):
        r = rigs[key]
        r.pose({})
        bx = boxes(r)
        if key == "hen":
            rider.pose(s2.RIDER_SEATED)
            bx += rider.boxes(s2.seat_matrix(r))
        tgt, dist, hgt = CAM[key]
        jobs.append((bx + [s2.hitbox_box(r)], OUT / "bind" / key / "ortho", s2.ORTHO, True))
        jobs.append((bx, OUT / "bind" / key / "sil",
                     [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
                      {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True}], True))
        jobs.append((bx, OUT / "bind" / key / "hero", [view("hero", tgt, 38, dist, hgt),
                                                        view("low", tgt, -140, dist, hgt * 0.4)], False))
        bm = boxes(r, bonemap=True)
        jobs.append((bm, OUT / "bind" / key / "bones", [view("bones", tgt, 38, dist, hgt)], False))
    eb = boxes(rigs["egg"])
    hb = [dict(b, corners=[[c[0] + 20, c[1], c[2]] for c in b["corners"]]) for b in boxes(rigs["hollow_egg"])]
    jobs.append((eb + hb, OUT / "bind" / "eggs", [view("eggs", (10, 8, 0), 30, 2.6, 0.5)], False))

    def posed(key, name, spec, rider_spec=None):
        r = rigs[key]
        pose(r, spec)
        bx = boxes(r)
        if rider_spec is not None:
            rider.pose(rider_spec)
            bx += rider.boxes(s2.seat_matrix(r))
        if spec.get("_dy"):
            bx = s2.lift(bx, spec["_dy"])
        tgt, dist, hgt = CAM[key]
        cam = dict(view("hero", tgt, 40, dist, hgt), **spec.get("_cam", {}))
        return (bx, OUT / "poses" / key / name, [cam], False)

    for name, cap, spec, rs in HEN_POSES:
        jobs.append(posed("hen", name, spec, rs))
    for name, cap, spec in ROOSTER_POSES:
        jobs.append(posed("rooster", name, spec))
    for name, cap, spec in HOLLOW_POSES:
        jobs.append(posed("hollow", name, spec))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: s2.render(*j), jobs))

    names = {"hen": "the hen (phase 1, take A) with the Rider", "rooster": "the rooster (phase 2, take C)",
             "hollow": "the hollow (phase 3, take B on rooster C)"}
    for key, title in names.items():
        d = OUT / "bind" / key
        s2.tile_sheet(f"Gallus restart, session 2: {title}, bind pose",
                      [(d / "sil/side.png", "side, silhouette"), (d / "sil/front.png", "front, silhouette"),
                       (d / "hero/hero.png", "three-quarter"),
                       (d / "ortho/side.png", "side, hitbox in red"), (d / "ortho/front.png", "front"),
                       (d / "ortho/back.png", "back"),
                       (d / "hero/low.png", "from behind, low"), (d / "bones/bones.png", "one colour per bone"),
                       ] + ([(OUT / "bind/eggs/eggs.png", "the eggs: plain, hollow")] if key == "hen" else []),
                      OUT / f"design_{key}.png")
    s2.tile_sheet("Gallus restart, session 2: phase 1 key poses (with the Rider)",
                  [(OUT / f"poses/hen/{n}/hero.png", c) for n, c, _, _ in HEN_POSES], OUT / "poses_hen.png")
    s2.tile_sheet("Gallus restart, session 2: phase 2 key poses",
                  [(OUT / f"poses/rooster/{n}/hero.png", c) for n, c, _ in ROOSTER_POSES], OUT / "poses_rooster.png")
    s2.tile_sheet("Gallus restart, session 2: phase 3 key poses",
                  [(OUT / f"poses/hollow/{n}/hero.png", c) for n, c, _ in HOLLOW_POSES], OUT / "poses_hollow.png")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
