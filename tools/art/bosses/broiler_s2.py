"""Gallus, the Broiler (model 3 of 4), session 2: design lock (plan: docs/art/bosses/gallus/ancestor/plan.md).

Session 1's take C, the Strongman (with its silhouette fix), rebuilt as one rig, `occultech_gallus_broiler`: a pigeon
chest thrust out, the head held high on its neck, the tail cocked up, the Rider in the dip of the back; from the front
an hourglass (broad shoulders, round breast, narrow waist, legs in an A-frame) with the wings planted on its hips.

Every mass keeps session 1's shape exactly. A mass that is tilted as a whole gets its tilt from its bone's rest rotation
(the chest, the belly, the rump, the neck, the wings, the thighs), so every cube in it stays square to its bone or on
one free turn; poses add to the rest rotation.

Bones (pivots inside the joints):
- `broiler` (the root) > `body` at the hips: waist, shoulders, collar, saddle; `chest`, `belly`, `rump` (tilted masses).
  - `neck` > `br_head` (with `jaw`: the lower bill and wattle).
  - `tail`: the cocked-up fan.
  - `wing_<side>` (shoulder: the upper wing) > `forearm_<side>` (elbow: the lower wing, the fist, the primaries).
  - `thigh_<side>` (the drumstick) > `shin_<side>` > `foot_<side>`.
  - `laid_egg` (hidden until it lays one).
  - `rider` (the seat) > `rider_head` > `rider_hat_worn` (hidden: the hat jammed on for the rough rides);
    `rider_arm_left` (the reins) > `rider_sign` (hidden until a tell); `rider_arm_right` > `rider_hat` (the hat waved).

Model units: 16 = one block, y up, facing -z, the right side is +x. Cube sizes are whole texels.
Run from tools/art: python bosses/broiler_s2.py [pose ...] [nosheet]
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
from bosses import ancestor_s2 as a2  # noqa: E402
from bosses.ancestor_s2 import snap, bones_of  # noqa: E402
from bosses.dread_concepts import limb  # noqa: E402
from bosses import broiler_s1 as s1  # noqa: E402
from bosses.broiler_s1 import bev, foot, egg, S  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s2_design"
NAME = "occultech_gallus_broiler"
PALETTE = dict(a2.PALETTE, **s1.PALETTE, sign=(226, 206, 160), wood=(110, 74, 42), hitbox=(220, 60, 60))
SIDES = {-1: "left", 1: "right"}

HIP = np.array([0, 70, 10.0])
NECK = np.array([0, 126, -30.0])
HEAD = np.array([0, 148, -36.0])            # the bottom of the head box, at its back face's middle
TAIL = np.array([0, 94, 46.0])
SHOULDER = {sd: np.array([sd * 56, 120, -4.0]) for sd in SIDES}
ELBOW = {sd: np.array([sd * 76, 98, 2.0]) for sd in SIDES}
FIST = {sd: np.array([sd * 44, 64, 6.0]) for sd in SIDES}
LEG_HIP = {sd: np.array([sd * 20, 64, 10.0]) for sd in SIDES}
FOOT = {sd: np.array([sd * 40, 8, -6.0]) for sd in SIDES}
SHANK = 30
SEAT = np.array([0, 140, 14.0])
SPLAY = 90.0                                 # the Rider's legs straight out over the broad back (a barrel rider)


# ==== bones that keep a rest rotation ===================================================================================

class At:
    """Places cubes by their world centre inside a bone (which may be turned): the cube takes the bone's turn, plus its
    own one free turn."""

    def __init__(self, g):
        self.g = g
        self.inv = np.linalg.inv(g.world_matrix())

    def box(self, name, c, size, mat, rotation=(0, 0, 0)):
        lc = (self.inv @ np.array([*map(float, c), 1.0]))[:3]
        return self.g.box(name, tuple(lc), tuple(float(v) for v in size), mat, rotation=tuple(rotation))

    def local(self, c):
        return (self.inv @ np.array([*map(float, c), 1.0]))[:3]

    def bev(self, name, c, size, mat, k):
        """A bevelled mass centred at world point c, square to the bone (its bevels follow the bone's axes)."""
        bev(self.g, name, tuple(self.local(c)), size, mat, k=k)

    def group(self, *a, **k):
        raise RuntimeError("tilted masses go in their own bone (bone()), not in a nested group")


def bone(parent, name, pivot, rest=(0, 0, 0)):
    """A bone whose pivot is given in world space; `rest` is its rotation relative to its parent at rest."""
    inv = np.linalg.inv(parent.world_matrix())
    o = (inv @ np.array([*map(float, pivot), 1.0]))[:3]
    g = parent.group(name, tuple(o), tuple(float(v) for v in rest))
    g.rest = [float(v) for v in rest]
    return g


def slab(g, name, c, size, mat, k, tilt):
    """A feather slab turned `tilt` about x: the core boxes and the four 45-degree plates along x (free: one axis);
    the short edges keep a k notch, too small to see on a feather."""
    w, h, L = (float(v) for v in size)
    cx, cy, cz = c
    R = s1.box
    for nm, sz in (("x", (w, h - 2 * k, L - 2 * k)), ("y", (w - 2 * k, h, L - 2 * k)), ("z", (w - 2 * k, h - 2 * k, L))):
        R(g, f"{name}_{nm}", c, sz, mat, (tilt, 0, 0))
    a = math.radians(tilt)
    up, back = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
    d = k * math.sqrt(2)
    for i, (sa, sb) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        p = np.array(c, float) + up * sa * (h / 2 - k) + back * sb * (L / 2 - k)
        R(g, f"{name}_e{i}", p, (w - 2 * k, d, d), mat, (tilt + 45, 0, 0))


# ==== the bird ==========================================================================================================

def build_broiler(m):
    root = m.group("broiler", (0, 0, 0))
    root.rest = [0.0, 0.0, 0.0]
    B = {"broiler": root}
    body = B["body"] = bone(root, "body", HIP)
    b = At(body)
    bev(b, "waist", (0, 64, 12), (54, 34, 50), "feather", k=12)
    bev(b, "shoulders", (0, 122, 0), (118, 30, 44), "feather", k=12)      # the top of the V
    bev(b, "collar", (0, 130, -28), (62, 20, 50), "feather", k=8)
    # the pigeon chest, its round underside and the rump: tilted masses, each in its own bone
    for nm, c, size, mat, k, tilt in (("chest", (0, 102, -16), (98, 72, 80), "feather", 24, 22.5),
                                      ("belly", (0, 82, -22), (70, 40, 56), "belly", 14, -22.5),
                                      ("rump", (0, 82, 34), (66, 50, 46), "feather", 14, 22.5)):
        B[nm] = bone(body, nm, c, (tilt, 0, 0))
        At(B[nm]).bev(nm, c, size, mat, k)
    # the tail, cocked up: three feather slabs fanned at 0, 22.5 and 45 degrees back from upright
    B["tail"] = bone(body, "tail", TAIL)
    t = At(B["tail"])
    for i, (ang, f) in enumerate(((0.0, 0.85), (22.5, 1.0), (45.0, 0.8))):
        r = math.radians(ang)
        c = TAIL + np.array([0, math.cos(r), math.sin(r)]) * 58 * f / 2
        slab(t, f"tail{i}", c, (32 - 4 * i, 58 * f, 32), "feather", 5, ang)

    # the neck, tipped back: the head held high over the chest
    B["neck"] = bone(body, "neck", NECK, (22.5, 0, 0))
    At(B["neck"]).bev("neck", (0, 138, -34), (38, 40, 34), "feather", 10)
    B["br_head"] = bone(B["neck"], "br_head", HEAD, (-22.5, 0, 0))
    h = At(B["br_head"])
    x0, y0, z0 = HEAD
    zf = z0 - 3 * S
    s1.box(h, "head", (x0, y0 + 3 * S, z0 - 1.5 * S), (4 * S, 6 * S, 3 * S), "feather")
    s1.box(h, "bill_up", (x0, y0 + 4 * S, zf - S), (4 * S, S, 2 * S), "beak")
    for sd in (-1, 1):                               # eye marks for the review; session 4 paints them on the texture
        s1.box(h, f"eye{sd}", (x0 + sd * 1.5 * S, y0 + 4.5 * S, zf - 0.5), (S, S, 1), "eye")
        s1.box(h, f"eyes{sd}", (x0 + sd * (2 * S + 0.5), y0 + 4.5 * S, zf + 0.5 * S), (1, S, S), "eye")
    top = y0 + 6 * S
    s1.box(h, "comb", (x0, top + 3, z0 - 1.6 * S), (S, 6, 2.6 * S), "comb")
    for i, (dz, hh) in enumerate(((-0.9, 9), (0.0, 13), (0.9, 9))):
        s1.box(h, f"combpt{i}", (x0, top + hh / 2 + 2, z0 - 1.6 * S + dz * S), (S, hh, S - 1), "comb")
    B["jaw"] = bone(B["br_head"], "jaw", (x0, y0 + 3.5 * S, zf))
    j = At(B["jaw"])
    s1.box(j, "bill_lo", (x0, y0 + 3 * S, zf - S), (4 * S, S, 2 * S), "beak")
    s1.box(j, "wattle", (x0, y0 + 1.5 * S, zf - 0.5 * S), (2 * S, 2 * S, 2 * S), "wattle")

    # the wings, akimbo: out and down from the shoulder at 45, a round elbow, back in at 45 to a fist on the hip
    for sd, side in SIDES.items():
        sh, el, fs = SHOULDER[sd], ELBOW[sd], FIST[sd]
        w = B[f"wing_{side}"] = bone(body, f"wing_{side}", sh, (0, 0, sd * 45))
        At(w).bev(f"wing_up_{side}", (sh + el) / 2, (16, float(np.linalg.norm(el - sh)) + 8, 34), "feather", 5)
        f = B[f"forearm_{side}"] = bone(w, f"forearm_{side}", el, (0, 0, -sd * 90))
        fa = At(f)
        fa.bev(f"wing_lo_{side}", (el + fs) / 2, (14, float(np.linalg.norm(fs - el)) + 8, 34), "feather", 5)
        fa.bev(f"elbow_{side}", el, (20, 20, 36), "feather", 6)
        fa.bev(f"fist_{side}", fs + [sd * 2, 0, 4], (22, 22, 30), "shade", 7)
        for i, dy in enumerate((-8, 0, 8)):                  # the bunched primaries poking out behind the fist
            lc = fa.local(fs) + np.array([sd * 2, dy, 23 - abs(dy) / 2])
            f.box(f"prim{i}_{side}", tuple(lc), (8, 7, 14 - abs(dy) / 2), "shade")

    # the legs: a big drumstick slanting out from the hip (A-frame), the shank leaning back from the foot
    a = math.radians(22.5)
    for sd, side in SIDES.items():
        hp, ft = LEG_HIP[sd], FOOT[sd]
        hock = ft + np.array([0, SHANK * math.cos(a), SHANK * math.sin(a)])
        th = B[f"thigh_{side}"] = bone(body, f"thigh_{side}", hp, (0, 0, sd * 22.5))
        L = float(np.linalg.norm(hp - hock)) + 14
        At(th).bev(f"drum_{side}", (hp + hock) / 2 + [0, 4, 0], (40, L, 42), "feather", 12)
        sn = B[f"shin_{side}"] = bone(th, f"shin_{side}", hock, (0, 0, -sd * 22.5))
        sa = At(sn)
        s1.box(sa, f"shank_{side}", (ft + hock) / 2, (14, SHANK, 14), "leg", (22.5, 0, 0))
        s1.box(sa, f"hock_{side}", hock, (16, 10, 16), "leg")
        fo = B[f"foot_{side}"] = bone(sn, f"foot_{side}", ft)
        foot(At(fo), f"foot_{side}", (ft[0], ft[2]), 26, 8)

    # the egg it lays, hidden until then: under the rump
    B["laid_egg"] = bone(body, "laid_egg", (0, 14, 40))
    B["laid_egg"].visible = False
    egg(At(B["laid_egg"]), "laid", (0, 40), 30)

    s1.box(b, "saddle", SEAT + [0, -2, -2], (34, 4, 30), "leather", (22.5, 0, 0))
    hand = cowboy(B, body, SEAT)
    # the reins: from his fist to a point under the bill, then one to each side of the bill
    bill = np.array([0, y0 + 3.5 * S, zf - S])
    meet = (hand + bill) / 2 + np.array([0, -8, 0])
    limb(B["rider_arm_left"], "rein_back", hand, meet, 1.2, 1.2, "leather", extra=1)
    for sd in (-1, 1):
        limb(B["br_head"], f"rein_front{sd}", bill + [sd * 12.5, 0, 0], meet, 1.2, 1.2, "leather", extra=1)
    return B


def hat(g, name, c):
    """The cowboy hat: a wide brim with its sides curled up, a dented crown, a band."""
    hx, hy, hz = c
    s1.box(g, f"{name}_brim", (hx, hy, hz), (24, 2, 28), "hat")
    for sd in (-1, 1):
        s1.box(g, f"{name}_curl{sd}", (hx + sd * 13, hy + 2, hz), (6, 2, 26), "hat", (0, 0, sd * 45))
    s1.box(g, f"{name}_crown", (hx, hy + 6, hz + 1), (16, 10, 16), "hat")
    s1.box(g, f"{name}_dent", (hx, hy + 11, hz + 1), (5, 2, 12), "hatband")
    s1.box(g, f"{name}_band", (hx, hy + 2.5, hz + 1), (17, 3, 17), "hatband")


def cowboy(B, parent, seat):
    """The rodeo Rider: vanilla's baby zombie at exactly 3x (head 6, torso 4 x 5 x 2, limbs 2 x 5 x 2), a leather vest,
    a red bandana, his legs splayed over the broad back; the reins in the left hand, the hat waved in the right (and a
    hidden second hat jammed on his head for the rough rides). Returns the left fist."""
    R = 3
    x, y, z = seat
    g = B["rider"] = bone(parent, "rider", seat)
    r = At(g)
    s1.box(r, "torso", (x, y + 7.5, z), (4 * R, 5 * R, 2 * R), "shirt")
    for sd in (-1, 1):
        s1.box(r, f"vest{sd}", (x + sd * 3.5, y + 7.5, z), (5, 5 * R + 1, 2 * R + 1), "vest")
        a = math.radians(SPLAY)
        d = np.array([sd * math.sin(a), -math.cos(a), 0])
        c = np.array([x + sd * R, y + 1, z]) + d * 7.5
        s1.box(r, f"rleg{sd}", c, (2 * R, 5 * R, 2 * R), "jeans", (0, 0, -sd * SPLAY))
        s1.box(r, f"boot{sd}", c + d * 8.5, (2 * R + 1, 5, 2 * R + 1), "boot", (0, 0, -sd * SPLAY))
    s1.box(r, "bandana", (x, y + 14, z), (4 * R + 1, 3, 2 * R + 1), "bandana")
    s1.box(r, "bandana_tip", (x, y + 11, z - R - 0.5), (6, 6, 1), "bandana", (0, 0, 45))
    hy = y + 15
    hd = B["rider_head"] = bone(g, "rider_head", (x, hy, z))
    rh = At(hd)
    s1.box(rh, "rider_face", (x, hy + 3 * R, z), (6 * R, 6 * R, 6 * R), "zskin")
    for sd in (-1, 1):
        s1.box(rh, f"reye{sd}", (x + sd * 1.5 * R, hy + 3.5 * R, z - 3 * R - 0.5), (R, R, 1), "zface")
    s1.box(rh, "mouth", (x, hy + 1.6 * R, z - 3 * R - 0.5), (3 * R, 1, 1), "zface")
    s1.box(rh, "hair", (x, hy + 6 * R + 1, z), (6 * R + 1, 3, 6 * R + 1), "hatband")
    worn = B["rider_hat_worn"] = bone(hd, "rider_hat_worn", (x, hy + 6 * R, z))
    worn.visible = False
    hat(At(worn), "worn", (x, hy + 6 * R + 1, z))
    # the left arm forward to the reins; the right arm raised, waving the hat (the rodeo "yee-haw")
    al = B["rider_arm_left"] = bone(g, "rider_arm_left", (x - 3 * R, y + 13, z))
    s1.box(At(al), "arm_l", (x - 3 * R, y + 12, z - 6), (2 * R, 2 * R, 5 * R), "shirt", (22.5, 0, 0))
    hand = np.array([x - 3 * R, y + 9, z - 13.0])
    sg = B["rider_sign"] = bone(al, "rider_sign", hand)
    sg.visible = False
    sa = At(sg)
    s1.box(sa, "stick", hand + [0, 12, 0], (4, 30, 4), "wood")
    s1.box(sa, "board", hand + [0, 34, -1], (24, 20, 1), "sign")
    ar = B["rider_arm_right"] = bone(g, "rider_arm_right", (x + 3 * R - 1, y + 15, z))   # the arm's shoulder end
    s1.box(At(ar), "arm_r", (x + 3 * R + 2, y + 22, z), (2 * R, 5 * R, 2 * R), "shirt", (0, 0, -22.5))
    hc = np.array([x + 3 * R + 8, y + 34, z])
    hb = B["rider_hat"] = bone(ar, "rider_hat", hc, (0, 0, -22.5))
    hat(At(hb), "hat", hc)
    return hand


# ==== poses =============================================================================================================

def reset(m):
    for g in m.groups:
        g.rotation = list(getattr(g, "rest", [0.0, 0.0, 0.0]))
        g.offset = np.zeros(3)
        g.scale = None
        g.shown = g.visible


def apply(m, spec):
    B = bones_of(m)
    reset(m)
    for name, r in spec.get("rot", {}).items():
        B[name].rotation = [a + float(v) for a, v in zip(B[name].rest, r)]
    for name, o in spec.get("off", {}).items():
        B[name].offset = np.array(o, float)
    for name, s in spec.get("scale", {}).items():
        B[name].scale = tuple(s)
    for name in spec.get("show", ()):
        B[name].shown = True
    for name in spec.get("hide", ()):
        B[name].shown = False


def wings(up, fore=0.0, swing=0.0, sides=(-1, 1)):
    """Both wings (or one): `up` raises the upper wing from the akimbo (degrees about z, mirrored), `fore` opens the
    elbow (straightens the lower wing out), `swing` swings the wing back (degrees about y; negative swings it
    forward)."""
    out = {}
    for sd in sides:
        side = SIDES[sd]
        out[f"wing_{side}"] = (0, -sd * swing, sd * up)
        out[f"forearm_{side}"] = (0, 0, sd * fore)
    return out


def legs(sd, thigh, shin, foot_=0.0):
    side = SIDES[sd]
    return {f"thigh_{side}": (thigh, 0, 0), f"shin_{side}": (shin, 0, 0), f"foot_{side}": (foot_, 0, 0)}


AIR = ("flap_hop",)
POSES = {
    "idle": {},
    "flex": {"rot": dict(wings(120, 150), chest=(-6, 0, 0), neck=(8, 0, 0), br_head=(6, 0, 0), jaw=(-12, 0, 0),
                         rider_arm_right=(0, 0, 10)),
             "scale": {"chest": (1.06, 1.06, 1.06)}},
    "waddle": {"rot": dict(broiler=(0, -8, 10), neck=(0, 0, -8), br_head=(0, 0, -6), **legs(1, 34, -48, 24),
                           **legs(-1, -14, 8), **wings(14, 0), tail=(0, 0, -14), rider=(0, 0, -10))},
    "charge": {"rot": dict(broiler=(-26, 0, 0), neck=(-34, 0, 0), br_head=(34, 0, 0), jaw=(-18, 0, 0),
                           **wings(36, 50, 50), **legs(-1, 40, -36, 14), **legs(1, -26, 18), tail=(20, 0, 0),
                           rider=(26, 0, 0), rider_arm_right=(-60, 0, 120), rider_head=(-10, 0, 0)),
               "show": ["rider_hat_worn"], "hide": ["rider_hat"]},
    "flap_hop": {"rot": dict(broiler=(8, 0, 0), **wings(105, 90), neck=(12, 0, 0), jaw=(-26, 0, 0),
                             **legs(-1, 20, -30, 30), **legs(1, 14, -24, 30), tail=(-14, 0, 0),
                             rider=(-10, 0, 0), rider_arm_right=(0, 0, 20), rider_head=(8, 0, 0)),
                 "off": {"rider": (0, 8, 0)}},
    "belly_flop": {"rot": dict(broiler=(-72, 0, 0), neck=(34, 0, 0), br_head=(40, 0, 0), jaw=(-24, 0, 0),
                               **wings(70, 70), **legs(-1, -50, 40, 40), **legs(1, -60, 50, 40), tail=(-70, 0, 0),
                               rider=(64, 0, 0), rider_arm_right=(0, 0, 30)),
                   "scale": {"body": (1.2, 1.08, 0.7)}, "off": {"broiler": (0, 0, 90), "rider": (0, 30, 0)},
                   "yaw": 72},
    "slap_tell": {"rot": dict(body=(0, 18, 0), neck=(0, -24, 0), br_head=(0, -10, 0), **wings(110, 60, 40, (1,)),
                              rider_arm_left=(84, 0, -10), rider_sign=(-84, 0, 0), rider_head=(0, -20, 0)),
                  "show": ["rider_sign"]},
    "slap": {"rot": dict(body=(0, -26, 0), neck=(0, 16, 0), br_head=(0, 10, 0), jaw=(-20, 0, 0),
                         **wings(80, 90, -60, (1,)), wing_left=(0, 0, 20), rider=(0, 0, -10)),
             "show": ["rider_hat_worn"], "hide": ["rider_hat"]},
    "lay_egg": {"rot": dict(body=(14, 0, 0), neck=(-14, 0, 0), br_head=(-6, 0, 0), jaw=(-10, 0, 0),
                            **legs(-1, -36, 60, -24), **legs(1, -36, 60, -24), tail=(-24, 0, 0),
                            rider_arm_right=(0, 0, -150), rider_head=(-10, 0, 0)),
                "off": {"body": (0, -14, 0)}, "show": ["laid_egg", "rider_hat_worn"], "hide": ["rider_hat"]},
    "winded": {"rot": dict(broiler=(34, 0, 0), neck=(-10, 0, 26), br_head=(10, 24, 16), jaw=(-30, 0, 0),
                           **wings(-14, 70), **legs(-1, 84, -6, -20), **legs(1, 70, -16, -10), tail=(56, 0, 0),
                           rider=(-34, 0, 0), rider_head=(0, 0, 14)),
               "scale": {"body": (1.06, 0.92, 1.06)}, "rider_at": (74, -76), "hide": ["rider_hat"],
               "show": ["rider_hat_worn"]},
}
TITLES = {"idle": "idle (the bind pose): akimbo", "flex": "flex: the spawn and the taunt",
          "waddle": "waddle, mid-stride", "charge": "waddle charge: head down, the Rider hangs on",
          "flap_hop": "flap and hop: 2 blocks up, flailing", "belly_flop": "belly-flop: the shockwave",
          "slap_tell": "wing slap tell: wing back, the sign", "slap": "the wing slap: a strongman's swat",
          "lay_egg": "laying an egg: squat and strain", "winded": "winded: sat down hard (the damage window)"}
POSE_VIEWS = [
    {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
    {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 5.0, "dist": 20},
]
LIFT = 32                                   # the hop: drawn 2 blocks up


def hitbox_bounds():
    """The chicken's body and legs (not the wings, the head or the tail): 6 wide, 8.5 tall, 6 long."""
    return (-48.0, 0.0, -58.0), (48.0, 136.0, 38.0)


def in_rider(name, m):
    return name in RIDER_CUBES.setdefault(id(m), {c.name for c in m.cubes if any(
        g.name.startswith("rider") for g in a2.subtree_up(c.group))})


RIDER_CUBES = {}


def placed(m, key):
    bx = a2.boxes(m, ground=True, palette=PALETTE)
    at = POSES[key].get("rider_at")
    if at:                                   # the thrown Rider, set down on the floor at (x, z), facing the players
        rb = [b for b in bx if in_rider(b["name"], m)]
        pts = np.array([p for b in rb for p in b["corners"]])
        sh = np.array([at[0] - (pts[:, 0].min() + pts[:, 0].max()) / 2, -pts[:, 1].min(),
                       at[1] - (pts[:, 2].min() + pts[:, 2].max()) / 2])
        bx = [dict(b, corners=[(np.array(p) + sh).tolist() for p in b["corners"]]) if in_rider(b["name"], m) else b
              for b in bx]
    if key in AIR:
        bx = [dict(b, corners=[[p[0], p[1] + LIFT, p[2]] for p in b["corners"]]) for b in bx]
    return bx


def render_pose(m, key):
    apply(m, POSES[key])
    bx = placed(m, key)
    views = [dict(v, yaw=POSES[key].get("yaw", v.get("yaw"))) if v["name"] == "clay" else v for v in POSE_VIEWS]
    v2.run_blender(bx, OUT / "poses" / key, views)
    return key


def build():
    m = Model(NAME)
    build_broiler(m)
    snap(m)
    for g in m.groups:
        g.rest = list(getattr(g, "rest", [0.0, 0.0, 0.0]))
    return m


def main(args):
    v2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    m = build()
    keys = [k for k in POSES if k in args] or list(POSES)
    reset(m)
    bx = placed(m, "idle")
    frm, to = hitbox_bounds()
    hb = [dict(b, color=[v * 0.55 + 0.4 for v in b["color"]]) for b in bx]
    corners = [[x, y, z] for x in (frm[0], to[0]) for y in (frm[1], to[1]) for z in (frm[2], to[2])]
    jobs = [] if "posesonly" in args else [
        (bx, OUT / "bind", [
            {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 34, "height": 5.0, "dist": 20},
            {"name": "front", "mode": "flat", "camera": "persp", "yaw": -6, "height": 4.0, "dist": 18,
             "player": False},
            {"name": "back", "mode": "flat", "camera": "persp", "yaw": 150, "height": 11.0, "dist": 14,
             "player": False},
            {"name": "rider", "mode": "flat", "camera": "persp", "eye": [70, 190, -40], "look": [0, 150, 24],
             "lens": 40, "player": False},
            {"name": "below", "mode": "flat", "camera": "persp", "yaw": 20, "height": 1.62, "dist": 11, "lens": 22,
             "player": False},
            {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": -40, "height": 5.0, "dist": 20}]),
        (hb + [{"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.35, "corners": corners}],
         OUT / "hitbox", [{"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
                          {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}]),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(v2.run_blender, *j) for j in jobs]
        list(pool.map(lambda k: render_pose(build(), k), keys))
        for f in futs:
            f.result()
    if "nosheet" in args or "posesonly" in args:
        return
    reset(m)
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    bb = m.to_bbmodel()
    add_hitbox(bb, *hitbox_bounds())
    (design / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    stats = dict(m.stats(), model=NAME, bones=len(m.groups),
                 hitbox_blocks=[round((t - s_) / 16, 2) for s_, t in zip(frm, to)])
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text(parts(m) + "\n", encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def parts(m):
    rows = [f"### `{m.name}`", "", "| Bone | Parent | Rest turn | Cubes | Materials |", "|---|---|---|---|---|"]
    for g in m.groups:
        if g.name == "broiler":
            continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent is not None and g.parent.name not in ("root", "broiler") else "-"
        note = " (hidden)" if not g.visible else ""
        rest = ", ".join(f"{v:g}" for v in g.rest) if any(g.rest) else "-"
        rows.append(f"| `{g.name}`{note} | {parent} | {rest} | {len(cubes)} | {', '.join(mats) or '-'} |")
    return "\n".join(rows)


def sheets():
    pad, top = 10, 56
    keys = list(POSES)
    tw, th = 330, 270
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 2 * 3 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Broiler, session 2: key poses (side, front, clay)", font=sheet._font(24),
            fill=sheet.INK)
    for i, key in enumerate(keys):
        c, block = i % 5, i // 5
        for r, v in enumerate(("side", "front", "clay")):
            x, y = pad + c * (tw + pad), top + (block * 3 + r) * (th + 26 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            if r == 2:
                dr.text((x, y + th + 4), TITLES[key], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "bind" / "hero.png", "idle (bind pose)"), (OUT / "bind" / "front.png", "front"),
             (OUT / "bind" / "back.png", "the back and the Rider"), (OUT / "bind" / "rider.png", "the Rider, close"),
             (OUT / "bind" / "below.png", "a player's view"), (OUT / "bind" / "q_clay.png", "clay"),
             (OUT / "hitbox" / "side.png", "hitbox, side"), (OUT / "hitbox" / "front.png", "hitbox, front")]
    tw, th = 400, 320
    img = Image.new("RGB", (pad + 4 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Broiler, session 2: the bind pose, the Rider and the hitbox", font=sheet._font(24),
            fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 4) * (tw + pad), top + (i // 4) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "design.png")


if __name__ == "__main__":
    main(sys.argv[1:])
