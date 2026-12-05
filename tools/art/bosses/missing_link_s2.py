"""Gallus, the Missing Link (model 2 of 4), session 2: design lock (plan: docs/art/bosses/gallus/ancestor/plan.md).

Session 1's take A, the Archaeopteryx, rebuilt as one rig, `occultech_gallus_missing_link`, laid out from the start
for BetterModel's draw cost (model 1's session 3 lesson): the wings' bones run straight along x, so the arm boxes are
square to them, and every feather plane sits square or on one turn of 22.5 or 45 degrees. The eyes are left to the
vanilla texture (session 4), and the Rider is vanilla's baby zombie at exactly 3x.

The bind pose is the glide: wings spread level, legs tucked back, about 3.5 blocks up.

Bones (pivots inside the joints):
- `missing_link` (the root) > `body` at the hips: torso, chest, belly, saddle, the egg basket.
  - `neck` > `hi_head` (with `jaw`: the lower bill and wattle; the teeth ride on the upper bill).
  - `wing_<side>` (shoulder: upper arm, coverts) > `forearm_<side>` (secondaries) > `hand_<side>` (primaries, the
    three clawed fingers).
  - `tail0` > `tail1` > `tail2` > `tail_fan`: the bony tail feathered down both sides.
  - `thigh_<side>` > `shin_<side>` > `foot_<side>`: tucked back in flight, let down to land.
  - `rider` (the seat) > `rider_head`, `rider_scarf`, `rider_arm_left` (the reins) > `rider_sign` (hidden until a
    tell), `rider_arm_right` > `rider_egg` (hidden until he drops one).

Model units: 16 = one block, y up, facing -z, the right side is +x. Cube sizes are whole texels.
Run from tools/art: python bosses/missing_link_s2.py [pose ...] [nosheet]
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
from bosses.ancestor_s2 import (P, snap, bones_of, reset, apply, boxes, fbox, limb, frame, lb, sub, world, rx,  # noqa
                                dirv, _n, F0, feather)
from bosses import missing_link_s1 as s1  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s2_design"
NAME = "occultech_gallus_missing_link"
PALETTE = dict(a2.PALETTE, **s1.PALETTE, sign=(226, 206, 160), wood=(110, 74, 42), hitbox=(220, 60, 60))
SIDES = {-1: "left", 1: "right"}

Y = 28                                     # the body's middle in the glide: the feet at the origin
HIP = np.array([0, Y - 2, 10.0])
NECK = np.array([0, Y + 8, -26.0])
HEAD = np.array([0, Y + 14, -50.0])        # the bottom of the head box at its back third (vanilla's neck pivot)
SEAT = np.array([0, Y + 17, -4.0])
WY = Y + 6                                 # the wings' leading edge height
WING = [(14, -16)]                         # the shoulder (x, z)
WING_SEGMENTS = ((26, 22.5), (26, 0.0), (32, -22.5))   # (length, degrees swung forward): upper arm, forearm, hand
# per arm bone, the feathers along it: (where along it 0..1, flight feather length, its sweep back in degrees,
# the covert's length). Lengths grow smoothly out to the wrist, then fan round the tip.
FEATHERS = (((0.15, 28, 0, 14), (0.5, 32, 0, 16), (0.85, 35, 0, 17)),
            ((0.1, 37, 0, 18), (0.35, 39, 0, 18), (0.6, 41, 0, 19), (0.85, 43, 0, 19)),
            ((0.05, 45, 0, 19), (0.3, 46, 0, 18), (0.52, 44, 22.5, 17), (0.74, 40, 22.5, 15), (0.95, 33, 45, 12)))
TAIL = [np.array(p, float) for p in ((0, Y + 2, 26), (0, Y + 1, 56), (0, Y, 86), (0, Y, 116))]


def box(g, name, lo, hi, mat):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return g.cube(name, np.minimum(lo, hi), np.maximum(lo, hi), mat)


def cross(g, name, c, size, mat, rot=(0, 0, 0), cham=0.22):
    """A rounded mass of two crossed plain boxes (w x h, L long along z), both turned by the same one free angle: a
    chamfered section without the 45-degree corner plates (which cost displays and break the surface into strips).
    The narrower box is a texel shorter, so their ends don't share a plane."""
    w, h, L = size
    k = max(1, round(min(w, h) * cham))
    c = tuple(np.asarray(c, float))
    g.box(f"{name}_a", c, (w, h - 2 * k, L), mat, rotation=rot)
    g.box(f"{name}_b", c, (w - 2 * k, h, L - 1), mat, rotation=rot)


def plane(g, name, root, length, width, yaw, mat, y_off=0.0):
    """A flight feather: a 1-texel plane lying flat, `length` back from `root` (along +z turned by `yaw` about y, a
    free angle), `width` across."""
    a = math.radians(yaw)
    d = np.array([math.sin(a), 0.0, math.cos(a)])
    c = np.asarray(root, float) + d * length / 2 + np.array([0, y_off, 0])
    return g.box(name, tuple(c), (width, 1, length), mat, rotation=(0, yaw, 0))


# ==== the bird ==========================================================================================================

def build_link(m):
    root = m.group("missing_link", (0, 0, 0))
    B = {"body": root.group("body", tuple(HIP))}
    body = B["body"]
    # one streamlined fuselage: a deep chest tapering to the tail, a rounded keel under it (crossed plain boxes: one
    # continuous mass from every side, no rotated plates)
    cross(body, "chest", (0, Y + 1, -18), (30, 30, 26), "feather")
    cross(body, "mid", (0, Y, 4), (32, 28, 26), "feather")
    cross(body, "rump", (0, Y + 1, 23), (24, 20, 16), "feather")
    cross(body, "breast", (0, Y - 1, -31), (24, 24, 4), "feather")
    cross(body, "keel", (0, Y - 12, -6), (22, 8, 34), "belly", cham=0.3)
    # the underline curves: a 45-degree chamfer under the breast, a 22.5-degree slope up from the belly to the tail
    cross(body, "breast_low", (0, Y - 8, -25), (24, 12, 14), "belly", rot=(45.0, 0, 0))
    cross(body, "vent", (0, Y - 7, 20), (20, 10, 20), "belly", rot=(-22.5, 0, 0))
    box(body, "saddle", (-13, Y + 14, -14), (13, Y + 17, 8), "leather")
    s1.basket(body, "basket", (0, Y + 14, 14), w=18, d=12, h=8)

    # the neck and the head: vanilla's chicken head at 5x, a row of little teeth on the upper bill
    B["neck"] = body.group("neck", tuple(NECK))
    # an S: up out of the chest at 45 degrees, then forward at 22.5 into the back of the head; one cross-section all
    # the way, and a collar of feathers over the joint with the body
    a = NECK
    for k, (ang, L) in enumerate(((45.0, 14.0), (22.5, 12.0))):
        r = math.radians(ang)
        b = a + L * np.array([0, math.sin(r), -math.cos(r)])
        cross(B["neck"], f"neck{k}", (a + b) / 2, (16, 16, L + 5), "feather", rot=(ang, 0, 0))
        a = b
    cross(B["neck"], "collar", NECK + np.array([0, 1, -1]), (22, 18, 10), "feather", rot=(45.0, 0, 0))
    s = 5
    Fh = frame(HEAD, rx(-6), s)
    B["hi_head"] = B["neck"].group("hi_head", tuple(HEAD))
    hd = B["hi_head"]
    lb(hd, "head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
    Fu = sub(Fh, (0, 3, -2.5), rx(6))
    lb(hd, "bill_up", Fu, (-2, 0, -2), (2, 1, 0), "beak")
    for k, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
        lb(hd, f"tooth{k}", Fu, (x - 0.2, -0.5, -1.9), (x + 0.2, 0, -1.5), "tooth")
    hinge = world(Fh, (0, 3, -2.5))
    B["jaw"] = hd.group("jaw", tuple(hinge))
    Fj = sub(Fh, (0, 3, -2.5), rx(-20))
    lb(B["jaw"], "bill_lo", Fj, (-2, -1, -2), (2, 0, 0), "beak")
    lb(B["jaw"], "wattle", Fj, (-1, -3, -1.2), (1, -1, 0.8), "wattle")
    crown = world(Fh, (0.1, 5.6, -0.6))
    R = Fh[1]
    for k, (a, L) in enumerate(((-28, 2.6), (2, 3.2), (30, 2.4))):
        d = R @ np.array([math.sin(math.radians(a)) * 0.5, 1.0, 0.45])
        feather(hd, f"crest{k}", F0, crown - d * 4, crown + _n(d) * s * L, s * 1.0, R @ np.array([1.0, 0, 0]),
                "comb", "comb", thick=1)

    # the wings: a bent arm (the upper arm swung forward, the forearm straight out, the hand swept back), so the
    # leading edge arcs; the flight feathers lengthen smoothly to the wrist and fan out round the tip; coverts follow
    # the arm. Every turn is one free angle about y.
    for sd, side in SIDES.items():
        J = [np.array([sd * WING[0][0], WY, WING[0][1]])]
        for L, fwd in WING_SEGMENTS:
            r = math.radians(fwd)
            J.append(J[-1] + L * np.array([sd * math.cos(r), 0, -math.sin(r)]))
        B[f"wing_{side}"] = body.group(f"wing_{side}", tuple(J[0]))
        B[f"forearm_{side}"] = B[f"wing_{side}"].group(f"forearm_{side}", tuple(J[1]))
        B[f"hand_{side}"] = B[f"forearm_{side}"].group(f"hand_{side}", tuple(J[2]))
        bones = (B[f"wing_{side}"], B[f"forearm_{side}"], B[f"hand_{side}"])
        for k, ((L, fwd), g) in enumerate(zip(WING_SEGMENTS, bones)):
            j0, j1 = J[k], J[k + 1]
            g.box(f"{('arm', 'forearm', 'hand')[k]}_{side}", tuple((j0 + j1) / 2), (L + 2, 4 - (k == 2), 6 - k),
                  "feather", rotation=(0, sd * fwd, 0))
            for n, (t, flen, yaw, clen) in enumerate(FEATHERS[k]):
                root = j0 + (j1 - j0) * t
                plane(g, f"flight{k}{n}_{side}", root + np.array([0, 0, 1]), flen, 10, sd * yaw, "wing",
                      y_off=-(n % 2))
                plane(g, f"covert{k}{n}_{side}", root + np.array([0, 0, -3]), clen, 11, sd * yaw, "feather",
                      y_off=2.5)
        # three clawed fingers out of the leading edge at the wrist, hooked down
        w = J[2]
        h = bones[2]
        for k, dx in enumerate((-3, 1, 5)):
            c = w + np.array([sd * dx, 0, -6])
            h.box(f"finger{k}_{side}", tuple(c), (2, 2, 8), "skin")
            h.box(f"claw{k}_{side}", tuple(c + np.array([0, -0.5, -5])), (2, 2, 4), "claw", rotation=(45, 0, 0))

    # the tail: a bony tail in three bones, a pair of feathers off every few texels, a fan at the end
    parent = body
    for k in range(3):
        B[f"tail{k}"] = parent.group(f"tail{k}", tuple(TAIL[k]))
        parent = B[f"tail{k}"]
    B["tail_fan"] = parent.group("tail_fan", tuple(TAIL[3]))
    for k, (w_, h_) in enumerate(((14, 12), (10, 9), (7, 6))):
        a, b = TAIL[k], TAIL[k + 1]
        g = B[f"tail{k}"]
        box(g, f"tailbone{k}", (-w_ / 2, a[1] - h_ / 2, a[2] - 1), (w_ / 2, a[1] + h_ / 2, b[2] + 1), "skin")
        for j, f_ in enumerate((0.1, 0.45, 0.8)):            # overlapping, swept back: a frond, not a fishbone
            z = a[2] + (b[2] - a[2]) * f_
            L = 34 - 3 * (3 * k + j)
            for sd, side in SIDES.items():
                plane(g, f"frond{k}{j}_{side}", (sd * (w_ / 2 - 1), a[1] + (j % 2), z), L, 10, sd * 22.5, "wing")
    fan = B["tail_fan"]
    e = TAIL[3]
    box(fan, "tailtip", (-2.5, e[1] - 2, e[2] - 1), (2.5, e[1] + 2, e[2] + 8), "skin")
    for k, yaw in enumerate((-22.5, 0, 22.5)):
        plane(fan, f"fan{k}", (0, e[1] + (1 if k == 1 else 0), e[2] + 4), 28 if k == 1 else 24, 9, yaw, "wing")

    # the legs: tucked back under the tail in flight
    for sd, side in SIDES.items():
        hip, knee, hock, ball = (np.array(p, float) for p in ((sd * 9, Y - 8, 12), (sd * 10, Y - 13, 22),
                                                              (sd * 10, Y - 13, 32), (sd * 10, Y - 13, 40)))
        B[f"thigh_{side}"] = body.group(f"thigh_{side}", tuple(hip))
        B[f"shin_{side}"] = B[f"thigh_{side}"].group(f"shin_{side}", tuple(knee))
        B[f"foot_{side}"] = B[f"shin_{side}"].group(f"foot_{side}", tuple(hock))
        th, sh, ft = B[f"thigh_{side}"], B[f"shin_{side}"], B[f"foot_{side}"]
        # tucked flush under the rump: a feathered drumstick, the shin and foot laid back along the tail
        cross(th, f"thigh_{side}", (hip + knee) / 2 + np.array([0, 1, 0]), (11, 12, 15), "feather", rot=(22.5, 0, 0))
        box(sh, f"shin_{side}", (sd * 10 - 3, Y - 16, knee[2] - 1), (sd * 10 + 3, Y - 10, hock[2] + 1), "skin")
        box(ft, f"meta_{side}", (sd * 10 - 3, hock[1] - 3, hock[2] - 1), (sd * 10 + 3, hock[1] + 3, ball[2]), "leg")
        for k, yaw in enumerate((-22.5, 0, 22.5)):
            ft.box(f"toe{k}_{side}", (sd * 10 + math.sin(math.radians(yaw)) * 6, ball[1] - 1, ball[2] + 6),
                   (4, 4, 12), "leg", rotation=(0, yaw, 0))
            ft.box(f"tclaw{k}_{side}", (sd * 10 + math.sin(math.radians(yaw)) * 12, ball[1] - 2, ball[2] + 13),
                   (3, 3, 4), "claw", rotation=(-45, yaw, 0) if yaw == 0 else (0, yaw, 0))

    # the Rider
    hand = aviator(B, body, SEAT, R=3, lean=10)
    meet = (hand + world(Fh, (0, 3.4, -3.0))) / 2 + np.array([0, -4, 0])
    limb(B["rider_arm_left"], "rein_back", hand, meet, 1, 1, "leather_dk", extra=1)
    for sd in (-1, 1):
        limb(hd, f"rein_front{sd}", world(Fh, (sd * 2.05, 3.4, -3.2)), meet, 1, 1, "leather_dk", extra=1)
    return B


def aviator(B, parent, seat, R=3, lean=0.0):
    """The aviator Rider: vanilla's baby zombie (head 6, torso 4 x 5 x 2, limbs 2 x 5 x 2) at R, a leather flying jacket
    and a cap with ear flaps, goggles on the forehead, a red scarf streaming back (its own bone, for the wind), the
    reins in the left hand, an egg ready in the right (hidden until he drops one), and the picture sign. Returns the
    left fist."""
    F = frame(seat, np.eye(3), R)
    B["rider"] = parent.group("rider", tuple(seat))
    g = B["rider"]
    Fu = sub(F, (0, 0.4, 0), rx(-lean))
    lb(g, "torso", Fu, (-2, 0, -1), (2, 5, 1), "zskin")             # vanilla's baby zombie body (texture later)
    lb(g, "jacket", Fu, (-2.25, -0.4, -1.25), (2.25, 4.4, 1.25), "leather")
    lb(g, "collar", Fu, (-2.4, 4.0, -1.4), (2.4, 4.8, 1.4), "leather_dk")
    for sd in (-1, 1):                                             # legs astride, boots hanging
        H = np.array([sd * 1.0, 0.2, 0])
        d = dirv(55, 50, sd)
        limb(g, f"leg{sd}", world(F, H), world(F, H + d * 4), 2 * R, 2 * R, "leather_dk", side=F[1][:, 0])
    neck = world(Fu, (0, 5, 0))
    B["rider_scarf"] = g.group("rider_scarf", tuple(world(Fu, (0.4, 4.6, -1.4))))
    knot = world(Fu, (0.4, 4.6, -1.4))
    for k, (dx, dy, L) in enumerate(((0.35, 0.45, 18), (0.65, 0.12, 15))):
        d = _n(np.array([dx, dy, 1.0]))
        feather(B["rider_scarf"], f"scarf{k}", F0, knot, knot + d * L, 3.5, (0, 1, 0), "scarf", "scarf", thick=1)
    B["rider_head"] = g.group("rider_head", tuple(neck))
    hg = B["rider_head"]
    Fh = sub(Fu, (0, 5, 0), rx(-6))
    lb(hg, "head", Fh, (-3, 0, -3), (3, 6, 3), "zskin")
    lb(hg, "cap", Fh, (-3.3, 4.4, -3.3), (3.3, 6.7, 3.3), "leather")
    lb(hg, "cap_band", Fh, (-3.4, 4.7, -3.4), (3.4, 5.4, 3.4), "leather_dk")
    for sd in (-1, 1):
        lb(hg, f"flap{sd}", Fh, (sd * 3.25 - 0.35, 1.4, -1.3), (sd * 3.25 + 0.35, 4.6, 1.3), "leather")
        lb(hg, f"goggle{sd}", Fh, (sd * 1.6 - 1.1, 5.0, -3.75), (sd * 1.6 + 1.1, 6.3, -3.4), "goggle")
    out = None
    for sd, side, (p, ab) in ((-1, "left", (78, 8)), (1, "right", (150, 30))):
        Sh = np.array([sd * 3.0, 4.4, 0])
        B[f"rider_arm_{side}"] = g.group(f"rider_arm_{side}", tuple(world(Fu, Sh)))
        ag = B[f"rider_arm_{side}"]
        d = dirv(p, ab, sd)
        a, h = world(Fu, Sh - d * 0.6), world(Fu, Sh + d * 5)
        limb(ag, "arm", a, h, 2 * R, 2 * R, "leather", side=Fu[1][:, 0])
        if side == "left":
            out = h
            B["rider_sign"] = ag.group("rider_sign", tuple(h))        # the picture sign, as on model 1
            sg = B["rider_sign"]
            sg.visible = False
            up = np.array([0, 1.0, 0])
            limb(sg, "stick", h - up * 2, h + up * 9 * R, 1.2 * R, 1.2 * R, "wood")
            fbox(sg, "board", h + up * (9 * R + 4) + np.array([0, 0, -1.5]), (1, 0, 0), (0, 1, 0),
                 (8 * R, 6.67 * R, 1), "sign")
        else:
            B["rider_egg"] = ag.group("rider_egg", tuple(h))
            B["rider_egg"].visible = False
            s1.egg(B["rider_egg"], "egg", h + np.array([0, 4, 0]), 7)
    return out


# ==== poses =============================================================================================================

def wings(up, fore=0.0, hand=0.0, sweep=0.0, fold=0.0):
    """Both wings: `up` raises the arm (degrees, a z turn mirrored per side), `fore`/`hand` bend further out along it,
    `sweep` swings the arm back (a y turn), `fold` folds the hand back along the forearm."""
    out = {}
    for sd, side in SIDES.items():
        out[f"wing_{side}"] = (0, -sd * sweep, sd * up)
        out[f"forearm_{side}"] = (0, -sd * fold * 0.4, sd * fore)
        out[f"hand_{side}"] = (0, -sd * fold, sd * hand)
    return out


def legs(thigh, shin, foot, spread=0.0):
    out = {}
    for sd, side in SIDES.items():
        out[f"thigh_{side}"] = (thigh, 0, -sd * spread)
        out[f"shin_{side}"] = (shin, 0, 0)
        out[f"foot_{side}"] = (foot, 0, 0)
    return out


def tail(*pitch, yaw=(0, 0, 0, 0)):
    return {f"tail{k}" if k < 3 else "tail_fan": (pitch[k], yaw[k], 0) for k in range(4)}


GROUND = ("crash", "takeoff")
POSES = {
    "glide": {"rot": dict(wings(6, 2, 2))},
    "flap_up": {"rot": dict(wings(42, 14, -12, sweep=-6), body=(4, 0, 0), neck=(-4, 0, 0), **tail(-4, -2, 0, 0))},
    "flap_down": {"rot": dict(wings(-30, -10, -18, sweep=6), body=(-4, 0, 0), neck=(4, 0, 0), **tail(4, 3, 2, 0),
                              **legs(-10, 0, 0))},
    "bank": {"rot": dict(wings(8, 2, 2), missing_link=(0, -10, 28), neck=(0, -8, -14), hi_head=(0, -10, -10),
                         **tail(0, 0, 0, 0, yaw=(6, 8, 10, 12)))},
    "bomb_drop": {"rot": dict(wings(10, 4, 0), missing_link=(0, 0, -10), rider=(0, 0, -28), rider_head=(26, 0, -10),
                              rider_arm_right=(70, 0, -40), rider_arm_left=(-20, 0, 0)), "show": ["rider_egg"]},
    "swoop_tell": {"rot": dict(wings(36, 10, 0, sweep=-18), missing_link=(26, 0, 0), neck=(18, 0, 0),
                               hi_head=(10, 0, 0), jaw=(-20, 0, 0), **tail(-10, -8, -6, 0), **legs(40, -20, -30),
                               rider_arm_left=(-10, 0, 20)), "show": ["rider_sign"]},
    "swoop": {"rot": dict(wings(14, 0, 0, sweep=42, fold=30), missing_link=(-28, 0, 0), neck=(-6, 0, 0),
                          hi_head=(-10, 0, 0), jaw=(-26, 0, 0), **tail(8, 6, 4, 0), **legs(80, -60, -40),
                          rider=(-16, 0, 0), rider_head=(-12, 0, 0))},
    "screech": {"rot": dict(wings(24, 18, 10, sweep=-10), body=(16, 0, 0), neck=(26, 0, 0), hi_head=(22, 0, 0),
                            jaw=(-34, 0, 0), **tail(-10, -6, -4, 0), rider=(-12, 0, 0),
                            rider_arm_right=(-120, 0, -30), rider_arm_left=(-140, 0, 30))},
    "crash": {"rot": dict(wings(-12, -6, -4, sweep=-14), missing_link=(-4, 0, 6), neck=(-24, 0, 0),
                          hi_head=(-18, 20, 34), jaw=(-24, 0, 0), **tail(6, 4, 2, 0, yaw=(0, 10, 16, 10)),
                          **legs(120, -60, -30, spread=20), rider=(0, 0, 70), rider_head=(0, 0, 20)),
              "off": {"rider": (-46, -44, 6)}},
    "takeoff": {"rot": dict(wings(56, 20, -10, sweep=-12), body=(14, 0, 0), neck=(10, 0, 0), hi_head=(6, 0, 0),
                            **tail(-8, -4, -2, 0), **legs(-74, 60, 14))},
}
TITLES = {"glide": "glide (the bind pose)", "flap_up": "wing beat: up", "flap_down": "wing beat: down",
          "bank": "banking turn", "bomb_drop": "bombing run: the Rider drops an egg",
          "swoop_tell": "swoop tell: pull up, claws forward, the sign", "swoop": "the swoop: diving down the line",
          "screech": "screech: wings flared, beak wide", "crash": "crash landing (the damage window)",
          "takeoff": "takeoff from the floor"}
POSE_VIEWS = [
    {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
    {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 9.0, "dist": 17, "target_z": 3.2},
]


def hitbox_bounds():
    """The body (not the wings, neck, head or tail): 2.5 blocks wide, 2.5 tall, 3.75 long, centred on the glide."""
    return (-20.0, Y - 18.0, -34.0), (20.0, Y + 22.0, 26.0)


LIFT = 48                                   # renders only: flight poses drawn 3 blocks up, off the floor


def placed(m, key):
    """The pose's boxes: flight poses drawn in the air (LIFT), the floor poses set down."""
    bx = boxes(m, ground=key in GROUND)
    if key not in GROUND:
        bx = [dict(b, corners=[[p[0], p[1] + LIFT, p[2]] for p in b["corners"]]) for b in bx]
    return bx


def render_pose(m, key):
    apply(m, POSES[key])
    bx = placed(m, key)
    v2.run_blender(bx, OUT / "poses" / key, POSE_VIEWS)
    lo = min(min(p[1] for p in b["corners"]) for b in bx)
    return key, round(lo / 16, 2)


def build():
    m = Model(NAME)
    build_link(m)
    snap(m)
    return m


def main(args):
    v2.PALETTE.update(PALETTE)
    a2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    m = build()
    keys = [k for k in POSES if k in args] or list(POSES)
    reset(m)
    bx = placed(m, "glide")
    frm, to = hitbox_bounds()
    frm, to = (frm[0], frm[1] + LIFT, frm[2]), (to[0], to[1] + LIFT, to[2])
    hb = [dict(b, color=[v * 0.55 + 0.4 for v in b["color"]]) for b in bx]
    corners = [[x, y, z] for x in (frm[0], to[0]) for y in (frm[1], to[1]) for z in (frm[2], to[2])]
    jobs = [
        (bx, OUT / "bind", [
            {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 34, "height": 10.0, "dist": 17, "target_z": 3.4},
            {"name": "front", "mode": "flat", "camera": "persp", "yaw": -6, "height": 4.6, "dist": 16, "target_z": 3.6,
             "player": False},
            {"name": "back", "mode": "flat", "camera": "persp", "yaw": 160, "height": 9.0, "dist": 13, "target_z": 4.0,
             "player": False},
            {"name": "top", "mode": "flat", "camera": "persp", "yaw": 0, "height": 21, "dist": 1.0, "lens": 30},
            {"name": "below", "mode": "flat", "camera": "persp", "yaw": 24, "height": 1.62, "dist": 9, "lens": 22,
             "player": False, "target_z": 3.6},
            {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": -40, "height": 8.0, "dist": 17,
             "target_z": 3.2}]),
        (hb + [{"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.35, "corners": corners}],
         OUT / "hitbox", [{"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
                          {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}]),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(v2.run_blender, *j) for j in jobs]
        lows = dict(pool.map(lambda k: render_pose(build(), k), keys))
        for f in futs:
            f.result()
    if "nosheet" in args:
        print(lows)
        return
    reset(m)
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    bb = m.to_bbmodel()
    add_hitbox(bb, *hitbox_bounds())
    (design / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    stats = dict(m.stats(), model=NAME, hitbox_blocks=[round((t - s_) / 16, 2) for s_, t in zip(frm, to)],
                 lowest_point_per_pose_blocks=lows)
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    a2.OUT = OUT
    (OUT / "parts.md").write_text(parts(m) + "\n", encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def parts(m):
    rows = [f"### `{m.name}`", "", "| Bone | Parent | Cubes | Materials |", "|---|---|---|---|"]
    for g in m.groups:
        if g.name == "missing_link":
            continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent is not None and g.parent.name not in ("root", "missing_link") else "-"
        note = " (hidden)" if not g.visible else ""
        rows.append(f"| `{g.name}`{note} | {parent} | {len(cubes)} | {', '.join(mats) or '-'} |")
    return "\n".join(rows)


def sheets():
    pad, top = 10, 56
    keys = list(POSES)
    tw, th = 330, 270
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 2 * 3 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Missing Link, session 2: key poses (side, front, clay)", font=sheet._font(24),
            fill=sheet.INK)
    for i, key in enumerate(keys):
        c, block = i % 5, i // 5
        for r, v in enumerate(("side", "front", "clay")):
            x, y = pad + c * (tw + pad), top + (block * 3 + r) * (th + 26 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            if r == 2:
                dr.text((x, y + th + 4), TITLES[key], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "bind" / "hero.png", "the glide (bind pose)"), (OUT / "bind" / "front.png", "front"),
             (OUT / "bind" / "back.png", "the back and the Rider"), (OUT / "bind" / "top.png", "from above"),
             (OUT / "bind" / "below.png", "a player's view from below"), (OUT / "bind" / "q_clay.png", "clay"),
             (OUT / "hitbox" / "side.png", "hitbox, side"), (OUT / "hitbox" / "front.png", "hitbox, front")]
    tw, th = 400, 320
    img = Image.new("RGB", (pad + 4 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Missing Link, session 2: the glide, the Rider and the hitbox", font=sheet._font(24),
            fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 4) * (tw + pad), top + (i // 4) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "design.png")


if __name__ == "__main__":
    main(sys.argv[1:])
