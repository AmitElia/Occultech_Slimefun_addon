"""Gallus, the Last Cluck (model 4 of 4), session 2: design lock (plan: docs/art/bosses/gallus/ancestor/plan.md).

Session 1's pick rebuilt as rigs:
- `occultech_gallus_last_cluck`: B's lean runner hen at vanilla's scale (1x), ridden by vanilla's baby zombie whose one
  giveaway is C's gold crown, two texels too wide, slipped over one eye.
- `occultech_gallus_chick`: shell-pants, rebuilt. A fuzzy chick with a big head, standing in the bottom half of its
  egg like a pair of trousers: its legs come out through the bottom of the shell, its dino tail through the back. The
  top half of the shell is its hat at the hatch.
- `occultech_gallus_egg`: the fight eggs, one shape shared by all three (and by the chick's shell): splat, hatch and
  golden, as variant bones at one origin, plus the splat's yolk puddle.

A mass that is tilted as a whole gets its tilt from its bone's rest rotation, so every cube in it stays square to its
bone; poses add to the rest rotation. Cube sizes are whole texels; the eye marks (thinner than a texel) are for the
review only, session 4 paints the eyes.

Bones of the jockey:
- `cluck` (the root) > `body` at the hips (rest 22.5: the body tipped up): body, breast.
  - `neck` > `ck_head` > `jaw` (the lower bill and the wattle).
  - `tail`; `wing_<side>`; `thigh_<side>` > `shin_<side>` > `foot_<side>`.
  - `golden_egg` (hidden until it lays it), `last_feather` (hidden: the feather that drifts down at the end).
  - `rider` (the seat, upright) > `rider_head` > `crown`; `rider_arm_left` (holding the neck feathers),
    `rider_arm_right` (pointing on), `rider_leg_<side>`.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from tools/art: python bosses/last_cluck_s2.py [pose ...] [nosheet] [chick] [egg]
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
from bosses.ancestor_s2 import bones_of  # noqa: E402
from bosses import last_cluck_s1 as s1  # noqa: E402
from bosses.last_cluck_s1 import bev, foot  # noqa: E402
from bosses.broiler_s2 import At, bone  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s2_design"
NAME = "occultech_gallus_last_cluck"
CHICK = "occultech_gallus_chick"
EGG = "occultech_gallus_egg"
PALETTE = dict(s1.PALETTE, hitbox=(220, 60, 60), white=(250, 250, 250), fluff=(255, 234, 100),
               fluff_dk=(248, 200, 70))
SIDES = {-1: "left", 1: "right"}
MARKS = {"eye", "zface", "tooth", "white", "speck", "crack"}       # review marks, may be thinner than a texel

HIP = np.array([0, 9, 1.0])
NECK = np.array([0, 11, -4.0])
HEAD = np.array([0, 13, -5.0])               # the bottom of the head box, at its back face's middle
TAIL = np.array([0, 11.5, 4.0])
SHOULDER = {sd: np.array([sd * 3.5, 11, -1.5]) for sd in SIDES}
SEAT = np.array([0, 13, 3.0])
FOOT_Z = 0.5
SHANK, THIGH = 5, 4
KNEE = HIPA = 22.5


def snap(m):
    """Whole-texel sizes, except the review marks."""
    for c in m.cubes:
        if c.mat in MARKS:
            continue
        lo, hi = np.array(c.frm), np.array(c.to)
        centre, size = (lo + hi) / 2, np.maximum(np.round(hi - lo), 1)
        c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()


# ==== the jockey ========================================================================================================

def build_cluck(m):
    root = m.group("cluck", (0, 0, 0))
    root.rest = [0.0, 0.0, 0.0]
    B = {"cluck": root}
    body = B["body"] = bone(root, "body", HIP, (22.5, 0, 0))
    b = At(body)
    b.bev("body", (0, 10, 1), (6, 5, 9), "feather", 1)
    b.bev("breast", (0, 9, -3), (5, 4, 4), "belly", 1)

    nk = B["neck"] = bone(body, "neck", NECK, (-45, 0, 0))
    At(nk).box("neck", (0, 12.5, -5), (3, 4, 3), "feather")
    hd = B["ck_head"] = bone(nk, "ck_head", HEAD, (22.5, 0, 0))
    h = At(hd)
    x0, y0, z0 = HEAD
    zf = z0 - 3
    h.box("head", (x0, y0 + 3, z0 - 1.5), (4, 6, 3), "feather")
    h.box("bill_up", (x0, y0 + 3.5, zf - 1), (4, 1, 2), "beak")
    for sd in (-1, 1):
        h.box(f"eye{sd}", (x0 + sd * 1.5, y0 + 4.5, zf - 0.1), (1, 1, 0.2), "eye")
        h.box(f"eyes{sd}", (x0 + sd * 2.1, y0 + 4.5, zf + 0.5), (0.2, 1, 1), "eye")
    for i, (dz, hh) in enumerate(((-0.8, 1.5), (0, 2.5), (0.8, 1.5))):
        h.box(f"comb{i}", (x0, y0 + 6 + hh / 2 - 0.5, z0 - 1.6 + dz), (1, hh, 1), "comb")
    j = At(bone(hd, "jaw", (x0, y0 + 3, zf)))
    B["jaw"] = j.g
    j.box("bill_lo", (x0, y0 + 2.5, zf - 1), (4, 1, 2), "beak")
    j.box("wattle", (x0, y0 + 1, zf - 1), (2, 2, 2), "wattle")

    tl = B["tail"] = bone(body, "tail", TAIL, (-45, 0, 0))
    t = At(tl)
    t.box("tail", (0, 11.5, 6.5), (4, 1, 6), "feather")
    t.box("tail2", (0, 12.5, 7.5), (2, 1, 5), "shade")

    for sd, side in SIDES.items():
        w = B[f"wing_{side}"] = bone(body, f"wing_{side}", SHOULDER[sd])
        wa = At(w)
        x = sd * 3.5
        wa.box(f"wing_{side}", (x, 9, 1.5), (1, 4, 6), "feather")
        wa.box(f"prim_{side}", (x, 7.5, 5), (1, 1, 2), "shade")
        wa.box(f"prim2_{side}", (x, 8.5, 5), (1, 1, 1), "shade")
        # the leg: the drumstick leans forward from the hock into the body, the shank back from the foot
        a, bb = math.radians(KNEE), math.radians(HIPA)
        ft = np.array([sd * 1.5, 1.0, FOOT_Z])
        u = np.array([0, math.cos(a), math.sin(a)])
        hock = ft + u * SHANK
        v = np.array([0, math.cos(bb), -math.sin(bb)])
        top = hock + v * THIGH
        th = B[f"thigh_{side}"] = bone(body, f"thigh_{side}", top, (-45, 0, 0))
        At(th).bev(f"drum_{side}", hock + v * THIGH / 2 + v * 0.5, (3, THIGH + 1, 3), "feather", 1)
        sn = B[f"shin_{side}"] = bone(th, f"shin_{side}", hock, (45, 0, 0))
        At(sn).box(f"shank_{side}", ft + u * SHANK / 2, (1, SHANK, 1), "leg")
        fo = B[f"foot_{side}"] = bone(sn, f"foot_{side}", ft, (-22.5, 0, 0))
        foot(At(fo), f"foot_{side}", (ft[0], ft[2]), 2, 1, y=0.0, spread=30)

    # the golden egg it lays when caught (hidden): the fight egg's shape, under the tail. As big as the hen, on purpose.
    ge = B["golden_egg"] = bone(body, "golden_egg", (0, 0, 9.0), (-22.5, 0, 0))
    ge.visible = False
    egg_full(At(ge), "golden", (0, 0, 9), "goldegg")
    At(ge).box("golden_shine", (-2, 7, 6.4), (1, 3, 0.4), "shine")
    # the last feather, drifting down at the very end (hidden; the plugin floats it)
    lf = B["last_feather"] = bone(root, "last_feather", (2, 22, -2))
    lf.visible = False
    At(lf).box("feather_vane", (2, 22, -2), (1, 1, 5), "feather", (0, 0, 22.5))
    At(lf).box("feather_quill", (2, 22, 1), (1, 1, 2), "shade", (0, 0, 22.5))

    rider(B, body)
    return B


def rider(B, parent):
    """Vanilla's baby zombie at 1x, box for box with zombie_baby.png (head 6, torso 4 x 5 x 2, arms 2 x 5 x 2, legs
    2 x 4 x 2), sat up on the hen: the left hand holds
    the neck feathers, the right points on; the gold crown slipped over his left eye."""
    x, y, z = SEAT
    g = B["rider"] = bone(parent, "rider", SEAT, (-22.5, 0, 0))
    r = At(g)
    r.box("torso", (x, y + 2.5, z), (4, 5, 2), "zshirt")
    for sd, side in SIDES.items():
        lg = B[f"rider_leg_{side}"] = bone(g, f"rider_leg_{side}", (x + sd, y + 0.5, z), (30, 0, sd * 40))
        At(lg).box(f"rleg_{side}", np.array([x + sd, y + 0.5, z]) + rot_down(30, sd * 40) * 2, (2, 4, 2), "zpants")
    hd = B["rider_head"] = bone(g, "rider_head", (x, y + 5, z))
    rh = At(hd)
    hc = np.array([x, y + 8, z])
    rh.box("rider_face", hc, (6, 6, 6), "zskin")
    for sd in (-1, 1):
        rh.box(f"reye{sd}", hc + [sd * 1.5, 0.5, -3.1], (1, 1, 0.2), "zface")
    rh.box("mouth", hc + [0, -1.4, -3.1], (3, 0.6, 0.2), "zface")
    c0 = hc + [0, 2.5, 0]
    cr = B["crown"] = bone(hd, "crown", c0, (0, 0, -22.5))
    ca = At(cr)
    ca.box("crown_band", c0, (8, 2, 8), "gold")
    for i, (dx, dz) in enumerate(((-3.5, -3.5), (0, -3.5), (3.5, -3.5), (3.5, 0), (3.5, 3.5), (0, 3.5), (-3.5, 3.5),
                                  (-3.5, 0))):
        ca.box(f"crown_pt{i}", c0 + [dx, 2, dz], (1, 2, 1), "gold_dk" if i % 2 else "gold")
    ca.box("crown_jewel", c0 + [0, 0, -4.2], (2, 1, 0.4), "jewel")
    for sd, side, rest in ((-1, "left", 60.0), (1, "right", 120.0)):
        sh = np.array([x + sd * 3, y + 4, z])
        ar = B[f"rider_arm_{side}"] = bone(g, f"rider_arm_{side}", sh, (rest, 0, 0))
        At(ar).box(f"arm_{side}", sh + rot_down(rest, 0) * 2, (2, 5, 2), "zshirt")


def rot_down(rx_deg, rz_deg):
    """The direction of a limb hanging straight down, turned rx about x, then rz about z (as a bone's rest)."""
    a, c = math.radians(rx_deg), math.radians(rz_deg)
    d = np.array([0, -math.cos(a), -math.sin(a)])
    return np.array([d[0] * math.cos(c) - d[1] * math.sin(c), d[0] * math.sin(c) + d[1] * math.cos(c), d[2]])


# ==== the shared egg and the chick ======================================================================================

EGG_PARTS = [((5, 2, 5), 1.0, 1), ((7, 7, 7), 4.5, 1), ((6, 3, 6), 8.5, 1), ((4, 2, 4), 10.5, 1)]   # (size, y, k)
CUT = 6.0                                     # where the shell breaks: below is the chick's trousers, above its hat
TEETH = [(x, z) for z in (-3, 3) for x in (-3, -1, 1, 3)] + [(x, z) for x in (-3, 3) for z in (-1, 1)]


def egg_full(a, name, at, mat):
    """The fight egg, 7 wide and 12 tall (three-quarters of a block): four bevelled sections, the blunt end down."""
    x, y, z = at
    for i, (size, cy, k) in enumerate(EGG_PARTS):
        a.bev(f"{name}{i}", (x, y + cy, z), size, mat, k)


def egg_pants(a, name, at, mat="egg"):
    """The bottom half of a broken egg: the two lower sections cut at CUT, a jagged rim of teeth, tall and short in
    turn (the hat's teeth fill the gaps)."""
    x, y, z = at
    a.bev(f"{name}0", (x, y + 1, z), (5, 2, 5), mat, 1)
    a.bev(f"{name}1", (x, y + 3.5, z), (7, 5, 7), mat, 1)
    for i, (dx, dz) in enumerate(TEETH):
        hgt = 2 if i % 2 else 1
        a.box(f"{name}_tooth{i}", (x + dx * 0.9, y + CUT + hgt / 2 - 0.5, z + dz * 0.9), (1, hgt, 1), mat)


def egg_hat(a, name, at, mat="egg"):
    """The top half: the two upper sections and a band, its teeth hanging down into the trousers' gaps."""
    x, y, z = at
    a.bev(f"{name}0", (x, y + 8.5, z), (6, 3, 6), mat, 1)
    a.bev(f"{name}1", (x, y + 10.5, z), (4, 2, 4), mat, 1)
    a.bev(f"{name}_band", (x, y + 7.0, z), (7, 2, 7), mat, 1)
    for i, (dx, dz) in enumerate(TEETH):
        if i % 2 == 0:
            a.box(f"{name}_tooth{i}", (x + dx * 0.9, y + 5.5, z + dz * 0.9), (1, 1, 1), mat)


def build_chick(m):
    """Shell-pants: a fuzzy chick with a big head, standing in the bottom of its egg like a pair of trousers, the legs
    out through the bottom, a little dino tail with green spines out through the back, clawed dino feet, two teeth."""
    root = m.group("chick", (0, 0, 0))
    root.rest = [0.0, 0.0, 0.0]
    B = {"chick": root}
    P = 2.0                                                   # the trousers stand on legs 2 texels long
    hips = B["hips"] = bone(root, "hips", (0, P + 3, 0))
    egg_pants(At(hips), "pants", (0, P, 0))
    for sd, side in SIDES.items():
        lg = B[f"leg_{side}"] = bone(hips, f"leg_{side}", (sd * 1.5, P + 1, 0))
        la = At(lg)
        la.box(f"shank_{side}", (sd * 1.5, 1.5, 0.5), (1, 3, 1), "leg")
        foot(la, f"foot_{side}", (sd * 1.5, 0.0), 3, 1, spread=25)
    tl = B["tail"] = bone(hips, "tail", (0, P + 2.5, 3), (-22.5, 0, 0))
    ta = At(tl)
    d = np.array([0, math.sin(math.radians(22.5)), math.cos(math.radians(22.5))])
    o = np.array([0, P + 2.5, 3])
    ta.box("tail0", o + d * 2.5, (2, 2, 4), "fluff_dk")
    ta.box("tail1", o + d * 6, (1, 1, 4), "fluff_dk")
    for i, f in enumerate((2.0, 4.0, 6.0)):
        ta.box(f"spine{i}", o + d * f + [0, 1.5 - i * 0.25, 0], (1, 1, 1), "scale")
    bd = B["body"] = bone(hips, "body", (0, P + CUT, 0))
    ba = At(bd)
    ba.bev("fluff", (0, P + 7.5, 0.5), (6, 6, 6), "fluff", 2)
    hd = B["head"] = bone(bd, "head", (0, P + 10, -0.5))
    ha = At(hd)
    hc = np.array([0, P + 12, -1.5])
    ha.box("head", hc, (5, 5, 5), "fluff")
    ha.box("beak_up", hc + [0, -0.5, -3], (2, 1, 2), "beak")
    for sd in (-1, 1):
        ha.box(f"eye{sd}", hc + [sd * 1.3, 0.7, -2.6], (1, 2, 0.2), "eye")
        ha.box(f"glint{sd}", hc + [sd * 1.3 + 0.25, 1.3, -2.75], (0.4, 0.5, 0.1), "white")
    for i, (dz, ang) in enumerate(((-0.8, -22.5), (0.2, 0), (1.2, 22.5))):
        ha.box(f"tuft{i}", hc + [0, 3.5, dz], (1, 2, 1), "fluff_dk", (ang, 0, 0))
    jw = B["jaw"] = bone(hd, "jaw", hc + [0, -1, -2])
    ja = At(jw)
    ja.box("beak_lo", hc + [0, -1.5, -2.75], (2, 1, 1.5), "beak")
    for sd in (-1, 1):
        ja.box(f"tooth{sd}", hc + [sd * 0.5, -0.85, -3.4], (0.4, 0.4, 0.4), "tooth")
    for sd, side in SIDES.items():
        w = B[f"wing_{side}"] = bone(bd, f"wing_{side}", (sd * 3, P + 8.5, 0), (0, 0, sd * 30))
        At(w).box(f"wing_{side}", (sd * 3.3, P + 7.5, 0.8), (1, 3, 3), "fluff_dk")
    hat = B["shell_hat"] = bone(hd, "shell_hat", (0, P + 10, 0))
    hat.visible = False
    egg_hat(At(hat), "hat", (0, P + 5.5, -1))
    return B


def build_egg(m):
    """The fight eggs: one shape, three variants at one origin (only one shown), and the splat's yolk puddle."""
    root = m.group("egg", (0, 0, 0))
    root.rest = [0.0, 0.0, 0.0]
    B = {"egg": root}
    for key, mat in (("splat", "egg"), ("hatch", "egg"), ("golden", "goldegg")):
        g = B[key] = bone(root, key, (0, 0, 0))
        g.visible = key == "splat"
        a = At(g)
        egg_full(a, key, (0, 0, 0), mat)
        if key == "hatch":
            for i, (dx, dy, dz) in enumerate(((-3.6, 3, -1), (3.6, 4, 1), (-1, 8, -3.1), (2, 2.5, -3.6),
                                              (0, 10, 2.1), (-2, 6, 3.6))):
                a.box(f"hatch_speck{i}", (dx, dy, dz), (0.2 if abs(dx) > 3 else 1, 1, 0.2 if abs(dx) <= 3 else 1),
                      "speck")
            for i, (dx, dy) in enumerate(((-3, 6), (-2, 5), (-1, 6), (0, 5), (1, 6), (2, 5), (3, 6))):
                a.box(f"hatch_crack{i}", (dx, dy, -3.6), (1, 1, 0.2), "crack")
            a.box("hatch_beak", (0, 5.5, -4), (2, 1, 1), "beak")
        if key == "golden":
            a.box("golden_shine", (-2, 7, -2.6), (1, 3, 0.4), "shine")
    y = B["yolk"] = bone(root, "yolk", (0, 0, 0))
    y.visible = False
    a = At(y)
    a.box("puddle", (0, 0.25, 0), (24, 0.5, 20), "yolk")
    a.box("puddle2", (-2, 0.5, 1), (14, 0.5, 12), "yolk")
    a.box("yolk_heart", (0, 1, 0), (6, 1, 6), "yolk")
    for i, (dx, dz, ang) in enumerate(((5, -3, 22.5), (-6, 2, -45), (3, 6, 0))):
        a.box(f"shard{i}", (dx, 0.5, dz), (2, 1, 3), "egg", (0, ang, 0))
    return B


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
    for name in spec.get("show", ()):
        B[name].shown = True
    for name in spec.get("hide", ()):
        B[name].shown = False


def wings(up, sides=(-1, 1), fwd=0.0):
    """`up` swings the folded wing out and up from the side (about z, mirrored); `fwd` about x."""
    return {f"wing_{SIDES[sd]}": (fwd, 0, sd * up) for sd in sides}


def leg(sd, thigh, shin, foot_=0.0):
    side = SIDES[sd]
    return {f"thigh_{side}": (thigh, 0, 0), f"shin_{side}": (shin, 0, 0), f"foot_{side}": (foot_, 0, 0)}


SULK = dict(rider=(22.5, 0, 0), rider_leg_left=(60, 0, 25), rider_leg_right=(60, 0, -25),
            rider_arm_left=(30, 0, 50), rider_arm_right=(-30, 0, -50), rider_head=(-18, 32, 0), crown=(0, 0, -14))
POSES = {
    "idle": {},
    "run": {"rot": dict(cluck=(-18, 0, 0), neck=(-22, 0, 0), ck_head=(30, 0, 0), **leg(-1, 40, -55, 20),
                        **leg(1, -32, 18, 18), **wings(28), tail=(-12, 0, 0), rider=(-14, 0, 0),
                        rider_arm_right=(52, 0, -14), rider_head=(8, 0, 0))},
    "flutter": {"rot": dict(cluck=(8, 0, 0), neck=(16, 0, 0), ck_head=(-10, 0, 0), jaw=(-28, 0, 0), **wings(112),
                            **leg(-1, -14, 34, 40), **leg(1, -24, 40, 44), tail=(-22, 0, 0), rider=(8, 0, 0),
                            rider_arm_right=(56, 0, -14), rider_leg_left=(0, 0, -22), rider_leg_right=(0, 0, 22)),
                "off": {"rider": (0, 1.5, 0)}, "lift": 16},
    "double_back": {"rot": dict(cluck=(0, 52, -14), neck=(0, -34, 0), ck_head=(0, -48, 0), shin_left=(0, 0, 0),
                                thigh_left=(-6, 0, -26), **leg(1, 42, -62, 26), **wings(40), tail=(0, 30, 0),
                                rider=(0, -10, 18), rider_arm_right=(52, 0, -14), rider_head=(0, -26, 0))},
    "peck": {"rot": dict(cluck=(-30, 0, 0), neck=(-34, 0, 0), ck_head=(-46, 0, 0), **leg(-1, 34, -22, 18),
                         **leg(1, 30, -18, 18), tail=(-26, 0, 0), rider=(24, 0, 0), rider_arm_right=(-70, 0, 0),
                         rider_arm_left=(-50, 0, 20), rider_head=(-12, 0, 0))},
    "chicken_out": {"rot": dict(cluck=(22, 0, 0), neck=(32, 0, 0), ck_head=(-14, 0, 0), jaw=(-26, 0, 0),
                                **wings(70), tail=(-34, 0, 0), **leg(1, -26, 26, 0), **leg(-1, 6, -6, 0),
                                rider=(14, 0, 0), rider_arm_right=(56, 0, -14), rider_head=(0, 24, 0))},
    "pop": {"rot": dict(neck=(14, 0, 0), ck_head=(-8, 0, 0), jaw=(-16, 0, 0), **wings(92), tail=(-14, 0, 0),
                        rider_arm_left=(118, 0, -16), rider_arm_right=(58, 0, 16), crown=(0, 0, -12))},
    "caught": {"rot": dict(**leg(-1, -84, 124), **leg(1, -84, 124), **wings(-6), neck=(-14, 0, 0),
                           ck_head=(-12, 0, 12), tail=(16, 0, 0), **SULK),
               "rider_at": (-14, -10), "show": ["last_feather"], "off": {"last_feather": (0, 4, 0)}},
    "lay_golden": {"rot": dict(body=(-14, 0, 0), **leg(-1, -40, 70), **leg(1, -40, 70), neck=(10, 0, 0),
                               ck_head=(-6, 0, 0), jaw=(-14, 0, 0), tail=(-30, 0, 0), **wings(14), **SULK),
                   "rider_at": (-14, -10), "show": ["golden_egg"]},
}
TITLES = {"idle": "idle (the bind pose): pointing on", "run": "run: flat out, the Rider holds his crown",
          "flutter": "flutter-off after a hit: 1 block up", "double_back": "doubling back: a hard turn, looking back",
          "peck": "lured: pecking the seeds", "chicken_out": "chickening out near the lurer",
          "pop": "the pop: the arrival, ta-da", "caught": "caught: sat down, the Rider sulks, a feather",
          "lay_golden": "the golden egg (the loot)"}
CHICK_POSES = {
    "idle": {},
    "hatch": {"rot": dict(body=(0, 0, 0), head=(-10, 0, 0), **{f"wing_{s}": (0, 0, sd * -30) for sd, s in SIDES.items()}),
              "off": {"body": (0, -3, 0)}, "show": ["shell_hat"]},
    "run": {"rot": dict(chick=(-14, 0, 0), leg_left=(40, 0, 0), leg_right=(-34, 0, 0), head=(14, 0, 0),
                        tail=(-14, 0, 0), wing_left=(0, 0, -50), wing_right=(0, 0, 50), hips=(0, 0, 6))},
    "bite": {"rot": dict(chick=(-22, 0, 0), body=(-18, 0, 0), head=(-6, 0, 0), jaw=(-40, 0, 0), leg_left=(30, 0, 0),
                         leg_right=(-26, 0, 0), tail=(-24, 0, 0), wing_left=(0, 0, -70), wing_right=(0, 0, 70))},
}
CHICK_TITLES = {"idle": "idle: shell-pants", "hatch": "the hatch: hunkered in, the hat on",
                "run": "running in the pack", "bite": "the bite: lunge, two teeth"}
POSE_VIEWS = [
    {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": False},
    {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 1.6, "dist": 4.2, "player": False,
     "lens": 40},
    {"name": "flat", "mode": "flat", "camera": "persp", "yaw": -34, "height": 1.5, "dist": 4.2, "player": False,
     "lens": 40},
]


def hitbox_bounds():
    """The hen and the Rider's lower half: 0.75 wide, 1 tall, 1 long. Bigger than vanilla's chicken (0.4 x 0.7) on
    purpose: a boss you have to catch, not a pixel hunt."""
    return (-6.0, 0.0, -9.0), (6.0, 16.0, 7.0)


def rider_names(m):
    return {c.name for c in m.cubes if any(g.name.startswith("rider") or g.name == "crown"
                                           for g in a2.subtree_up(c.group))}


def placed(m, key, poses):
    bx = a2.boxes(m, ground=True, palette=PALETTE)
    spec = poses[key]
    at = spec.get("rider_at")
    if at:                                   # the Rider, off the saddle, sat on the floor at (x, z)
        names = rider_names(m)
        rb = [b for b in bx if b["name"] in names]
        pts = np.array([p for b in rb for p in b["corners"]])
        sh = np.array([at[0] - (pts[:, 0].min() + pts[:, 0].max()) / 2, -pts[:, 1].min(),
                       at[1] - (pts[:, 2].min() + pts[:, 2].max()) / 2])
        bx = [dict(b, corners=[(np.array(p) + sh).tolist() for p in b["corners"]]) if b["name"] in names else b
              for b in bx]
        rest = [b for b in bx if b["name"] not in names]
        lo = min(p[1] for b in rest for p in b["corners"])
        bx = [dict(b, corners=[[p[0], p[1] - lo, p[2]] for p in b["corners"]]) if b["name"] not in names else b
              for b in bx]
    if spec.get("lift"):
        bx = [dict(b, corners=[[p[0], p[1] + spec["lift"], p[2]] for p in b["corners"]]) for b in bx]
    return bx


def build(kind="cluck"):
    m = Model({"cluck": NAME, "chick": CHICK, "egg": EGG}[kind])
    {"cluck": build_cluck, "chick": build_chick, "egg": build_egg}[kind](m)
    snap(m)
    for g in m.groups:
        g.rest = list(getattr(g, "rest", [0.0, 0.0, 0.0]))
    return m


def render_pose(kind, key, poses, sub, views=POSE_VIEWS):
    m = build(kind)
    apply(m, poses[key])
    v2.run_blender(placed(m, key, poses), OUT / sub / key, views)
    return key


def main(args):
    v2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    m = build()
    keys = [k for k in POSES if k in args] or list(POSES)
    reset(m)
    bx = placed(m, "idle", POSES)
    frm, to = hitbox_bounds()
    hb = [dict(b, color=[v * 0.55 + 0.4 for v in b["color"]]) for b in bx]
    corners = [[x, y, z] for x in (frm[0], to[0]) for y in (frm[1], to[1]) for z in (frm[2], to[2])]
    small = dict(player=False, lens=40)
    jobs = [
        (bx, OUT / "bind", [
            {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 34, "height": 1.2, "dist": 3.0, **small},
            {"name": "front", "mode": "flat", "camera": "persp", "yaw": -6, "height": 1.0, "dist": 2.8, **small},
            {"name": "back", "mode": "flat", "camera": "persp", "yaw": 150, "height": 1.8, "dist": 2.6, **small},
            {"name": "rider", "mode": "flat", "camera": "persp", "eye": [14, 32, -16], "look": [0, 21, 2], **small},
            {"name": "below", "mode": "flat", "camera": "persp", "yaw": 20, "height": 1.62, "dist": 5, "lens": 24,
             "player": False, "target_z": 0.4},
            {"name": "player", "mode": "clay", "camera": "ortho_side", "player": True},
            {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": -40, "height": 1.2, "dist": 3.0, **small}]),
        (hb + [{"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.35, "corners": corners}],
         OUT / "hitbox", [{"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
                          {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}]),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(v2.run_blender, *j) for j in jobs]
        futs += [pool.submit(render_pose, "cluck", k, POSES, "poses") for k in keys]
        futs += [pool.submit(render_pose, "chick", k, CHICK_POSES, "chick", chick_views()) for k in CHICK_POSES]
        futs += [pool.submit(render_egg, k) for k in ("splat", "hatch", "golden")]
        for f in futs:
            f.result()
    if "nosheet" in args:
        return
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    stats = {}
    for kind in ("cluck", "chick", "egg"):
        mm = build(kind)
        reset(mm)
        bb = mm.to_bbmodel()
        if kind == "cluck":
            add_hitbox(bb, *hitbox_bounds())
        (design / f"{mm.name}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
        stats[mm.name] = dict(mm.stats(), bones=len(mm.groups))
    stats[NAME]["hitbox_blocks"] = [round((t - s_) / 16, 2) for s_, t in zip(frm, to)]
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text("\n\n".join(parts(build(k)) for k in ("cluck", "chick", "egg")) + "\n",
                                  encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def chick_views():
    return [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": False},
            {"name": "front", "mode": "flat", "camera": "persp", "yaw": -8, "height": 0.7, "dist": 1.9,
             "player": False, "lens": 40, "target_z": 0.45},
            {"name": "q", "mode": "flat", "camera": "persp", "yaw": -40, "height": 0.9, "dist": 1.9, "player": False,
             "lens": 40, "target_z": 0.45},
            {"name": "back", "mode": "flat", "camera": "persp", "yaw": 140, "height": 0.9, "dist": 1.9,
             "player": False, "lens": 40, "target_z": 0.45}]


def render_egg(key):
    m = build("egg")
    spec = {"show": [key] + (["yolk"] if key == "splat" else []), "hide": [k for k in ("splat", "hatch", "golden")
                                                                         if k != key]}
    apply(m, spec)
    v2.run_blender(a2.boxes(m, ground=True, palette=PALETTE), OUT / "egg" / key,
                   [{"name": "q", "mode": "flat", "camera": "persp", "yaw": -30, "height": 1.1, "dist": 2.4,
                     "player": False, "lens": 40, "target_z": 0.35}])


def parts(m):
    rows = [f"### `{m.name}`", "", "| Bone | Parent | Rest turn | Cubes | Materials |", "|---|---|---|---|---|"]
    top = m.groups[0].name
    for g in m.groups:
        if g.name == top:
            continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent is not None and g.parent.name not in ("root", top) else "-"
        note = " (hidden)" if not g.visible else ""
        rest = ", ".join(f"{v:g}" for v in g.rest) if any(g.rest) else "-"
        rows.append(f"| `{g.name}`{note} | {parent} | {rest} | {len(cubes)} | {', '.join(mats) or '-'} |")
    return "\n".join(rows)


def sheets():
    pad, top = 10, 56
    keys = list(POSES)
    tw, th = 300, 250
    cols = 3
    img = Image.new("RGB", (pad + cols * 4 * (tw // 2 + 4) + cols * pad, 10), sheet.BG)
    # poses: one row per pose group of three, each pose as side / front / clay / colour
    sw = tw // 2 + 60
    W = pad + cols * (4 * sw + pad * 2)
    H = top + math.ceil(len(keys) / cols) * (th + 30 + pad)
    img = Image.new("RGB", (W, H), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Last Cluck, session 2: key poses (side, front, clay, colour)",
            font=sheet._font(24), fill=sheet.INK)
    for i, key in enumerate(keys):
        c, r = i % cols, i // cols
        x0, y = pad + c * (4 * sw + pad * 2), top + r * (th + 30 + pad)
        for j, v in enumerate(("side", "front", "clay", "flat")):
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", sw - 4, th), (x0 + j * sw, y))
        dr.text((x0, y + th + 4), TITLES[key], font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "bind" / "hero.png", "idle (bind pose)"), (OUT / "bind" / "front.png", "front"),
             (OUT / "bind" / "back.png", "the back"), (OUT / "bind" / "rider.png", "the Rider and the crown"),
             (OUT / "bind" / "below.png", "a player's view from 5 blocks"),
             (OUT / "bind" / "player.png", "beside a player"),
             (OUT / "hitbox" / "side.png", "hitbox, side"), (OUT / "hitbox" / "front.png", "hitbox, front")]
    tw, th = 400, 320
    img = Image.new("RGB", (pad + 4 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Last Cluck, session 2: the bind pose, the Rider and the hitbox",
            font=sheet._font(24), fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 4) * (tw + pad), top + (i // 4) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "design.png")
    # the chick (four poses, four views) and the three eggs
    tw, th = 300, 260
    rows = list(CHICK_POSES)
    img = Image.new("RGB", (pad + 180 + 4 * (tw + pad), top + (len(rows) + 1) * (th + pad) + 30), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Session 2: shell-pants, rebuilt (side, front, three-quarter, back), and the fight eggs",
            font=sheet._font(24), fill=sheet.INK)
    for r, key in enumerate(rows):
        y = top + r * (th + pad)
        dr.text((pad, y + th // 2 - 10), CHICK_TITLES[key], font=sheet._font(15), fill=sheet.INK)
        for c, v in enumerate(("side", "front", "q", "back")):
            img.paste(sheet._tile(OUT / "chick" / key / f"{v}.png", tw, th), (pad + 180 + c * (tw + pad), y))
    y = top + len(rows) * (th + pad)
    dr.text((pad, y + th // 2 - 10), "the eggs: splat\n(and its puddle),\nhatch, golden", font=sheet._font(15),
            fill=sheet.INK)
    for c, key in enumerate(("splat", "hatch", "golden")):
        img.paste(sheet._tile(OUT / "egg" / key / "q.png", tw, th), (pad + 180 + c * (tw + pad), y))
    img.save(OUT / "chick_eggs.png")


if __name__ == "__main__":
    main(sys.argv[1:])
