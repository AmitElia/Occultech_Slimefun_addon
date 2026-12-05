"""Gallus, the Ancestor (model 1 of 4), session 2: design lock (plan: docs/art/bosses/gallus/ancestor/plan.md).

Session 1's take A, the Rex, rebuilt as one rig, `occultech_gallus_ancestor`, with the fixes the session-1 review
listed: one egg-shaped torso instead of stacked slabs, drumstick thighs that grow out of the body's sides (a pear from
the front), a real bird's Z-leg, a tail that curves up into a rooster's sickle feathers, the eggshell hat, the Rider
sitting up on the shoulders where he can be seen, and his picture sign.

Bones (pivots inside the joints), the bind pose is the stance between clips:
- `body` at the hips: torso, belly, saddle.
  - `neck` > `hi_head` (with `jaw`, the lower bill and wattle, and `hat`, the eggshell that comes off at the first big
    hit); the reins' front half rides on `hi_head`.
  - `arm_<side>`: the tiny arms, one bone each.
  - `tail0` > `tail1` > `tail2` > `tail_fan`.
  - `rider` (the seat) > `rider_head`, `rider_arm_left` > `rider_sign` (hidden until a tell), `rider_arm_right`
    (the club).
- `thigh_<side>` > `shin_<side>` > `foot_<side>` off the root, so the feet stay planted while the body moves.

A second, small model is the arrival prop: `occultech_gallus_fossil_egg`, an amber egg in two halves.

Model units: 16 = one block, y up, facing -z, the right side is +x. Cube sizes are whole texels.
Run from tools/art: python bosses/ancestor_s2.py
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model, add_hitbox  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import limb, fbox  # noqa: E402
from bosses.dread_s2 import subtree_up  # noqa: E402
from bosses.gallus_concepts import frame, lb, lc, sub, world, rx, ry, rz, dirv  # noqa: E402
from bosses.gallus_r1 import prism, feather, curve  # noqa: E402
from bosses import ancestor_s1 as s1  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s2_design"
NAME = "occultech_gallus_ancestor"
EGG = "occultech_gallus_fossil_egg"
F0 = frame((0, 0, 0))
SIDES = {-1: "left", 1: "right"}
PALETTE = dict(s1.PALETTE, shell=(226, 196, 158), shell_dk=(196, 160, 120), shell_in=(250, 244, 226), amber=(222, 134, 34),
               amber_dk=(168, 86, 22), wood=(170, 120, 70), sign=(226, 206, 160), sickle=(70, 74, 84),
               sickle2=(98, 104, 116), hitbox=(220, 60, 60))

# the joints (bind pose)
HIP = np.array([0, 86, 8.0])
NECK = np.array([0, 112, -34.0])
HEAD = np.array([0, 112, -58.0])          # the bottom of the head box at its back third
SEAT = np.array([0, 128, -16.0])
TAIL = [np.array(p, float) for p in ((0, 104, 40), (0, 100, 70), (0, 99, 96), (0, 112, 122))]
LEG = {sd: [np.array(p, float) for p in ((sd * 25, 86, 8), (sd * 29, 50, -12), (sd * 28, 22, 14), (sd * 28, 6, 2))]
       for sd in (-1, 1)}
ARM = {sd: [np.array(p, float) for p in ((sd * 24, 92, -44), (sd * 28, 82, -52), (sd * 27, 79, -61))]
       for sd in (-1, 1)}


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def P(g, name, a, b, w, h, mat, up=(0, 1, 0), cham=0.3):
    prism(g, name, F0, a, b, w, h, mat, up, cham)


def egg(g, name, a, b, w, h, mat, up=(0, 1, 0), caps=(0.62, 0.62)):
    """A rounded mass: a chamfered middle, and at each end a slightly smaller step and a small cap, so the ends read
    round from every side."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    P(g, name + "_mid", a + d * 0.16, b - d * 0.16, w, h, mat, up, cham=0.32)
    P(g, name + "_a1", a + d * 0.05, a + d * 0.2, w * 0.88, h * 0.88, mat, up, cham=0.34)
    P(g, name + "_a2", a, a + d * 0.07, w * caps[0], h * caps[0], mat, up, cham=0.34)
    P(g, name + "_b1", b - d * 0.2, b - d * 0.05, w * 0.88, h * 0.88, mat, up, cham=0.34)
    P(g, name + "_b2", b - d * 0.07, b, w * caps[1], h * caps[1], mat, up, cham=0.34)


# ==== the Rex ===========================================================================================================

# the eggshell hat (frame units: one vanilla texel of the 6x head): a low wide dome sitting level on the crown, wider
# than the head like a cap, and a ragged rim of triangular shards (short over the eyes, long down the sides and back)
HAT_PIVOT = (0.0, 5.7, -1.0)
HAT_TILT = 0.0
HAT_CZ = 0.0
# in texels (the hat's own space: y up from the rim, the head's front at -z): a straight wall, two rings of sloped
# panels (22.5 and 45 degrees, free angles) and a cap, so the shell curves in smooth facets, not stair steps
HAT_W, HAT_D, HAT_WALL = 30, 26, 8
EYE3 = np.eye(3)
# the broken rim: squares turned 45 degrees about the face's normal, half buried in the wall, so each shows as a clean
# triangle hanging below it. Per face: (where along it -1..1, the square's side in texels)
HAT_TEETH = {"front": ((-0.9, 6), (-0.05, 5), (0.85, 6)), "back": ((-0.85, 8), (0.05, 10), (0.9, 7)),
             "left": ((-0.8, 9), (0.6, 10)), "right": ((-0.7, 10), (0.75, 8))}


# the dome: the fossil egg's own top half at the hat's size, (bottom, top, width, depth) in texels; chamfered masses
HAT_MASSES = ((0.0, 9.0, 30, 26), (8.5, 14.5, 25, 21), (14.0, 18.5, 16, 14))
HAT_CHAM = 0.2


def hat_dome(g, F, cz):
    u = 1 / 6
    for k, (y0, y1, w, d) in enumerate(HAT_MASSES):
        prism(g, f"hat{k}", F, (0, y0 * u, cz), (0, y1 * u, cz), w * u, d * u, "shell", up=(0, 0, 1),
              cham=(HAT_CHAM, 0.3, 0.38)[k])


def hat_rim(g, F, cz):
    """The broken rim's teeth: 1-texel squares turned 45 degrees, centred on the wall's bottom edge just inside its
    face, so the top half is buried and the bottom half hangs as a triangle; their slanted edges are painted as the
    pale inside of the shell."""
    u = 1 / 6
    W, D = HAT_W, HAT_D
    n_ = 0
    for face, teeth in HAT_TEETH.items():
        for at, side in teeth:
            ch = HAT_CHAM * min(W, D)
            if face in ("front", "back"):
                z = (-1 if face == "front" else 1) * (D / 2 - 1.0)
                c, size, R = (at * (W / 2 - ch - side * 0.35), 0, z), (side, side, 1), rz(45)
            else:
                x = (-1 if face == "left" else 1) * (W / 2 - 1.0)
                c, size, R = (x, 0, at * (D / 2 - ch - side * 0.35)), (1, side, side), rx(45)
            lc(g, f"hat_tooth{n_}", F, np.array(c, float) * u + np.array([0, 0, cz]), np.array(size, float) * u,
               "shell", R)
            n_ += 1


def build_rex(m):
    root = m.group("ancestor", (0, 0, 0))
    B = {"body": root.group("body", tuple(HIP))}
    body = B["body"]
    # the torso: one egg, tipped up toward the chest, a lighter belly under it, a deep breast in front
    # each slant of the underline is one rotated mass: the breast tips down to the belly, the rump tips up to the tail
    P(body, "torso", (0, 100, 40), (0, 106, -30), 62, 56, "feather", cham=0.34)
    P(body, "breast", (0, 106, -20), (0, 94, -46), 54, 46, "feather", cham=0.36)
    P(body, "belly", (0, 82, 20), (0, 84, -28), 50, 26, "belly", cham=0.36)
    P(body, "rump", (0, 92, 36), (0, 106, 54), 46, 40, "feather", cham=0.36)
    # the saddle: a pelt blanket over the shoulders, its corners hanging
    fbox(body, "saddle", (0, 131, -16), (0, 0.05, -1), (0, 1, 0), (26, 3, 38), "pelt")
    for sd in (-1, 1):
        fbox(body, f"saddle_flap{sd}", (sd * 20, 124, -16), (0, 0, -1), (sd * 0.5, 1, 0), (22, 3, 12), "pelt")

    # the neck: short and thick, an S that sets the big head forward, a cape of feathers round its base
    B["neck"] = body.group("neck", tuple(NECK))
    s1.chain(B["neck"], "neck", [(0, 136, -26), (0, 142, -40), (0, 144, -52)], [38, 32], [36, 30], "feather",
             flush=True)
    s1.hackle(B["neck"], "hackle", (0, 122, -34), 18, 7, 30, 13, down=0.8, spread=170)

    # the head: vanilla's chicken head at 6x, the eggshell hat cocked on it, the crest poking out of a hole on top
    s = 6
    Fh = frame(HEAD, rx(-4), s)
    B["hi_head"] = B["neck"].group("hi_head", tuple(HEAD))
    hd = B["hi_head"]
    lb(hd, "head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
    lb(hd, "bill_up", sub(Fh, (0, 3, -2.5), rx(6)), (-2, 0, -2), (2, 1, 0), "beak")
    hinge = world(Fh, (0, 3, -2.5))
    B["jaw"] = hd.group("jaw", tuple(hinge))
    Fj = sub(Fh, (0, 3, -2.5), rx(-16))
    lb(B["jaw"], "bill_lo", Fj, (-2, -1, -2), (2, 0, 0), "beak")
    lb(B["jaw"], "wattle", Fj, (-1, -3, -1.2), (1, -1, 0.8), "wattle")
    # the eyes are vanilla's, painted on the head (session 4)
    crown = world(Fh, (0.1, 9.3, 0.2))          # out of the hole in the top of the hat
    R = Fh[1]
    for k, (a, L) in enumerate(((-28, 3.0), (2, 3.6), (30, 2.8))):
        d = R @ np.array([math.sin(math.radians(a)) * 0.5, 1.0, 0.35])
        feather(hd, f"crest{k}", F0, crown - d * 6, crown + _n(d) * s * L, s * 1.1, R @ np.array([1.0, 0, 0]),
                "comb", "comb", thick=1)
    # the hat: the narrow end of the egg's shell, pushed back on the head like a cap (so the eyes and the pale inside
    # of the front rim show), a tall tapering dome over a ragged broken rim of uneven shards. Revised after session 7:
    # the first hat (a squat box with an even row of teeth) read as a gold crown, not a broken shell.
    B["hat"] = hd.group("hat", tuple(world(Fh, HAT_PIVOT)))
    Fhat = sub(Fh, HAT_PIVOT, rx(HAT_TILT))
    cz = HAT_CZ
    hat_dome(B["hat"], Fhat, cz)
    hat_rim(B["hat"], Fhat, cz)
    # the tiny arms
    for sd, side in SIDES.items():
        sh, el, wr = ARM[sd]
        B[f"arm_{side}"] = body.group(f"arm_{side}", tuple(sh))
        g = B[f"arm_{side}"]
        s1.chain(g, "arm", [sh, el, wr], [8, 6], [8, 6], "skin", up=(0, 0, -1))
        g.box("armfan", tuple(el + np.array([sd * 1, -4, 3])), (1, 10, 6), "feather", rotation=(-22.5, 0, 0))
        for k in (-1, 1):
            g.box(f"finger{k}", tuple(wr + np.array([k * 1.5, -2, -2])), (2, 2, 5), "claw", rotation=(-45, 0, 0))

    # the tail: three bones and the fan; it rises to a rooster's arch of sickle feathers
    pts = [(0, 122, 36), (0, 116, 64), (0, 110, 90), (0, 112, 110), (0, 118, 124)]
    ws, hs = [42, 30, 20, 13], [40, 28, 19, 12]
    parent = body
    for k in range(3):
        B[f"tail{k}"] = parent.group(f"tail{k}", tuple(TAIL[k]))
        parent = B[f"tail{k}"]
    B["tail_fan"] = parent.group("tail_fan", tuple(TAIL[3]))
    for k in range(4):
        s1.chain(B[f"tail{min(k, 2)}"], f"tail{k}_", [pts[k], pts[k + 1]], [ws[k]], [hs[k]], "skin", flush=True)
    end = np.array([0, 112, 124.0])
    fan = B["tail_fan"]
    for k, (x, h, L) in enumerate(((-0.55, 1.0, 34), (-0.25, 1.25, 42), (0.0, 1.4, 48), (0.25, 1.25, 42),
                                   (0.55, 1.0, 34))):
        mat = "sickle" if k % 2 == 0 else "sickle2"
        base = end + np.array([x * 10, 0, 0])
        mid = base + _n((x, h, 0.55)) * L * 0.55
        tip = mid + _n((x * 0.7, -0.1, 1.0)) * L * 0.55 + np.array([0, -10, 0])
        nrm = np.cross(_n(mid - base), np.array([1.0, 0, 0])) if abs(x) < 0.1 else np.array([1.0, 0, -x])
        curve(fan, f"sickle{k}", F0, [base, mid, tip], [12, 10], (1.0, 0, 0) if abs(x) < 0.3 else nrm, mat, mat)
    s1.fan(fan, "covert", end, [(0.6, 0.5, 1), (-0.6, 0.5, 1), (0, 0.4, 1)], 22, 11, "feather", (1, 0, 0))

    # the legs: a drumstick thigh grown out of the body's side, a bird's Z (knee forward, hock back), big orange feet
    for sd, side in SIDES.items():
        hip, knee, hock, ball = LEG[sd]
        B[f"thigh_{side}"] = root.group(f"thigh_{side}", tuple(hip))
        B[f"shin_{side}"] = B[f"thigh_{side}"].group(f"shin_{side}", tuple(knee))
        B[f"foot_{side}"] = B[f"shin_{side}"].group(f"foot_{side}", tuple(hock))
        th, sh, ft = B[f"thigh_{side}"], B[f"shin_{side}"], B[f"foot_{side}"]
        # the drumstick: a round top sunk into the body's side, tapering to the knee, feather trousers at its hem
        P(th, "thigh", hip + np.array([sd * 2, 12, 12]), hip + (knee - hip) * 0.62, 30, 38, "feather",
          up=(0, 0, -1), cham=0.36)
        P(th, "thigh_lo", hip + (knee - hip) * 0.5, knee + np.array([0, 2, 0]), 20, 22, "feather", up=(0, 0, -1),
          cham=0.36)
        hem = hip + (knee - hip) * 0.6
        s1.fan(th, "trouser", hem, [(sd * 0.35, -1, 0.5), (sd * 0.45, -1, 0.0), (sd * 0.35, -1, -0.5)], 16, 12,
               "feather", (1, 0, 0))
        s1.chain(sh, "shin", [knee, (knee + hock) / 2, hock], [16, 13], [16, 13], "skin", up=(0, 0, -1))
        P(ft, "meta", hock, ball, 11, 11, "leg", up=(0, 0, -1))
        # toes: one box each, splayed at BetterModel's free angles (session 3: 48 cubes a foot down to 8)
        toe_L, toe_w = 22, 7
        for k, a in enumerate((22.5, 0, -22.5)):
            d = ry(a) @ np.array([0, 0, -1.0])
            base = np.array([ball[0], 0, ball[2]])
            th_ = 7 if k == 1 else 6                    # the middle toe a texel higher: no shared top faces
            ft.box(f"toe{k}", tuple(base + d * toe_L / 2 + np.array([0, th_ / 2 + (0 if k == 1 else 0.5), 0])), (toe_w, th_, toe_L), "leg",
                   rotation=(0, a, 0))
            ft.box(f"claw{k}", tuple(base + d * (toe_L + 2) + np.array([0, 2, 0])), (5, 4, 6), "claw",
                   rotation=(0, a, 0))
        ft.box("heel", (ball[0], 2.5, ball[2] + 6), (6, 5, 10), "leg")

    # the Rider
    hand = caveman(B, body, SEAT, R=3, lean=8)
    # the reins: the back half in his fist, the front half tied round the beak; they meet in the air
    meet = (hand + world(Fh, (0, 3.4, -3.4))) / 2 + np.array([0, -6, 0])
    limb(B["rider_arm_left"], "rein_back", hand, meet, 1, 1, "vine", extra=1)
    for sd in (-1, 1):
        limb(hd, f"rein_front{sd}", world(Fh, (sd * 2.05, 3.4, -3.6)), meet, 1, 1, "vine", extra=1)
    return B


def caveman(B, parent, seat, R=3, lean=0.0):
    """The stone-age Rider: vanilla's baby zombie (head 6, torso 4 x 6 x 2, limbs 2 x 6 x 2) at R astride the
    shoulders; a pelt tunic with a zigzag hem and one strap, a bone through his topknot, a bone club. Returns the left
    fist (the reins)."""
    F = frame(seat, np.eye(3), R)
    B["rider"] = parent.group("rider", tuple(seat))
    g = B["rider"]
    Fu = sub(F, (0, 0.4, 0), rx(-lean))
    lb(g, "torso", Fu, (-2, 0, -1), (2, 5, 1), "zskin")   # vanilla baby zombie: 4 x 5 x 2
    lb(g, "tunic", Fu, (-2.25, -0.8, -1.25), (2.25, 4.2, 1.25), "pelt")
    for i, x in enumerate((-1.5, 0, 1.5)):                          # the hem's teeth
        lb(g, f"hem{i}", Fu, (x - 0.5, -1.6, -1.25), (x + 0.5, -0.8, 1.25), "pelt")
    S = world(Fu, (-1.2, 5.0, 0))
    fbox(g, "strap", world(Fu, (0.2, 4.6, 0)), Fu[1] @ _n((1, -0.8, 0)), Fu[1] @ np.array([0, 0, 1.0]),
         (6.4 * R, 2.6 * R, 1.1 * R), "pelt")
    for sd in (-1, 1):                                             # legs astride, feet hanging
        H = np.array([sd * 1.0, 0.2, 0])
        d = dirv(55, 50, sd)
        limb(g, f"leg{sd}", world(F, H), world(F, H + d * 4), 2 * R, 2 * R, "zskin", side=F[1][:, 0])
    neck = world(Fu, (0, 5, 0))
    B["rider_head"] = g.group("rider_head", tuple(neck))
    hg = B["rider_head"]
    Fh = sub(Fu, (0, 5, 0), rx(-6))
    lb(hg, "head", Fh, (-3, 0, -3), (3, 6, 3), "zskin")
    lb(hg, "hair", Fh, (-3.3, 5.0, -3.3), (3.3, 6.7, 3.3), "pelt_dark")
    lb(hg, "topknot", Fh, (-1.0, 6.6, -0.6), (1.0, 8.6, 1.4), "pelt_dark")
    lb(hg, "hairbone", Fh, (-4.2, 7.4, 0.0), (4.2, 8.0, 0.8), "bone")
    for sd in (-1, 1):
        lb(hg, f"hairknob{sd}", Fh, (sd * 4.0 - 0.7, 7.0, -0.2), (sd * 4.0 + 0.7, 8.4, 1.0), "bone")
    out = None
    for sd, side, (p, ab) in ((-1, "left", (78, 8)), (1, "right", (160, 28))):
        Sh = np.array([sd * 3.0, 4.4, 0])
        B[f"rider_arm_{side}"] = g.group(f"rider_arm_{side}", tuple(world(Fu, Sh)))
        ag = B[f"rider_arm_{side}"]
        d = dirv(p, ab, sd)
        a, h = world(Fu, Sh - d * 0.6), world(Fu, Sh + d * 5)
        limb(ag, "arm", a, h, 2 * R, 2 * R, "zskin", side=Fu[1][:, 0])
        if side == "left":
            out = h
            # the picture sign: a stick and a board, hidden until a tell (the picture is texture)
            B["rider_sign"] = ag.group("rider_sign", tuple(h))
            sg = B["rider_sign"]
            sg.visible = False
            up = np.array([0, 1.0, 0])
            limb(sg, "stick", h - up * 2, h + up * 9 * R, 1.2 * R, 1.2 * R, "wood")
            fbox(sg, "board", h + up * (9 * R + 4) + np.array([0, 0, -1.5]), (1, 0, 0), (0, 1, 0),
                 (8 * R, 6.67 * R, 1), "sign")
        else:
            dd = Fu[1] @ d
            cd = _n(dd + np.array([0, 0.4, 0.45]))
            limb(ag, "club", h - cd * 2, h + cd * 7 * R, 1.34 * R, 1.34 * R, "bone")
            P(ag, "clubknob", h + cd * 5.5 * R, h + cd * 9 * R, 3.67 * R, 3.67 * R, "bone", up=(0, 0, 1))
    return out


# ==== the fossil egg (the arrival prop) ================================================================================

def build_egg(m):
    """An amber egg, 5.5 blocks tall, cracked round its middle: the top half flies off, the bottom stays in the
    circle until the arrival ends."""
    root = m.group("egg", (0, 0, 0))
    base = root.group("shell_base", (0, 0, 0))
    top = root.group("shell_top", (0, 46, 0))
    up = (0, 0, 1)
    P(base, "foot", (0, 0, 0), (0, 8, 0), 44, 44, "amber_dk", up, cham=0.34)
    P(base, "low", (0, 6, 0), (0, 20, 0), 62, 62, "amber", up, cham=0.34)
    P(base, "belly", (0, 18, 0), (0, 44, 0), 70, 70, "amber", up, cham=0.32)
    P(top, "shoulder", (0, 44, 0), (0, 64, 0), 66, 66, "amber", up, cham=0.32)
    P(top, "crown", (0, 62, 0), (0, 78, 0), 52, 52, "amber", up, cham=0.34)
    P(top, "tip", (0, 76, 0), (0, 88, 0), 32, 32, "amber", up, cham=0.36)
    # the crack: teeth of the bottom half bite up into the top, and back
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        out = np.array([math.sin(a), 0, math.cos(a)])
        rim = out * 33.5
        g, y0 = (base, 44) if k % 2 == 0 else (top, 40)
        fbox(g, f"tooth{k}", rim + np.array([0, y0 + 2, 0]), (0, 1, 0), out, (8, 2, 14), "amber")
    # the fossil inside: a shadow of the Ancestor curled up, seen through the amber (texture later)
    return root


# ==== rig tools =========================================================================================================

def snap(m):
    """Whole-texel sizes."""
    for c in m.cubes:
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (lo + hi) / 2
        size = np.maximum(np.round(hi - lo), 1)
        c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()


def bones_of(m):
    return {g.name: g for g in m.groups}


def reset(m):
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
        g.offset = np.zeros(3)
        g.scale = None
        g.shown = g.visible


def apply(m, spec):
    B = bones_of(m)
    reset(m)
    for name, r in spec.get("rot", {}).items():
        B[name].rotation = [float(v) for v in r]
    for name, o in spec.get("off", {}).items():
        B[name].offset = np.array(o, float)
    for name, s in spec.get("scale", {}).items():
        B[name].scale = tuple(s)
    for name in spec.get("show", ()):
        B[name].shown = True


def hidden(g):
    return any(not getattr(x, "shown", x.visible) for x in subtree_up(g))


def boxes(m, ground=True, palette=PALETTE):
    res = []
    for c in m.cubes:
        if hidden(c.group):
            continue
        off = np.zeros(3)
        for g in subtree_up(c.group):
            o = getattr(g, "offset", None)
            if o is not None:
                off = off + o
        corners = c.corners() + off
        res.append({"name": c.name, "mat": c.mat, "color": [v / 255 for v in palette[c.mat][:3]],
                    "corners": corners.tolist()})
    if ground:
        lo = min(min(p[1] for p in b["corners"]) for b in res)
        for b in res:
            b["corners"] = [[p[0], p[1] - lo, p[2]] for p in b["corners"]]
    return res


def legs(l_thigh, l_shin, l_foot, r_thigh, r_shin, r_foot):
    return {"thigh_left": (l_thigh, 0, 0), "shin_left": (l_shin, 0, 0), "foot_left": (l_foot, 0, 0),
            "thigh_right": (r_thigh, 0, 0), "shin_right": (r_shin, 0, 0), "foot_right": (r_foot, 0, 0)}


# The fight's moments: bone rotations from the bind pose (degrees x y z; +x pitches a forward part up and swings a
# hanging part forward), offsets, cartoon squash (pose previews), and hidden bones shown.
POSES = {
    "idle": {},
    "walk": {"rot": dict(legs(28, -30, 10, -22, 8, 14), body=(2, 0, 3), neck=(-4, 4, 0), tail0=(0, -6, 0),
                         tail1=(0, -8, 0), rider=(0, 0, -6))},
    "stomp_tell": {"rot": dict(legs(-6, 0, 0, 58, -64, 30), body=(12, 0, 6), neck=(6, 0, 0), hi_head=(10, 0, 0),
                               arm_left=(40, 0, 0), arm_right=(40, 0, 0), tail0=(-10, 0, 0),
                               rider_arm_left=(-70, 0, 0)),
                   "show": ["rider_sign"]},
    "stomp": {"rot": dict(legs(-24, 30, -10, 22, -6, -16), body=(-8, 0, 0), neck=(-10, 0, 0), hi_head=(-6, 0, 0),
                          tail0=(12, 0, 0), tail1=(10, 0, 0), jaw=(-10, 0, 0)),
              "scale": {"body": (1.08, 0.86, 1.04)}},
    "roar": {"rot": dict(legs(-12, 10, 0, -12, 10, 0), body=(18, 0, 0), neck=(26, 0, 0), hi_head=(18, 0, 0),
                         jaw=(-34, 0, 0), arm_left=(-30, 0, -30), arm_right=(-30, 0, 30), tail0=(-14, 0, 0),
                         tail1=(-8, 0, 0), rider=(-14, 0, 0), rider_head=(-20, 0, 0)),
             "scale": {"body": (1.0, 1.06, 1.0)}},
    "peck": {"rot": dict(legs(30, -22, 0, 18, -10, 0), body=(-22, 0, 0), neck=(-46, 0, 0), hi_head=(-30, 0, 0),
                         jaw=(8, 0, 0), tail0=(20, 0, 0), tail1=(10, 0, 0), rider=(30, 0, 0),
                         rider_arm_right=(-40, 0, 0))},
    "tail_whip": {"rot": dict(legs(10, -6, 0, -10, 6, 0), body=(0, 34, 0), neck=(0, -30, 0), hi_head=(0, -24, 0),
                              tail0=(0, 26, 0), tail1=(0, 30, 0), tail2=(0, 26, 0), tail_fan=(0, 20, 0),
                              rider=(0, -20, 0))},
    "bonk": {"rot": {"rider": (16, 0, 0), "rider_arm_right": (110, 0, 0), "rider_head": (10, 0, 0),
                     "neck": (0, 0, 0), "hi_head": (0, 18, 0)}},
    "hat_off": {"rot": dict(legs(-8, 6, 0, 6, -4, 0), body=(-4, 0, -6), neck=(-8, 0, 10), hi_head=(-10, 0, 24),
                            jaw=(-18, 0, 0), hat=(-40, 0, 70)),
                "off": {"hat": (20, 46, -6)}},
    "dazed": {"rot": dict(legs(70, -120, 60, 70, -120, 60), body=(-10, 0, 8), neck=(-30, 0, 20),
                          hi_head=(-20, 10, 30), jaw=(-20, 0, 0), arm_left=(-20, 0, -40), arm_right=(-20, 0, 40),
                          tail0=(16, 20, 0), tail1=(10, 20, 0), rider=(0, 0, 30), rider_head=(0, 0, 20))},
}
TITLES = {"idle": "idle", "walk": "walk, mid-stride", "stomp_tell": "stomp tell: foot up, the Rider's sign",
          "stomp": "stomp: squash on landing", "roar": "the Roar: rears up, beak wide", "peck": "jackhammer peck",
          "tail_whip": "tail whip", "bonk": "the Rider bonks a climber", "hat_off": "first big hit: the hat flies",
          "dazed": "dazed: the phase change"}
POSE_VIEWS = [
    {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": False},
    {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 5.2, "dist": 25, "target_z": 5.0},
]


def hitbox_bounds():
    """The body and thighs, from the breast to the rump, up to the top of the back (not the neck, head or tail):
    4.5 blocks wide, 8.5 tall, 6.25 long."""
    return (-36.0, 0.0, -48.0), (36.0, 136.0, 52.0)


def parts(m):
    rows = [f"### `{m.name}`", "", "| Bone | Parent | Cubes | Materials |", "|---|---|---|---|"]
    for g in m.groups:
        if g.parent is None or g.parent.name == "root":
            if g.name in ("ancestor", "egg"):
                continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent is not None and g.parent.name not in ("root", "ancestor", "egg") else "-"
        note = " (hidden)" if not g.visible else ""
        rows.append(f"| `{g.name}`{note} | {parent} | {len(cubes)} | {', '.join(mats) or '-'} |")
    return "\n".join(rows)


def render_pose(m, key):
    apply(m, POSES[key])
    v2.run_blender(boxes(m), OUT / "poses" / key, POSE_VIEWS)
    lo = min(min(p[1] for p in b["corners"]) for b in boxes(m, ground=False))
    return key, round(lo / 16, 2)


def main(args):
    v2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    m = Model(NAME)
    build_rex(m)
    snap(m)
    e = Model(EGG)
    build_egg(e)
    snap(e)
    keys = [k for k in POSES if k in args] or list(POSES)
    if "nosheet" not in args:
        reset(m)
        bx = boxes(m, ground=False)
        frm, to = hitbox_bounds()
        hb = [dict(b, color=[v * 0.55 + 0.4 for v in b["color"]]) for b in bx]
        corners = [[x, y, z] for x in (frm[0], to[0]) for y in (frm[1], to[1]) for z in (frm[2], to[2])]
        jobs = [
            (bx, OUT / "bind", [
                {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 34, "height": 5.6, "dist": 21, "target_z": 5.4},
                {"name": "front", "mode": "flat", "camera": "persp", "yaw": -6, "height": 3.4, "dist": 19, "target_z": 4.8,
                 "player": False},
                {"name": "back", "mode": "flat", "camera": "persp", "yaw": 150, "height": 9.0, "dist": 17, "target_z": 5.0,
                 "player": False},
                {"name": "side", "mode": "flat", "camera": "ortho_side"},
                {"name": "eye", "mode": "flat", "camera": "persp", "yaw": 22, "height": 1.62, "dist": 11, "lens": 22,
                 "player": False, "target_z": 4.8},
                {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": -40, "height": 4.4, "dist": 21,
                 "target_z": 4.6}]),
            (hb + [{"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.35, "corners": corners}],
             OUT / "hitbox", [{"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
                              {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}]),
            (boxes(e, ground=False), OUT / "egg", [
                {"name": "whole", "mode": "flat", "camera": "persp", "yaw": 30, "height": 3.0, "dist": 11,
                 "target_z": 2.6},
                {"name": "cracked", "mode": "clay", "camera": "persp", "yaw": 30, "height": 3.0, "dist": 11,
                 "target_z": 2.6}]),
        ]
    else:
        jobs = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(v2.run_blender, *j) for j in jobs[:2]]
        lows = dict(pool.map(lambda k: render_pose(clone(), k), keys))
        for f in futs:
            f.result()
    if jobs:
        apply(e, {"off": {"shell_top": (14, 30, 0)}, "rot": {"shell_top": (0, 0, -40)}})
        v2.run_blender(boxes(e, ground=False), OUT / "egg", [jobs[2][2][1]])
        reset(e)
        v2.run_blender(boxes(e, ground=False), OUT / "egg", [jobs[2][2][0]])
    if "nosheet" in args:
        print(lows)
        return
    reset(m)
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    bb = m.to_bbmodel()
    add_hitbox(bb, *hitbox_bounds())
    (design / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    (design / f"{EGG}.bbmodel").write_text(json.dumps(e.to_bbmodel(), indent=1), encoding="utf-8")
    frm, to = hitbox_bounds()
    stats = dict(m.stats(), model=NAME, hitbox_blocks=[round((t - s) / 16, 2) for s, t in zip(frm, to)],
                 lowest_point_per_pose_blocks=lows, egg=dict(e.stats(), model=EGG))
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text(parts(m) + "\n\n" + parts(e) + "\n", encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def clone():
    """A fresh rig per pose thread (poses set bone state)."""
    m = Model(NAME)
    build_rex(m)
    snap(m)
    return m


def sheets():
    pad, top = 10, 56
    keys = list(POSES)
    tw, th = 330, 270
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 2 * 3 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Ancestor, session 2: key poses (side, front, clay)", font=sheet._font(24),
            fill=sheet.INK)
    for i, key in enumerate(keys):
        c, block = i % 5, i // 5
        for r, v in enumerate(("side", "front", "clay")):
            x, y = pad + c * (tw + pad), top + (block * 3 + r) * (th + 26 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            if r == 2:
                dr.text((x, y + th + 4), TITLES[key], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "bind" / "hero.png", "bind pose"), (OUT / "bind" / "front.png", "front"),
             (OUT / "bind" / "back.png", "the back and the Rider"), (OUT / "bind" / "side.png", "side"),
             (OUT / "bind" / "q_clay.png", "clay"), (OUT / "bind" / "eye.png", "a player's eye"),
             (OUT / "hitbox" / "side.png", "hitbox, side"), (OUT / "hitbox" / "front.png", "hitbox, front"),
             (OUT / "egg" / "whole.png", "the fossil egg"), (OUT / "egg" / "cracked.png", "the egg cracks")]
    tw, th = 400, 320
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Ancestor, session 2: bind pose, hitbox and the fossil egg", font=sheet._font(24),
            fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 5) * (tw + pad), top + (i // 5) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "design.png")


if __name__ == "__main__":
    main(sys.argv[1:])
