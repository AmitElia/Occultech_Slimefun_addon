"""Gallus, session 1: three takes on "start true, move away as the fight goes on" (plan: docs/art/bosses/gallus/overhaul/plan.md).

The fight (docs/design.md, "Gate: Gallus", reworked 2026-11-28): two linked bodies (Gallus and the Rider), the crow
countdown (three comb teeth light, one per crow), eggs that give a boon when broken, and the phases the Joust,
Unhorsed, the Hollowing and the Last Cluck.

Every take starts the same way: phase 1 is a vanilla chicken at five times its size (vanilla's boxes, its face and
wattle), with feathers in clumps, a saddle and caparison, a binding round the neck and a three-tooth comb (the
countdown). The Rider is a baby zombie at one and a half times vanilla's baby size, in a helmet too big for him.
Unhorsed, it is a real rooster; the takes differ in where the Hollowing goes:
- A, the Moult: a white rooster that sheds in phase 2 (plucked patches, feathers in the air) and ends as a flying bird
  skeleton with a cyan fire in its ribcage and a few ragged feathers left.
- B, the Weathervane: a red-and-gold rooster in phase 2 that ends as the church-spire cockerel, an embossed gilt
  copper weathervane (arrow, compass cross, verdigris) hovering over the arena with the Rider on its back.
- C, the Hollow: a black rooster cracking with violet light in phase 2 that ends as a void silhouette with no wings,
  flying inside an orbit of black-and-gold tile feathers.

Frames: 1 the Joust, 2 the crow (third tooth lit, the Grand Joust's lane), 3 Unhorsed (the Rider runs to remount),
4 the Hollowing (the last form over the Hollow Eggs), 5 the False Dawn (light sweeps from the east, shade behind each
unbroken egg, a boon on the player who broke one), 6 the Last Cluck (a real-size chicken jockey running away).

Model units: 16 = one block, y up, facing -z at yaw 0, the right side is +x.
Run from the repository root: python tools/art/bosses/gallus_concepts.py [A] [B] [C] [frame ...]
"""
import json
import math
import shutil
import subprocess
import sys
import threading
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
from bosses.doppel_concepts import PALETTE as DOPPEL, SKIN, figure, rx, ry, rz, dirv  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s1_concepts"
PALETTE = {
    # the vanilla chicken
    "feather": (240, 240, 236), "feather2": (214, 212, 206), "beak": (238, 178, 50), "wattle": (204, 40, 40),
    "leg": (230, 168, 52), "eye": (22, 20, 24), "comb": (196, 34, 40), "comb_lit": (255, 236, 150),
    # tack and bindings
    "leather": (110, 70, 44), "leather_dk": (70, 44, 30), "cloth": (62, 36, 84), "sigil": (186, 120, 255),
    "bind": (176, 108, 255), "iron": (150, 152, 160), "iron_dark": (70, 72, 80), "wood": (120, 86, 52),
    # the Rider (a baby zombie)
    "zskin": (82, 130, 62), "zface": (24, 40, 20), "zshirt": (40, 168, 170), "zpants": (64, 60, 150),
    "zshoe": (70, 70, 74), "slit": (12, 12, 16), "plume": (200, 40, 44), "banner": (226, 222, 210),
    # players
    "pshirt": (150, 56, 48),
    # A, the Moult
    "plucked": (222, 170, 160), "bone": (226, 218, 196), "bone_dark": (176, 166, 140), "socket": (30, 28, 34),
    "hollow": (92, 232, 226, 150), "hollow_eye": (140, 255, 248), "feather_old": (214, 204, 172),
    # B, the Weathervane
    "redbrown": (150, 52, 32), "hackle_gold": (228, 150, 52), "sickle": (24, 48, 40), "gilt": (214, 168, 70),
    "gilt_hi": (240, 204, 110), "gilt_dark": (140, 100, 40), "verdigris": (86, 170, 140),
    # C, the Hollow
    "black_f": (30, 28, 36), "black_f2": (48, 44, 58), "void": (14, 10, 22), "voidglow": (176, 96, 255),
    "comb_dark": (90, 24, 60), "tile": (26, 22, 30), "gold": (206, 160, 64),
    # eggs and boons
    "egg_white": (244, 240, 226), "egg_gold": (240, 196, 74), "egg_shell": (210, 196, 170), "egg_down": (190, 214, 236),
    "egg_bone": (232, 226, 206), "egg_gilt": (222, 176, 76), "egg_void": (22, 18, 30), "boon": (255, 214, 96),
    # the arena
    "glyph": (92, 70, 120), "warn": (220, 60, 50, 150), "warn_y": (240, 200, 60), "shade": (10, 8, 16, 200),
    "dawn": (255, 214, 150, 90), "dawn_floor": (255, 226, 170, 110),
}
PLAYER = dict(SKIN, torso="pshirt", arm_up="pshirt")
LAST = threading.local()  # the head point the last vchicken() call in this thread left, for effects around it
EYE = np.eye(3)


# ==== frames: a local space (origin, rotation, scale) ==================================================================

def frame(at, R=EYE, s=1.0):
    return np.array(at, float), np.array(R, float), float(s)


def world(F, p):
    at, R, s = F
    return at + R @ (np.array(p, float) * s)


def sub(F, origin, Rl=EYE):
    """A child space at a local point, turned by Rl, same scale."""
    return world(F, origin), F[1] @ Rl, F[2]


def lb(g, name, F, lo, hi, mat):
    """A box from two local corners."""
    at, R, s = F
    lo, hi = np.array(lo, float), np.array(hi, float)
    return fbox(g, name, world(F, (lo + hi) / 2), R[:, 0], R[:, 1], tuple(np.abs(hi - lo) * s), mat)


def lc(g, name, F, c, size, mat, Rl=EYE):
    """A box by local centre and size, turned by Rl about its centre."""
    at, R, s = F
    M = R @ Rl
    return fbox(g, name, world(F, c), M[:, 0], M[:, 1], tuple(np.array(size, float) * s), mat)


def oball(g, name, F, c, size, mat, Rl=EYE):
    """A rounded mass: four boxes, each cut back on two axes."""
    for k, f in enumerate(((1, .72, .72), (.72, 1, .72), (.72, .72, 1), (.88, .88, .88))):
        lc(g, f"{name}_{k}", F, c, np.array(size, float) * f, mat, Rl)


def seg(g, name, F, a, b, w, d, mat):
    s = F[2]
    limb(g, name, world(F, a), world(F, b), w * s, d * s, mat, side=F[1][:, 0])


def arc(g, name, F, base, steps, w, d, mat, tip=None):
    """A bent feather or bone: steps = [(length, angle from +z toward +y in degrees, sideways drift)]."""
    p = np.array(base, float)
    for k, (L, ang, dx) in enumerate(steps):
        a = math.radians(ang)
        q = p + np.array([dx, math.sin(a) * L, math.cos(a) * L])
        seg(g, f"{name}_{k}", F, p, q, w, d, tip if (tip and k == len(steps) - 1) else mat)
        p = q
    return p


# ==== phase 1: the vanilla chicken =====================================================================================

def vchicken(g, name, at, yaw=0.0, s=5.0, pitch=0.0, head=0.0, beak=0.0, wings="fold", lit=0, stride=0.0,
             clumps=True, tack=True, bind=True, seed=None):
    """Vanilla's chicken boxes at scale s. pitch: the body's front up (degrees, about the hips); head: the beak up;
    beak: open (degrees); wings: fold, spread or guard (the right wing over the back); lit: comb teeth lit (0-3);
    seed: a take's hint of its last form on the phase-1 bird (gilt tips, void cracks). Returns the saddle point."""
    F = frame(at, ry(yaw), s)
    Fb = sub(F, (0, 5, 0), rx(pitch))
    tip = {"B": "gilt", "C": "black_f2"}.get(seed, "feather2")
    lb(g, f"{name}_body", Fb, (-3, 0, -4), (3, 6, 4), "feather")
    if clumps:
        lb(g, f"{name}_ruff", Fb, (-2.6, -0.5, -4.5), (2.6, 2.6, -3.8), "feather2")
        lb(g, f"{name}_rump", Fb, (-2.6, 1.2, 3.9), (2.6, 5.2, 4.7), "feather2")
        lb(g, f"{name}_tail1", Fb, (-1.6, 4.0, 4.2), (1.6, 7.6, 5.6), "feather")
        lb(g, f"{name}_tail2", Fb, (-1.0, 6.8, 5.0), (1.0, 8.8, 6.3), tip)
        for sd in (-1, 1):
            lb(g, f"{name}_flank{sd}", Fb, (sd * 3, 0.4, -2.5), (sd * 3.4, 2.0, 3.0), "feather2")
    if seed == "C":
        for k, (y, z0, z1) in enumerate(((3.2, -3, 0.5), (1.8, 0.5, 3.4))):
            lb(g, f"{name}_crack{k}", Fb, (3.0, y, z0), (3.12, y + 0.35, z1), "voidglow")
    # head (pivot at the neck: vanilla's head is y 9..15, z -6..-3)
    Fh = sub(Fb, (0, 4, -3.5), rx(head))
    lb(g, f"{name}_head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
    LAST.head = world(Fh, (0, 4, -1))
    Fu = sub(Fh, (0, 3, -2.5), rx(beak * 0.6))
    Fl = sub(Fh, (0, 3, -2.5), rx(-beak * 0.4))
    lb(g, f"{name}_bill_up", Fu, (-2, 0, -2), (2, 1, 0), "beak")
    lb(g, f"{name}_bill_lo", Fl, (-2, -1, -2), (2, 0, 0), "beak")
    Fw = sub(Fh, (0, 2, -2.5), rx(-beak * 0.4))
    lb(g, f"{name}_wattle", Fw, (-1, -2, -1), (1, 0, 1), "wattle")
    for sd in (-1, 1):
        lb(g, f"{name}_eye{sd}", Fh, (sd * 1.0, 4, -2.56), (sd * 2.0, 5, -2.5), "eye")
        lb(g, f"{name}_eyes{sd}", Fh, (sd * 2.0, 4, -2.2), (sd * 2.06, 5, -1.2), "eye")
    for k, h in enumerate((1.5, 2.1, 1.5)):
        lb(g, f"{name}_comb{k}", Fh, (-0.5, 6, -2.2 + k * 0.9), (0.5, 6 + h, -1.5 + k * 0.9),
           "comb_lit" if k < lit else "comb")
    if bind:
        lb(g, f"{name}_bind_f", Fh, (-2.3, 0.2, -2.8), (2.3, 0.8, -2.5), "bind")
        lb(g, f"{name}_bind_b", Fh, (-2.3, 0.2, 0.5), (2.3, 0.8, 0.8), "bind")
        for sd in (-1, 1):
            lb(g, f"{name}_bind{sd}", Fh, (sd * 2.0, 0.2, -2.8), (sd * 2.3, 0.8, 0.8), "bind")
    # legs (not pitched with the body)
    for sd in (-1, 1):
        Fl = sub(F, (sd * 1.5, 5, -0.5), rx(stride * sd))
        lb(g, f"{name}_leg{sd}", Fl, (-0.5, -5, -0.5), (0.5, 0, 0.5), "leg")
        for t, x in enumerate((-1.2, 0, 1.2)):
            lb(g, f"{name}_toe{sd}{t}", Fl, (x - 0.35, -5, -2.6), (x + 0.35, -4.6, 0), "leg")
        lb(g, f"{name}_heel{sd}", Fl, (-0.35, -5, 0), (0.35, -4.6, 1.2), "leg")
    # wings (vanilla's: 1 x 4 x 6 at the body's sides)
    for sd in (-1, 1):
        if wings == "spread":
            Rw = rz(sd * 100)
        elif wings == "guard" and sd == 1:
            Rw = rz(150) @ rx(-10)
        elif wings == "flap":
            Rw = rz(sd * 60)
        else:
            Rw = EYE
        Fw = sub(Fb, (sd * 3, 6, -3), Rw)
        x0, x1 = (0, 1) if sd > 0 else (-1, 0)
        lb(g, f"{name}_wing{sd}", Fw, (x0, -4, 0), (x1, 0, 6), "feather")
        if clumps:
            lb(g, f"{name}_prim{sd}", Fw, (x0 + sd * 0.1, -4.7, 2), (x1 - sd * 0.1, -3.9, 6.2), tip)
            lb(g, f"{name}_prim2{sd}", Fw, (x0 + sd * 0.1, -3.4, 5.8), (x1 - sd * 0.1, -0.8, 7.0), tip)
    if tack:
        lb(g, f"{name}_saddle", Fb, (-3.3, 6, -1.6), (3.3, 6.5, 2.0), "leather")
        lb(g, f"{name}_cantle", Fb, (-2, 6.5, 1.5), (2, 7.5, 2.2), "leather_dk")
        lb(g, f"{name}_pommel", Fb, (-1, 6.5, -1.7), (1, 7.1, -1.1), "leather_dk")
        for sd in (-1, 1):
            lb(g, f"{name}_drape{sd}", Fb, (sd * 3.0, 1.2, -2.8), (sd * 3.25, 6.2, 3.0), "cloth")
            lb(g, f"{name}_sigil{sd}", Fb, (sd * 3.25, 2.8, -0.6), (sd * 3.35, 5.0, 1.4), "sigil")
            lb(g, f"{name}_strap{sd}", Fb, (sd * 3.25, 3.2, 0.0), (sd * 3.45, 6.2, 0.4), "leather_dk")
            lb(g, f"{name}_stirrup{sd}", Fb, (sd * 3.2, 2.8, -0.5), (sd * 3.9, 3.2, 0.9), "iron")
    return world(Fb, (0, 6.6, 0.3)), F[1] @ rx(pitch)


# ==== the Rider: a baby zombie knight ==================================================================================

GEAR = {
    "A": {"helm": "iron", "plate": "iron", "plume": "plume", "eye": "slit", "crest": "plume"},
    "B": {"helm": "gilt", "plate": "gilt", "plume": "comb", "eye": "slit", "crest": "comb"},
    "C": {"helm": "void", "plate": "tile", "plume": "gold", "eye": "voidglow", "crest": "horns"},
}


def zombie(g, name, hip, Rbase=EYE, R=1.5, lean=0.0, head=(0, 0, 0), arm_l=(80, 8), arm_r=(80, 8),
           leg_l=(0, 0), leg_r=(0, 0), gear=None):
    """A baby zombie (vanilla's baby: head 6, torso 4 x 6 x 2, limbs 2 x 6 x 2) at scale R, hip = the middle of its
    hips. arm/leg = (forward, out) in degrees from hanging straight down. Returns the hands' points and the arm
    directions."""
    F = frame(hip, Rbase, R)
    Fu = sub(F, (0, 0, 0), rx(-lean))
    gear = gear or GEAR["A"]
    lb(g, f"{name}_torso", Fu, (-2, 0, -1), (2, 6, 1), "zshirt")
    lb(g, f"{name}_plate", Fu, (-2.3, 1.6, -1.3), (2.3, 6.2, 1.3), gear["plate"])
    Fh = sub(Fu, (0, 6, 0), ry(head[2]) @ rz(-head[1]) @ rx(-head[0]))
    lb(g, f"{name}_head", Fh, (-3, 0, -3), (3, 6, 3), "zskin")
    # vanilla's baby-zombie face shows: the helmet is open-faced, its brim slipping down to his brows
    for sd in (-1, 1):
        lb(g, f"{name}_eyeb{sd}", Fh, (sd * 0.8, 2.4, -3.06), (sd * 2.2, 3.4, -3.0), "zface" if gear["eye"] == "slit" else gear["eye"])
    lb(g, f"{name}_mouth", Fh, (-1.2, 1.0, -3.06), (1.2, 1.5, -3.0), "zface")
    lb(g, f"{name}_helm_top", Fh, (-3.7, 6.0, -3.7), (3.7, 7.6, 3.7), gear["helm"])
    lb(g, f"{name}_helm_back", Fh, (-3.7, -0.4, 3.0), (3.7, 6.0, 3.7), gear["helm"])
    for sd in (-1, 1):
        lb(g, f"{name}_helm_side{sd}", Fh, (sd * 3.0, -0.4, -3.7), (sd * 3.7, 6.0, 3.0), gear["helm"])
    lb(g, f"{name}_brim", Fh, (-3.9, 3.9, -4.0), (3.9, 6.2, -3.0), gear["helm"])
    lb(g, f"{name}_nasal", Fh, (-0.4, 1.6, -3.5), (0.4, 3.9, -3.0), gear["helm"])
    if gear["crest"] == "horns":
        for sd in (-1, 1):
            seg(g, f"{name}_horn{sd}", Fh, (sd * 3.2, 6.4, 0), (sd * 5.4, 10.5, 1.4), 1.4, 1.4, "gold")
    elif gear["crest"] == "comb":
        for k in range(3):
            lb(g, f"{name}_crest{k}", Fh, (-0.6, 7.4, -2.4 + k * 1.8), (0.6, 9.4 + (k == 1) * 0.8, -1.0 + k * 1.8), gear["plume"])
    else:
        lb(g, f"{name}_plume", Fh, (-0.7, 7.4, -1.2), (0.7, 10.4, 2.6), gear["plume"])
        lb(g, f"{name}_plume2", Fh, (-0.6, 8.6, 2.4), (0.6, 10.0, 4.6), gear["plume"])
    out = {}
    for sd, (p, ab), key in ((-1, arm_l, "l"), (1, arm_r, "r")):
        S = np.array([sd * 3.0, 5.2, 0])
        d = dirv(p, ab, sd)
        seg(g, f"{name}_arm{key}", Fu, S - d * 0.8, S + d * 6, 2, 2, "zskin")
        lb(g, f"{name}_pauldron{key}", Fu, (sd * 2.0, 4.6, -1.4), (sd * 4.4, 6.6, 1.4), gear["plate"])
        out["hand_" + key] = world(Fu, S + d * 6)
        out["dir_" + key] = Fu[1] @ d
    for sd, (p, ab), key in ((-1, leg_l, "l"), (1, leg_r, "r")):
        H = np.array([sd * 1.0, 0.2, 0])
        d = dirv(p, ab, sd)
        seg(g, f"{name}_leg{key}", F, H, H + d * 4.6, 2, 2, "zpants")
        seg(g, f"{name}_shoe{key}", F, H + d * 4.6, H + d * 6, 2.1, 2.1, "zshoe")
    out["head"] = world(Fh, (0, 7, 0))
    return out


def lance(g, name, hand, d, length=66, back=12, gear="A"):
    d = np.array(d, float) / np.linalg.norm(d)
    a, b = hand - d * back, hand + d * length
    limb(g, f"{name}_shaft", a, b, 2.2, 2.2, "wood")
    for k, (w, off) in enumerate(((7, 3), (5, 5), (3.2, 7))):
        limb(g, f"{name}_vamp{k}", hand + d * (off - 1), hand + d * (off + 1), w, w, {"B": "gilt", "C": "tile"}.get(gear, "iron"))
    limb(g, f"{name}_tip", b - d * 1, b + d * 7, 1.6, 1.6, "iron")
    side = np.cross(d, [0, 1, 0])
    side = side / (np.linalg.norm(side) + 1e-9)
    p = b - d * 8
    fbox(g, f"{name}_pennon", p - d * 3 + side * 0.0 + np.array([0, -3, 0]), d, [0, 1, 0], (8, 6, 0.4),
         {"B": "comb", "C": "voidglow"}.get(gear, "plume"))


def banner(g, name, hand, gear="A", up=(0, 1, 0)):
    up = np.array(up, float)
    top = hand + up * 40
    limb(g, f"{name}_pole", hand - up * 8, top, 1.8, 1.8, "wood")
    limb(g, f"{name}_bar", top - np.array([7, 0, 0]), top + np.array([7, 0, 0]), 1.4, 1.4, "wood")
    fbox(g, f"{name}_cloth", top + np.array([0, -11, 0.6]), (1, 0, 0), (0, 1, 0), (13, 20, 0.5), "banner")
    fbox(g, f"{name}_mark", top + np.array([0, -10, 0.2]), (1, 0, 0), (0, 1, 0), (5, 9, 0.5),
         {"B": "gilt", "C": "voidglow"}.get(gear, "sigil"))


def rider_on(g, name, seat, Rbody, take, pose="couch", R=1.5):
    """The Rider astride a saddle: couch (lance lowered), banner (raised), point (at the sky), reins."""
    gear = GEAR[take]
    hip = seat + Rbody @ np.array([0, 0.4 * R, 0])
    legs = dict(leg_l=(68, 40), leg_r=(68, 40))
    if pose == "couch":
        o = zombie(g, name, hip, Rbody, R, lean=14, arm_l=(78, 12), arm_r=(62, 4), gear=gear, **legs)
        lance(g, name + "_lance", o["hand_r"], Rbody @ np.array([-0.12, -0.18, -1.0]), gear=take)
    elif pose == "banner":
        o = zombie(g, name, hip, Rbody, R, lean=-6, arm_l=(78, 12), arm_r=(170, 10), gear=gear, **legs)
        banner(g, name + "_banner", o["hand_r"], take)
    elif pose == "point":
        o = zombie(g, name, hip, Rbody, R, lean=-10, head=(-28, 0, 0), arm_l=(80, 14), arm_r=(176, 4), gear=gear, **legs)
    else:
        o = zombie(g, name, hip, Rbody, R, lean=6, arm_l=(70, 6), arm_r=(70, 6), gear=gear, **legs)
    return o


# ==== phase 2: a real rooster ==========================================================================================

ROOSTER = {
    "A": {"body": "feather", "breast": "feather", "hackle": "feather2", "sickle": "feather", "sickle_tip": "feather2",
          "wing": "feather", "wing_bar": "feather2", "comb": "comb", "face": "wattle", "leg": "leg", "beak": "beak"},
    "B": {"body": "redbrown", "breast": "sickle", "hackle": "hackle_gold", "sickle": "sickle", "sickle_tip": "gilt",
          "wing": "redbrown", "wing_bar": "gilt", "comb": "comb", "face": "wattle", "leg": "leg", "beak": "beak"},
    "C": {"body": "black_f", "breast": "black_f", "hackle": "black_f2", "sickle": "black_f", "sickle_tip": "black_f2",
          "wing": "black_f", "wing_bar": "black_f2", "comb": "comb_dark", "face": "comb_dark", "leg": "void",
          "beak": "black_f2"},
    "void": {"body": "void", "breast": "void", "hackle": "void", "sickle": "void", "sickle_tip": "voidglow",
             "wing": "void", "wing_bar": "voidglow", "comb": "voidglow", "face": "void", "leg": "void", "beak": "void"},
}


def rooster(g, name, at, yaw=0.0, m=ROOSTER["A"], wings="fold", lit=0, beak=0.0, neck=0.0, kick=False,
            legs="stand", lit_mat="comb_lit", eye="eye"):
    """A rooster about 5.5 blocks to the comb: upright, long scaly legs with spurs, hackles, sickle tail, the
    three-tooth comb. neck: 0..1 stretched forward; legs: stand or tuck (flying)."""
    F = frame(at, ry(yaw))
    Rb = rx(22)
    oball(g, f"{name}_body", F, (0, 46, 4), (30, 28, 44), m["body"], Rb)
    oball(g, f"{name}_breast", F, (0, 44, -12), (26, 30, 22), m["breast"])
    oball(g, f"{name}_saddle", F, (0, 56, 12), (24, 10, 22), m["hackle"], rx(-18))
    # neck and head
    hb = np.array([0, 74 - 6 * neck, -22 - 14 * neck])
    nb = np.array([0, 56, -14])
    for k, t in enumerate((0.15, 0.5, 0.85)):
        oball(g, f"{name}_neck{k}", F, nb + (hb - nb) * t, (15 - 3 * t, 13, 14 - 3 * t), m["hackle"])
    for k in range(10):
        a = math.radians(-150 + k * 300 / 9)
        r0, r1 = np.array([math.sin(a) * 6, 0, math.cos(a) * 6]), np.array([math.sin(a) * 12, 0, math.cos(a) * 12])
        base = nb + (hb - nb) * 0.55
        seg(g, f"{name}_hackle{k}", F, base + r0 + [0, 4, 0], base + r1 + [0, -10, 3], 8, 2.2, m["hackle"])
    hc = hb + np.array([0, 5, -2])
    Fh = sub(F, hc, rx(10 * neck))
    lc(g, f"{name}_head", Fh, (0, 0, 0), (10, 11, 13), m["hackle"])
    for sd in (-1, 1):
        lc(g, f"{name}_face{sd}", Fh, (sd * 4.8, -0.5, -3.5), (1, 6, 6), m["face"])
        lc(g, f"{name}_eye{sd}", Fh, (sd * 5.4, 0.6, -4.2), (0.6, 2.2, 2.2), eye)
        lc(g, f"{name}_wattle{sd}", Fh, (sd * 1.4, -8.5, -6.5), (2.4, 7, 4), m["face"])
    Fu = sub(Fh, (0, -1, -6.5), rx(beak * 0.6))
    Fl = sub(Fh, (0, -1, -6.5), rx(-beak * 0.4))
    lc(g, f"{name}_beak", Fu, (0, 1.2, -3), (5, 3.2, 6), m["beak"])
    lc(g, f"{name}_beak_tip", Fu, (0, 0.4, -7), (3.4, 2.4, 3.4), m["beak"])
    lc(g, f"{name}_beak_lo", Fl, (0, -0.9, -2.8), (4.4, 1.8, 5.2), m["beak"])
    lc(g, f"{name}_comb", Fh, (0, 6.5, 0), (2.4, 2, 14), m["comb"])
    for k, (z, h) in enumerate(((-5, 8), (0, 10), (5, 7))):
        lc(g, f"{name}_tooth{k}", Fh, (0, 6.5 + h / 2, z), (2.4, h, 4.4), lit_mat if k < lit else m["comb"])
    # legs
    for sd in (-1, 1):
        if legs == "tuck":
            oball(g, f"{name}_thigh{sd}", F, (sd * 9, 36, 10), (12, 14, 15), m["body"])
            seg(g, f"{name}_shank{sd}", F, (sd * 9, 32, 12), (sd * 9, 30, 32), 4.5, 4.5, m["leg"])
            for t, dx in enumerate((-3, 0, 3)):
                seg(g, f"{name}_toe{sd}{t}", F, (sd * 9, 30, 32), (sd * 9 + dx, 24, 38), 2.4, 2.0, m["leg"])
            continue
        oball(g, f"{name}_thigh{sd}", F, (sd * 9, 35, 8), (12, 16, 15), m["body"])
        if kick and sd == 1:
            A, K = np.array([10, 20, -22]), np.array([9, 30, 2])
            seg(g, f"{name}_shank{sd}", F, K, A, 4.5, 4.5, m["leg"])
            seg(g, f"{name}_spur{sd}", F, K + (A - K) * 0.55, K + (A - K) * 0.55 + [0, -1, -6], 2, 2, "bone")
            for t, dx in enumerate((-4, 0, 4)):
                seg(g, f"{name}_toe{sd}{t}", F, A, A + [dx, -6, -8], 2.4, 2.0, m["leg"])
            continue
        A = np.array([sd * 10, 2, 4])
        seg(g, f"{name}_shank{sd}", F, (sd * 9, 30, 8), A, 4.5, 4.5, m["leg"])
        seg(g, f"{name}_spur{sd}", F, (sd * 9.6, 12, 6), (sd * 9.8, 10, 12), 2, 2, "bone")
        for t, dx in enumerate((-4, 0, 4)):
            seg(g, f"{name}_toe{sd}{t}", F, A, A + [dx, -1, -11], 2.5, 2.0, m["leg"])
        seg(g, f"{name}_toeb{sd}", F, A, A + [0, -1, 6], 2.5, 2.0, m["leg"])
    # wings
    for sd in (-1, 1):
        if wings == "fold":
            lc(g, f"{name}_wing{sd}", F, (sd * 15.5, 47, 6), (3, 20, 34), m["wing"], rx(18))
            lc(g, f"{name}_bar{sd}", F, (sd * 16.8, 44, 5), (1.2, 4, 26), m["wing_bar"], rx(18))
            lc(g, f"{name}_prim{sd}", F, (sd * 15, 38, 24), (2.5, 9, 12), m["wing_bar"], rx(10))
            continue
        if wings == "none":
            continue
        up = {"spread": -18, "guard": -64, "buffet": 8}[wings]
        Fw = sub(F, (sd * 13, 56, -6), rz(sd * up) @ ry(sd * -8))
        lb(g, f"{name}_wpanel{sd}", Fw, (0, -1, -4) if sd > 0 else (-30, -1, -4), (30, 1, 10) if sd > 0 else (0, 1, 10), m["wing"])
        lb(g, f"{name}_wlead{sd}", Fw, (0, -1.3, -5.5) if sd > 0 else (-32, -1.3, -5.5),
           (32, 1.3, -3) if sd > 0 else (0, 1.3, -3), m["wing_bar"])
        for k in range(6):
            x = sd * (8 + k * 5)
            lc(g, f"{name}_wprim{sd}{k}", Fw, (x, -0.2 + 0.25 * k, 14 + k * 1.6), (4.6, 1.4, 14 + k * 2.6), m["wing_bar"] if k > 3 else m["wing"],
               ry(sd * (6 + k * 5)))
    # tail: sickles over and down, coverts at the base
    base = np.array([0, 56, 22])
    for k in range(5):
        dx = (k - 2) * 2.6
        L = 9 - abs(k - 2) * 1.1
        steps = [(L, 78, dx * 0.2), (L, 62, dx * 0.3), (L, 40, dx * 0.4), (L, 12, dx * 0.4), (L, -22, dx * 0.3),
                 (L * 0.9, -52, dx * 0.2)]
        arc(g, f"{name}_sickle{k}", F, base + [dx, 0, 0], steps, 3.6, 1.4, m["sickle"], m["sickle_tip"])
    for k in range(4):
        dx = (k - 1.5) * 4
        arc(g, f"{name}_covert{k}", F, base + [dx, -4, -2], [(7, 40, dx * 0.3), (7, 10, dx * 0.2), (6, -30, 0)],
            4.4, 1.6, m["hackle"])
    return F


# ==== phase 3 ==========================================================================================================

def bone_bird(g, name, at, yaw=0.0, lit=0, beak=10):
    """A: the Moult's end, a flying bird skeleton with a fire in its ribcage."""
    F = frame(at, ry(yaw))
    lc(g, f"{name}_spine", F, (0, 9, 1), (4, 3, 30), "bone")
    for i in range(5):
        z = -9 + i * 5
        for sd in (-1, 1):
            seg(g, f"{name}_rib{i}{sd}a", F, (sd * 2, 8, z), (sd * 11, 0, z + 1), 2, 2, "bone")
            seg(g, f"{name}_rib{i}{sd}b", F, (sd * 11, 0, z + 1), (sd * 3, -11, z - 2), 2, 2, "bone")
    lc(g, f"{name}_keel", F, (0, -15, -2), (2, 12, 26), "bone")
    lc(g, f"{name}_sternum", F, (0, -10, -2), (13, 2, 22), "bone_dark")
    oball(g, f"{name}_fire", F, (0, -1, -1), (14, 13, 20), "hollow")
    # neck vertebrae up to the skull
    pts = [np.array(p, float) for p in ((0, 9, -14), (0, 12, -18), (0, 16, -21), (0, 20, -23), (0, 24, -25))]
    for k, p in enumerate(pts):
        lc(g, f"{name}_vert{k}", F, p, (4.4, 3.4, 3.4), "bone", rx(-20 * k))
    Fs = sub(F, (0, 29, -30), rx(14))
    lc(g, f"{name}_skull", Fs, (0, 0, 0), (9, 9, 11), "bone")
    for sd in (-1, 1):
        lc(g, f"{name}_socket{sd}", Fs, (sd * 4.4, 0.6, -1.5), (0.6, 4.4, 4.4), "socket")
        lc(g, f"{name}_eye{sd}", Fs, (sd * 4.7, 0.6, -1.5), (0.6, 1.8, 1.8), "hollow_eye")
    Fu = sub(Fs, (0, -1, -5.5), rx(beak * 0.5))
    Fl = sub(Fs, (0, -1, -5.5), rx(-beak * 0.5))
    lc(g, f"{name}_beak", Fu, (0, 0.8, -4), (5, 2.6, 8), "bone_dark")
    lc(g, f"{name}_beak_tip", Fu, (0, 0.2, -9), (3, 2, 3.4), "bone_dark")
    lc(g, f"{name}_jaw", Fl, (0, -1, -3.5), (4, 1.6, 7), "bone_dark")
    for k, (z, h) in enumerate(((-3, 5), (0, 7), (3, 5))):
        lc(g, f"{name}_spike{k}", Fs, (0, 4.5 + h / 2, z), (1.8, h, 2.4), "hollow_eye" if k < lit else "bone")
    lc(g, f"{name}_pelvis", F, (0, 7, 15), (12, 4, 12), "bone")
    lc(g, f"{name}_pygo", F, (0, 10, 22), (4, 4, 6), "bone_dark")
    for k in range(3):
        dx = (k - 1) * 4
        arc(g, f"{name}_rag{k}", F, (dx, 10, 24), [(8, 40, dx * 0.3), (8, 5, dx * 0.3), (6, -40, 0)], 3, 1, "feather_old")
    for sd in (-1, 1):
        seg(g, f"{name}_femur{sd}", F, (sd * 6, 4, 13), (sd * 8, -8, 8), 3, 3, "bone")
        seg(g, f"{name}_tibia{sd}", F, (sd * 8, -8, 8), (sd * 7, -22, 16), 2.6, 2.6, "bone")
        seg(g, f"{name}_tarsus{sd}", F, (sd * 7, -22, 16), (sd * 7, -30, 10), 2.4, 2.4, "bone")
        for t, dx in enumerate((-3, 0, 3)):
            seg(g, f"{name}_claw{sd}{t}", F, (sd * 7, -30, 10), (sd * 7 + dx, -34, 4), 1.8, 1.8, "bone_dark")
        # wing bones and the feathers left on them
        S, E, W, T = (np.array([sd * 6, 7, -8]), np.array([sd * 24, 12, -3]), np.array([sd * 42, 13, -10]),
                      np.array([sd * 60, 9, -5]))
        seg(g, f"{name}_humerus{sd}", F, S, E, 3, 3, "bone")
        seg(g, f"{name}_ulna{sd}", F, E, W, 2.4, 2.4, "bone")
        seg(g, f"{name}_radius{sd}", F, E + [0, -2.4, 0], W + [0, -2.4, 0], 1.6, 1.6, "bone_dark")
        seg(g, f"{name}_digit{sd}", F, W, T, 2.2, 2.2, "bone")
        for k, (p, L) in enumerate(((0.2, 14), (0.45, 18), (0.9, 20), (1.25, 22), (1.6, 19))):
            q = E + (W - E) * p if p <= 1 else W + (T - W) * (p - 1) * 1.4
            if k == 2 and sd < 0:
                continue                                   # a gap: one gone
            seg(g, f"{name}_quill{sd}{k}", F, q, q + [sd * 2, -3, L], 4, 1, "feather_old")
    return F


def weathervane(g, name, at, yaw=0.0, lit=0, letters=True, scale=1.5):
    """B: the church-spire cockerel, embossed gilt copper over an arrow and a compass cross; at = its feet."""
    F = frame(at, ry(yaw), scale)
    # a horizontal teardrop of a body, the breast thrown up, the wing raised on it
    lc(g, f"{name}_body", F, (0, 20, 3), (6, 16, 36), "gilt")
    lc(g, f"{name}_body2", F, (0, 21, 0), (6, 22, 24), "gilt")
    lc(g, f"{name}_body3", F, (0, 18.5, 8), (6, 11, 38), "gilt")
    lc(g, f"{name}_breast", F, (0, 26, -12), (6, 16, 12), "gilt", rx(30))
    lc(g, f"{name}_wing", F, (0, 22, 3), (9, 12, 22), "gilt_hi", rx(-6))
    for k in range(3):
        lc(g, f"{name}_groove{k}", F, (0, 18.5 + k * 3.2, 4 + k * 1.5), (9.4, 0.9, 18 - k * 4), "gilt_dark", rx(-6))
    # neck, head, comb (the countdown), wattle, beak
    seg(g, f"{name}_neck", F, (0, 27, -15), (0, 40, -20), 9, 6, "gilt")
    lc(g, f"{name}_head", F, (0, 44, -21), (6, 9, 11), "gilt")
    lc(g, f"{name}_eye", F, (0, 45.5, -23.5), (7.4, 2, 2), "gilt_dark")
    lc(g, f"{name}_beak", F, (0, 43, -29), (4, 2.6, 6), "gilt_dark", rx(-12))
    lc(g, f"{name}_wattle", F, (0, 38.5, -25), (3, 5, 3), "comb")
    for k, (z, h) in enumerate(((-25, 5), (-21, 7), (-17, 5))):
        lc(g, f"{name}_tooth{k}", F, (0, 48.5 + h / 2, z), (3.4, h, 3.6), "comb_lit" if k < lit else "comb")
    # the tail: a fan of sickle plates sweeping up from the rump and over, curling down behind
    for k in range(5):
        a = 64 - k * 15
        L = 13 - abs(k - 1) * 0.8
        arc(g, f"{name}_plate{k}", F, (0, 24 - k * 1.5, 18), [(L, a, 0), (L * 0.9, a - 34, 0), (L * 0.8, a - 76, 0),
                                                            (L * 0.5, a - 118, 0)], 6, 3, "gilt", "gilt_hi")
    for k, (y, z) in enumerate(((13, 4), (15, 18), (27, 22))):
        lc(g, f"{name}_verd{k}", F, (0, y, z), (6.6, 4, 6), "verdigris")
    # legs onto the arrow
    for sd in (-1, 1):
        seg(g, f"{name}_leg{sd}", F, (0, 12, 1 + sd * 4), (0, -3, 1 + sd * 6), 3, 3, "gilt_dark")
    lc(g, f"{name}_arrow", F, (0, -5, 0), (2, 2, 62), "gilt_dark")
    lc(g, f"{name}_head_arrow", F, (0, -5, -33), (2, 8, 8), "gilt", rx(45))
    lc(g, f"{name}_fletch", F, (0, -5, 30), (1.5, 12, 10), "gilt")
    lc(g, f"{name}_finial", F, (0, -9, 0), (6, 6, 6), "gilt")
    lc(g, f"{name}_rod", F, (0, -36, 0), (2.6, 54, 2.6), "iron_dark")
    lc(g, f"{name}_verd_rod", F, (0, -52, 0), (3.2, 10, 3.2), "verdigris")
    for k, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        a, b = np.array([0, -34, 0]), np.array([dx * 26, -34, dz * 26])
        seg(g, f"{name}_cross{k}", F, a, b, 2, 2, "iron_dark")
        if letters:
            lc(g, f"{name}_letter{k}", F, b + [dx * 2, 0, dz * 2], (7 if dz else 1.6, 9, 1.6 if dz else 7), "gilt")
    lc(g, f"{name}_foot", F, (0, -64, 0), (5, 5, 5), "gilt")
    return F


def hollow_bird(g, name, at, yaw=0.0, lit=0, spin=0.0):
    """C: a void silhouette of the rooster with no wings, flying inside an orbit of black-and-gold tile feathers."""
    F = rooster(g, name, at, yaw, ROOSTER["void"], wings="none", lit=lit, legs="tuck", lit_mat="comb_lit",
                eye="voidglow")
    for k, (z, y) in enumerate(((-10, 50), (0, 46), (10, 50))):
        for sd in (-1, 1):
            lc(g, f"{name}_glowrib{k}{sd}", F, (sd * 15.2, y, z), (0.5, 14, 1.2), "voidglow", rx(18))
    c = np.array([0, 50, 2])
    for r, (tilt, n) in enumerate(((8, 20), (-24, 18))):
        Ro = rz(tilt) @ ry(spin + r * 20)
        for k in range(n):
            a = 2 * math.pi * k / n
            p = c + Ro @ np.array([math.cos(a) * 44, 0, math.sin(a) * 44])
            t = Ro @ np.array([-math.sin(a), 0, math.cos(a)])
            o = (F[0] + F[1] @ p)
            tw, up = F[1] @ t, F[1] @ (Ro @ np.array([0, 1, 0]))
            fbox(g, f"{name}_tile{r}{k}", o, tw, up, (12, 1.2, 4.4), "tile")
            fbox(g, f"{name}_tip{r}{k}", o + tw * 7, tw, up, (3, 1.6, 4.8), "gold")
    return F


# ==== eggs, players, the arena =========================================================================================

HOLLOW_EGG = {"A": ("egg_bone", "hollow_eye"), "B": ("egg_gilt", "gilt_dark"), "C": ("egg_void", "voidglow")}


def egg(g, name, pos, mat, h=12.0, band=None, broken=False):
    F = frame(pos)
    w = h * 0.78
    if broken:
        oball(g, f"{name}_half1", F, (-w * 0.5, h * 0.18, 0), (w, h * 0.36, w), mat)
        oball(g, f"{name}_half2", F, (w * 0.6, h * 0.16, w * 0.2), (w * 0.9, h * 0.32, w * 0.9), mat, rz(70))
        return
    x, y0, z = pos
    g.blob(f"{name}_lo", (x, y0 + h * 0.4, z), (w / 2, h * 0.4, w / 2), mat, layers=6, axes=("y",))
    g.blob(f"{name}_hi", (x, y0 + h * 0.58, z), (w * 0.4, h * 0.42, w * 0.4), mat, layers=6, axes=("y",))
    if band:
        lc(g, f"{name}_band", F, (0, h * 0.45, 0), (w * 1.02, h * 0.08, w * 1.02), band)
        lc(g, f"{name}_crack", F, (w * 0.3, h * 0.66, -w * 0.47), (1.0, h * 0.3, 0.6), band, rz(20))


def boon(g, name, pos):
    for k in range(10):
        a = 2 * math.pi * k / 10
        g.box(f"{name}{k}", (pos[0] + math.cos(a) * 11, 14 + 6 * (k % 2), pos[2] + math.sin(a) * 11), (1.6, 1.6, 1.6), "boon")


def player(g, name, at, yaw, pose="ready"):
    if pose == "run":
        return figure(g, name, at, yaw=yaw, tilt=12, arm_l=(-40, 6, 30), arm_r=(50, 6, 40), leg_l=(-30, 0, 30),
                      leg_r=(40, 0, 50), scheme=PLAYER, sword=(40, 0))
    if pose == "crouch":
        return figure(g, name, (at[0], at[1] - 3, at[2]), yaw=yaw, tilt=24, arm_l=(30, 10, 40), arm_r=(40, 10, 50),
                      leg_l=(40, 2, 90), leg_r=(40, 2, 90), scheme=PLAYER, sword=(20, 10))
    if pose == "swing":
        return figure(g, name, at, yaw=yaw, arm_r=(130, 10, 20), arm_l=(30, 10, 20), leg_l=(-14, 0, 6),
                      leg_r=(18, 0, 12), scheme=PLAYER, sword=(160, 0))
    return figure(g, name, at, yaw=yaw, arm_r=(50, 8, 30), arm_l=(20, 10, 20), leg_l=(-6, 0, 4), leg_r=(8, 0, 6),
                  scheme=PLAYER, sword=(70, 0))


def arena(g, r=112):
    for k in range(36):
        a = 2 * math.pi * k / 36
        g.box(f"glyph{k}", (math.cos(a) * r, 0.15, math.sin(a) * r), (7, 0.3, 2.4), "glyph",
              rotation=(0, -math.degrees(a), 0))


def facing(frm, to):
    d = np.array(to, float) - np.array(frm, float)
    return math.degrees(math.atan2(-d[0], -d[2]))


# ==== the six frames ===================================================================================================

def f_joust(m, t):
    g = m.group("root", (0, 0, 0))
    arena(g)
    seat, Rb = vchicken(g, "gallus", (0, 0, 20), yaw=50, pitch=-6, head=-8, wings="fold", stride=26, seed=t)
    rider_on(g, "rider", seat, Rb, t, "couch")
    player(g, "p1", (-30, 0, -70), facing((-30, 0, -70), (0, 0, 20)), "ready")
    player(g, "p2", (52, 0, -40), facing((52, 0, -40), (0, 0, 20)), "run")
    egg(g, "egg1", (40, 0, 40), "egg_white")
    egg(g, "egg2", (-56, 0, 10), "egg_gold")
    egg(g, "egg3", (-20, 0, 70), "egg_shell")
    return (0, 48, 0), dict(yaw=18, dist=12.5, height=2.6, lens=24)


def f_crow(m, t):
    g = m.group("root", (0, 0, 0))
    arena(g)
    seat, Rb = vchicken(g, "gallus", (0, 0, 30), yaw=0, pitch=24, head=12, beak=40, wings="flap", lit=3, seed=t)
    rider_on(g, "rider", seat, Rb, t, "couch")
    # the ring of feathers from the third crow
    head = LAST.head
    for k in range(14):
        a = 2 * math.pi * k / 14
        p = head + np.array([math.cos(a) * 26, math.sin(a) * 18, math.sin(a) * 6])
        fbox(g, f"ringfeather{k}", p, (math.cos(a), math.sin(a), 0), (0, 0, 1), (7, 1.4, 3), "feather")
    # the Grand Joust's lane
    g.box("lane", (0, 0.2, -50), (22, 0.4, 150), "warn")
    player(g, "p1", (-34, 0, -70), facing((-34, 0, -70), (0, 0, 30)), "run")
    player(g, "p2", (8, 0, -86), facing((8, 0, -86), (0, 0, 30)), "ready")
    return (0, 54, -10), dict(yaw=128, dist=11.5, height=2.0, lens=24)


def f_unhorsed(m, t):
    g = m.group("root", (0, 0, 0))
    arena(g)
    F = rooster(g, "gallus", (10, 0, 30), yaw=50, m=ROOSTER[t], wings="buffet", kick=True, neck=0.6, beak=18)
    if t == "A":
        for k, (c, s) in enumerate((((0, 64, -16), (11, 9, 10)), ((14, 44, 4), (6, 14, 20)), ((-14, 50, 0), (6, 10, 14)))):
            oball(g, f"pluck{k}", F, c, s, "plucked")
        rng = np.random.default_rng(3)
        for k in range(16):
            p = (rng.uniform(-50, 60), rng.uniform(6, 100), rng.uniform(-20, 70))
            g.box(f"shed{k}", p, (5, 0.8, 2.2), "feather", rotation=tuple(rng.uniform(-80, 80, 3)))
    if t == "C":
        for k, (c, s, r) in enumerate((((15.4, 48, 0), (0.5, 3, 22), 18), ((-15.4, 44, 8), (0.5, 3, 16), 30),
                                       ((0, 44, -23.2), (12, 3, 0.5), 0))):
            lc(g, f"crack{k}", F, c, s, "voidglow", rx(r))
        rng = np.random.default_rng(5)
        for k in range(10):
            p = (rng.uniform(-20, 40), rng.uniform(80, 120), rng.uniform(0, 60))
            g.box(f"lift{k}", p, (5, 0.8, 2.2), "black_f", rotation=tuple(rng.uniform(-60, 60, 3)))
    # the Rider on foot runs back to remount; a player knocks him away
    rp = np.array([-44, 9.3, -40.0])
    o = zombie(g, "rider", rp, ry(facing(rp, (10, 0, 30))) @ rx(-6), 1.5, lean=8, arm_l=(80, 10), arm_r=(80, 10),
               leg_l=(-40, 0), leg_r=(46, 0), gear=GEAR[t])
    for k in range(6):
        q = rp + (np.array([10, 0, 30]) - rp) * (0.18 + k * 0.12)
        g.box(f"path{k}", (q[0], 0.25, q[2]), (5, 0.5, 5), "warn_y")
    player(g, "p1", (-66, 0, -58), facing((-66, 0, -58), rp), "swing")
    player(g, "p2", (40, 0, -36), facing((40, 0, -36), (10, 0, 30)), "ready")
    egg(g, "egg1", (-70, 0, 40), "egg_down")
    egg(g, "egg2", (66, 0, 50), "egg_white")
    return (-6, 42, -6), dict(yaw=30, dist=13.5, height=0.8, lens=24)


EGG_RING = [(math.cos(a) * 78, math.sin(a) * 78) for a in np.linspace(0.3, 2 * math.pi + 0.3, 7)[:-1]]


def last_form(g, t, at, yaw, lit=0, pose="couch"):
    if t == "A":
        F = bone_bird(g, "gallus", at, yaw, lit)
        seat, Rb = world(F, (0, 11, -1)), F[1]
    elif t == "B":
        F = weathervane(g, "gallus", at, yaw, lit)
        seat, Rb = world(F, (0, 29.5, 4)), F[1]
    else:
        F = hollow_bird(g, "gallus", at, yaw, lit, spin=15)
        seat, Rb = world(F, (0, 62, 6)), F[1] @ rx(18)
    rider_on(g, "rider", seat, Rb, t, pose)


def f_hollowing(m, t):
    g = m.group("root", (0, 0, 0))
    arena(g)
    at = {"A": (0, 92, 0), "B": (0, 104, 0), "C": (0, 52, 0)}[t]
    last_form(g, t, at, {"A": -24, "B": 70, "C": 60}[t], pose="couch")
    mat, band = HOLLOW_EGG[t]
    for k, (x, z) in enumerate(EGG_RING):
        egg(g, f"hegg{k}", (x, 0, z), mat, h=22, band=band)
    player(g, "p1", (-30, 0, -46), facing((-30, 0, -46), EGG_RING[3][0:1] + (0, EGG_RING[3][1])), "swing")
    player(g, "p2", (44, 0, -20), facing((44, 0, -20), (0, 0, 0)), "ready")
    player(g, "p3", (10, 0, 60), facing((10, 0, 60), (0, 0, 0)), "run")
    return (0, 70, 0), dict(yaw=28, dist=13.0, height=0.6, lens=22)


def f_dawn(m, t):
    g = m.group("root", (0, 0, 0))
    arena(g)
    at = {"A": (-10, 100, -20), "B": (-10, 108, -20), "C": (-10, 60, -20)}[t]
    last_form(g, t, at, {"A": 70, "B": 128, "C": 128}[t], lit=3, pose="point")
    mat, band = HOLLOW_EGG[t]
    eggs = [(30, -50), (-20, 40), (40, 60)]
    for k, (x, z) in enumerate(eggs):
        egg(g, f"hegg{k}", (x, 0, z), mat, h=22, band=band)
        g.box(f"shade{k}", (x - 46, 0.2, z), (80, 0.4, 16), "shade")
    egg(g, "broken", (-50, 0, -30), mat, h=22, broken=True)
    # the sheet of dawn light sweeping in from the east (+x), and the floor it has lit
    g.box("dawn", (82, 50, 0), (2, 100, 230), "dawn")
    g.box("dawn_floor", (98, 0.3, 0), (32, 0.6, 230), "dawn_floor")
    player(g, "p1", (14, 0, -50), facing((14, 0, -50), (82, 0, -50)), "crouch")
    player(g, "p2", (-34, 0, 40), facing((-34, 0, 40), (82, 0, 40)), "crouch")
    player(g, "p3", (-62, 0, -30), facing((-62, 0, -30), at), "ready")
    boon(g, "boon", (-62, 0, -30))
    return (0, 46, 0), dict(yaw=-38, dist=15.0, height=3.2, lens=22)


def f_cluck(m, t):
    g = m.group("root", (0, 0, 0))
    seat, Rb = vchicken(g, "gallus", (0, 0, 0), yaw=-90, s=1.0, pitch=-8, head=-10, beak=20, wings="spread", stride=30,
                        tack=False, bind=False, seed=t)
    zombie(g, "rider", seat + np.array([0, 0.3, 0]), Rb, 1.0, lean=18, arm_l=(90, 20), arm_r=(150, 30),
           leg_l=(60, 40), leg_r=(60, 40), gear=GEAR[t])
    player(g, "p1", (-34, 0, 4), facing((-34, 0, 4), (0, 0, 0)), "run")
    player(g, "p2", (-46, 0, -18), facing((-46, 0, -18), (0, 0, 0)), "run")
    g.box("feather", (-10, 22, 2), (4.5, 0.6, 1.6), "feather", rotation=(10, 30, 25))
    return (-8, 10, 0), dict(yaw=52, dist=4.4, height=0.5, lens=30)


FRAMES = [("joust", "1. the Joust: true to the jockey", f_joust),
          ("crow", "2. the third crow: the Grand Joust's lane", f_crow),
          ("unhorsed", "3. Unhorsed: a real rooster; he runs to remount", f_unhorsed),
          ("hollowing", "4. the Hollowing over the Hollow Eggs", f_hollowing),
          ("dawn", "5. the False Dawn: shade behind each egg", f_dawn),
          ("cluck", "6. the Last Cluck: a real-size jockey flees", f_cluck)]
TAKES = {"A": "the Moult", "B": "the Weathervane", "C": "the Hollow"}
SKY = {"dawn": (0.42, 0.30, 0.30)}


def render(take, key, fn):
    m = Model(f"gallus_{take}_{key}")
    target, view = fn(m, take)
    d = OUT / take / key
    d.mkdir(parents=True, exist_ok=True)
    v = {"name": "hero", "mode": "flat", "camera": "persp", "target": [float(x) for x in target], "player": False, **view}
    job = d / "render_job.json"
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": [v], "res": [900, 700],
                               "player": False, "sky": SKY.get(key, (0.12, 0.11, 0.15)), "ground": (0.30, 0.29, 0.30)}),
                   encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    return d / "hero.png"


def main(args):
    takes = [t for t in "ABC" if t in args] or list("ABC")
    keys = [k for k, _, _ in FRAMES if k in args] or [k for k, _, _ in FRAMES]
    v2.PALETTE.update(DOPPEL)
    v2.PALETTE.update(PALETTE)
    jobs = [(t, k, fn) for t in takes for k, _, fn in FRAMES if k in keys]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: render(*j), jobs))
    if len(keys) < len(FRAMES):
        return
    tw, th, pad, top = 440, 342, 10, 56
    for t in takes:
        img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Gallus, session 1: take {t}, {TAKES[t]}", font=sheet._font(26), fill=sheet.INK)
        for k, (f, cap, _) in enumerate(FRAMES):
            x, y = pad + (k % 3) * (tw + pad), top + (k // 3) * (th + 30 + pad)
            img.paste(sheet._tile(OUT / t / f / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 5), cap, font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{t}.png")
    if len(takes) == 3:
        tw, th = 300, 233
        img = Image.new("RGB", (pad + 6 * (tw + pad) + 160, top + 3 * (th + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), "Gallus, session 1: three takes, frame by frame", font=sheet._font(26), fill=sheet.INK)
        for r, t in enumerate("ABC"):
            y = top + r * (th + pad)
            dr.text((pad, y + th // 2 - 10), f"{t}\n{TAKES[t]}", font=sheet._font(17), fill=sheet.INK)
            for k, (f, _, _) in enumerate(FRAMES):
                img.paste(sheet._tile(OUT / t / f / "hero.png", tw, th), (pad + 160 + k * (tw + pad), y))
        img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
