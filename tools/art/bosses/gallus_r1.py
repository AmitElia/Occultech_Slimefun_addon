"""Gallus restart, session 1 (docs/art/bosses/gallus/overhaul/restart/design_brief.md).

Three forms, three takes each, built to the restart's rules: big chamfered masses, slants as single rotated elements,
hanging and fanning feathers as tapered planes (cut-out textures later), the vanilla anchor exact, real anatomy.

- The hen (phase 1):
  A refined: vanilla's boxes at 5x with Mojang's own cold-chicken additions (a plane tail fin, a head ruff),
    chamfered edges, layered wing planes and proper legs.
  B hen body: vanilla's head at 4x (exact face) on a plump, egg-shaped hen body; short ruff, a small upright tail fan.
  C heavy vanilla: vanilla's boxes at 5x, deeper in the chest, thick legs and big feet, a ruff cape at the neck.
- The rooster (phase 2), one parametric builder:
  A proud: classic carriage, tail high and full.
  B gamecock: tall and upright, long thick legs, a tight short tail, a big mane: the fighter.
  C heavy: broad and low, a huge cape and a long sweeping tail.
- The rotted rooster (phase 3), the same builder with decay:
  A ragged: the rooster's own silhouette, wings spread to fly, a rib cavity on one flank, one wing stripped.
  B half-skeleton: split down the middle, the right side bone (ribs, wing, skull), the left side still feathered.
  C carrion: a hunched vulture carriage, a bare S-curved neck, ragged wings spread wide, the tail collapsed.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from the repository root: python tools/art/bosses/gallus_r1.py [hen] [rooster] [rotted]
"""
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import fbox, limb  # noqa: E402
from bosses import gallus_concepts as G  # noqa: E402
from bosses.gallus_concepts import EYE, frame, lb, lc, rx, ry, rz, sub, world  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/restart/s1_concepts"
PALETTE = dict(G.PALETTE, **{
    "feather": (236, 236, 232), "feather2": (196, 194, 186), "feather3": (216, 214, 208),
    "redbrown": (160, 62, 34), "hackle_gold": (224, 152, 54), "sickle": (20, 58, 44), "gilt": (214, 168, 70),
    "black_f": (30, 28, 40), "black_f2": (62, 58, 76), "bone": (222, 214, 190), "bone_dark": (166, 156, 132),
    "void_core": (150, 76, 230), "cavity": (16, 10, 22), "earlobe": (236, 230, 220), "zskin": (82, 130, 62),
    "bone_black": (58, 52, 62), "comb_dark": (166, 46, 90),
})


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# ==== shape tools =======================================================================================================

def prism(g, name, F, a, b, w, h, mat, up=(0, 1, 0), cham=0.3):
    """A chamfered mass from a to b (local points), w wide and h tall across: two crossed boxes and four 45-degree
    corner plates, so it reads round from every side without steps."""
    A, B = world(F, a), world(F, b)
    s = F[2]
    w, h = w * s, h * s
    e1 = _n(B - A)
    e2 = F[1] @ np.asarray(up, float)
    e2 = _n(e2 - e1 * (e2 @ e1))
    e3 = np.cross(e1, e2)
    L = float(np.linalg.norm(B - A))
    mid = (A + B) / 2
    c = cham * min(w, h)
    fbox(g, f"{name}_a", mid, e1, e2, (L, h - 2 * c, w), mat)
    fbox(g, f"{name}_b", mid, e1, e2, (L, h, w - 2 * c), mat)
    for sy in (-1, 1):
        for sx in (-1, 1):
            d = _n(sy * e2 + sx * e3)
            dist = ((h / 2 - c) + w / 2) / math.sqrt(2) if True else 0
            fbox(g, f"{name}_c{sy}{sx}", mid + d * (dist - c * 0.36), e1, d, (L, c * 0.72, c * 1.42), mat)


def egg(g, name, F, a, b, w, h, mat, up=(0, 1, 0), front=0.72, back=0.6):
    """A tapered egg: a chamfered middle and two shorter, narrower caps."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    prism(g, name + "_mid", F, a + d * 0.2, b - d * 0.2, w, h, mat, up, cham=0.34)
    prism(g, name + "_front", F, a + d * 0.06, a + d * 0.24, w * 0.88, h * 0.88, mat, up, cham=0.34)
    prism(g, name + "_front2", F, a, a + d * 0.08, w * back, h * back, mat, up, cham=0.34)
    prism(g, name + "_back", F, b - d * 0.24, b - d * 0.06, w * 0.86, h * 0.86, mat, up, cham=0.34)
    prism(g, name + "_back2", F, b - d * 0.08, b, w * front * 0.8, h * front * 0.8, mat, up, cham=0.34)


def feather(g, name, F, a, b, width, normal, mat, tip=None, thick=0.7):
    """A tapered feather plane from a to b (local), its flat side facing `normal`: full width for two thirds, then a
    narrower tip."""
    A, B = world(F, a), world(F, b)
    n = F[1] @ np.asarray(normal, float)
    dvec = B - A
    sdir = np.cross(n, dvec)
    if np.linalg.norm(sdir) < 1e-6:
        sdir = np.cross([0, 0, 1.0], dvec)
    M = A + dvec * 0.64
    s = F[2]
    limb(g, name + "_a", A, M, width * s, thick, mat, side=sdir)
    limb(g, name + "_b", M - dvec * 0.02, B, width * 0.5 * s, thick, tip or mat, side=sdir)


def curve(g, name, F, pts, widths, normal, mat, tip=None):
    """A bent feather (a sickle): plane segments through local points, each narrower."""
    for k in range(len(pts) - 1):
        last = k == len(pts) - 2
        if last:
            feather(g, f"{name}_{k}", F, pts[k], pts[k + 1], widths[k], normal, mat, tip)
        else:
            A, B = world(F, pts[k]), world(F, pts[k + 1])
            n = F[1] @ np.asarray(normal, float)
            limb(g, f"{name}_{k}", A, B + (B - A) * 0.04, widths[k] * F[2], 0.7, mat, side=np.cross(n, B - A))


def bone(g, name, F, a, b, t, mat="bone"):
    A, B = world(F, a), world(F, b)
    limb(g, name, A, B, t * F[2], t * F[2], mat, side=F[1][:, 0])


def arc_points(base, length, start, end, n, side=0.0):
    """Points along an arc in the y-z plane: angles from straight back (+z) toward up (+y), in degrees."""
    pts, p = [np.asarray(base, float)], np.asarray(base, float)
    for k in range(n):
        a = math.radians(start + (end - start) * (k + 0.5) / n)
        p = p + np.array([side / n, math.sin(a) * length / n, math.cos(a) * length / n])
        pts.append(p)
    return pts


# ==== the rooster (phase 2) and its rotted forms (phase 3) =============================================================

ROOSTER_TAKES = {
    "A": dict(title="proud", tilt=28, body=(30, 30, 48), leg=1.0, leg_len=1.0, neck=1.0, cape=1.0, tail=1.0,
              tail_rise=1.0, sickles=2),
    "B": dict(title="gamecock", tilt=42, body=(26, 28, 42), leg=1.35, leg_len=1.35, neck=1.15, cape=1.15, tail=0.62,
              tail_rise=0.8, sickles=1),
    "C": dict(title="heavy", tilt=18, body=(36, 32, 54), leg=1.2, leg_len=0.85, neck=0.9, cape=1.4, tail=1.35,
              tail_rise=0.75, sickles=3),
}
COLOURS = {"body": "redbrown", "breast": "sickle", "hackle": "hackle_gold", "saddle": "hackle_gold", "wing": "redbrown",
           "bow": "hackle_gold", "bar": "sickle", "primary": "redbrown", "sickle": "sickle", "tip": "gilt",
           "tail": "sickle", "thigh": "redbrown", "leg": "leg", "comb": "comb", "wattle": "wattle", "beak": "beak"}
BLACK = {k: "black_f" for k in COLOURS}
BLACK.update({"hackle": "black_f2", "saddle": "black_f2", "bow": "black_f2", "bar": "black_f2", "tip": "black_f2",
              "leg": "bone", "comb": "comb_dark", "wattle": "comb_dark", "beak": "bone_black"})


def rooster(g, at=(0, 0, 0), take="A", colours=COLOURS, rot=None, yaw=0.0, wings="fold", lit=0):
    """rot: None, "ragged", "half" or "carrion". Returns points (seat, head) for placing the Rider."""
    P = ROOSTER_TAKES[take]
    F = frame(at, ry(yaw))
    C = colours
    bw, bh, bl = P["body"]
    tilt = P["tilt"] if rot != "carrion" else 6
    ll = P["leg_len"]
    hip_y = 20 * ll + 8
    # --- the body: an egg tilted up at the front, the breast fuller and lower --------------------------------------
    Rb = rx(tilt)
    cen = np.array([0, hip_y + bh * 0.42, 4])
    ax = Rb @ np.array([0, 0, -1.0])
    front, back = cen + ax * bl * 0.5, cen - ax * bl * 0.5
    up = Rb @ np.array([0, 1.0, 0])
    if rot in ("ragged", "half", "carrion"):
        # rotted open on the right: the back, the breast and the left flank stay; ribs over a cavity
        egg(g, "back", F, front + up * bh * 0.22, back + up * bh * 0.22, bw, bh * 0.5, C["body"], up=up)
        egg(g, "flank_l", F, front + [-bw * 0.22, 0, 0], back + [-bw * 0.22, 0, 0], bw * 0.55, bh * 0.9, C["body"],
            up=up)
        prism(g, "cavity", F, front * 0.75 + back * 0.25 + [bw * 0.1, -2, 0], front * 0.2 + back * 0.8 + [bw * 0.1, -2, 0],
              bw * 0.62, bh * 0.62, "cavity", up=up)
        prism(g, "core", F, front * 0.7 + back * 0.3 + [bw * 0.08, -2, 0], front * 0.3 + back * 0.7 + [bw * 0.08, -2, 0],
              bw * 0.4, bh * 0.4, "void_core", up=up)
        n_ribs = 6 if rot != "ragged" else 4
        for i in range(n_ribs):
            t = 0.22 + 0.56 * i / (n_ribs - 1)
            top = front * (1 - t) + back * t + up * bh * 0.3 + [bw * 0.12, 0, 0]
            out = top + [bw * 0.38, -bh * 0.3, 3]
            low = front * (1 - t) + back * t - up * bh * 0.42 + [bw * 0.12, 0, 5]
            bone(g, f"rib{i}a", F, top, out, 2.2)
            bone(g, f"rib{i}b", F, out, low, 2.2)
        bone(g, "keel", F, front * 0.85 + back * 0.15 - up * bh * 0.5, front * 0.25 + back * 0.75 - up * bh * 0.45, 3,
             "bone_dark")
        if rot == "carrion":
            egg(g, "breast", F, front - up * 4 + ax * 2 + [0, -2, 0], front * 0.5 + back * 0.5 - up * 6, bw * 0.7,
                bh * 0.6, C["breast"], up=up)
    else:
        # one egg; the breast is the same mass (its colour is texture), not a drum stuck on the front
        egg(g, "body", F, front, back, bw, bh, C["body"], up=up, front=0.66, back=0.72)
    # --- legs: a feathered drumstick, a thick scaled shank, a spur, three toes forward and one back -----------------
    lw = 6 * P["leg"]
    for sd in (-1, 1):
        hip = np.array([sd * bw * 0.3, hip_y + 8, 6])
        hock = np.array([sd * bw * 0.33, hip_y - 6 * ll, 10])
        foot = np.array([sd * bw * 0.34, 2.5, 6])
        bare = rot in ("half",) and sd > 0 or rot == "carrion"
        if not bare:
            prism(g, f"thigh{sd}", F, hip, hock + [0, 2, 0], 12 * P["leg"], 13 * P["leg"], C["thigh"], up=(0, 0, 1))
        else:
            bone(g, f"femur{sd}", F, hip, hock, 3.4)
        bone(g, f"shank{sd}", F, hock, foot, lw if not bare else lw * 0.6, C["leg"] if not bare else "bone")
        spur_at = foot + (hock - foot) * 0.3
        bone(g, f"spur{sd}", F, spur_at, spur_at + [0, -1.5, 6 * P["leg"]], 2.2, "bone")
        for t, a in enumerate((-22, 0, 22)):
            d = np.array([math.sin(math.radians(a)) * sd * -1, 0, -math.cos(math.radians(a))])
            L = 14 * P["leg"] * (1.0 if t == 1 else 0.85)
            bone(g, f"toe{sd}{t}", F, foot, foot + d * L + [0, -2, 0], 3.2 * min(P["leg"], 1.2), C["leg"])
        bone(g, f"toeb{sd}", F, foot, foot + [0, -2, 7], 3, C["leg"])
    # --- the wings ---------------------------------------------------------------------------------------------------
    shoulder = front + up * bh * 0.28 - ax * 6
    for sd in (-1, 1):
        sh = shoulder + [sd * bw * 0.45, 0, 0]
        stripped = (rot == "ragged" and sd < 0) or (rot == "half" and sd > 0)
        if wings == "fold":
            tipw = back + up * 2 + [sd * bw * 0.46, 0, 6]
            if stripped:
                bone(g, f"humerus{sd}", F, sh, sh + (tipw - sh) * 0.45, 3)
                bone(g, f"ulna{sd}", F, sh + (tipw - sh) * 0.45, tipw, 2.4)
                continue
            n = np.array([sd, 0.0, 0.0])
            prism(g, f"wing{sd}", F, sh, tipw, 5, bh * 0.62, C["wing"], up=up)
            prism(g, f"bow{sd}", F, sh + up * 3, sh + (tipw - sh) * 0.5 + up * 4, 5.6, bh * 0.26, C["bow"], up=up)
            for k in range(3):
                feather(g, f"prim{sd}{k}", F, tipw - up * (k * 3.5) - (tipw - sh) * 0.15,
                        tipw + _n(tipw - sh) * 12 - up * (2 + k * 3.5), 6, n, C["primary"], C["bar"])
        else:
            # spread to fly: arm, forearm and hand, secondaries along the forearm, primaries fanning off the hand
            el = sh + np.array([sd * 22, 4, 2])
            wr = el + np.array([sd * 24, 2, -4])
            hand = wr + np.array([sd * 18, -3, 2])
            ragged = rot is not None
            if stripped or rot == "carrion":
                bone(g, f"humerus{sd}", F, sh, el, 3.4)
                bone(g, f"ulna{sd}", F, el, wr, 2.8)
                bone(g, f"radius{sd}", F, el + [0, -2.2, 1], wr + [0, -2.2, 1], 1.8, "bone_dark")
                bone(g, f"hand{sd}", F, wr, hand, 2.6)
            if not stripped:
                prism(g, f"arm{sd}", F, sh, el, 8, 4, C["wing"], up=(0, 0, 1)) if rot != "carrion" else None
                prism(g, f"forearm{sd}", F, el, wr, 7, 3.5, C["wing"], up=(0, 0, 1)) if rot != "carrion" else None
                for k in range(7):
                    if ragged and k in ((1, 4) if rot != "carrion" else (0, 2, 3, 5)):
                        continue
                    t = k / 6
                    base = sh + (el - sh) * min(1, t * 2) if t < 0.5 else el + (wr - el) * (t - 0.5) * 2
                    L = 18 + 6 * t
                    feather(g, f"sec{sd}{k}", F, base, base + np.array([sd * 2, -3, L]), 7, (0, 1, 0), C["wing"],
                            C["bar"])
                for k in range(5):
                    if ragged and k in ((2,) if rot != "carrion" else (1, 3)):
                        continue
                    t = k / 4
                    base = wr + (hand - wr) * t
                    ang = math.radians(40 + 50 * t)
                    L = 24 + 8 * t
                    d = np.array([sd * math.sin(ang), -0.15, math.cos(ang)]) * L
                    feather(g, f"pri{sd}{k}", F, base, base + d, 6, (0, 1, 0), C["primary"], C["bar"])
            elif stripped:
                for k, t in enumerate((0.3, 0.8)):
                    base = wr + (hand - wr) * t
                    feather(g, f"left{sd}{k}", F, base, base + np.array([sd * 6, -3, 22]), 6, (0, 1, 0), C["primary"])
    # --- the neck: an S, thickening into the hackle cape --------------------------------------------------------------
    nk = P["neck"]
    n0 = shoulder + ax * 2 + up * 2
    if rot == "carrion":
        n1 = n0 + np.array([0, 8, -10]) * nk
        n2 = n1 + np.array([0, 2, -14]) * nk
        hb = n2 + np.array([0, -4, -6]) * nk
    else:
        n1 = n0 + np.array([0, 14, -3]) * nk
        n2 = n1 + np.array([0, 9, -6]) * nk
        hb = n2 + np.array([0, 3, -5])
    bare_neck = rot in ("half", "carrion")
    if bare_neck:
        for k, (a, b) in enumerate(((n0, n1), (n1, n2), (n2, hb))):
            for j in range(3):
                p = a + (b - a) * (j + 0.5) / 3
                prism(g, f"vert{k}{j}", F, p - _n(b - a) * 1.6, p + _n(b - a) * 1.6, 5, 5, "bone")
        if rot == "half":
            prism(g, "neck_l1", F, n0 + [-3, 0, 0], n1 + [-3, 0, 0], 8, 12, C["hackle"], up=(0, 0, 1))
    else:
        prism(g, "neck1", F, n0, n1, 13 * nk, 14 * nk, C["hackle"], up=(0, 0, 1))
        prism(g, "neck2", F, n1 - _n(n1 - n0) * 2, n2, 11 * nk, 12 * nk, C["hackle"], up=(0, 0, 1))
    # the hackle cape: pointed feather planes from high on the neck, flaring over the shoulders
    cape = P["cape"]
    ring = n1 * 0.6 + n2 * 0.4
    count = 12
    for layer, (rb, rt, drop, width, yoff) in enumerate(((5, 17, 24, 11, 4), (4, 11, 15, 8, 9))):
        for k in range(count - 2 * layer):
            a = math.radians(-160 + k * 320 / (count - 2 * layer - 1))
            if rot == "ragged" and k in (2, 7):
                continue
            if rot == "half" and math.sin(a) > 0.1:
                continue
            if rot == "carrion" and k % 2:
                continue
            out = np.array([math.sin(a), 0, math.cos(a)])
            base = ring + out * rb + [0, yoff, 0]
            tipp = ring + out * (rt * cape) + np.array([0, yoff - drop * cape, 3 * cape])
            feather(g, f"hackle{layer}_{k}", F, base, tipp, width * cape, out, C["hackle"])
    # --- the head: small, the beak hooked, the three-tooth comb (the countdown), wattles ----------------------------
    head_down = rot == "carrion"
    Fh = sub(F, hb + np.array([0, 4, -3]), rx(-25 if head_down else 8))
    skull = rot in ("half",)
    if skull:
        lc(g, "head_l", Fh, (-2.5, 0, 0), (5, 10, 12), C["hackle"])
        lc(g, "skull", Fh, (2.5, 0, 0.2), (5, 9.6, 11.6), "bone")
    elif rot == "carrion":
        lc(g, "skull", Fh, (0, 0, 0), (9, 9, 12), "bone")
    else:
        lc(g, "head", Fh, (0, 0, 0), (10, 10, 12), C["hackle"])
    for sd in (-1, 1):
        if not (skull and sd > 0) and rot != "carrion":
            lc(g, f"face{sd}", Fh, (sd * 5.1, -0.5, -3), (0.4, 5, 6), C["wattle"])
            lc(g, f"lobe{sd}", Fh, (sd * 5.15, -3.5, 1), (0.4, 3, 3), "earlobe")
        lc(g, f"eye{sd}", Fh, (sd * 5.25, 1, -3.5), (0.4, 1.6, 1.6), "eye" if rot is None else "voidglow")
    Fb = sub(Fh, (0, -0.5, -6), rx(-12))
    lc(g, "beak", Fb, (0, 0.8, -3.4), (5, 3.4, 7), C["beak"])
    lc(g, "beak_hook", Fb, (0, -0.3, -7.4), (3.2, 3, 2.4), C["beak"], rx(-30))
    lc(g, "beak_lo", Fb, (0, -1.4, -2.8), (4.2, 1.6, 5.4), C["beak"])
    if rot != "carrion":
        for sd in (-1, 1):
            if skull and sd > 0:
                continue
            lc(g, f"wattle{sd}", Fh, (sd * 1.4, -8.5, -6), (2.4, 7.5, 4.5), C["wattle"], rx(8))
    # a single comb: one solid blade over the skull, three broad points along its top (the countdown's teeth)
    lc(g, "comb_base", Fh, (0, 7.5, 0.5), (2.6, 5, 14), C["comb"])
    for k, (z, h, w) in enumerate(((-4.6, 6, 5.4), (0, 8, 5.8), (4.6, 5.4, 5.4))):
        lc(g, f"tooth{k}", Fh, (0, 9.6 + h / 2 - 1, z), (2.6, h, w), "comb_lit" if k < lit else C["comb"],
           rx(-14 + k * 14))
    # --- the saddle and the tail: sickles rise over the back and arc down behind; lesser sickles and coverts ---------
    rump = back + up * bh * 0.32
    for k in range(5):
        x = (k - 2) * 4.5
        if rot and k in (1, 4):
            continue
        feather(g, f"saddle{k}", F, rump - ax * 10 + [x, 4, 0], rump + [x * 1.3, -12, 10], 7, (0, 1, 0.4), C["saddle"])
    T = P["tail"]
    rise = P["tail_rise"]
    tb = rump + up * 2
    if rot == "carrion":
        for k in range(3):
            x = (k - 1) * 5
            curve(g, f"droop{k}", F, arc_points(tb + [x, 0, 0], 30 * T, -10, -70, 3, side=x * 0.8), (6, 5, 4),
                  (1, 0, 0), C["sickle"], C["tip"])
    else:
        for k in range(5):                                           # main tail: a high, full fan behind the sickles
            x = (k - 2) * 3.5
            ang = math.radians(50 + (k - 2) * 6)
            L = (38 - abs(k - 2) * 3) * T
            feather(g, f"tail{k}", F, tb + [x, 0, 0], tb + np.array([x * 2.2, math.sin(ang) * L * rise + 4,
                                                                      math.cos(ang) * L]), 11, (1, 0, 0), C["tail"])
        n_s = P["sickles"]
        for side in (-1, 1):
            for k in range(n_s):
                if rot == "ragged" and side > 0 and k == 0:
                    continue
                # the inner sickles rise highest and fall furthest; each outer one lower, shorter and a little out
                x = side * (1.5 + 3 * k)
                L = (66 - 12 * k) * T
                steps = 5 if not (rot and k == n_s - 1) else 2
                pts = arc_points(tb + [x, 4 - 3 * k, -2 + 2 * k], L, (80 - 12 * k) * rise + 6, -80 + 8 * k, steps,
                                 side=side * (2 + 4 * k))
                curve(g, f"sickle{side}{k}", F, pts, (10, 10, 9, 8, 6)[:steps], (1, 0, 0), C["sickle"], C["tip"])
            for k in range(3):                                       # lesser sickles fill the fountain underneath
                x = side * (3 + 3 * k)
                pts = arc_points(tb + [x, -2 - 2 * k, 2], (40 - 5 * k) * T, 46 - 8 * k, -76, 3, side=side * (2 + 3 * k))
                curve(g, f"lesser{side}{k}", F, pts, (9, 8, 6), (1, 0, 0), C["sickle"], C["tip"])
    return {"seat": world(F, back * 0.55 + front * 0.45 + up * bh * 0.5 + np.array([0, 1, 0])), "body_up": F[1] @ Rb}


# ==== the hen (phase 1) =================================================================================================

def hen(g, take="A", at=(0, 0, 0), yaw=0.0):
    """Returns the saddle point and the body's rotation (for seating the Rider)."""
    F = frame(at, ry(yaw), 5.0 if take != "B" else 1.0)
    if take in ("A", "C"):
        deep = 1.25 if take == "C" else 1.0
        Fb = sub(F, (0, 5, 0))
        y0 = 0 if take == "A" else -1.4
        # vanilla's body box, its long edges chamfered (four plates), a little deeper in C
        lb(g, "body", Fb, (-3, y0, -4), (3, 6, 4), "feather")
        for sy, sx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            cy = 6 if sy > 0 else y0
            fbox(g, f"edge{sy}{sx}", world(Fb, (sx * 3 - sx * 0.2, cy - sy * 0.2, 0)), F[1][:, 2],
                 F[1] @ _n([sx, sy, 0]), (8 * 5, 0.5 * 5, 0.9 * 5), "feather2")
        # Mojang's cold-chicken additions: the tail fin (a plane) and a head ruff, here as a fan of three
        # a small tail fan rising off the rump, three pointed feather planes (Mojang's fin, made a tuft)
        for k, (x, a) in enumerate(((-1.0, -14), (0, 0), (1.0, 14))):
            Ft = sub(Fb, (x, 5.2, 3.4), ry(a) @ rx(-48))
            L = 3.2 if k == 1 else 2.6
            lb(g, f"tailfin{k}", Ft, (-0.08, -0.6, 0), (0.08, 0.6, L * 0.65), "feather")
            lb(g, f"tailtip{k}", Ft, (-0.08, -0.3, L * 0.6), (0.08, 0.3, L), "feather2")
        Fh = sub(Fb, (0, 4, -3.5))
        lb(g, "head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
        lb(g, "ruff", Fh, (-3, -0.5, -2.2), (3, 2.5, 1.8), "feather3")
        lb(g, "bill", Fh, (-2, 2, -4.5), (2, 4, -2.5), "beak")
        lb(g, "wattle", Fh, (-1, 0, -3.5), (1, 2, -2.5), "wattle")
        for sd in (-1, 1):
            lb(g, f"eye{sd}", Fh, (sd * 1.0, 4, -2.56), (sd * 2.0, 5, -2.5), "eye")
        for k, h in enumerate((1.4, 2.0, 1.4)):
            lb(g, f"comb{k}", Fh, (-0.4, 6, -2.2 + k * 0.9), (0.4, 6 + h, -1.5 + k * 0.9), "comb")
        lb(g, "binding", Fh, (-2.25, 1.0, -2.75), (2.25, 1.4, 0.75), "bind")
        # wings: vanilla's box, then two layered feather planes (coverts, primaries) fanning back
        for sd in (-1, 1):
            Fw = sub(Fb, (sd * 3, 6, -3))
            x0, x1 = (0, 1) if sd > 0 else (-1, 0)
            lb(g, f"wing{sd}", Fw, (x0, -4, 0), (x1, 0, 6), "feather")
            lb(g, f"primaries{sd}", Fw, (x0 + sd * 0.05, -4.2, 3), (x1 - sd * 0.05, -1.2, 8.2), "feather2")
        # legs: vanilla's leg made a real leg: thicker, a hock, three toes and a back toe
        legw = 1.7 if take == "A" else 2.3
        for sd in (-1, 1):
            Fl = sub(F, (sd * 1.5, 5, -0.5))
            lb(g, f"thighfluff{sd}", Fl, (-1.1 * legw, -0.6, -1.1), (1.1 * legw, 0.6, 1.1), "feather3")
            lb(g, f"leg{sd}", Fl, (-0.45 * legw, -4.6, -0.45 * legw), (0.45 * legw, 0, 0.45 * legw), "leg")
            for t, a in enumerate((-24, 0, 24)):
                Ft = sub(Fl, (0, -4.7, 0), ry(-a * sd))
                lb(g, f"toe{sd}{t}", Ft, (-0.3 * legw, -0.3, -2.8 * legw), (0.3 * legw, 0.25, 0.2), "leg")
            lb(g, f"heel{sd}", Fl, (-0.3, -5, 0), (0.3, -4.55, 1.3), "leg")
        if take == "C":
            for sd in (-1, 1):
                Fc = sub(Fh, (sd * 2.2, 0.5, -0.8), rz(sd * 14))
                lb(g, f"cape{sd}", Fc, (-0.15, -3.2, -1.8), (0.15, 0.5, 2.6), "feather3")
        lb(g, "saddle", Fb, (-2.4, 6, -1.2), (2.4, 6.4, 1.6), "leather")
        lb(g, "cloth", Fb, (-3.1, 5.9, -1.6), (3.1, 6.0, 2.0), "cloth")
        return world(Fb, (0, 6.5, 0.2)), F[1]
    # B: vanilla's head at 4x (exact) on a plump hen
    s = 4.0
    tilt = 14
    Rb = rx(tilt)
    cen = np.array([0, 46, 6])
    ax = Rb @ np.array([0, 0, -1.0])
    up = Rb @ np.array([0, 1.0, 0])
    front, back = cen + ax * 22, cen - ax * 20
    egg(g, "body", F, front, back, 36, 34, "feather", up=up, front=0.8, back=0.78)
    egg(g, "breast", F, front - up * 6 + ax * 2, cen - up * 6, 32, 28, "feather", up=up)
    Fh = frame(np.array(at) + np.array([0, 48, -26]), ry(yaw), s)
    lb(g, "head", Fh, (-2, 0, -1.5), (2, 6, 1.5), "feather")
    lb(g, "bill", Fh, (-2, 2, -3.5), (2, 4, -1.5), "beak")
    lb(g, "wattle", Fh, (-1, 0, -2.5), (1, 2, -1.5), "wattle")
    for sd in (-1, 1):
        lb(g, f"eye{sd}", Fh, (sd * 1.0, 4, -1.56), (sd * 2.0, 5, -1.5), "eye")
    for k, h in enumerate((1.4, 2.0, 1.4)):
        lb(g, f"comb{k}", Fh, (-0.4, 6, -1.3 + k * 0.9), (0.4, 6 + h, -0.6 + k * 0.9), "comb")
    lb(g, "binding", Fh, (-2.25, 0.4, -1.75), (2.25, 0.8, 1.75), "bind")
    for k in range(7):                                    # a short ruff where head meets body
        a = math.radians(-150 + k * 50)
        out = np.array([math.sin(a), 0, math.cos(a)])
        base = np.array([0, 52, -22]) + out * 6
        feather(g, f"ruff{k}", F, base + [0, 4, 0], base + out * 7 + [0, -9, 3], 9, out, "feather3")
    for sd in (-1, 1):                                    # wings folded along the body, primaries past the tail
        sh = front + up * 8 + np.array([sd * 17, 0, 6])
        tp = back + up * 6 + np.array([sd * 17, 0, 0])
        prism(g, f"wing{sd}", F, sh, tp, 5, 18, "feather", up=up)
        for k in range(3):
            feather(g, f"prim{sd}{k}", F, tp - up * k * 3, tp + _n(tp - sh) * 10 - up * (1 + k * 3), 6,
                    (sd, 0, 0), "feather2")
    for k in range(5):                                    # a small upright tail fan
        x = (k - 2) * 4
        tb = back + up * 6
        feather(g, f"tail{k}", F, tb + [x, 0, 0], tb + np.array([x * 1.6, 22 - abs(k - 2) * 3, 8]), 9, (1, 0, 0),
                "feather")
    for sd in (-1, 1):                                    # thick legs under the centre of mass
        hip = np.array([sd * 9, 32, 8])
        hock = np.array([sd * 10, 22, 8])
        foot = np.array([sd * 10, 2.5, 5])
        prism(g, f"thigh{sd}", F, hip + [0, 6, 0], hock, 13, 13, "feather3", up=(0, 0, 1))
        bone(g, f"shank{sd}", F, hock, foot, 5.5, "leg")
        for t, a in enumerate((-22, 0, 22)):
            d = np.array([math.sin(math.radians(a)) * -sd, 0, -math.cos(math.radians(a))])
            bone(g, f"toe{sd}{t}", F, foot, foot + d * 13 + [0, -2, 0], 3.2, "leg")
        bone(g, f"toeb{sd}", F, foot, foot + [0, -2, 6], 3, "leg")
    seat = cen + up * 18 + np.array([0, 0, 2])
    prism(g, "saddle", F, seat + ax * 8 - up * 2, seat - ax * 8 - up * 2, 22, 3, "leather", up=up)
    prism(g, "cloth", F, seat + ax * 9 - up * 4, seat - ax * 9 - up * 4, 34, 2, "cloth", up=up)
    return world(F, seat + up * 1.5), F[1] @ Rb


# ==== renders ===========================================================================================================

VIEWS = [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
         {"name": "side_flat", "mode": "flat", "camera": "ortho_side", "player": True},
         {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
         {"name": "q_sil", "mode": "silhouette", "camera": "persp", "yaw": 38, "height": 2.6, "player": True},
         {"name": "q_flat", "mode": "flat", "camera": "persp", "yaw": 38, "height": 2.6, "player": True}]


def build(form, take):
    m = Model(f"gallus_r1_{form}_{take}")
    g = m.group("root", (0, 0, 0))
    if form == "hen":
        seat, Rb = hen(g, take)
        G.rider_on(g, "rider", seat, Rb, "A", "couch")
    elif form == "rooster":
        rooster(g, take=take)
    else:
        rot = {"A": "ragged", "B": "half", "C": "carrion"}[take]
        tk = {"A": "A", "B": "A", "C": "C"}[take]
        rooster(g, take=tk, colours=BLACK, rot=rot, wings="spread", at=(0, 18, 0))
    return m


def render(form, take):
    m = build(form, take)
    d = OUT / form / take
    d.mkdir(parents=True, exist_ok=True)
    job = d / "render_job.json"
    views = [dict(v, dist=11, target_z=3.0) if (form == "rotted" and v["camera"] == "persp") else v for v in VIEWS]
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": views,
                               "res": [800, 700], "sky": (0.16, 0.15, 0.19)}), encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    return len(m.cubes)


TITLES = {"hen": ("the hen (phase 1)", {"A": "A refined vanilla", "B": "B vanilla head, hen body",
                                         "C": "C heavy vanilla"}),
          "rooster": ("the rooster (phase 2)", {k: f"{k} {v['title']}" for k, v in ROOSTER_TAKES.items()}),
          "rotted": ("the rotted rooster (phase 3)", {"A": "A ragged", "B": "B half-skeleton", "C": "C carrion"})}


def main(args):
    v2.PALETTE.update(G.DOPPEL)
    v2.PALETTE.update(PALETTE)
    forms = [f for f in ("hen", "rooster", "rotted") if f in args] or ["hen", "rooster", "rotted"]
    jobs = [(f, t) for f in forms for t in "ABC"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        counts = dict(zip(jobs, pool.map(lambda j: render(*j), jobs)))
    tw, th, pad, top, lw = 340, 300, 10, 56, 190
    for f in forms:
        title, names = TITLES[f]
        img = Image.new("RGB", (lw + 5 * (tw + pad), top + 3 * (th + pad) + 30), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Gallus restart, session 1: {title}  (side, side in colour, front, three-quarter, colour)",
                font=sheet._font(24), fill=sheet.INK)
        for r, t in enumerate("ABC"):
            y = top + r * (th + pad)
            dr.text((pad, y + th // 2 - 20), f"{names[t]}\n{counts[(f, t)]} elements", font=sheet._font(17),
                    fill=sheet.INK)
            for c, v in enumerate(VIEWS):
                img.paste(sheet._tile(OUT / f / t / f"{v['name']}.png", tw, th), (lw + c * (tw + pad), y))
        img.save(OUT / f"{f}.png")
    print(counts)


if __name__ == "__main__":
    main(sys.argv[1:])
