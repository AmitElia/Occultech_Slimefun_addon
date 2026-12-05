"""Gallus, the Broiler (model 3 of 4), session 1: three body plans (docs/art/bosses/gallus/ancestor/plan.md).

The third step of the backwards evolution: the flier has become a giant, fat, modern farm chicken, too heavy to fly.
It tries anyway (flaps, hops two blocks and belly-flops into a shockwave), waddles into charges, slaps with its wings
and lays eggs from the ground. Full cartoon. The Rider is a rodeo cowboy riding a bucking bird.

Built the way the approved models were (missing_link_s2.py), not as a blockout: whole-texel boxes, round masses as
crossed boxes, every turn one free angle (0, 22.5 or 45 degrees about one axis), vanilla's chicken head at exactly 6x.
- A, the Barrel: vanilla's chicken pumped up. Its box body has swollen into a long round barrel with a sagging belly;
  the head sits on the front corner as on vanilla's, the little slab wings are far too small for it, the stick legs
  have become short stout drumsticks.
- B, the Fluffball (after the silkie breed): all fluff, a round shaggy cloud with no legs to see, big feathered feet
  poking out under it, a pom-pom crest flopping over the eyes, the outline broken by tufts.
- C, the Strongman: chest-proud and top-heavy, a huge puffed-out breast over a narrow waist and big drumstick thighs,
  the wings planted on its hips like fists (akimbo). The wing slap is a strongman's swat.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from tools/art: python bosses/broiler_s1.py [A] [B] [C]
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
from bosses.dread_concepts import limb  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s1_concepts"
PALETTE = {
    "feather": (238, 236, 228), "fluff": (244, 242, 236), "belly": (230, 222, 200), "shade": (214, 210, 200),
    "beak": (238, 178, 50), "wattle": (204, 40, 40), "comb": (210, 36, 42), "eye": (22, 20, 24),
    "leg": (232, 170, 54), "claw": (70, 58, 52), "egg": (246, 240, 222),
    # the rodeo Rider
    "zskin": (82, 130, 62), "zface": (24, 40, 20), "shirt": (70, 104, 160), "vest": (120, 76, 42),
    "jeans": (54, 72, 112), "hat": (150, 104, 62), "hatband": (70, 46, 30), "bandana": (200, 44, 40),
    "rope": (196, 160, 100), "leather": (110, 70, 40), "boot": (80, 52, 32),
}
S = 6                                         # vanilla's chicken head scale: one vanilla pixel = 6 units


# ==== shapes ============================================================================================================

def box(g, name, c, size, mat, rot=(0, 0, 0)):
    return g.box(name, tuple(float(v) for v in c), tuple(float(v) for v in size), mat, rotation=tuple(rot))


def mass(g, name, c, size, mat, rot=(0, 0, 0), k=None):
    """A round mass: three boxes, the full section with its corners cut in two steps (w x h-2k, w-k x h-k, w-2k x h),
    each a texel shorter than the last so no two ends share a plane. Reads round from the front, clean from the side."""
    w, h, L = size
    k = k if k is not None else max(2, round(min(w, h) * 0.2))
    box(g, f"{name}_a", c, (w, h - 2 * k, L), mat, rot)
    box(g, f"{name}_b", c, (w - k, h - k, L - 1), mat, rot)
    box(g, f"{name}_c", c, (w - 2 * k, h, L - 2), mat, rot)


def bev(g, name, c, size, mat, k=None, rot=(0, 0, 0)):
    """A bevelled box: every edge cut at 45 degrees by k, the way a Blockbench modeller rounds a big mass. Three core
    boxes (each with two of its axes k shorter at each end), one 45-degree turned box along each of the twelve edges
    (its diagonal lies on the cut), and a box that half-fills the eight corners. Every turn is one free 45 about one
    axis; a mass turned as a whole sits in its own bone (`rot`), so its parts stay free."""
    w, h, L = (float(v) for v in size)
    k = float(k if k is not None else round(min(w, h, L) * 0.22))
    if any(rot):
        g = g.group(f"{name}_bone", tuple(c), tuple(rot))
    cx, cy, cz = (float(v) for v in c)
    box(g, f"{name}_x", c, (w, h - 2 * k, L - 2 * k), mat)
    box(g, f"{name}_y", c, (w - 2 * k, h, L - 2 * k), mat)
    box(g, f"{name}_z", c, (w - 2 * k, h - 2 * k, L), mat)
    box(g, f"{name}_k", c, (w - k, h - k, L - k), mat)
    d = k * math.sqrt(2)
    for i, (sa, sb) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box(g, f"{name}_ex{i}", (cx, cy + sa * (h / 2 - k), cz + sb * (L / 2 - k)), (w - 2 * k, d, d), mat, (45, 0, 0))
        box(g, f"{name}_ey{i}", (cx + sa * (w / 2 - k), cy, cz + sb * (L / 2 - k)), (d, h - 2 * k, d), mat, (0, 45, 0))
        box(g, f"{name}_ez{i}", (cx + sa * (w / 2 - k), cy + sb * (h / 2 - k), cz), (d, d, L - 2 * k), mat, (0, 0, 45))


def chicken_head(g, name, at, comb=True):
    """Vanilla's chicken head at exactly 6x, square on: the 4 x 6 x 3 head, the 4 x 2 x 2 bill, the 2 x 2 x 2 wattle,
    the eyes on the front corners. `at` = the bottom of the head box, at its back face's middle. Returns the face's z."""
    x0, y0, z0 = at
    zf = z0 - 3 * S
    box(g, f"{name}_head", (x0, y0 + 3 * S, z0 - 1.5 * S), (4 * S, 6 * S, 3 * S), "feather")
    box(g, f"{name}_bill", (x0, y0 + 3.5 * S, zf - S), (4 * S, 2 * S, 2 * S), "beak")
    box(g, f"{name}_wattle", (x0, y0 + 1.5 * S, zf - 0.5 * S), (2 * S, 2 * S, 2 * S), "wattle")
    for sd in (-1, 1):
        box(g, f"{name}_eye{sd}", (x0 + sd * 1.5 * S, y0 + 4.5 * S, zf - 0.5), (S, S, 1), "eye")
        box(g, f"{name}_eyes{sd}", (x0 + sd * (2 * S + 0.5), y0 + 4.5 * S, zf + 0.5 * S), (1, S, S), "eye")
    if comb:                                          # a modern hen's single comb: one blade with three rounded points
        top = y0 + 6 * S
        box(g, f"{name}_comb", (x0, top + 3, z0 - 1.6 * S), (S, 6, 2.6 * S), "comb")
        for i, (dz, h) in enumerate(((-0.9, 9), (0.0, 13), (0.9, 9))):
            box(g, f"{name}_combpt{i}", (x0, top + h / 2 + 2, z0 - 1.6 * S + dz * S), (S, h, S - 1), "comb")
    return zf


def foot(g, name, at, toe=22, w=7, spread=22.5):
    """A chicken foot on the floor: three forward toes at -spread / 0 / +spread degrees, a back toe, a claw on each."""
    x, z = at
    for i, a in enumerate((-spread, 0.0, spread)):
        r = math.radians(a)
        d = np.array([math.sin(r), 0, -math.cos(r)])
        c = np.array([x, w / 2, z]) + d * toe / 2
        box(g, f"{name}_toe{i}", c, (w, w, toe), "leg", (0, -a, 0))
        box(g, f"{name}_claw{i}", c + d * (toe / 2 + 2), (w - 2, w - 2, 4), "claw", (0, -a, 0))
    box(g, f"{name}_heel", (x, w / 2, z + toe * 0.3), (w - 1, w - 1, toe * 0.45), "leg")


def leg(g, name, x, foot_z, shank_L, shank_w, thigh, toe=24, toe_w=8, knee=22.5, hip=22.5):
    """A chicken leg with a bend in it: the orange shank leans back from the foot to the hock (`knee` degrees), the
    feathered drumstick leans forward from there up into the body (`hip` degrees). Returns the drumstick's top."""
    a, b = math.radians(knee), math.radians(hip)
    foot_pt = np.array([x, toe_w, foot_z], float)
    u = np.array([0, math.cos(a), math.sin(a)])                 # up and back (+z)
    box(g, f"{name}_shank", foot_pt + u * shank_L / 2, (shank_w, shank_L, shank_w), "leg", (knee, 0, 0))
    hock = foot_pt + u * shank_L
    v = np.array([0, math.cos(b), -math.sin(b)])                # up and forward (-z)
    tw, tL, td = thigh
    top = hock + v * (tL - 6)
    bev(g, f"{name}_drum", hock + v * (tL / 2 - 6), (tw, tL, td), "feather", k=round(min(tw, td) * 0.28),
        rot=(-hip, 0, 0))
    foot(g, f"{name}_foot", (x, foot_z), toe, toe_w)
    return top


def slab_wing(g, name, x, y, z, h, L, t=8, rot=(22.5, 0, 0)):
    """A folded wing: a bevelled slab on the body's side, tipped like the body (front up, tips down at the back), its
    back edge cut into three stepped primaries."""
    w = g.group(f"{name}_bone", (x, y, z), rot)
    bev(w, name, (x, y, z), (t, h, L), "feather", k=3)
    for i in range(3):
        hh = h / 3
        n = 12 - 3 * i
        box(w, f"{name}_tip{i}", (x, y + h / 2 - hh * (i + 0.5), z + L / 2 + n / 2 - 1), (t - 2, hh - 1, n), "shade")


def egg(g, name, at, h=24):
    """A laid egg standing on the floor: three round masses, the blunt end down."""
    x, z = at
    w = round(h * 0.72)
    bev(g, f"{name}_low", (x, h * 0.36, z), (w, h * 0.72, w), "egg", k=round(w * 0.3))
    bev(g, f"{name}_top", (x, h * 0.74, z), (round(w * 0.74), h * 0.5, round(w * 0.74)), "egg", k=round(w * 0.24))


def cowboy(g, name, seat, splay=45.0):
    """The rodeo Rider: vanilla's baby zombie at exactly 3x (head 6, torso 4 x 5 x 2, limbs 2 x 5 x 2), straddling the
    bird with his legs splayed over its back, a cowboy hat with curled sides, a red bandana, a leather vest; the reins
    in his left hand, a lasso swung over his head in the right. Returns the left hand's point (for the reins)."""
    R = 3
    x, y, z = seat
    box(g, f"{name}_torso", (x, y + 7.5, z), (4 * R, 5 * R, 2 * R), "shirt")
    for sd in (-1, 1):
        box(g, f"{name}_vest{sd}", (x + sd * 3.5, y + 7.5, z), (5, 5 * R + 1, 2 * R + 1), "vest")
    box(g, f"{name}_bandana", (x, y + 14, z), (4 * R + 1, 3, 2 * R + 1), "bandana")
    box(g, f"{name}_bandana_tip", (x, y + 11, z - R - 0.5), (6, 6, 1), "bandana", (0, 0, 45))
    hy = y + 15
    box(g, f"{name}_head", (x, hy + 3 * R, z), (6 * R, 6 * R, 6 * R), "zskin")
    for sd in (-1, 1):
        box(g, f"{name}_eye{sd}", (x + sd * 1.5 * R, hy + 3.5 * R, z - 3 * R - 0.5), (R, R, 1), "zface")
    box(g, f"{name}_mouth", (x, hy + 1.6 * R, z - 3 * R - 0.5), (3 * R, 1, 1), "zface")
    # bare-headed: a tuft of hair; the hat is waved overhead (the rodeo "yee-haw")
    box(g, f"{name}_hair", (x, hy + 6 * R + 1, z), (6 * R + 1, 3, 6 * R + 1), "hatband")
    # the legs splayed over the back, boots at the ends
    for sd in (-1, 1):
        a = math.radians(splay)
        d = np.array([sd * math.sin(a), -math.cos(a), 0])
        c = np.array([x + sd * R, y, z]) + d * 7.5
        box(g, f"{name}_leg{sd}", c, (2 * R, 5 * R, 2 * R), "jeans", (0, 0, -sd * splay))
        box(g, f"{name}_boot{sd}", c + d * 8.5, (2 * R + 1, 5, 2 * R + 1), "boot", (0, 0, -sd * splay))
    # arms: the left forward to the reins, the right straight up swinging the lasso
    box(g, f"{name}_arml", (x - 3 * R, y + 12, z - 6), (2 * R, 2 * R, 5 * R), "shirt", (22.5, 0, 0))
    hand = np.array([x - 3 * R, y + 9, z - 13.0])
    box(g, f"{name}_armr", (x + 3 * R + 2, y + 22, z), (2 * R, 5 * R, 2 * R), "shirt", (0, 0, -22.5))
    # the hat in his raised hand, tipped out: a wide brim with its sides curled up, a dented crown, a band
    hat = g.group(f"{name}_hat_bone", (x + 3 * R + 8, y + 34, z), (0, 0, -22.5))
    hx, hyy = x + 3 * R + 8, y + 34
    box(hat, f"{name}_brim", (hx, hyy, z), (24, 2, 28), "hat")
    for sd in (-1, 1):
        box(hat, f"{name}_curl{sd}", (hx + sd * 13, hyy + 2, z), (6, 2, 26), "hat", (0, 0, sd * 45))
    box(hat, f"{name}_crown", (hx, hyy + 6, z + 1), (16, 10, 16), "hat")
    box(hat, f"{name}_dent", (hx, hyy + 11, z + 1), (5, 2, 12), "hatband")
    box(hat, f"{name}_band", (hx, hyy + 2.5, z + 1), (17, 3, 17), "hatband")
    return hand


def reins(g, name, hand, bill):
    for sd in (-1, 1):
        limb(g, f"{name}{sd}", hand, np.asarray(bill, float) + np.array([sd * 12.5, 0, 0]), 1.2, 1.2, "leather")


# ==== the takes =========================================================================================================

def hen_tail(g, name, at, L, w, mat="feather", depth=20):
    """A hen's tail: a fan of bevelled feather slabs standing in the body's plane (broad from the side, thin from the
    front), at 0, 22.5 and 45 degrees back from upright, the upright one longest."""
    x, y, z = at
    for i, (ang, f) in enumerate(((0.0, 0.85), (22.5, 1.0), (45.0, 0.8))):
        r = math.radians(ang)
        d = np.array([0, math.cos(r), math.sin(r)])
        c = np.array([x, y, z], float) + d * L * f / 2
        t = g.group(f"{name}{i}_bone", tuple(c), (ang, 0, 0))
        bev(t, f"{name}{i}", c, (w - 4 * i, L * f, depth), mat, k=5)


def take_a(g):
    """The Barrel: a classic hen's profile, inflated: the body tipped up at the front, a deep breast, fluffy pants at
    the back, a short neck with a collar, a hen's tail, the folded wings too small for it, bent legs."""
    bev(g, "body", (0, 66, 6), (96, 76, 106), "feather", k=16, rot=(22.5, 0, 0))
    bev(g, "breast", (0, 58, -36), (84, 66, 40), "belly", k=16, rot=(22.5, 0, 0))
    bev(g, "pants", (0, 40, 32), (88, 40, 44), "feather", k=14)
    bev(g, "neck", (0, 102, -42), (40, 44, 34), "feather", k=10, rot=(-22.5, 0, 0))
    bev(g, "collar", (0, 96, -34), (60, 22, 46), "feather", k=8)
    zf = chicken_head(g, "head", (0, 112, -50))
    hen_tail(g, "tail", (0, 84, 46), 50, 26)
    for sd in (-1, 1):
        slab_wing(g, f"wing{sd}", sd * 51, 70, 8, 40, 62, t=10)
        leg(g, f"leg{sd}", sd * 26, -8, 28, 12, (28, 34, 30))
    box(g, "saddle", (0, 110, 12), (34, 4, 30), "leather", (22.5, 0, 0))
    hand = cowboy(g, "rider", (0, 112, 12))
    reins(g, "rein", hand, (0, 112 + 3.5 * S, zf - S))
    egg(g, "egg", (30, 90))
    return "the Barrel"


def take_b(g):
    """The Fluffball: a silkie, a round shaggy ball of fluff, a pom-pom crest and a beard, feathered feet."""
    Y = 64
    bev(g, "body", (0, Y, 0), (104, 90, 100), "fluff", k=24, rot=(22.5, 0, 0))    # two bevelled masses crossed at
    bev(g, "body2", (0, Y, 0), (100, 90, 100), "fluff", k=24, rot=(-22.5, 0, 0))  # +-22.5: round from the side
    hen_tail(g, "tail", (0, Y + 24, 44), 40, 34, mat="fluff")
    for i, (x, y, z, w, h) in enumerate(((0, Y + 44, 22, 60, 30),)):
        bev(g, f"lump{i}", (x, y, z), (w, h, w), "fluff", k=round(min(w, h) * 0.3))
    bev(g, "neck", (0, Y + 40, -42), (46, 34, 36), "fluff", k=10)
    hy = Y + 40
    zf = chicken_head(g, "head", (0, hy, -48), comb=False)
    # the pom-pom: a round fluff crest on the crown flopping forward over the eyes; a beard of fluff under the bill
    bev(g, "pompom", (0, hy + 6 * S + 12, -48 - 1.5 * S), (58, 40, 50), "fluff", k=14)     # a big fluffy afro
    bev(g, "pompom_top", (0, hy + 6 * S + 30, -48 - 1.5 * S + 2), (40, 14, 36), "fluff", k=6)
    bev(g, "fringe", (0, hy + 6 * S - 1, -48 - 3 * S - 4), (36, 12, 10), "fluff", k=4)    # flopping over the eyes
    bev(g, "muff", (0, hy + 6, -48 - 1.5 * S - 2), (34, 16, 24), "fluff", k=6)
    for sd in (-1, 1):
        x = sd * 30
        leg(g, f"leg{sd}", x, -24, 18, 12, (30, 30, 30), knee=22.5, hip=22.5)
        bev(g, f"boot{sd}", (x, 12, -20), (22, 14, 22), "fluff", k=6)              # feathered shanks
        box(g, f"fringe{sd}", (x + sd * 15, 6, -24), (14, 3, 20), "fluff", (0, 0, sd * 22.5))
        slab_wing(g, f"wing{sd}", sd * 52, Y + 2, 6, 40, 50, t=10)
    box(g, "saddle", (0, Y + 47, 6), (34, 4, 30), "leather")
    hand = cowboy(g, "rider", (0, Y + 49, 6))
    reins(g, "rein", hand, (0, hy + 3.5 * S, zf - S))
    egg(g, "egg", (34, 88))
    return "the Fluffball"


def strong_leg(g, name, sd, hip, foot_x, foot_z, toe=26):
    """A power-stance leg: a big round drumstick slanting out and down from the hip (one 22.5 roll about z, in its own
    bone), then the orange shank leaning back 22.5 from the foot up to the hock under it. Front view: an A-frame."""
    hx, hy, hz = hip
    a = math.radians(22.5)
    shank_L, sw = 30, 14
    hock = np.array([foot_x, 8 + shank_L * math.cos(a), foot_z + shank_L * math.sin(a)])
    box(g, f"{name}_shank", (foot_x, 8 + shank_L * math.cos(a) / 2, foot_z + shank_L * math.sin(a) / 2),
        (sw, shank_L, sw), "leg", (22.5, 0, 0))
    top = np.array([hx, hy, hz])
    mid = (top + hock) / 2 + np.array([0, 4, 0])
    L = float(np.linalg.norm(top - hock)) + 14
    bev(g, f"{name}_drum", tuple(mid), (40, L, 42), "feather", k=12, rot=(0, 0, sd * 22.5))
    box(g, f"{name}_hock", tuple(hock), (sw + 2, 10, sw + 2), "leg")
    foot(g, f"{name}_foot", (foot_x, foot_z), toe, 8)


def akimbo(g, name, sd, shoulder, elbow, hip_pt, depth=34):
    """A wing planted on the hip like a fist: a broad feathered slab out and down from the shoulder at 45 degrees, a
    rounded elbow, a second slab back in to the hip at 45 degrees, its primaries bunched there into a fist."""
    sh, el, hp = (np.array(p, float) for p in (shoulder, elbow, hip_pt))
    for part, a, b, t, ang in (("up", sh, el, 16, sd * 45), ("lo", el, hp, 14, -sd * 45)):
        L = float(np.linalg.norm(b - a)) + 8
        bev(g, f"{name}_{part}", tuple((a + b) / 2), (t, L, depth), "feather", k=5, rot=(0, 0, ang))
    bev(g, f"{name}_elbow", tuple(el), (20, 20, depth + 2), "feather", k=6)
    bev(g, f"{name}_fist", tuple(hp + [sd * 2, 0, 4]), (22, 22, depth - 4), "shade", k=7)
    for i, dy in enumerate((-8, 0, 8)):                       # the bunched primaries poking out behind the fist
        box(g, f"{name}_prim{i}", tuple(hp + [sd * 2, dy, depth / 2 + 6 - abs(dy) / 2]), (8, 7, 14 - abs(dy) / 2),
            "shade")


def take_c(g):
    """The Strongman: a pigeon chest thrust out, the head held high and proud on its neck, the tail cocked up behind,
    the Rider in the dip between; from the front an hourglass (broad pecs, round breast, narrow waist, legs in an
    A-frame), the wings planted on the hips."""
    # the breast: two bevelled masses crossed at +-22.5, so it is round from the side, pushed forward and up
    bev(g, "breast", (0, 102, -16), (98, 72, 80), "feather", k=24, rot=(22.5, 0, 0))
    bev(g, "belly", (0, 82, -22), (70, 40, 56), "belly", k=14, rot=(-22.5, 0, 0))   # the breast's round underside
    bev(g, "pecs", (0, 122, 0), (118, 30, 44), "feather", k=12)                     # the shoulders: the top of the V
    bev(g, "waist", (0, 64, 12), (54, 34, 50), "feather", k=12)
    bev(g, "rump", (0, 82, 34), (66, 50, 46), "feather", k=14, rot=(22.5, 0, 0))
    hen_tail(g, "tail", (0, 94, 46), 58, 32, depth=32)                                         # cocked up, proud
    # the neck rising from the top of the chest, tipped back a little: the head held high over the thrust-out breast
    bev(g, "neck", (0, 138, -34), (38, 40, 34), "feather", k=10, rot=(22.5, 0, 0))
    bev(g, "collar", (0, 130, -28), (62, 20, 50), "feather", k=8)
    zf = chicken_head(g, "head", (0, 148, -36))
    for sd in (-1, 1):
        strong_leg(g, f"leg{sd}", sd, (sd * 20, 64, 10), sd * 40, -6)
        akimbo(g, f"wing{sd}", sd, (sd * 56, 120, -4), (sd * 76, 98, 2), (sd * 44, 64, 6))
    box(g, "saddle", (0, 124, 22), (32, 4, 28), "leather", (22.5, 0, 0))
    hand = cowboy(g, "rider", (0, 126, 22))
    reins(g, "rein", hand, (0, 148 + 3.5 * S, zf - S))
    egg(g, "egg", (32, 84))
    return "the Strongman"


TAKES = {"A": take_a, "B": take_b, "C": take_c}


def build_rex():
    """The approved model 1 at its design lock, for the side-by-side: hidden bones (signs, the thrown hat) left out."""
    from bosses import ancestor_s2 as as2
    m = Model("rex_cmp")
    as2.build_rex(m)
    m.cubes = [c for c in m.cubes if not as2.hidden(c.group)]
    v2.PALETTE.update({k: v for k, v in as2.PALETTE.items() if k not in PALETTE})
    return m, "model 1, the Rex (approved)"

# ==== renders ===========================================================================================================

VIEWS = [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
         {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
         {"name": "q_sil", "mode": "silhouette", "camera": "persp", "yaw": 40, "height": 3.0, "dist": 18, "player": True},
         {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": 40, "height": 3.0, "dist": 18, "player": True},
         {"name": "q_flat", "mode": "flat", "camera": "persp", "yaw": -38, "height": 3.6, "dist": 18, "player": True},
         {"name": "eye", "mode": "flat", "camera": "persp", "yaw": 20, "height": 1.62, "player": False, "lens": 22,
          "dist": 11}]


def build(take):
    if take == "R":
        return build_rex()
    m = Model(f"broiler_s1_{take}")
    g = m.group("root", (0, 0, 0))
    title = TAKES[take](g)
    return m, title


def render(take, views=VIEWS, sub=""):
    m, title = build(take)
    d = OUT / take / sub if sub else OUT / take
    d.mkdir(parents=True, exist_ok=True)
    job = d / "render_job.json"
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": views,
                               "res": [800, 700], "sky": (0.16, 0.15, 0.19)}), encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    size = json.loads(r.stdout.split("RENDER_DONE", 1)[1].strip().splitlines()[0])["size_blocks"]
    return title, len(m.cubes), size


HEADS = {"A": (0, 130, -62), "B": (0, 122, -60), "C": (0, 166, -54)}
SEATS = {"A": (0, 124, 12), "B": (0, 125, 6), "C": (0, 138, 22)}


def closeups(takes):
    """Close-ups before showing anything: the face, the Rider, a foot, per take (flat colour)."""
    def views(t):
        h, r = np.array(HEADS[t], float), np.array(SEATS[t], float)
        return [{"name": "c_face", "mode": "flat", "camera": "persp", "eye": (h + [-34, 10, -70]).tolist(),
                 "look": h.tolist(), "lens": 40, "player": False},
                {"name": "c_rider", "mode": "flat", "camera": "persp", "eye": (r + [60, 30, -70]).tolist(),
                 "look": (r + [0, 8, 0]).tolist(), "lens": 40, "player": False},
                {"name": "c_foot", "mode": "flat", "camera": "persp", "eye": [-70, 40, -110], "look": [-26, 14, -12],
                 "lens": 40, "player": False}]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda t: render(t, views(t), "close"), takes))
    tw, th, pad = 400, 350, 10
    img = Image.new("RGB", (3 * (tw + pad) + 120, len(takes) * (th + pad) + 50), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Broiler session 1: close-ups (face, Rider, foot)", font=sheet._font(22), fill=sheet.INK)
    for r, t in enumerate(takes):
        dr.text((pad, 50 + r * (th + pad) + th // 2), t, font=sheet._font(30), fill=sheet.INK)
        for c, n in enumerate(("c_face", "c_rider", "c_foot")):
            img.paste(sheet._tile(OUT / t / "close" / f"{n}.png", tw, th), (110 + c * (tw + pad), 50 + r * (th + pad)))
    img.save(OUT / "closeups.png")


def main(args):
    v2.PALETTE.update(PALETTE)
    if "close" in args:
        return closeups([t for t in "ABC" if t in args] or list("ABC"))
    takes = [t for t in "ABCR" if t in args] or list("ABCR")
    with ThreadPoolExecutor(max_workers=4) as pool:
        info = dict(zip(takes, pool.map(render, takes)))
    tw, th, pad, top, lw = 330, 290, 10, 56, 200
    img = Image.new("RGB", (lw + len(VIEWS) * (tw + pad), top + len(takes) * (th + pad) + 20), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Broiler, session 1  (side, front, three-quarter, clay, colour, player's eye)",
            font=sheet._font(24), fill=sheet.INK)
    for r, t in enumerate(takes):
        y = top + r * (th + pad)
        title, n, size = info[t]
        dr.text((pad, y + th // 2 - 40), f"{t}, {title}\n{n} elements\n{size[0]} x {size[1]} x {size[2]}\nblocks (w, l, h)",
                font=sheet._font(17), fill=sheet.INK)
        for c, v in enumerate(VIEWS):
            img.paste(sheet._tile(OUT / t / f"{v['name']}.png", tw, th), (lw + c * (tw + pad), y))
    img.save(OUT / ("takes.png" if len(takes) == 4 else f"takes_{''.join(takes)}.png"))
    print(info)


if __name__ == "__main__":
    main(sys.argv[1:])
