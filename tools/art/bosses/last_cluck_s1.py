"""Gallus, the Last Cluck (model 4 of 4), session 1: three takes (docs/art/bosses/gallus/ancestor/plan.md).

The end of the backwards evolution: at 12% a poof and a "pop", and a real-size chicken jockey bolts. It flutters off
after every hit, runs loops and doubles back; seeds pull it close but it chickens out near the lurer. Caught, the
Rider sulks, the chicken lays one last golden egg that holds the loot, and a single feather drifts down. The Rider
keeps one giveaway accessory, so the real one can be told from any chicken.

All three are real-size (vanilla 1x: about a block and a half with the Rider); they differ in build and accessory:
- A, the Spitting Image: vanilla's chicken jockey exactly, box for box. The Rider still wears model 1's broken
  eggshell hat: the fight ends where it began.
- B, the Racing Jockey: a lean, long-legged runner built for the chase, the Rider a racehorse jockey (silks,
  skull cap with goggles, a crop) crouched over a number cloth. "Chicken jockey" taken literally.
- C, the Bantam: a small, cocky bantam cockerel, upright, with a tall sickle tail, a big comb and spurs: at the
  very end it is finally a rooster (Gallus). The Rider wears a gold crown far too big for him.
A last row holds the props this model owns: the three fight eggs (splat, hatch, golden) and three dino chicks.

Built like models 1-3: whole-texel boxes, every turn one free angle (0, 22.5 or 45 degrees about one axis), vanilla's
chicken head and baby zombie at a whole scale. Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from tools/art: python bosses/last_cluck_s1.py [A] [B] [C] [P] | close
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

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s1_concepts"
PALETTE = {
    "feather": (238, 236, 228), "shade": (212, 208, 198), "belly": (232, 226, 206),
    "beak": (238, 178, 50), "wattle": (204, 40, 40), "comb": (210, 36, 42), "eye": (22, 20, 24),
    "leg": (232, 170, 54), "claw": (70, 58, 52), "spur": (150, 120, 80),
    # the Rider: vanilla's baby zombie
    "zskin": (82, 130, 62), "zface": (24, 40, 20), "zshirt": (40, 160, 168), "zpants": (64, 60, 150),
    # A: model 1's broken eggshell
    "shell": (214, 176, 132), "shell_dk": (170, 128, 88), "shell_in": (246, 238, 218),
    # B: racing silks
    "silk_a": (214, 40, 120), "silk_b": (250, 208, 40), "cloth": (238, 238, 240), "cloth_rim": (200, 40, 48),
    "leather": (110, 70, 40), "glass": (120, 190, 220), "crop": (40, 36, 34), "boot": (36, 30, 28),
    # C: the crown
    "gold": (240, 190, 40), "gold_dk": (196, 140, 24), "jewel": (200, 30, 60), "cape": (150, 24, 40),
    "sickle": (232, 230, 222),
    # props
    "egg": (246, 240, 222), "speck": (170, 140, 104), "crack": (60, 46, 36), "yolk": (250, 190, 40),
    "goldegg": (246, 196, 52), "shine": (255, 244, 190), "fluff": (255, 226, 70), "fluff_dk": (240, 186, 40),
    "skin": (232, 172, 160), "skin_dk": (196, 132, 126), "pin": (110, 120, 140), "scale": (120, 150, 90),
    "tooth": (250, 250, 244), "mouth": (150, 50, 50),
}


# ==== shapes ============================================================================================================

def box(g, name, c, size, mat, rot=(0, 0, 0)):
    return g.box(name, tuple(float(v) for v in c), tuple(float(v) for v in size), mat, rotation=tuple(rot))


def bev(g, name, c, size, mat, k=1, rot=(0, 0, 0)):
    """A bevelled box: every edge cut at 45 degrees by k (the way a Blockbench modeller rounds a mass). A mass turned
    as a whole sits in its own bone."""
    w, h, L = (float(v) for v in size)
    k = float(k)
    if any(rot):
        g = g.group(f"{name}_bone", tuple(c), tuple(rot))
    cx, cy, cz = (float(v) for v in c)
    box(g, f"{name}_x", c, (w, h - 2 * k, L - 2 * k), mat)
    box(g, f"{name}_y", c, (w - 2 * k, h, L - 2 * k), mat)
    box(g, f"{name}_z", c, (w - 2 * k, h - 2 * k, L), mat)
    d = k * math.sqrt(2)
    for i, (sa, sb) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box(g, f"{name}_ex{i}", (cx, cy + sa * (h / 2 - k), cz + sb * (L / 2 - k)), (w - 2 * k, d, d), mat, (45, 0, 0))
        box(g, f"{name}_ey{i}", (cx + sa * (w / 2 - k), cy, cz + sb * (L / 2 - k)), (d, h - 2 * k, d), mat, (0, 45, 0))
        box(g, f"{name}_ez{i}", (cx + sa * (w / 2 - k), cy + sb * (h / 2 - k), cz), (d, d, L - 2 * k), mat, (0, 0, 45))


def rx(p, pivot, deg):
    """A point turned about the x axis through `pivot` (positive lifts the front, -z, up)."""
    p, o = np.asarray(p, float), np.asarray(pivot, float)
    a = math.radians(deg)
    y, z = p[1] - o[1], p[2] - o[2]
    return np.array([p[0], o[1] + y * math.cos(a) - z * math.sin(a), o[2] + y * math.sin(a) + z * math.cos(a)])


def vhead(g, name, at, s, comb="hen"):
    """Vanilla's chicken head at exactly s x: the 4 x 6 x 3 head, the 4 x 2 x 2 bill, the 2 x 2 x 2 wattle, an eye on
    each front corner. `at` = the bottom of the head box at its back face's middle. Returns the bill's tip point."""
    x0, y0, z0 = at
    zf = z0 - 3 * s
    t = 0.2 * s
    box(g, f"{name}_head", (x0, y0 + 3 * s, z0 - 1.5 * s), (4 * s, 6 * s, 3 * s), "feather")
    box(g, f"{name}_bill", (x0, y0 + 3 * s, zf - s), (4 * s, 2 * s, 2 * s), "beak")
    box(g, f"{name}_wattle", (x0, y0 + s, zf - s), (2 * s, 2 * s, 2 * s), "wattle")
    for sd in (-1, 1):
        box(g, f"{name}_eye{sd}", (x0 + sd * 1.5 * s, y0 + 4.5 * s, zf - t / 2), (s, s, t), "eye")
        box(g, f"{name}_eyes{sd}", (x0 + sd * (2 * s + t / 2), y0 + 4.5 * s, zf + 0.5 * s), (t, s, s), "eye")
    top = y0 + 6 * s
    if comb == "hen":                                  # a small single comb, three rounded points
        for i, (dz, h) in enumerate(((-0.8, 1.5), (0, 2.5), (0.8, 1.5))):
            box(g, f"{name}_comb{i}", (x0, top + h * s / 2 - 0.5, z0 - 1.6 * s + dz * s), (s, h * s, s), "comb")
    elif comb == "rooster":                            # a cockerel's tall single comb: five points, the middle tallest
        box(g, f"{name}_comb", (x0, top + 1.0 * s, z0 - 1.5 * s), (s, 2 * s, 4 * s), "comb")
        for i, (dz, h) in enumerate(((-1.6, 3), (-0.8, 4), (0, 5), (0.8, 4.5), (1.6, 3.5))):
            box(g, f"{name}_combpt{i}", (x0, top + h * s / 2, z0 - 1.5 * s + dz * s), (s, h * s, s * 0.9), "comb")
        for sd in (-1, 1):                             # long hanging wattles
            box(g, f"{name}_lobe{sd}", (x0 + sd * 0.6 * s, y0 - 0.5 * s, zf - s), (s, 3 * s, s), "wattle")
    return np.array([x0, y0 + 3 * s, zf - 2 * s])


def foot(g, name, at, toe, w, y=0.0, spread=22.5):
    """A chicken foot on the floor: three forward toes at -spread / 0 / +spread degrees, a back toe, claws."""
    x, z = at
    for i, a in enumerate((-spread, 0.0, spread)):
        r = math.radians(a)
        d = np.array([math.sin(r), 0, -math.cos(r)])
        c = np.array([x, y + w / 2, z]) + d * toe / 2
        box(g, f"{name}_toe{i}", c, (w, w, toe), "leg", (0, -a, 0))
        box(g, f"{name}_claw{i}", c + d * (toe / 2 + w / 2), (w, w * 0.6, w), "claw", (0, -a, 0))
    box(g, f"{name}_heel", (x, y + w / 2, z + toe * 0.3), (w, w, toe * 0.5), "leg")


def leg(g, name, x, foot_z, shank_L, shank_w, thigh, toe, toe_w, knee=22.5, hip=22.5, spur=False):
    """A bent chicken leg: the shank leans back from the foot to the hock, the feathered drumstick leans forward from
    there into the body. Returns the drumstick's top."""
    a, b = math.radians(knee), math.radians(hip)
    base = np.array([x, toe_w, foot_z], float)
    u = np.array([0, math.cos(a), math.sin(a)])
    box(g, f"{name}_shank", base + u * shank_L / 2, (shank_w, shank_L, shank_w), "leg", (knee, 0, 0))
    hock = base + u * shank_L
    if spur:
        box(g, f"{name}_spur", base + u * shank_L * 0.35 + [0, 0, shank_w], (shank_w * 0.6, shank_w * 0.6, shank_w * 1.4),
            "spur", (-22.5, 0, 0))
    v = np.array([0, math.cos(b), -math.sin(b)])
    tw, tL, td = thigh
    bev(g, f"{name}_drum", hock + v * tL / 2, (tw, tL, td), "feather", k=max(1, round(min(tw, td) * 0.25)),
        rot=(-hip, 0, 0))
    foot(g, f"{name}_foot", (x, foot_z), toe, toe_w)
    return hock + v * tL


def slab_wing(g, name, x, y, z, h, L, t, rot=(22.5, 0, 0), k=1):
    """A folded wing on the body's side, tipped like the body, its back edge cut into three stepped primaries."""
    w = g.group(f"{name}_bone", (x, y, z), rot)
    bev(w, name, (x, y, z), (t, h, L), "feather", k=k)
    for i in range(3):
        hh = h / 3
        n = round(L * (0.3 - 0.07 * i))
        box(w, f"{name}_tip{i}", (x, y + h / 2 - hh * (i + 0.5), z + L / 2 + n / 2 - 0.5), (t - 0.5, hh - 0.5, n), "shade")


def egg(g, name, at, h, mat="egg", y=0.0):
    """An egg standing on its blunt end: two bevelled masses. Returns its top."""
    x, z = at
    w = round(h * 0.72)
    bev(g, f"{name}_low", (x, y + h * 0.36, z), (w, round(h * 0.72), w), mat, k=max(1, round(w * 0.28)))
    bev(g, f"{name}_top", (x, y + h * 0.74, z), (round(w * 0.72), round(h * 0.5), round(w * 0.72)), mat,
        k=max(1, round(w * 0.2)))
    return y + h


# ==== the Rider =========================================================================================================

def baby(g, name, R, seat, lean=0.0, legs=None, arms=None, shirt="zshirt", pants="zpants"):
    """Vanilla's baby zombie at exactly R x (head 6, torso 4 x 6 x 2, limbs 2 x 6 x 2), sat at `seat` (the bottom of
    the torso), the torso and head leaning `lean` degrees about the hips (negative = forward). legs / arms: per side
    (sd, [points]) chains in world space, for limbs. Returns {head centre, head top, shoulders, hands}."""
    seat = np.asarray(seat, float)
    t = g.group(f"{name}_torso_bone", tuple(seat), (lean, 0, 0))
    box(t, f"{name}_torso", seat + [0, 3 * R, 0], (4 * R, 6 * R, 2 * R), shirt)
    hc = seat + [0, 9 * R, 0]
    box(t, f"{name}_head", hc, (6 * R, 6 * R, 6 * R), "zskin")
    zf = hc[2] - 3 * R
    for sd in (-1, 1):
        box(t, f"{name}_eye{sd}", (hc[0] + sd * 1.5 * R, hc[1] + 0.5 * R, zf - 0.1 * R), (R, R, 0.2 * R), "zface")
    box(t, f"{name}_mouth", (hc[0], hc[1] - 1.4 * R, zf - 0.1 * R), (3 * R, 0.6 * R, 0.2 * R), "zface")
    out = {"head": rx(hc, seat, lean), "top": rx(hc + [0, 3 * R, 0], seat, lean), "group": t, "hc_local": hc}
    sh = {sd: rx(seat + [sd * 3 * R, 5 * R, 0], seat, lean) for sd in (-1, 1)}
    out["shoulder"] = sh
    for sd, pts in (legs or {}).items():
        chain = [seat + [sd * R, 0.5 * R, 0]] + [np.asarray(p, float) for p in pts]
        for i, (a, b) in enumerate(zip(chain, chain[1:])):
            limb(g, f"{name}_leg{sd}_{i}", a, b, 2 * R, 2 * R, pants, extra=R)
    hands = {}
    for sd, pts in (arms or {}).items():
        chain = [sh[sd]] + [np.asarray(p, float) for p in pts]
        for i, (a, b) in enumerate(zip(chain, chain[1:])):
            limb(g, f"{name}_arm{sd}_{i}", a, b, 2 * R, 2 * R, shirt, extra=R)
        box(g, f"{name}_hand{sd}", chain[-1], (2 * R, 2 * R, 2 * R), "zskin")
        hands[sd] = chain[-1]
    out["hands"] = hands
    return out


def reins(g, name, hands, bill, s):
    for sd, h in hands.items():
        limb(g, f"{name}{sd}", h, np.asarray(bill, float) + [sd * 2 * s, s, 2 * s], 0.5 * s, 0.5 * s, "leather")


# ==== the takes =========================================================================================================

def take_a(g):
    """The Spitting Image: vanilla's chicken jockey box for box (ChickenModel and the baby zombie), the Rider wearing
    model 1's broken eggshell as a hat."""
    box(g, "body", (0, 8, 0), (6, 6, 8), "feather")
    bill = vhead(g, "head", (0, 9, -3), 1)
    for sd in (-1, 1):
        box(g, f"wing{sd}", (sd * 3.5, 9, 0), (1, 4, 6), "feather")
        box(g, f"shank{sd}", (sd * 1.5, 3, -0.5), (1, 4, 1), "leg")
        foot(g, f"foot{sd}", (sd * 1.5, -0.5), 2, 1, spread=30)
    r = baby(g, "rider", 1, (0, 11, 1),
             legs={sd: [(sd * 3.6, 9.5, -3.0)] for sd in (-1, 1)},
             arms={sd: [(sd * 3, 16, -5)] for sd in (-1, 1)})
    # the eggshell hat: the top of a broken egg sat on the head, dome up, the broken rim jagged round the brow
    hc = r["head"]
    y = hc[1] + 3
    bev(g, "hat_dome", (hc[0], y + 1.5, hc[2]), (7, 3, 7), "shell", k=1)
    box(g, "hat_top", (hc[0], y + 3.25, hc[2]), (4, 1.5, 4), "shell")
    for i, (dx, dz, h) in enumerate(((-3, -3, 2), (0, -3.5, 1), (3, -3, 2), (3.5, 0, 1), (3, 3, 2), (0, 3.5, 1),
                                     (-3, 3, 2), (-3.5, 0, 1))):
        box(g, f"hat_tooth{i}", (hc[0] + dx, y - h / 2 + 0.5, hc[2] + dz), (1, h, 1), "shell_dk")
    return "the Spitting Image", {"face": (0, 12, -7), "seat": tuple(r["head"]), "foot": (-1.5, 1, -2)}


def wing1(g, name, x, y, z, rot=(22.5, 0, 0)):
    """Vanilla's folded wing (1 x 4 x 6) with its primaries stepping out behind and below."""
    w = g.group(f"{name}_bone", (x, y, z), rot)
    box(w, name, (x, y, z), (1, 4, 6), "feather")
    box(w, f"{name}_prim", (x, y - 1.5, z + 3.5), (1, 1, 2), "shade")
    box(w, f"{name}_prim2", (x, y - 0.5, z + 3.5), (1, 1, 1), "shade")


def take_b(g):
    """The Racing Jockey: a lean runner hen at 1x (longer shanks, the body tipped up, a stretched neck, a low
    streaming tail) carrying a racehorse jockey crouched over a number cloth."""
    s = 1
    bev(g, "body", (0, 10, 1), (6, 5, 9), "feather", k=1, rot=(22.5, 0, 0))
    bev(g, "breast", (0, 9, -3), (5, 4, 4), "belly", k=1, rot=(22.5, 0, 0))
    box(g.group("neck_bone", (0, 12.5, -5), (-22.5, 0, 0)), "neck", (0, 12.5, -5), (3, 4, 3), "feather")
    bill = vhead(g, "head", (0, 13, -5), s)
    box(g.group("tail_bone", (0, 11.5, 6.5), (-22.5, 0, 0)), "tail", (0, 11.5, 6.5), (4, 1, 6), "feather")
    box(g.group("tail2_bone", (0, 12.5, 7.5), (-22.5, 0, 0)), "tail2", (0, 12.5, 7.5), (2, 1, 5), "shade")
    for sd in (-1, 1):
        leg(g, f"leg{sd}", sd * 1.5, 0.5 + sd * 1.5, 5, 1, (3, 4, 3), toe=2, toe_w=1)
        wing1(g, f"wing{sd}", sd * 3.5, 9, 1.5)
    # the number cloth: a white pad with a red rim under the saddle, its edges hanging just over the wings' tops
    cl = g.group("cloth_bone", (0, 12.75, 2), (22.5, 0, 0))
    box(cl, "cloth", (0, 12.75, 2), (7, 1, 6), "cloth")
    box(cl, "cloth_rim", (0, 12.25, 2), (7.4, 1, 6.4), "cloth_rim")
    box(cl, "saddle", (0, 13.5, 2.5), (3, 1, 3), "leather")
    # the jockey: crouched forward, knees high on short stirrups, the crop raised
    seat = np.array([0, 13, 3.0])
    r = baby(g, "rider", s, seat, lean=-22.5,
             legs={sd: [(sd * 2.5, 14.5, -1.5), (sd * 3.5, 11, 0)] for sd in (-1, 1)},
             arms={-1: [(-2, 14.5, -4)], 1: [(3.5, 20, 2)]}, shirt="silk_a", pants="cloth")
    for sd in (-1, 1):
        box(g, f"rider_boot{sd}", (sd * 3.5, 10.5, 0), (2.4, 2, 2.4), "boot")
    t, hc = r["group"], r["hc_local"]
    box(t, "rider_sash", seat + [0, 3, 0], (4.4, 1, 2.4), "silk_b")
    h = r["hands"][1]
    limb(g, "crop", h, h + [1.5, 4.5, 4.5], 0.6, 0.6, "crop")
    # the skull cap: magenta and yellow quarters, a short peak, a pompom; goggles pushed up on the brow
    box(t, "cap", hc + [0, 3.5, 0], (7, 2, 7), "silk_a")
    box(t, "cap_quarter", hc + [0, 3.5, 0], (2, 2.2, 7.2), "silk_b")
    box(t, "cap_peak", hc + [0, 2.5, -4.5], (4, 0.6, 2), "silk_b")
    box(t, "cap_pompom", hc + [0, 5, 0], (1.4, 1.4, 1.4), "silk_b")
    box(t, "goggle_band", hc + [0, 2, 0], (6.6, 1, 6.6), "leather")
    for sd in (-1, 1):
        box(t, f"goggle{sd}", hc + [sd * 1.5, 2, -3.4], (2, 1.4, 0.8), "glass")
    reins(g, "rein", {-1: r["hands"][-1]}, bill, s)
    return "the Racing Jockey", {"face": tuple(bill + [0, 2, 0]), "seat": tuple(r["head"]), "foot": (-1.5, 1, -2)}


def take_c(g):
    """The Bantam: a small cocky cockerel at 1x, upright with the chest out, a tall arched sickle tail, a five-point
    comb and long wattles, spurs; the Rider in a gold crown far too big for him, slipped over one eye."""
    s = 1
    bev(g, "body", (0, 10, 1.5), (6, 5, 7), "feather", k=1, rot=(45, 0, 0))
    bev(g, "breast", (0, 10, -2), (6, 5, 4), "belly", k=1, rot=(22.5, 0, 0))
    bev(g, "hackle", (0, 13.5, -2.5), (5, 4, 4), "feather", k=1, rot=(-22.5, 0, 0))     # the neck cape
    bill = vhead(g, "head", (0, 15, -1.5), s, comb="rooster")
    # the sickle tail: two arched sickles (up, over, down) over two coverts
    for i, (x, sc) in enumerate(((-0.5, 1.0), (0.5, 0.75))):
        a = np.array([x, 12.0, 4.5])
        up = a + rx([0, 7 * sc, 0], [0, 0, 0], 22.5)
        box(g.group(f"sickle{i}_a_bone", tuple((a + up) / 2), (22.5, 0, 0)), f"sickle{i}_a", (a + up) / 2,
            (1, 7 * sc, 1.5), "sickle")
        top = up + [0, 0, 4 * sc]
        box(g, f"sickle{i}_b", (up + top) / 2 + [0, 0.25, 0], (1, 1.5, 4 * sc + 1), "sickle")
        down = top + rx([0, -6 * sc, 0], [0, 0, 0], -22.5)
        box(g.group(f"sickle{i}_c_bone", tuple((top + down) / 2), (-22.5, 0, 0)), f"sickle{i}_c", (top + down) / 2,
            (1, 6 * sc, 1.5), "sickle")
    for i, (ang, L, w) in enumerate(((22.5, 6, 4), (45, 5, 3))):
        a = np.array([0, 11.0, 4.0])
        c = a + rx([0, L / 2, 0], [0, 0, 0], ang)
        box(g.group(f"covert{i}_bone", tuple(c), (ang, 0, 0)), f"covert{i}", c, (w, L, 1), "feather")
    for sd in (-1, 1):
        leg(g, f"leg{sd}", sd * 1.5, 0.5 + sd * 1, 4, 1, (3, 4, 3), toe=2, toe_w=1, spur=True)
        wing1(g, f"wing{sd}", sd * 3.5, 8.5, 2, rot=(0, 0, 0))                               # dropped, strutting
    box(g.group("saddle_bone", (0, 13, 4), (45, 0, 0)), "saddle", (0, 13, 4), (4, 1, 4), "leather")
    seat = np.array([0, 13.5, 4.5])
    r = baby(g, "rider", s, seat, lean=0,
             legs={sd: [(sd * 3, 12, 2), (sd * 3.5, 9.5, 3)] for sd in (-1, 1)},
             arms={-1: [(-2.5, 16, -1)], 1: [(3.5, 22, -2.5)]})
    box(g, "cape", seat + [0, 3, 1.5], (4, 6, 1), "cape")
    # the crown: a gold band two texels too wide for the head, slipped down over his left eye
    hc = r["head"]
    c0 = hc + [0, 2.5, 0]
    cr = g.group("crown_bone", tuple(c0), (0, 0, -22.5))
    box(cr, "crown_band", c0, (8, 2, 8), "gold")
    for i, (dx, dz) in enumerate(((-3.5, -3.5), (0, -3.5), (3.5, -3.5), (3.5, 0), (3.5, 3.5), (0, 3.5), (-3.5, 3.5),
                                  (-3.5, 0))):
        box(cr, f"crown_pt{i}", c0 + [dx, 2, dz], (1, 2, 1), "gold_dk" if i % 2 else "gold")
    box(cr, "crown_jewel", c0 + [0, 0, -4.2], (2, 1, 0.4), "jewel")
    reins(g, "rein", {-1: r["hands"][-1]}, bill, s)
    return "the Bantam", {"face": tuple(bill + [0, 2, 0]), "seat": tuple(hc), "foot": (-1.5, 1, -2)}


def chick_raptor(g, x):
    """Raptor chick: a yellow fluffball stretched into a raptor's lean, long tail out behind, big hind feet, tiny
    arms, a toothy beak."""
    bev(g, f"r_body", (x, 6, 1), (5, 5, 7), "fluff", k=1, rot=(22.5, 0, 0))
    box(g, f"r_head", (x, 9.5, -3.5), (4, 4, 4), "fluff")
    box(g, f"r_beak", (x, 8.8, -6.5), (2, 1.5, 2), "beak")
    for sd in (-1, 1):
        box(g, f"r_tooth{sd}", (x + sd * 0.6, 7.8, -6.8), (0.5, 0.6, 0.5), "tooth")
        box(g, f"r_eye{sd}", (x + sd * 1.1, 10.3, -5.55), (1, 1.2, 0.2), "eye")
        box(g, f"r_arm{sd}", (x + sd * 2.6, 5.5, -2), (0.6, 0.8, 2), "fluff_dk", (22.5, 0, 0))
        box(g, f"r_leg{sd}", (x + sd * 1.4, 2.2, 1), (1, 3.4, 1), "leg", (22.5, 0, 0))
        foot(g, f"r_foot{sd}", (x + sd * 1.4, 0), 2.4, 0.8)
    box(g.group("r_tail_bone", (x, 6.5, 6.5), (-22.5, 0, 0)), "r_tail", (x, 6.5, 6.5), (2, 2, 6), "fluff")
    box(g.group("r_tail2_bone", (x, 8, 10.5), (-22.5, 0, 0)), "r_tail2", (x, 8, 10.5), (1, 1, 4), "fluff_dk")


def chick_shell(g, x):
    """Shell-pants: a round fuzzy chick still sitting in the bottom of its egg, a little dino tail poking out the
    back of the shell, clawed feet out the bottom."""
    bev(g, "s_body", (x, 6.5, 0), (6, 6, 6), "fluff", k=1.5)
    box(g, "s_tuft", (x, 10, -0.5), (1, 2, 1), "fluff_dk", (-22.5, 0, 0))
    box(g, "s_beak", (x, 6.8, -3.6), (2, 1.2, 1.5), "beak")
    for sd in (-1, 1):
        box(g, f"s_eye{sd}", (x + sd * 1.3, 8, -3.1), (1, 1.4, 0.2), "eye")
        foot(g, f"s_foot{sd}", (x + sd * 1.5, -2.5), 2, 0.8)
        box(g, f"s_wing{sd}", (x + sd * 3.1, 6.5, 0.5), (0.5, 2, 3), "fluff_dk")
    bev(g, "s_shell", (x, 3.5, 0), (7, 4, 7), "egg", k=1.5)
    for i, (dx, dz, h) in enumerate(((-3, -3, 1.5), (0, -3.5, 2.5), (3, -3, 1.5), (3.5, 0, 2.5), (3, 3, 1.5),
                                     (0, 3.5, 2.5), (-3, 3, 1.5), (-3.5, 0, 2.5))):
        box(g, f"s_tooth{i}", (x + dx, 5.5 + h / 2, dz), (1, h, 1), "egg")
    box(g.group("s_tail_bone", (x, 3, 4.5), (-22.5, 0, 0)), "s_tail", (x, 3, 4.5), (1.5, 1.5, 4), "fluff_dk")


def chick_pin(g, x):
    """Pinfeather: a bare pink hatchling with a scaly tail, a mohawk of pin feathers and an open, toothed beak: the
    ancestor showing through."""
    bev(g, "p_body", (x, 5.5, 1), (5, 5, 6), "skin", k=1, rot=(22.5, 0, 0))
    box(g, "p_head", (x, 9.5, -2.5), (4, 4, 4), "skin")
    box(g, "p_jaw_top", (x, 9.2, -5.3), (2.4, 1, 2.2), "beak")
    box(g, "p_jaw_low", (x, 7.6, -5), (2, 0.8, 1.8), "beak", (-22.5, 0, 0))
    box(g, "p_mouth", (x, 8.4, -4.8), (1.8, 0.8, 1.4), "mouth")
    for sd in (-1, 1):
        box(g, f"p_tooth{sd}", (x + sd * 0.6, 8.4, -6.1), (0.4, 0.6, 0.4), "tooth")
        box(g, f"p_eye{sd}", (x + sd * 1.2, 10.4, -4.55), (1.4, 1.6, 0.2), "eye")
        box(g, f"p_leg{sd}", (x + sd * 1.4, 2, 1), (1, 3, 1), "leg", (22.5, 0, 0))
        foot(g, f"p_foot{sd}", (x + sd * 1.4, 0), 2.4, 0.8)
    for i, dz in enumerate((-3.5, -2.5, -1.5)):
        box(g, f"p_pin{i}", (x, 12 + (1 - abs(i - 1)) * 0.5, dz), (0.6, 2 + (1 - abs(i - 1)), 0.6), "pin",
            (-22.5, 0, 0))
    box(g.group("p_tail_bone", (x, 5.5, 6.5), (-22.5, 0, 0)), "p_tail", (x, 5.5, 6.5), (2, 1.5, 5), "scale")
    box(g.group("p_tail2_bone", (x, 7, 10), (-22.5, 0, 0)), "p_tail2", (x, 7, 10), (1, 1, 3), "scale")


def take_p(g):
    """The props: the splat egg, the hatch egg (speckled, cracking, a beak poking out), the golden egg, three chicks."""
    egg(g, "splat", (-36, 0), 10)
    box(g, "splat_puddle", (-36, 0.25, -9), (9, 0.5, 7), "yolk")                      # what it leaves behind
    egg(g, "hatch", (-20, 0), 10)
    for i, (dx, dy, dz) in enumerate(((-3.6, 3, -1), (3.6, 4, 1), (-1, 6, -3.6), (2, 2.5, -3.6), (0, 8.5, 2.6))):
        box(g, f"hatch_speck{i}", (-20 + dx, dy, dz), (0.6 if abs(dx) > 3 else 1, 1, 0.6 if abs(dz) > 3 else 1), "speck")
    for i, (dx, dy) in enumerate(((-2, 6), (-1, 5), (0, 6), (1, 5), (2, 6))):
        box(g, f"hatch_crack{i}", (-20 + dx, dy, -3.7), (1, 1, 0.3), "crack")
    box(g, "hatch_beak", (-20, 5.5, -4.2), (1.5, 1, 1), "beak")
    egg(g, "golden", (-4, 0), 10, mat="goldegg")
    box(g, "golden_shine", (-6, 6.5, -3.4), (1, 2.5, 0.4), "shine")
    chick_raptor(g, 12)
    chick_shell(g, 26)
    chick_pin(g, 40)
    return "the props", {"face": (12, 8, -6), "seat": (26, 6, -2), "foot": (40, 8, -4)}


def take_f(g):
    """The pick (2026-12-04): B's runner hen, ridden by vanilla's baby zombie whose one giveaway is C's gold crown,
    two texels too wide and slipped over one eye. Shell-pants, the picked chick, stands beside it for scale."""
    s = 1
    bev(g, "body", (0, 10, 1), (6, 5, 9), "feather", k=1, rot=(22.5, 0, 0))
    bev(g, "breast", (0, 9, -3), (5, 4, 4), "belly", k=1, rot=(22.5, 0, 0))
    box(g.group("neck_bone", (0, 12.5, -5), (-22.5, 0, 0)), "neck", (0, 12.5, -5), (3, 4, 3), "feather")
    bill = vhead(g, "head", (0, 13, -5), s)
    box(g.group("tail_bone", (0, 11.5, 6.5), (-22.5, 0, 0)), "tail", (0, 11.5, 6.5), (4, 1, 6), "feather")
    box(g.group("tail2_bone", (0, 12.5, 7.5), (-22.5, 0, 0)), "tail2", (0, 12.5, 7.5), (2, 1, 5), "shade")
    for sd in (-1, 1):
        leg(g, f"leg{sd}", sd * 1.5, 0.5 + sd * 1.5, 5, 1, (3, 4, 3), toe=2, toe_w=1)
        wing1(g, f"wing{sd}", sd * 3.5, 9, 1.5)
    # the Rider sits up (B's crouch put his head right behind the chicken's), reins in one hand, pointing on
    seat = np.array([0, 13, 3.0])
    r = baby(g, "rider", s, seat, lean=0,
             legs={sd: [(sd * 3, 11.5, 1), (sd * 3.5, 9, 2)] for sd in (-1, 1)},
             arms={-1: [(-2, 15.5, -2.5)], 1: [(3.5, 21, -1.5)]})
    hc = r["head"]
    c0 = hc + [0, 2.5, 0]
    cr = g.group("crown_bone", tuple(c0), (0, 0, -22.5))
    box(cr, "crown_band", c0, (8, 2, 8), "gold")
    for i, (dx, dz) in enumerate(((-3.5, -3.5), (0, -3.5), (3.5, -3.5), (3.5, 0), (3.5, 3.5), (0, 3.5), (-3.5, 3.5),
                                  (-3.5, 0))):
        box(cr, f"crown_pt{i}", c0 + [dx, 2, dz], (1, 2, 1), "gold_dk" if i % 2 else "gold")
    box(cr, "crown_jewel", c0 + [0, 0, -4.2], (2, 1, 0.4), "jewel")
    reins(g, "rein", {-1: r["hands"][-1]}, bill, s)
    chick_shell(g, -12)
    return "the pick", {"face": tuple(bill + [0, 2, 0]), "seat": tuple(hc), "foot": (-12, 6, -3)}


TAKES = {"A": take_a, "B": take_b, "C": take_c, "P": take_p, "F": take_f}
NAMES = {"P": "eggs and chicks"}


# ==== renders ===========================================================================================================

def views(t):
    d = {"A": 3.4, "B": 3.4, "C": 3.4, "P": 7.0, "F": 3.8}[t]
    first = ({"name": "side", "mode": "silhouette", "camera": "persp", "yaw": 0, "height": 1.2, "dist": 6,
              "player": False, "lens": 40} if t == "P" else
             {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True})
    return [first,
            {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
            {"name": "q_sil", "mode": "silhouette", "camera": "persp", "yaw": 40, "height": d * 0.45, "dist": d,
             "player": False, "lens": 40},
            {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": 40, "height": d * 0.45, "dist": d,
             "player": False, "lens": 40},
            {"name": "q_flat", "mode": "flat", "camera": "persp", "yaw": -38, "height": d * 0.5, "dist": d,
             "player": False, "lens": 40},
            {"name": "eye", "mode": "flat", "camera": "persp", "yaw": 20, "height": 1.62, "player": False, "lens": 24,
             "dist": 5, "target_z": 0.4}]


def player_at(m):
    """Stand the player a block to the model's left and a little in front, so no view hides one behind the other."""
    lo, hi = m.bounds()
    return [lo[0] / 16 - 0.5, -lo[2] / 16 + 0.6]


def build(take):
    m = Model(f"last_cluck_s1_{take}")
    g = m.group("root", (0, 0, 0))
    title, marks = TAKES[take](g)
    return m, title, marks


def render(take, vs=None, sub=""):
    m, title, _ = build(take)
    d = OUT / take / sub if sub else OUT / take
    d.mkdir(parents=True, exist_ok=True)
    job = d / "render_job.json"
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": vs or views(take),
                               "res": [800, 700], "sky": (0.16, 0.15, 0.19), "player_at": player_at(m)}), encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    size = json.loads(r.stdout.split("RENDER_DONE", 1)[1].strip().splitlines()[0])["size_blocks"]
    return title, len(m.cubes), size


def closeups(takes):
    """Close-ups: the face, the Rider and a foot per take (the props row: each chick)."""
    def vs(t):
        _, _, mk = build(t)
        sc = {"A": 0.25, "B": 0.3, "C": 0.3, "P": 0.3, "F": 0.3}[t]
        f, r, ft = (np.array(mk[k], float) for k in ("face", "seat", "foot"))
        return [{"name": "c_face", "mode": "flat", "camera": "persp", "eye": (f + np.array([-34, 10, -70]) * sc).tolist(),
                 "look": f.tolist(), "lens": 40, "player": False},
                {"name": "c_rider", "mode": "flat", "camera": "persp", "eye": (r + np.array([60, 30, -70]) * sc).tolist(),
                 "look": r.tolist(), "lens": 40, "player": False},
                {"name": "c_foot", "mode": "flat", "camera": "persp", "eye": (ft + np.array([-44, 26, -90]) * sc).tolist(),
                 "look": ft.tolist(), "lens": 40, "player": False}]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda t: render(t, vs(t), "close"), takes))
    tw, th, pad = 400, 350, 10
    img = Image.new("RGB", (3 * (tw + pad) + 120, len(takes) * (th + pad) + 50), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Last Cluck session 1: close-ups (face, Rider, foot; props: the three chicks)",
            font=sheet._font(22), fill=sheet.INK)
    for r, t in enumerate(takes):
        dr.text((pad, 50 + r * (th + pad) + th // 2), t, font=sheet._font(30), fill=sheet.INK)
        for c, n in enumerate(("c_face", "c_rider", "c_foot")):
            img.paste(sheet._tile(OUT / t / "close" / f"{n}.png", tw, th), (110 + c * (tw + pad), 50 + r * (th + pad)))
    img.save(OUT / ("closeups.png" if takes == list("ABCP") else f"closeups_{''.join(takes)}.png"))


def main(args):
    v2.PALETTE.update(PALETTE)
    if "close" in args:
        return closeups([t for t in "ABCPF" if t in args] or list("ABCP"))
    takes = [t for t in "ABCPF" if t in args] or list("ABCP")
    with ThreadPoolExecutor(max_workers=4) as pool:
        info = dict(zip(takes, pool.map(render, takes)))
    vs = views("A")
    tw, th, pad, top, lw = 330, 290, 10, 56, 200
    img = Image.new("RGB", (lw + len(vs) * (tw + pad), top + len(takes) * (th + pad) + 20), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Last Cluck, session 1  (side, front, three-quarter, clay, colour, player's eye "
                       "from 5 blocks)", font=sheet._font(24), fill=sheet.INK)
    for r, t in enumerate(takes):
        y = top + r * (th + pad)
        title, n, size = info[t]
        dr.text((pad, y + th // 2 - 40), f"{t}, {title}\n{n} elements\n{size[0]} x {size[1]} x {size[2]}\nblocks (w, l, h)",
                font=sheet._font(17), fill=sheet.INK)
        for c, v in enumerate(vs):
            img.paste(sheet._tile(OUT / t / f"{v['name']}.png", tw, th), (lw + c * (tw + pad), y))
    img.save(OUT / ("takes.png" if len(takes) == 4 else f"takes_{''.join(takes)}.png"))
    print(info)


if __name__ == "__main__":
    main(sys.argv[1:])
