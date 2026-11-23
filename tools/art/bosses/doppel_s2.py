"""Doppelganger, session 2: design lock (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Session 1's take B, the Cut Strings, as three rigs:

1. `occultech_doppelganger`, the boss.
   - **The body** is BetterModel's player template, exactly: the same bone names, pivots and cubes as
     `plugins/BetterModel/players/steve.bbmodel`. Its tagged bones (`phip_hip`, `pw_waist`, `pc_chest`, `h_ph_head`,
     `pra_`/`prfa_`/`pla_`/`plfa_` arms, `prl_`/`prfl_`/`pll_`/`plfl_` legs) draw the copied player's skin from a
     profile. `pri_`/`pli_` hold its items, and `tag_name` carries its name like a player's name tag.
   - `blank_<limb>`: one per limb, a shell over the skin. It is the faceless grey figure that descends, and it is
     hidden limb by limb from the head down as your skin develops on landing. It comes back for the death.
   - `glow_strand_<point>`: the six glowing strings, on the head, back, both wrists and both knees. They are root
     bones that animation keeps on their limb points. They snap on landing, the right wrist's flashes back for every
     tell, and all six return for the death.
   - `ob_hitbox`: a player-sized hitbox.
2. `occultech_doppelganger_echo`: the dark echo, and its afterimages.
   - The player's proportions in ink, drawn by our own cubes, not skin limbs, so it needs no tint on a skin.
   - Violet eye slits, tatters of shadow off the back and arms, and ink dripping from the fingers.
3. `occultech_doppelganger_reflection`: a reflection. The owner's own skin on player-limb bones, nothing else (its
   glass shell and then its mirror fragments were removed on 2026-11-21).

Model units: 16 = one block, y up, facing -z, the right side is +x (the template's own frame).
Run from the repository root: python tools/art/bosses/doppel_s2.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model, add_hitbox, pivot_matrix  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.heartwood_s2 import euler, turn_to  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s2_design"
NAME = "occultech_doppelganger"
PALETTE = {
    # stand-ins for the copied skin (drawn by BetterModel from the profile in game)
    "skin": (198, 150, 112), "shirt": (38, 146, 158), "pants": (52, 58, 138),
    "blank": (122, 116, 136), "strand": (232, 214, 255), "shard": (205, 232, 244, 120), "shard_rim": (236, 250, 255),
    "ink": (30, 24, 40), "ink_tatter": (44, 32, 62), "ink_eye": (196, 110, 255), "drip": (14, 10, 20),
    "glass": (205, 232, 244, 110), "hitbox": (220, 60, 60), "tag": (240, 240, 240), "preview_eye": (40, 50, 120), "preview_hair": (72, 50, 34), "preview_blade": (120, 222, 222),
}

# BetterModel's player template (players/steve.bbmodel): bone, parent, pivot, its skin cube, stand-in colour
LIMBS = [
    ("phip_hip", None, (0, 11.25, 0), ((-3.75, 11.25, -1.875), (3.75, 15, 1.875)), "shirt"),
    ("pw_waist", "phip_hip", (0, 15, 0), ((-3.75, 15, -1.875), (3.75, 18.75, 1.875)), "shirt"),
    ("pc_chest", "pw_waist", (0, 18.75, 0), ((-3.75, 18.75, -1.875), (3.75, 22.5, 1.875)), "shirt"),
    ("h_ph_head", "pc_chest", (0, 22.5, 0), ((-3.75, 22.5, -3.75), (3.75, 30, 3.75)), "skin"),
    ("pra_right_arm", "pc_chest", (5, 22, 0), ((3.75, 16.875, -1.875), (7.5, 22.5, 1.875)), "shirt"),
    ("prfa_right_forearm", "pra_right_arm", (5, 16.5, 0), ((3.75, 11.25, -1.875), (7.5, 16.875, 1.875)), "skin"),
    ("pla_left_arm", "pc_chest", (-5, 22, 0), ((-7.5, 16.875, -1.875), (-3.75, 22.5, 1.875)), "shirt"),
    ("plfa_left_forearm", "pla_left_arm", (-5, 16.5, 0), ((-7.5, 11.25, -1.875), (-3.75, 16.875, 1.875)), "skin"),
    ("prl_right_leg", None, (1.875, 11.25, 0), ((0, 5.625, -1.875), (3.75, 11.25, 1.875)), "pants"),
    ("prfl_right_foreleg", "prl_right_leg", (1.875, 5.625, 0), ((0, 0, -1.875), (3.75, 5.625, 1.875)), "pants"),
    ("pll_left_leg", None, (-1.875, 11.25, 0), ((-3.75, 5.625, -1.875), (0, 11.25, 1.875)), "pants"),
    ("plfl_left_foreleg", "pll_left_leg", (-1.875, 5.625, 0), ((-3.75, 0, -1.875), (0, 5.625, 1.875)), "pants"),
]
ITEMS = [("pri_right_item", "prfa_right_forearm", (5.625, 10.875, 0)),
         ("pli_left_item", "plfa_left_forearm", (-5.625, 10.875, 0))]
SHORT = {"phip_hip": "hip", "pw_waist": "waist", "pc_chest": "chest", "h_ph_head": "head",
         "pra_right_arm": "right_arm", "prfa_right_forearm": "right_forearm", "pla_left_arm": "left_arm",
         "plfa_left_forearm": "left_forearm", "prl_right_leg": "right_leg", "prfl_right_foreleg": "right_foreleg",
         "pll_left_leg": "left_leg", "plfl_left_foreleg": "left_foreleg"}
# the strings: bone they hang from, the point in bind (model units)
STRANDS = {"head": ("h_ph_head", (0, 30, 0)), "back": ("pc_chest", (0, 20.5, 1.875)),
           "wrist_r": ("prfa_right_forearm", (5.625, 11.25, 0)), "wrist_l": ("plfa_left_forearm", (-5.625, 11.25, 0)),
           "knee_r": ("prfl_right_foreleg", (1.875, 5.625, -2.4)),
           "knee_l": ("plfl_left_foreleg", (-1.875, 5.625, -2.4))}
STRAND_LEN = 88                                  # 5.5 blocks: the top fades out in session 5's dashes
# the shell: 14 shards on three rings (radius, height, count, phase)
RINGS = [(19, 6, 4, 0.0), (21, 16, 6, 0.5), (18, 26, 4, 0.25)]   # a loose orbit, clear of the body
BLANK_INFLATE = 0.5
# each shell's extra thickness over BLANK_INFLATE: neighbours (and the legs crosswise) never share a face plane
SHEATH = {"phip_hip": 0.0, "pw_waist": 0.1, "pc_chest": 0.2, "h_ph_head": 0.0, "pra_right_arm": 0.0,
          "prfa_right_forearm": 0.3, "pla_left_arm": 0.0, "plfa_left_forearm": 0.3, "prl_right_leg": 0.1,
          "prfl_right_foreleg": 0.3, "pll_left_leg": 0.2, "plfl_left_foreleg": 0.4}


# 2026-11-21 redo (the user: the glass shell looked really bad): mirror fragments in varied sizes, each tilted
SHARD_SIZES = [(9, 14), (7, 11), (10, 16), (6, 10), (8, 13), (9, 12), (7, 15), (10, 13), (6, 12), (8, 16), (9, 11),
               (7, 13), (10, 14), (8, 12)]
SHARD_TILTS = [(10, -8), (-6, 12), (14, 4), (-12, -10), (4, 14), (-8, -4), (12, 10)]


def shard_spots():
    out = []
    for radius, h, n, phase in RINGS:
        for k in range(n):
            a = 2 * math.pi * (k + phase) / n
            out.append((np.array([math.cos(a) * radius, h, math.sin(a) * radius]), a))
    return out


def build_body(m, top, overlay=None, overlay_inflate=BLANK_INFLATE, tags=True):
    """The template's bones under `top`. overlay: a material for a shell bone over each limb (blank or glass)."""
    B = {}
    for i, (name, parent, pivot, (lo, hi), mat) in enumerate(LIMBS):
        bname = name if tags else ("hi_head" if name == "h_ph_head" else SHORT[name])
        g = (B[parent] if parent else top).group(bname, pivot)
        B[name] = g
        g.cube("skin", lo, hi, mat if tags else "ink")
        if tags and name == "h_ph_head":        # review only (the real face is the skin's): which way it looks
            for sx in (-1, 1):
                g.cube(f"preview_eye{sx}", (sx * 1.9 - 0.9, 25.5, -3.8), (sx * 1.9 + 0.9, 26.5, -3.75), "preview_eye")
            g.cube("preview_hair", (-3.8, 28.2, -3.8), (3.8, 30.05, 3.8), "preview_hair")
        if overlay:
            o = g.group(f"{overlay}_{SHORT[name]}", pivot)
            # neighbouring shells differ by a tenth of a texel, so no two share a face plane (flicker)
            inf = overlay_inflate + SHEATH[name]          # baked into the size: a sheath, not a texture inflate
            o.cube(overlay, np.array(lo) - inf, np.array(hi) + inf, overlay)
    if tags:
        for name, parent, pivot in ITEMS:
            B[name] = B[parent].group(name, pivot)
        it = B["pri_right_item"]                 # review only: the copied sword (the item bone draws the real one)
        it.cube("preview_grip", (5.2, 10.2, -1.5), (6.0, 11.4, 1.0), "preview_hair")
        it.cube("preview_guard", (4.4, 10.3, -2.3), (6.8, 11.3, -1.5), "preview_hair")
        it.cube("preview_blade", (5.3, 10.4, -12.5), (5.9, 11.2, -2.3), "preview_blade")
        B["tag_name"] = top.group("tag_name", (0, 36.8, 0))
    return B


def build_boss():
    m = Model(NAME)
    top = m.group("doppelganger", (0, 0, 0))
    B = build_body(m, top, overlay="blank")
    for key, (_, at) in STRANDS.items():
        g = top.group(f"glow_strand_{key}", at)
        g.cube("strand", (at[0] - 0.5, at[1] + 0.7, at[2] - 0.5), (at[0] + 0.5, at[1] + 0.7 + STRAND_LEN, at[2] + 0.5),
               "strand")
        B["strand_" + key] = g
    # no shell of shards: the user had it removed (2026-11-21, after glass and mirror versions)
    return m, B


def build_echo():
    m = Model(NAME + "_echo")
    top = m.group("echo", (0, 0, 0))
    B = build_body(m, top, tags=False)
    eyes = B["h_ph_head"].group("glow_eyes", (0, 22.5, 0))
    for s in (-1, 1):
        eyes.cube(f"eye{s}", (s * 1.9 - 1, 26.5, -3.75), (s * 1.9 + 1, 27.5, -3.75), "ink_eye")
    # tatters of shadow: plates hanging off the back of the chest and hip, and off each forearm
    tat = B["pc_chest"].group("tatters_back", (0, 22, 1.875))
    for k, (x, ln) in enumerate(((-2.5, 9), (0, 12), (2.5, 8))):
        tat.cube(f"tatter{k}", (x - 1, 22 - ln, 2.125), (x + 1, 22, 2.125), "ink_tatter")
    for side, arm in ((1, "prfa_right_forearm"), (-1, "plfa_left_forearm")):
        g = B[arm].group(f"tatters_{'right' if side > 0 else 'left'}", (side * 5.6, 16.5, 1.875))
        g.cube("tatter", (side * 5.6 - 1, 9, 2.125), (side * 5.6 + 1, 16, 2.125), "ink_tatter")
        g.cube("drip0", (side * 6.6 - 0.5, 9.5, -1), (side * 6.6 + 0.5, 11.25, 0), "drip")
        g.cube("drip1", (side * 4.6 - 0.5, 8.5, 0), (side * 4.6 + 0.5, 11.25, 1), "drip")
    return m, B


def build_reflection():
    """The owner's own skin on the player-limb bones, nothing else (2026-11-21: the glass shell and then the mirror
    fragments were both removed at the user's request)."""
    m = Model(NAME + "_reflection")
    top = m.group("reflection", (0, 0, 0))
    B = build_body(m, top)
    return m, B


# ==== posing ===========================================================================================================

def reset(m):
    for g in m.groups:
        g.rotation = list(getattr(g, "bind_rotation", [0.0, 0.0, 0.0]))
        g.offset = np.zeros(3)
        g.shown = g.visible


def world(g):
    """The bone's world matrix, its offset (a position key) included."""
    own = pivot_matrix(g.origin, g.rotation)
    own[:3, 3] += getattr(g, "offset", np.zeros(3))
    return own if g.parent is None else world(g.parent) @ own


def point(B, bone, p):
    return (world(B[bone]) @ np.array([*p, 1.0]))[:3]


def pose(m, B, spec):
    """spec: bone short name -> (x, y, z) degrees; "root": (offset, yaw); "strands": "taut" | "snap" | "tell" | "off";
    "shell": "off" | "lock" | "burst"; "blank": limbs (short names) still blank; "anchor": the strings' spread."""
    reset(m)
    off, yaw = spec.get("root", ((0, 0, 0), 0))
    top = m.groups[0]
    top.offset = np.array(off, float)
    top.rotation = [0.0, float(yaw), 0.0]
    for name in SHORT:
        r = spec.get(SHORT[name])
        if r is not None and name in B:
            B[name].rotation = [float(v) for v in r]
    if "pri_right_item" in B:                    # the review sword only for a blade's poses
        B["pri_right_item"].shown = bool(spec.get("sword"))
    # the skin develops from the head down: what is still blank keeps its shell
    blank = spec.get("blank", ())
    for name in SHORT:
        sh = next((g for g in m.groups if g.name == f"blank_{SHORT[name]}"), None)
        if sh is not None:
            sh.shown = SHORT[name] in blank
    # the strings: from their limb point up to the sky (or snapped and whipping away)
    mode = spec.get("strands", "off")
    rng = np.random.default_rng(3)
    Rtop = pivot_matrix((0, 0, 0), top.rotation)[:3, :3]
    for key, (bone, at) in STRANDS.items():
        if "strand_" + key not in B:
            continue
        g = B["strand_" + key]
        if mode == "off" or (mode == "tell" and key != "wrist_r"):
            g.shown = False
            continue
        here = point(B, bone, at)
        sky = np.array(at, float) * np.array([spec.get("anchor", 1.8), 1, 1.4]) + (0, 150, 0)
        sky = Rtop @ sky + top.offset
        d = _n(sky - here)
        if mode == "snap":                       # broken: the loose end whips up and away from its point
            here = here + np.array([rng.normal() * 4, 22 + rng.normal() * 6, rng.normal() * 4])
            d = _n(d + rng.normal(size=3) * 0.7)
        R = turn_to((0, 1, 0), d)
        # into the top bone's frame: the strand is the top's child
        Tl = np.linalg.inv(world(top))
        Rl = Rtop.T @ R
        g.rotation = [float(v) for v in euler(Rl)]
        g.offset = (Tl @ np.array([*here, 1.0]))[:3] - np.array(at, float)
        if mode == "tell":
            g.shortened = 0.35
    shell = spec.get("shell", "off")
    for i, (c, a) in enumerate(shard_spots()):
        if f"shard_{i}" not in B or "strand_head" not in B:     # the shell is the boss's; a reflection's stay
            break
        g = B[f"shard_{i}"]
        g.shown = shell != "off"
        if shell == "burst":
            out = np.array([math.cos(a), 0.0, math.sin(a)])
            g.offset = out * (16 + (i % 3) * 5) + np.array([0, 4 + (i % 4) * 3, 0])
            g.rotation = [float(v) for v in np.array(g.rotation) + (35 * (i % 3), 40 * (i % 2), 25)]


def boxes(m, ground=False):
    res = []
    for c in m.cubes:
        g = c.group
        if not all(getattr(x, "shown", True) for x in [g] + _ancestors(g)):
            continue
        lo, hi = np.array(c.frm, float) - c.inflate, np.array(c.to, float) + c.inflate
        if getattr(g, "shortened", None) and c.mat == "strand":
            hi[1] = lo[1] + (hi[1] - lo[1]) * g.shortened
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        M = world(g) @ pivot_matrix(c.origin, c.rotation)
        col = PALETTE[c.mat]
        b = {"name": c.name, "mat": c.mat, "color": [v / 255 for v in col[:3]], "corners": (M @ pts)[:3].T.tolist()}
        if len(col) > 3:
            b["alpha"] = col[3] / 255
        res.append(b)
    if ground:
        lo = min(min(p[1] for p in b["corners"]) for b in res)
        for b in res:
            b["corners"] = [[p[0], p[1] - lo, p[2]] for p in b["corners"]]
    return res


def _ancestors(g):
    out = []
    while g.parent is not None:
        g = g.parent
        out.append(g)
    return out


ALL = list(SHORT.values())
# Arms and legs hang down in bind: x > 0 swings them forward; z > 0 swings either to +x (out for the right arm).
POSES = {
    "descent": dict(root=((0, 48, 0), 25), strands="taut", blank=ALL, head=(-30, 0, 16), chest=(-6, 0, 4),
                    right_arm=(8, 0, 48), right_forearm=(0, 0, 70), left_arm=(4, 0, -44), left_forearm=(0, 0, -76),
                    right_leg=(-4, 0, 3), right_foreleg=(-6, 0, 0), left_leg=(34, 0, -3), left_foreleg=(-58, 0, 0)),
    "touchdown": dict(strands="snap", blank=["hip", "right_leg", "right_foreleg", "left_leg", "left_foreleg",
                                             "right_forearm", "left_forearm"],
                      head=(-14, 8, 0), chest=(-10, 0, 0), right_arm=(22, 0, 44), right_forearm=(14, 0, 0),
                      left_arm=(-8, 0, -40), left_forearm=(10, 0, 0), left_leg=(48, 0, -4), left_foreleg=(-78, 0, 0)),
    "idle": dict(sword=True, head=(-4, 10, 12), right_arm=(6, 0, 4), left_arm=(4, 0, -4), right_leg=(0, 0, 3),
                 left_leg=(0, 0, -3)),
    "tell": dict(sword=True, strands="tell", head=(14, 0, 6), chest=(8, 0, 0), right_arm=(168, 0, 10), right_forearm=(8, 0, 0),
                 left_arm=(-12, 0, -16), right_leg=(-6, 0, 0), left_leg=(10, 0, 0), left_foreleg=(-8, 0, 0)),
    "strike": dict(sword=True, head=(-6, 0, 0), waist=(-8, 0, 0), chest=(-12, 0, 0), right_arm=(96, 0, -8), right_forearm=(6, 0, 0),
                   left_arm=(-30, 0, -14), right_leg=(32, 0, 0), right_foreleg=(-14, 0, 0), left_leg=(-26, 0, 0),
                   left_foreleg=(-10, 0, 0)),
    "bow": dict(head=(0, -30, 0), chest=(0, -20, 0), left_arm=(88, 28, 0), right_arm=(88, 40, 0),
                right_forearm=(0, 0, 0), left_leg=(8, 0, -6), right_leg=(-6, 0, 6)),
    "fire": dict(head=(-6, 0, 0), chest=(-10, 0, 0), right_arm=(84, 0, -6), left_arm=(84, 0, 6), right_leg=(14, 0, 0),
                 left_leg=(-14, 0, 0)),
    "reflection": dict(shell="lock", head=(4, 0, 0), right_arm=(24, 0, 26), left_arm=(24, 0, -26),
                       right_forearm=(20, 0, 0), left_forearm=(20, 0, 0)),
    "shatter": dict(shell="burst", head=(24, 0, 0), chest=(10, 0, 0), right_arm=(30, 0, 70), left_arm=(30, 0, -70),
                    right_leg=(0, 0, 6), left_leg=(0, 0, -6)),
    "death": dict(root=((0, 14, 0), 0), strands="taut", blank=ALL, anchor=1.2, head=(-46, 0, 12), chest=(-10, 0, 0),
                  right_arm=(176, 0, 14), right_forearm=(-6, 0, 0), left_arm=(176, 0, -14), left_forearm=(-6, 0, 0),
                  right_leg=(8, 0, 0), right_foreleg=(-30, 0, 0), left_leg=(-4, 0, 0), left_foreleg=(-40, 0, 0)),
}
TITLES = {"descent": "the descent: blank, strung, can't be hurt", "touchdown": "touchdown: strings snap, skin develops",
          "idle": "idle: a beat too still, head cocked", "tell": "the tell: a string yanks its wrist",
          "strike": "a blade's strike", "bow": "a bow drawn", "fire": "a flame weapon's cone",
          "reflection": "reflection: arms open, still", "shatter": "half health: flung open",
          "death": "death: blank again, hauled up"}
ECHO_POSES = {
    "run": dict(waist=(-10, 0, 0), chest=(-12, 0, 0), head=(-4, 0, 0), right_arm=(-48, 0, 6), right_forearm=(40, 0, 0),
                left_arm=(52, 0, -6), left_forearm=(50, 0, 0), right_leg=(42, 0, 0), right_foreleg=(-60, 0, 0),
                left_leg=(-30, 0, 0), left_foreleg=(-20, 0, 0)),
    "run2": dict(waist=(-10, 0, 0), chest=(-12, 0, 0), head=(-4, 0, 0), right_arm=(52, 0, 6), right_forearm=(50, 0, 0),
                 left_arm=(-48, 0, -6), left_forearm=(40, 0, 0), right_leg=(-30, 0, 0), right_foreleg=(-20, 0, 0),
                 left_leg=(42, 0, 0), left_foreleg=(-60, 0, 0)),
    "strike": dict(sword=True, waist=(-14, 0, 0), chest=(-16, 0, 0), head=(-8, 0, 0), right_arm=(110, 0, 4),
                   right_forearm=(10, 0, 0), left_arm=(-40, 0, -10), right_leg=(46, 0, 0), right_foreleg=(-30, 0, 0),
                   left_leg=(-30, 0, 0), left_foreleg=(-30, 0, 0)),
}
def views(target=(0, 16, 0), dist=3.4, height=0.25, wide=False):
    t = [float(v) for v in target]
    return [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 35, "height": height, "dist": dist, "target": t,
         "player": False, "lens": 30},
        {"name": "front", "mode": "flat", "camera": "persp", "yaw": -4, "height": height, "dist": dist, "target": t,
         "player": False, "lens": 30},
        {"name": "sil", "mode": "silhouette", "camera": "ortho_side", "player": False},
    ]


VIEWS = views()


def render(bx, out, views=VIEWS):
    v2.run_blender(bx, out, views)


def main():
    v2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m, B = build_boss()
    from concurrent.futures import ThreadPoolExecutor
    jobs = []
    for key, spec in POSES.items():
        pose(m, B, spec)
        if key == "descent":
            vs = views((0, 66, 0), 4.4, -0.8)
        elif key == "death":
            vs = views((0, 38, 0), 4.0, -0.3)
        elif key in ("touchdown", "shatter"):
            vs = views((0, 20, 0), 4.6, 0.4)
        else:
            vs = VIEWS
        jobs.append((boxes(m), OUT / "poses" / key, vs))
    # the echo: a runner and its afterimages along a line
    e, EB = build_echo()
    gallery = []
    fades = [("ink", 1.0), ("ink", 0.72), ("ink", 0.5), ("ink", 0.32)]
    for k, (pk, (mat, alpha)) in enumerate(zip(("strike", "run", "run2", "run"), fades)):
        pose(e, EB, ECHO_POSES[pk])
        for b in boxes(e):
            b = dict(b)
            b["corners"] = [[p[0], p[1], p[2] + k * 18] for p in b["corners"]]
            if k:
                b["alpha"] = alpha if b["mat"] != "ink_eye" else max(alpha, 0.5)
            gallery.append(b)
    jobs.append((gallery, OUT / "echo", [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 70, "height": 0.4, "dist": 5.2, "target": [0, 15, 26],
         "player": False, "lens": 30},
        {"name": "front", "mode": "flat", "camera": "persp", "yaw": 12, "height": 0.2, "dist": 3.4, "target": [0, 15, 0],
         "player": False, "lens": 30},
        {"name": "sil", "mode": "silhouette", "camera": "ortho_side", "player": False}]))
    pose(e, EB, {})
    jobs.append((boxes(e), OUT / "echo_bind", VIEWS))
    r, RB = build_reflection()
    pose(r, RB, {"right_arm": (40, 0, 12), "right_forearm": (30, 0, 0), "left_arm": (-10, 0, -8),
                 "head": (-6, 0, 0), "right_leg": (16, 0, 0), "left_leg": (-12, 0, 0)})
    jobs.append((boxes(r), OUT / "reflection", VIEWS))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: render(*j), jobs))

    # export: bind poses, the boss with its hitbox
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    for model in (m, r):
        for c in [c for c in model.cubes if c.name.startswith("preview_")]:
            model.cubes.remove(c)
            c.group.children.remove(c)
    reset(m)
    bb = m.to_bbmodel()
    add_hitbox(bb, (-5, 0, -5), (5, 30, 5))
    (design / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    for model in (e, r):
        reset(model)
        (design / f"{model.name}.bbmodel").write_text(json.dumps(model.to_bbmodel(), indent=1), encoding="utf-8")
    stats = {}
    for model in (m, e, r):
        bones = [g for g in model.groups if any(not hasattr(c, "children") for c in g.children)]
        tagged = [g.name for g in bones if g.name in SHORT]
        stats[model.name] = {"bones_drawn": len(bones), "skin_limbs": len(tagged), "cubes": len(model.cubes)}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def sheets():
    tw, th, pad, top = 300, 233, 10, 56
    keys = list(POSES)
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 4 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 2: the boss's key moments (take B, the Cut Strings)", font=sheet._font(24),
            fill=sheet.INK)
    for i, key in enumerate(keys):
        for r, v in enumerate(("hero", "front")):
            x, y = pad + (i % 5) * (tw + pad), top + ((i // 5) * 2 + r) * (th + 30 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), TITLES[key][:40] if r == 0 else "front", font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "echo" / "hero.png", "the echo striking, its afterimages behind"),
             (OUT / "echo" / "front.png", "the echo, front"), (OUT / "echo_bind" / "hero.png", "the echo rig, bind"),
             (OUT / "reflection" / "hero.png", "a reflection: your skin under glass"),
             (OUT / "reflection" / "front.png", "a reflection, front"),
             (OUT / "echo_bind" / "front.png", "the echo rig, front: violet eye slits")]
    tw, th = 420, 327
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 2: the echo and the reflection", font=sheet._font(24), fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 3) * (tw + pad), top + (i // 3) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "echo_reflection.png")


if __name__ == "__main__":
    main()
