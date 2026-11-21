"""Corrupted Colossus, session 1: three fresh concepts as cuboid blockouts.

The fight (boss/tier3/CorruptedColossus.java): an iron golem rebuilt by occult machinery, the boss the addon is named
for. It rears up and slams (a warned ring, jump to dodge), three pylons beam players and repair it, and below 30% it
overloads (sparks, faster slams). It drops the Corrupted Circuit (a comparator).

Every take keeps vanilla's iron golem head exactly, at 2x (cranium 8x10x8, nose 2x4x2 on the lower face; read from
IronGolemModel in the 26.2 client), on a body the size of the fight's golem (scale 1.8, about 5 blocks). The draft
concept in boss-visual-overhaul.md (an organ-and-furnace body with a pumped caged heart and purple crystal) is set
aside; none of its parts come back here.

- A, the Marionette: a dead golem worked like a puppet. A floating control cross of minecart rails hangs over it,
  with a rune-lit hub; glowing strings run to its head, wrists, back and knees. The slam: the cross hauls it into the
  air and lets it drop.
- B, the Wired Brute: a knuckle-walking, gorilla-built golem whose back has been opened into a redstone circuit.
  Redstone torches stand along its spine like dorsal spines, a giant comparator sits on its shoulders, redstone runs
  down its arms. The slam: it rears onto its legs with both fists locked overhead.
- C, the Anvil Titan: an upright, top-heavy golem whose hands were replaced by anvils, chained on. Its chest is an
  iron-bars cage around the golem's poppy, grown into a wither rose. The slam: both anvils raised overhead.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from the repository root: python tools/art/bosses/colossus_concepts.py [A] [B] [C] [quick]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.monarch_s1 import ball, octo  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s1_concepts"
PALETTE = {
    "iron": (176, 170, 160), "iron_dark": (112, 108, 104), "iron_deep": (70, 68, 70), "vine": (70, 96, 52),
    "eye": (226, 44, 52), "hollow": (26, 24, 30),
    # A: the control cross
    "tie": (96, 72, 52), "rail": (128, 128, 134), "hub": (54, 52, 60), "rune": (96, 236, 226), "string": (96, 236, 226),
    "hook": (84, 84, 92),
    # B: the circuit
    "board": (52, 50, 54), "stick": (112, 82, 52), "redstone": (220, 34, 26), "repeater": (150, 150, 146),
    # C: anvils and the rose
    "anvil": (66, 66, 72), "anvil_edge": (98, 98, 104), "chain": (76, 76, 84), "bars": (96, 96, 102),
    "stem": (34, 40, 30), "rose": (226, 44, 52),
}
REST, SLAM = "rest", "slam"
K = 2.0                                     # the head's scale


# ==== shared parts =====================================================================================================

def head_frame(droop=0.0, roll=0.0):
    """The head's axes: e1 its right, u its up, f its face direction. droop > 0 looks down, roll > 0 lolls right."""
    a, r = math.radians(droop), math.radians(roll)
    u = np.array([math.sin(r), math.cos(a) * math.cos(r), -math.sin(a) * math.cos(r)])
    f = _n(np.array([0, -math.sin(a), -math.cos(a)]) - u * (np.array([0, -math.sin(a), -math.cos(a)]) @ u))
    e1 = _n(np.cross(f, u))                 # the right, for a model facing -z
    return e1, u, f


def golem_head(g, base, droop=0.0, roll=0.0, eye="eye", k=K):
    """Vanilla's iron golem head at k times. base: the middle of the cranium's underside."""
    base = np.array(base, float)
    e1, u, f = head_frame(droop, roll)
    fbox(g, "cranium", base + u * 5 * k, e1, u, (8 * k, 10 * k, 8 * k), "iron")
    fbox(g, "nose", base + u * 3 * k + f * 5 * k, e1, u, (2 * k, 4 * k, 2 * k), "iron")
    fbox(g, "brow", base + u * 7.4 * k + f * 4.15 * k, e1, u, (7 * k, 1.2 * k, 0.5 * k), "iron_dark")
    for s in (-1, 1):
        fbox(g, f"eye{s}", base + u * 6.4 * k + f * 4.05 * k + e1 * s * 1.6 * k, e1, u, (1.6 * k, 1.0 * k, 0.3 * k), eye)
    return base + u * 5 * k


def arm(g, name, sh, el, wr, wu, wf, mat="iron", side=(1, 0, 0)):
    oseg(g, name + "_up", sh, el, wu, wu, mat, 0.25, extra=wu * 0.5)
    oseg(g, name + "_fore", el, wr, wf, wf, mat, 0.25, extra=wf * 0.4)


# ==== A: the Marionette ================================================================================================

def take_a(m, pose):
    g = m.group("colossus", (0, 0, 0))
    lift = 16 if pose == SLAM else 0
    hip = np.array([0, 33 + lift, 2])
    chest = np.array([0, 60 + lift, -1 if pose == REST else 2])
    # the body: vanilla's barrel chest and narrow waist, a little slumped
    oseg(g, "waist", hip, hip + (0, 10, -1), 18, 12, "iron_dark", 0.3, extra=2)
    oseg(g, "chest", hip + (0, 7, -0.5), chest, 40, 23, "iron", 0.3)
    g.box("hole", tuple(chest + (5, -11, -10.3)), (9, 9, 1), "hollow")            # a plate torn off the chest
    neck = chest + (0, -1, -6)
    hc = golem_head(g, neck, droop=24 if pose == REST else -18, roll=12 if pose == REST else -8)
    # vines hanging from the shoulders
    for s, x in ((-1, -15), (1, 13)):
        oseg(g, f"vine{s}", chest + (x, -1, -10.8), chest + (x + s, -21, -10.6), 3, 1, "vine", 0.0)
    # legs: hanging slack, toes scraping the ground
    knees = {}
    for s in (-1, 1):
        h = hip + (s * 8, 0, 0)
        if pose == REST:
            kn, an = h + (s * 1, -16, -5), np.array([s * 9, 6, 1])
        else:
            kn, an = h + (s * 2, -15, -3), h + (s * 3, -29, 3)
        oseg(g, f"thigh{s}", h, kn, 12, 10, "iron", 0.25, extra=5)
        oseg(g, f"shin{s}", kn, an, 11, 9, "iron", 0.25, extra=4)
        g.box(f"foot{s}", tuple(an + (0, -2, -1.5)), (11, 5, 12), "iron_dark")
        knees[s] = kn
    # arms: the left raised by its string, the right hanging; in the slam both yanked overhead
    wrists = {}
    for s in (-1, 1):
        sh = chest + (s * 23, 6, 1)
        ball(g, f"shoulder{s}", tuple(sh), (13, 13, 13), "iron", 0.3)
        if pose == SLAM:
            el, wr = sh + (s * 8, 17, 2), sh + (s * 6, 36, 0)
        elif s == -1:
            el, wr = sh + (s * 13, 6, -3), sh + (s * 15, 24, -6)
        else:
            el, wr = sh + (s * 2, -24, -3), sh + (s * 3, -46, -4)
        arm(g, f"arm{s}", sh, el, wr, 10, 12)
        hand_dir = _n(wr - el) if (pose == REST and s == 1) else np.array([0, -1.0, 0])
        hand = wr + hand_dir * 7
        oseg(g, f"hand{s}", wr, hand, 12, 9, "iron_dark", 0.3, extra=2)
        wrists[s] = wr
    # the control cross: two rail tracks on ties, a rune-lit hub
    top = 116 if pose == REST else 138
    tilt = 0.0 if pose == REST else 0.12
    cg = g.group("cross", (0, top, 0))
    hub = np.array([0, top, 4])

    def track(name, a, b):
        a, b = np.array(a, float), np.array(b, float)
        d = _n(b - a)
        side = _n(np.cross(d, [0, 1, 0])) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
        limb(cg, name + "_bed", a, b, 14, 5, "tie", side=side)
        for s in (-1, 1):
            limb(cg, f"{name}_rail{s}", a + side * s * 4.5 + (0, 3.4, 0), b + side * s * 4.5 + (0, 3.4, 0), 2, 2,
                 "rail", side=side)

    ends = {"l": hub + (-40, -40 * tilt, 0), "r": hub + (40, 40 * tilt, 0), "f": hub + (0, 0, -30), "b": hub + (0, 0, 26)}
    track("bar_x", ends["l"], ends["r"])
    track("bar_z", ends["f"], ends["b"])
    knee_bar = hub + (0, -1, -22)
    track("knee_bar", knee_bar + (-18, 0, 0), knee_bar + (18, 0, 0))
    octo(cg, "hub", tuple(hub + (0, 3, 0)), (20, 18, 20), "hub", 0.3)
    for s in (-1, 1):
        cg.box(f"rune_x{s}", tuple(hub + (s * 10.2, 3, 0)), (0.6, 9, 9), "rune")
        cg.box(f"rune_z{s}", tuple(hub + (0, 3, s * 10.2)), (9, 9, 0.6), "rune")
    cg.box("crank", tuple(hub + (0, 16, 0)), (4, 10, 4), "hook")
    cg.box("crank_arm", tuple(hub + (5, 21, 0)), (13, 3.5, 3.5), "hook")
    cg.box("crank_grip", tuple(hub + (10, 25, 0)), (3.5, 8, 3.5), "tie")

    def string(name, a, b):
        limb(g, name, a, b, 1.2, 1.2, "string")
        g.box(name + "_hook", tuple(np.array(a, float) + (0, -1.5, 0)), (3, 3, 3), "hook")

    string("s_head", ends["f"] + (0, -1, 0), hc + (0, 9, 0))
    string("s_back", ends["b"] + (0, -1, 0), chest + (0, 4, 10))
    for s, key in ((-1, "l"), (1, "r")):
        string(f"s_wrist{s}", ends[key] + (0, -1, 0), wrists[s])
        string(f"s_knee{s}", knee_bar + (s * 17, -1, 0), knees[s] + (0, 2, -5))
    return hc


# ==== B: the Wired Brute ===============================================================================================

def take_b(m, pose):
    g = m.group("colossus", (0, 0, 0))
    rest = pose == REST
    hip = np.array([0, 30 if rest else 34, 10 if rest else 4])
    lean = math.radians(48 if rest else 4)                   # the torso's lean forward from upright
    spine = np.array([0, math.cos(lean), -math.sin(lean)])
    chest_top = hip + spine * 40
    back_n = _n(np.array([0, math.sin(lean), math.cos(lean)]))           # out of the back
    # legs: short and bowed
    for s in (-1, 1):
        h = hip + (s * 10, 0, 0)
        kn = h + (s * 6, -14, -6 if rest else -4)
        an = np.array([s * 14, 6, h[2] + 1])
        oseg(g, f"thigh{s}", h, kn, 15, 14, "iron", 0.28, extra=6)
        oseg(g, f"shin{s}", kn, an, 13, 12, "iron", 0.28, extra=5)
        g.box(f"foot{s}", tuple(an + (0, -3.5, -2)), (14, 6, 16), "iron_dark")
    # the torso: a deep, wide barrel with a hump at the shoulders
    oseg(g, "belly", hip - spine * 2, hip + spine * 16, 24, 20, "iron_dark", 0.3)
    oseg(g, "chest", hip + spine * 12, chest_top, 44, 30, "iron", 0.3)
    hump = chest_top - spine * 6 + back_n * 6
    oseg(g, "hump", hump - spine * 12, hump + spine * 4, 36, 14, "iron", 0.35)
    # the open back: a dark board set into it, two rows of redstone torches as spines, repeaters between them
    board_c = chest_top - spine * 17 + back_n * 15
    fbox(g, "board", board_c, (1, 0, 0), spine, (26, 30, 2), "board")
    for row, x in enumerate((-7, 7)):
        for i in range(4):
            base = board_c + (x, 0, 0) + spine * (11 - i * 7.5)
            out = _n(back_n + spine * 0.55)
            limb(g, f"torch{row}{i}", base, base + out * 12, 2.4, 2.4, "stick")
            g.box(f"flame{row}{i}", tuple(base + out * 13), (4, 4, 4), "redstone")
    for i in range(3):
        fbox(g, f"repeater{i}", board_c + spine * (8 - i * 7.5) + back_n * 1.6, (1, 0, 0), spine, (6, 3.5, 2), "repeater")
    # the comparator on its shoulders: a slab, two torches at the back, one at the front, the dust between
    comp = chest_top + back_n * 9 + spine * 1
    fbox(g, "comparator", comp, (1, 0, 0), back_n, (22, 4, 22), "repeater")
    for (dx, dz) in ((-6, 6), (6, 6), (0, -7)):
        p = comp + (dx, 0, 0) + _n(np.cross([1.0, 0, 0], back_n)) * dz
        limb(g, f"ctorch{dx}{dz}", p, p + back_n * 9, 2.6, 2.6, "stick")
        g.box(f"cflame{dx}{dz}", tuple(p + back_n * 10), (4.4, 4.4, 4.4), "redstone")
    # the head: low between the shoulders, out in front
    neck = chest_top - spine * 6 - back_n * 12
    hc = golem_head(g, neck + (0, -4, -2), droop=-6 if rest else 8)
    # arms: huge forearms down to fists on the knuckles; in the slam locked together overhead
    for s in (-1, 1):
        sh = chest_top - spine * 7 + (s * 25, 0, 0) - back_n * 2
        ball(g, f"shoulder{s}", tuple(sh), (16, 16, 16), "iron", 0.3)
        if rest:
            el = sh + (s * 8, -18, -10)
            wr = np.array([s * 30, 18, sh[2] - 20])
            fpos = wr + (0, -9, -2)
        else:
            el = sh + (s * 12, 18, 0)
            wr = np.array([s * 6, sh[1] + 40, sh[2] - 6])
            fpos = wr + (0, 9, -2)
        arm(g, f"arm{s}", sh, el, wr, 13, 18)
        octo(g, f"fist{s}", tuple(fpos), (19, 17, 20), "iron_dark", 0.3)
        # redstone dust running down the arm
        a, b = sh + (0, 7, 0), el + (0, 8, 0)
        limb(g, f"wire_up{s}", a, b, 2.2, 1.4, "redstone")
        limb(g, f"wire_fore{s}", el + (0, 9.5, 0), wr + (0, 9.5 if rest else 0, 0) + (s * (0 if rest else 9), 0, 0),
             2.2, 1.4, "redstone")
    return hc


# ==== C: the Anvil Titan ===============================================================================================

def anvil_fist(g, name, wrist, down, k=2.0):
    """A vanilla anvil hung upside down from the wrist: its base at the wrist, its striking face at the bottom, the
    long top turned crosswise, so the front view shows the anvil's waisted profile."""
    down = _n(down)
    fwd = _n(np.array([0, 0, -1.0]) - down * (down @ np.array([0, 0, -1.0])))
    right = _n(np.cross(fwd, down)) * -1
    p = np.array(wrist, float)
    for nm, (w, h, d), mat in (("base", (12, 4, 12), "anvil"), ("step", (8, 1, 10), "anvil"),
                               ("waist", (4, 5, 8), "anvil"), ("face", (10, 6, 16), "anvil_edge")):
        fbox(g, f"{name}_{nm}", p + down * h * k / 2, right, -down, (d * k, h * k, w * k), mat)
        p = p + down * h * k
    return p


def take_c(m, pose):
    g = m.group("colossus", (0, 0, 0))
    rest = pose == REST
    hip = np.array([0, 34, 2])
    chest = np.array([0, 76, 0 if rest else 3])
    # legs: columns
    for s in (-1, 1):
        h = hip + (s * 10, 0, 0)
        kn = h + (s * 1.5, -16, -3)
        an = np.array([s * 12, 7, 2])
        oseg(g, f"thigh{s}", h, kn, 15, 14, "iron", 0.28, extra=6)
        oseg(g, f"shin{s}", kn, an, 14, 13, "iron", 0.28, extra=5)
        g.box(f"foot{s}", tuple(an + (0, -3.5, -2)), (15, 7, 17), "iron_dark")
    # narrow waist, broad chest
    oseg(g, "waist", hip - (0, 2, 0), hip + (0, 14, 0), 20, 15, "iron_dark", 0.3)
    oseg(g, "chest", hip + (0, 11, 0), chest - (0, 14, 0), 32, 22, "iron", 0.3)
    oseg(g, "chest_top", chest - (0, 22, 0), chest, 50, 25, "iron", 0.32)
    # the cage: a hollow in the chest behind iron bars, the wither rose inside
    cage = chest + (0, -15, -9)
    g.box("cavity", tuple(cage + (0, 0, -3.3)), (18, 18, 1), "hollow")
    for i, x in enumerate((-6.75, -2.25, 2.25, 6.75)):
        g.box(f"bar{i}", tuple(cage + (x, 0, -4.4)), (1.6, 19, 1.6), "bars")
    for y in (-9, 9):
        g.box(f"bar_rail{y}", tuple(cage + (0, y, -4.4)), (20, 1.8, 2.2), "bars")
    g.box("stem", tuple(cage + (0.5, -3, -3)), (1.2, 10, 1.2), "stem")
    g.box("bloom", tuple(cage + (0.5, 3, -3.2)), (5, 4, 3), "rose")
    g.box("leaf", tuple(cage + (-1.5, -4, -3)), (3, 1, 2), "stem")
    # shoulders: raised iron collars the head sits down between
    for s in (-1, 1):
        oseg(g, f"collar{s}", chest + (s * 15, -6, 1), chest + (s * 13, 8, 1), 14, 22, "iron_dark", 0.3)
    hc = golem_head(g, chest + (0, -6, -5), droop=4 if rest else -10)
    # arms down to anvils on chains
    for s in (-1, 1):
        sh = chest + (s * 30, -5, 1)
        ball(g, f"shoulder{s}", tuple(sh), (17, 17, 17), "iron", 0.3)
        if rest:
            el, wr = sh + (s * 7, -22, 2), sh + (s * 6, -40, -5)
            down = np.array([0, -1.0, -0.12])
        else:
            el, wr = sh + (s * 10, 20, 3), sh + (s * 2, 42, 0)
            down = np.array([s * -0.15, 1.0, 0.1])
        arm(g, f"arm{s}", sh, el, wr, 12, 13)
        anvil_fist(g, f"anvil{s}", wr, down)
        # chain wraps on the forearm
        d = _n(wr - el)
        for i in range(3):
            p = el + (wr - el) * (0.35 + i * 0.22)
            fbox(g, f"wrap{s}{i}", p, (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0), d, (14.5, 2.2, 14.5), "chain")
    return hc


# ==== render ===========================================================================================================

TAKES = {"A": ("the Marionette", take_a), "B": ("the Wired Brute", take_b), "C": ("the Anvil Titan", take_c)}
POSE_NAMES = {REST: "standing", SLAM: "the slam's rear-up"}
LABELS = {"hero": "three-quarter", "sil_front": "front, silhouette", "sil_side": "side, silhouette",
          "low": "a player's eye", "head": "the head", "back": "from behind"}


def views(m, head, quick):
    lo, hi = m.bounds()
    tall = (hi[1] - lo[1]) / 16
    mid = tall / 2
    vs = [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 40, "height": mid + 1.6, "dist": 4 + tall * 1.05,
         "target_z": mid},
        {"name": "sil_front", "mode": "silhouette", "camera": "ortho_front", "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
    ]
    if quick:
        return vs
    return vs + [
        {"name": "low", "mode": "clay", "camera": "persp", "yaw": -30, "height": 1.62, "dist": 7 + tall, "target_z": mid,
         "player": False},
        {"name": "back", "mode": "flat", "camera": "persp", "yaw": 150, "height": mid + 2.2, "dist": 6 + tall * 1.25,
         "target_z": mid, "player": False},
        {"name": "head", "mode": "flat", "camera": "persp", "yaw": 28, "dist": 3.4, "height": 0.5,
         "target": [float(v) for v in head], "player": False, "lens": 40},
    ]


def main(args):
    quick = "quick" in args
    takes = [t for t in "ABC" if t in args] or list("ABC")
    v2.PALETTE.update(PALETTE)
    for take in takes:
        title, build = TAKES[take]
        rows = []
        for pose in (REST,) if quick else (REST, SLAM):
            m = Model(f"colossus_{take}_{pose}")
            head = build(m, pose)
            d = OUT / take / pose
            if d.exists():
                shutil.rmtree(d)
            vs = views(m, head, quick)
            v2.run_blender(m.render_json(v2.PALETTE), d, vs)
            lo, hi = m.bounds()
            print(take, pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
            rows.append((pose, [v["name"] for v in vs]))
        tw, th, pad, top = 400, 310, 10, 56
        ncol = max(len(r[1]) for r in rows)
        img = Image.new("RGB", (pad + ncol * (tw + pad), top + len(rows) * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Corrupted Colossus, session 1: take {take}, {title}", font=sheet._font(26), fill=sheet.INK)
        for r, (pose, names) in enumerate(rows):
            for c, name in enumerate(names):
                x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
                img.paste(sheet._tile(OUT / take / pose / f"{name}.png", tw, th), (x, y))
                dr.text((x, y + th + 5), f"{POSE_NAMES[pose]}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{take}{'_quick' if quick else ''}.png")
    if not quick and len(takes) == 3:
        compare()


def compare():
    tw, th, pad, top = 520, 420, 12, 60
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Corrupted Colossus, session 1: three takes side by side", font=sheet._font(26), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, pose in enumerate((REST, SLAM)):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / pose / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {TAKES[take][0]}: {POSE_NAMES[pose]}", font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
