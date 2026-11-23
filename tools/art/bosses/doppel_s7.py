"""Doppelganger, session 7: animation (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Motion is authored, not blended pose to pose: every clip is a function of time (key poses joined with eases,
anticipation and overshoot, plus procedural layers: the marionette's sway, the slow spin, trembles). It is sampled
densely into Catmull-Rom keys.

**The strings** are re-aimed on every key. Each one's lower end is pinned to its limb point (head, back, wrists,
knees), and it points at a fixed spot in the sky. So as the figure turns and sinks, the strings swing and twist the
way real ones would. They snap by whipping their loose end upward. For the death they drop back down from the sky onto
the limbs, then haul.

**What the fight shows and hides** (strings, the blank shells) is BetterModel part visibility called from the code in
session 8. `visibility.json` lists each clip's timed events. The review rig bakes those events in as position keys
(hidden bones sent 25 blocks below the floor), so `/bm test` shows the real thing.

Clips: boss `spawn`, `idle`, `walk`, `strike`, `bow`, `fire`, `reflection`, `shatter`, `flinch`, `death`; echo
`run`, `strike`, `rise`, `sink`; afterimage `fade_run`, `fade_run2`, `fade_strike` (a frozen pose that sinks away).

Run from the repository root: python tools/art/bosses/doppel_s7.py --steve <steve.png> [--server] [--no-gif]
"""
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses import doppel_s2 as s2, doppel_s3 as s3, doppel_s4 as s4, doppel_s6 as s6  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, pick  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.heartwood_s2 import euler, turn_to  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s7_animation"
HIDE = np.array([0.0, -400.0, 0.0])
FPS = 12
LIMBS = list(s2.SHORT.values())


# ==== easing ===========================================================================================================

def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp01(x)
    return x ** 3


def back_out(x, s=1.7):
    x = clamp01(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def span(t, a, b):
    return clamp01((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, w):
    return tuple(float(x + (y - x) * w) for x, y in zip(a, b))


def blend(A, B, w):
    """Two poses mixed: limb rotations and the root."""
    out = {}
    for k in set(A) | set(B):
        a, b = A.get(k, (0, 0, 0)), B.get(k, (0, 0, 0))
        out[k] = lerp(a, b, w)
    return out


def timeline(t, keys):
    """keys: [(time, pose, ease)]: the pose at t, eased between neighbours (the ease shapes the way into a key)."""
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (t0, p0, _), (t1, p1, e) in zip(keys[:-1], keys[1:]):
        if t <= t1:
            return blend(p0, p1, e(span(t, t0, t1)))
    return dict(keys[-1][1])


def add(P, **layers):
    out = dict(P)
    for k, v in layers.items():
        out[k] = tuple(a + b for a, b in zip(out.get(k, (0, 0, 0)), v))
    return out


# ==== key poses (degrees; arms and legs hang down in bind: x > 0 swings forward, z > 0 swings toward +x) ==========

STAND = {"head": (0, 0, 0), "right_arm": (4, 0, 3), "left_arm": (3, 0, -3)}
HANG_A = {"head": (-34, 6, 18), "chest": (-6, 0, 4), "right_arm": (10, 0, 50), "right_forearm": (0, 0, 68),
          "left_arm": (4, 0, -46), "left_forearm": (0, 0, -74), "right_leg": (-4, 0, 3), "right_foreleg": (-8, 0, 0),
          "left_leg": (30, 0, -3), "left_foreleg": (-54, 0, 0)}
HANG_B = {"head": (-30, -8, -12), "chest": (-4, 0, -3), "right_arm": (4, 0, 40), "right_forearm": (0, 0, 78),
          "left_arm": (10, 0, -54), "left_forearm": (0, 0, -64), "right_leg": (22, 0, 3), "right_foreleg": (-44, 0, 0),
          "left_leg": (-4, 0, -3), "left_foreleg": (-10, 0, 0)}
TOE_DOWN = {"head": (-40, 0, 10), "chest": (-10, 0, 0), "right_arm": (6, 0, 34), "right_forearm": (0, 0, 40),
            "left_arm": (4, 0, -30), "left_forearm": (0, 0, -40), "right_leg": (2, 0, 2), "right_foreleg": (-2, 0, 0),
            "left_leg": (26, 0, -4), "left_foreleg": (-50, 0, 0)}
CRUMPLE = {"head": (-52, 0, 6), "chest": (-24, 0, 0), "waist": (-10, 0, 0), "right_arm": (-6, 0, 10),
           "right_forearm": (14, 0, 0), "left_arm": (-4, 0, -12), "left_forearm": (18, 0, 0),
           "right_leg": (40, 0, 4), "right_foreleg": (-78, 0, 0), "left_leg": (10, 0, -6), "left_foreleg": (-60, 0, 0),
           "root_off": (0, -3.5, 0)}
SNAP_UP = {"head": (12, 0, 0), "chest": (4, 0, 0), "right_arm": (2, 0, 6), "left_arm": (2, 0, -6)}
TELL_UP = {"head": (16, 0, 6), "chest": (8, 0, 0), "right_arm": (172, 0, 10), "right_forearm": (6, 0, 0),
           "left_arm": (-14, 0, -16), "right_leg": (-6, 0, 0), "left_leg": (8, 0, 0), "left_foreleg": (-8, 0, 0)}
SLASH = {"head": (-12, 10, 0), "waist": (-12, 0, 0), "chest": (-20, 28, 0), "right_arm": (22, 0, -52),
         "right_forearm": (10, 0, 0), "left_arm": (-34, 0, -18), "right_leg": (34, 0, 0), "right_foreleg": (-12, 0, 0),
         "left_leg": (-24, 0, 0), "left_foreleg": (-14, 0, 0), "root_off": (0, -0.6, -3)}
BOW_RAISE = {"head": (0, -28, 0), "chest": (0, -22, 0), "left_arm": (88, 30, 0), "right_arm": (86, 34, 0),
             "right_forearm": (0, 0, 0), "left_leg": (8, 0, -6), "right_leg": (-6, 0, 6)}
BOW_DRAWN = {"head": (2, -32, 0), "chest": (-2, -28, 0), "left_arm": (90, 30, 0), "right_arm": (90, 62, 0),
             "right_forearm": (0, 0, -96), "left_leg": (8, 0, -6), "right_leg": (-6, 0, 6)}
BOW_LOOSE = {"head": (2, -32, 0), "chest": (2, -30, 0), "left_arm": (92, 30, 0), "right_arm": (70, 80, 0),
             "right_forearm": (0, 0, -30), "left_leg": (8, 0, -6), "right_leg": (-6, 0, 6)}
FIRE = {"head": (-6, 0, 0), "chest": (-10, 0, 0), "right_arm": (84, 0, -8), "left_arm": (84, 0, 8),
        "right_forearm": (6, 0, 0), "left_forearm": (6, 0, 0), "right_leg": (16, 0, 0), "left_leg": (-14, 0, 0)}
OPEN = {"head": (6, 0, 14), "chest": (4, 0, 0), "right_arm": (22, 0, 30), "left_arm": (22, 0, -30),
        "right_forearm": (24, 0, 0), "left_forearm": (24, 0, 0)}
FLUNG = {"head": (28, 0, 0), "chest": (14, 0, 0), "waist": (6, 0, 0), "right_arm": (26, 0, 86),
         "left_arm": (26, 0, -86), "right_forearm": (-10, 0, 0), "left_forearm": (-10, 0, 0), "right_leg": (0, 0, 8),
         "left_leg": (0, 0, -8)}
SLUMP = {"head": (-36, 0, 8), "chest": (-14, 0, 0), "right_arm": (-2, 0, 6), "left_arm": (-2, 0, -6),
         "right_forearm": (8, 0, 0), "left_forearm": (8, 0, 0)}
FLINCH = {"head": (16, 0, -8), "chest": (10, 0, 0), "right_arm": (-14, 0, 14), "left_arm": (-10, 0, -12)}
BUCKLE = {"head": (-30, 0, 10), "chest": (-18, 0, 0), "waist": (-8, 0, 0), "right_arm": (-4, 0, 14),
          "left_arm": (6, 0, -10), "right_leg": (30, 0, 2), "right_foreleg": (-60, 0, 0), "left_leg": (16, 0, -4),
          "left_foreleg": (-44, 0, 0), "root_off": (0, -3, 0)}
HAULED = {"head": (-48, 0, 14), "chest": (-10, 0, 0), "right_arm": (176, 0, 16), "right_forearm": (-4, 0, 0),
          "left_arm": (176, 0, -16), "left_forearm": (-4, 0, 0), "right_leg": (8, 0, 0), "right_foreleg": (-26, 0, 0),
          "left_leg": (-6, 0, 0), "left_foreleg": (-40, 0, 0), "root_off": (0, 40, 0)}
RUN_A = {"waist": (-10, 0, 0), "chest": (-14, 0, 0), "head": (6, 0, 0), "right_arm": (-52, 0, 6),
         "right_forearm": (44, 0, 0), "left_arm": (60, 0, -6), "left_forearm": (54, 0, 0), "right_leg": (48, 0, 0),
         "right_foreleg": (-30, 0, 0), "left_leg": (-36, 0, 0), "left_foreleg": (-70, 0, 0)}
RUN_B = {"waist": (-10, 0, 0), "chest": (-14, 0, 0), "head": (6, 0, 0), "right_arm": (60, 0, 6),
         "right_forearm": (54, 0, 0), "left_arm": (-52, 0, -6), "left_forearm": (44, 0, 0), "right_leg": (-36, 0, 0),
         "right_foreleg": (-70, 0, 0), "left_leg": (48, 0, 0), "left_foreleg": (-30, 0, 0)}
SWIPE_WIND = {"waist": (-12, 0, 0), "chest": (-14, 30, 0), "head": (4, -20, 0), "right_arm": (120, 0, 30),
              "right_forearm": (20, 0, 0), "left_arm": (-30, 0, -20), "right_leg": (40, 0, 0),
              "right_foreleg": (-40, 0, 0), "left_leg": (-34, 0, 0), "left_foreleg": (-50, 0, 0)}
SWIPE_HIT = {"waist": (-16, 0, 0), "chest": (-18, -36, 0), "head": (0, 24, 0), "right_arm": (60, 0, -60),
             "right_forearm": (10, 0, 0), "left_arm": (-50, 0, -24), "right_leg": (46, 0, 0),
             "right_foreleg": (-30, 0, 0), "left_leg": (-40, 0, 0), "left_foreleg": (-56, 0, 0)}
CLAW_UP = {"head": (30, 0, 0), "chest": (10, 0, 0), "right_arm": (170, 0, 12), "left_arm": (160, 0, -14),
           "right_forearm": (-10, 0, 0), "left_forearm": (-10, 0, 0)}


# ==== clips: name -> (length, loop, pose(t), strings(t), shells(t), state(t)) =====================================
# strings(t): {strand: ("taut", None) | ("snap", p) | ("drop", p) | ("off", None)}
# shells(t): the limbs still blank (porcelain); state(t): the strings' tint state

ALL_STRANDS = list(s2.STRANDS)
DEVELOP = [("head", 0.0), ("chest", 0.08), ("right_arm", 0.16), ("left_arm", 0.16), ("waist", 0.2),
           ("right_forearm", 0.26), ("left_forearm", 0.26), ("hip", 0.3), ("right_leg", 0.36), ("left_leg", 0.36),
           ("right_foreleg", 0.44), ("left_foreleg", 0.44)]
LANDING, DEVELOP_AT = 4.5, 4.8
DROP = 64                                    # it starts 4 blocks up


def spawn_pose(t):
    # the descent: drifting down, slowing near the floor; the limbs swing between two hangs as the strings tug
    if t < LANDING:
        sway = 0.5 + 0.5 * math.sin(t * math.pi * 1.1)
        P = blend(HANG_A, HANG_B, smooth(sway))
        P = blend(P, TOE_DOWN, smooth(span(t, LANDING - 0.9, LANDING)))
        # an even drift (eased in and out only at the ends), so it floats rather than drops
        w = t / LANDING
        y = DROP * (1 - (0.15 * smooth(span(w, 0, 0.15)) + 0.7 * clamp01((w - 0.15) / 0.7) + 0.15 * smooth(span(w, 0.85, 1))))
        P["root_off"] = (0, max(0.0, y), 0)
        P["root_yaw"] = (0, 360 * smooth(w), 0)
        P = add(P, head=(0, 0, 6 * math.sin(t * 2.3)))
        return P
    # touchdown: the strings snap, it crumples, then the head snaps up and it stands (overshooting)
    P = timeline(t, [(LANDING, dict(TOE_DOWN, root_off=(0, 0, 0)), smooth),
                     (LANDING + 0.28, CRUMPLE, ease_out),
                     (DEVELOP_AT + 0.5, CRUMPLE, smooth),
                     (DEVELOP_AT + 0.72, SNAP_UP, back_out),
                     (5.9, STAND, smooth)])
    P["root_yaw"] = (0, 360, 0)
    return P


def spawn_strings(t):
    if t < LANDING:
        return {k: ("taut", None) for k in ALL_STRANDS}
    out = {}
    for i, k in enumerate(["knee_l", "knee_r", "wrist_l", "wrist_r", "back", "head"]):   # the head's lets go last
        p = span(t, LANDING + i * 0.05, LANDING + i * 0.05 + 0.3)
        out[k] = ("off", None) if p >= 1 else ("snap", p) if p > 0 else ("taut", None)
    return out


def spawn_shells(t):
    return [limb for limb, d in DEVELOP if t < DEVELOP_AT + d] if t >= LANDING else LIMBS


def idle_pose(t):
    # too still: a breath, and twice a cycle the head ticks over to one side and holds, then snaps back
    tick = smooth(span(t, 1.1, 1.18)) - smooth(span(t, 2.7, 2.78))
    P = add(STAND, chest=(1.5 * math.sin(t * math.pi / 2), 0, 0),
            head=(-4 * tick, 8 * tick, 16 * tick),
            right_arm=(2 * math.sin(t * math.pi / 2 + 1), 0, 0), left_arm=(2 * math.sin(t * math.pi / 2 + 2.2), 0, 0))
    return P


def walk_pose(t, length=1.0):
    # a player's walk, but the head stays dead level and locked forward
    ph = 2 * math.pi * t / length
    s = math.sin(ph)
    return {"right_leg": (30 * s, 0, 2), "left_leg": (-30 * s, 0, -2),
            "right_foreleg": (-max(0.0, -s) * 34, 0, 0), "left_foreleg": (-max(0.0, s) * 34, 0, 0),
            "right_arm": (-26 * s, 0, 4), "left_arm": (26 * s, 0, -4),
            "right_forearm": (10 + 8 * max(0.0, -s), 0, 0), "left_forearm": (10 + 8 * max(0.0, s), 0, 0),
            "chest": (-4, 5 * s, 0), "head": (2, -5 * s, 0)}


def strike_pose(t):
    return timeline(t, [(0.0, STAND, smooth), (0.16, TELL_UP, back_out), (0.4, TELL_UP, smooth),
                        (0.55, SLASH, ease_in), (0.72, SLASH, smooth), (1.0, STAND, smooth)])


def strike_strings(t):
    out = {k: ("off", None) for k in ALL_STRANDS}
    if t < 0.12:
        out["wrist_r"] = ("drop", span(t, 0.0, 0.12))
    elif t < 0.46:
        out["wrist_r"] = ("taut", None)
    elif t < 0.6:
        out["wrist_r"] = ("snap", span(t, 0.46, 0.6))
    return out


def bow_pose(t):
    P = timeline(t, [(0.0, STAND, smooth), (0.25, BOW_RAISE, smooth), (1.1, BOW_DRAWN, smooth),
                     (1.18, BOW_LOOSE, ease_out), (1.5, BOW_RAISE, smooth)])
    return add(P, right_arm=(0, 0, 1.2 * math.sin(t * 40) * span(t, 0.8, 1.1)))   # the draw trembles at full


def fire_pose(t):
    return add(FIRE, right_arm=(3 * math.sin(t * 2 * math.pi * 5), 0, 0),
               left_arm=(3 * math.sin(t * 2 * math.pi * 5 + 1.3), 0, 0), chest=(1.5 * math.sin(t * 2 * math.pi * 2), 0, 0))


def reflection_pose(t):
    P = timeline(t, [(0.0, STAND, smooth), (0.35, OPEN, back_out), (3.0, OPEN, smooth)])
    return add(P, head=(0, 0, 3 * math.sin(t * 1.7)), right_forearm=(1.2 * math.sin(t * 31), 0, 0),
               left_forearm=(1.2 * math.sin(t * 29), 0, 0))


def shatter_pose(t):
    return timeline(t, [(0.0, STAND, smooth), (0.14, FLUNG, back_out), (0.5, FLUNG, smooth), (1.2, SLUMP, smooth)])


def flinch_pose(t):
    return timeline(t, [(0.0, STAND, smooth), (0.08, FLINCH, ease_out), (0.4, STAND, smooth)])


def death_pose(t):
    P = timeline(t, [(0.0, STAND, smooth), (0.45, BUCKLE, ease_out), (1.2, BUCKLE, smooth), (1.5, dict(BUCKLE, right_arm=(150, 0, 16), left_arm=(150, 0, -16)), back_out),
                     (3.6, HAULED, smooth)])
    P["root_yaw"] = (0, 40 * smooth(span(t, 1.4, 3.6)), 0)
    return P


def death_strings(t):
    if t < 1.0:
        return {k: ("off", None) for k in ALL_STRANDS}
    return {k: (("drop", span(t, 1.0 + i * 0.04, 1.25 + i * 0.04)) if t < 1.25 + i * 0.04 else ("taut", None))
            for i, k in enumerate(ALL_STRANDS)}


def death_shells(t):
    return [limb for limb, d in DEVELOP if t >= 0.95 - d]


NONE_STRINGS = (lambda t: {k: ("off", None) for k in ALL_STRANDS})
NO_SHELLS = (lambda t: [])

BOSS_CLIPS = {
    "spawn": (5.9, "hold", spawn_pose, spawn_strings, spawn_shells, lambda t: "calm"),
    "idle": (4.0, "loop", idle_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "walk": (1.0, "loop", walk_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "strike": (1.0, "once", strike_pose, strike_strings, NO_SHELLS, lambda t: "tell"),
    "bow": (1.5, "once", bow_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "fire": (1.0, "loop", fire_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "reflection": (3.0, "hold", reflection_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "shatter": (1.2, "once", shatter_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "flinch": (0.4, "once", flinch_pose, NONE_STRINGS, NO_SHELLS, lambda t: "calm"),
    "death": (3.6, "hold", death_pose, death_strings, death_shells, lambda t: "dying"),
}
CONTACTS = {"strike": 0.55, "bow": 1.18}     # when the blow lands, when the arrow leaves (the fight times to these)


def run_pose(t, length=0.5):
    s = math.sin(2 * math.pi * t / length)
    return blend(RUN_B, RUN_A, 0.5 + 0.5 * s)


def echo_strike(t):
    return timeline(t, [(0.0, RUN_A, smooth), (0.14, SWIPE_WIND, ease_out), (0.25, SWIPE_HIT, ease_in),
                        (0.5, RUN_B, smooth)])


def rise_pose(t):
    P = timeline(t, [(0.0, CLAW_UP, smooth), (0.45, RUN_A, smooth), (0.6, RUN_A, smooth)])
    P["root_off"] = (0, -34 * (1 - ease_out(t / 0.45)), 0)
    return P


def sink_pose(t):
    P = timeline(t, [(0.0, RUN_A, smooth), (0.3, CLAW_UP, smooth), (0.6, CLAW_UP, smooth)])
    P["root_off"] = (0, -34 * ease_in(span(t, 0.1, 0.6)), 0)
    return P


ECHO_CLIPS = {
    "run": (0.5, "loop", run_pose),
    "strike": (0.5, "once", echo_strike),
    "rise": (0.6, "once", rise_pose),
    "sink": (0.6, "hold", sink_pose),
}
GHOST_FROM = {"fade_run": RUN_A, "fade_run2": RUN_B, "fade_strike": SWIPE_HIT}
GHOST_LEN = 1.5                               # held 0.9 s (its tint steps down), then sinks for 0.6 s


def ghost_pose(base):
    def fn(t):
        P = dict(base)
        P["root_off"] = (0, -34 * ease_in(span(t, 0.9, GHOST_LEN)), 0)
        return P
    return fn


# ==== posing a frame ===================================================================================================

def apply(m, B, P, strings, shells):
    spec = {k: v for k, v in P.items() if k in LIMBS}
    spec["root"] = (P.get("root_off", (0, 0, 0)), P.get("root_yaw", (0, 0, 0))[1])
    spec["blank"] = shells
    spec["strands"] = "off"
    s2.pose(m, B, spec)
    if "strand_head" not in B:
        return
    top = m.groups[0]
    Tl = np.linalg.inv(s2.world(top))
    Rtop = pivot_matrix((0, 0, 0), top.rotation)[:3, :3]
    for key, (bone, at) in s2.STRANDS.items():
        g = B["strand_" + key]
        mode, p = strings.get(key, ("off", None))
        g.shown = mode != "off"
        if mode == "off":
            continue
        here = s2.point(B, bone, at)
        sky = np.array([at[0] * 2.2, 190.0, at[2] * 1.6 + 2])       # a fixed spot overhead: the strings swing to it
        d = _n(sky - here)
        if mode == "snap":                       # the loose end whips up and outward
            out = _n(np.array([at[0] + 0.01, 0, at[2] + 0.5]))
            here = here + np.array([0, 70 * p ** 0.7, 0]) + out * 18 * p
            d = _n(d + out * 0.9 * p)
        elif mode == "drop":                     # dropping out of the sky onto its point
            here = here + np.array([0, 80 * (1 - ease_out(p)), 0])
        Rl = Rtop.T @ turn_to((0, 1, 0), d)
        g.rotation = [float(v) for v in euler(Rl)]
        g.offset = (Tl @ np.array([*here, 1.0]))[:3] - np.array(at, float)


def sample(m, B, length, loop, pose_fn, strings_fn=None, shells_fn=None, hide_in_tracks=True, dt=None):
    """Tracks for one clip. Hidden parts get position keys 25 blocks down (review rig only, hide_in_tracks)."""
    dt = dt or (0.025 if length <= 1.5 else 0.05)
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, dt)] + [length]
    out, prev = {}, {}
    for t in times:
        apply(m, B, pose_fn(t), strings_fn(t) if strings_fn else {}, shells_fn(t) if shells_fn else [])
        for g in m.groups:
            rest = np.array(getattr(g, "bind_rotation", (0, 0, 0)), float)
            d = pick(np.array(g.rotation, float), rest, prev.get(g.name))
            prev[g.name] = d
            out.setdefault(g.name, {}).setdefault("rotation", []).append((t, tuple(round(float(v), 2) for v in d)))
            off = np.array(getattr(g, "offset", np.zeros(3)), float)
            if hide_in_tracks and not getattr(g, "shown", True):
                off = off + HIDE
            out[g.name].setdefault("position", []).append((t, tuple(round(float(v), 3) for v in off)))
    s2.reset(m)
    clean = {}
    for b, ch in out.items():
        c2 = {}
        for name, keys in ch.items():
            if any(any(abs(v) > (0.05 if name == "rotation" else 1e-3) for v in k[1]) for k in keys):
                if loop == "loop":
                    keys = keys[:-1] + [(keys[-1][0], keys[0][1])]
                # a part shown or hidden switches at once: step there, so it never slides up from below the floor
                c2[name] = [(t, v, "step" if name == "position" and _jump(keys, i) else "catmullrom")
                            for i, (t, v) in enumerate(keys)]
        if c2:
            clean[b] = c2
    return clean


def _jump(keys, i):
    return any(abs(a - b) > 100 for j in (i - 1, i + 1) if 0 <= j < len(keys) for a, b in zip(keys[i][1], keys[j][1]))


def visibility(clips):
    """Each boss clip's timed show/hide events, for the fight's part-visibility calls (session 8)."""
    ev = {}
    for name, (length, _, _, strings_fn, shells_fn, _) in clips.items():
        events, last = [], {}
        for t in np.arange(0, length + 1e-6, 0.05):
            t = round(float(t), 2)
            shown = {f"glow_strand_{k}": v[0] != "off" for k, v in strings_fn(t).items()}
            blank = set(shells_fn(t))
            shown.update({f"blank_{limb}": limb in blank for limb in LIMBS})
            for part, on in shown.items():
                if last.get(part) != on:
                    if part in last or on:
                        events.append({"t": t, "part": part, "show": on})
                    last[part] = on
        ev[name] = events
    return ev


# ==== export ==========================================================================================================

def export(name, builder, kind, clips, hitbox, uvs):
    m, B = builder()
    s3.strip_preview(m)
    for g in m.groups:
        g.visible = True
    split_long(m)
    for c in m.cubes:
        if c.mat == "drip":
            c.frm = [float(np.floor(v)) for v in c.frm]
            c.to = [float(np.ceil(v)) for v in c.to]
    atlas_src = s6.OUT / f"{name}.png"
    _, faces_uv, _ = s4.build(m, kind, uvs, None)
    bb = s4.to_bbmodel(m, name, atlas_src, faces_uv, hitbox, {})
    tracks = {}
    anims = []
    for clip, spec in clips.items():
        length, loop = spec[0], spec[1]
        tr = sample(m, B, length, loop, spec[2], spec[3] if len(spec) > 3 else None, spec[4] if len(spec) > 4 else None)
        tracks[clip] = (length, tr)
        anims += animations(name, {clip: (length, loop, {"m": tr})}, "m")
    bb["animations"] = anims
    path = OUT / f"{name}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    return m, B, bb, tracks, path


# ==== previews ========================================================================================================

def frame_boxes(m, bb, tr, t):
    mats = matrices(m, as_tracks(tr), t)
    boxes = []
    for i, c in enumerate(m.cubes):
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        corners = (M @ pts)[:3].T
        if corners[:, 1].max() < -100:            # hidden below the floor
            continue
        boxes.append({"corners": corners.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in s4.GLOWING,
                      "uv": bb["elements"][i]["faces"]})
    return boxes


def gif(m, bb, tr, length, texture, out, view, tag):
    tmp = out / f"_{tag}"
    tmp.mkdir(parents=True, exist_ok=True)
    times = [min(length, k / FPS) for k in range(int(round(length * FPS)) + 1)]

    def one(k):
        d = tmp / f"f{k:03d}"
        d.mkdir(exist_ok=True)
        job = d / "job.json"
        job.write_text(json.dumps({"texture": str(texture), "out": d.as_posix(), "boxes": frame_boxes(m, bb, tr, times[k]),
                                   "views": [dict(view, name="frame", res=(560, 560))], "player_at": (40, 40)}),
                       encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return d / "frame.png"
    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(one, range(len(times))))
    imgs = [Image.open(p).convert("RGB") for p in paths]
    imgs[0].save(out / f"{tag}.gif", save_all=True, append_images=imgs[1:], duration=int(1000 / FPS), loop=0)
    strip = Image.new("RGB", (8 * 180, 180))
    for k in range(8):
        strip.paste(imgs[min(len(imgs) - 1, round(k * (len(imgs) - 1) / 7))].resize((180, 180)), (k * 180, 0))
    strip.save(out / f"{tag}_strip.png")
    shutil.rmtree(tmp)
    return out / f"{tag}_strip.png"


def texture(name, base_rgba, tints, out):
    img = np.array(Image.open(s6.OUT / f"{name}.png").convert("RGBA")).astype(float)
    if base_rgba is not None:
        img[64:128, 0:64] = base_rgba
    for (u0, v0, u1, v1), rgb in tints:
        img[v0:v1, u0:u1, :3] *= np.array(rgb) / 255
    return s6.save(img, out)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    uvs = s4.template_uvs()
    steve = Path(argv[argv.index("--steve") + 1]) if "--steve" in argv else None
    stand_in = np.array(Image.open(steve).convert("RGBA"))[:64, :64].astype(float) if steve else None
    m, B, bb, btr, bpath = export("occultech_doppelganger_rig", s2.build_boss, "blank", BOSS_CLIPS,
                                  ((-5, 0, -5), (5, 30, 5)), uvs)
    e, EB, ebb, etr, epath = export("occultech_doppelganger_echo_rig", s2.build_echo, "ink", ECHO_CLIPS, None, uvs)
    ghost_clips = {k: (GHOST_LEN, "hold", ghost_pose(v)) for k, v in GHOST_FROM.items()}
    g, GB, gbb, gtr, gpath = export("occultech_doppelganger_echo_ghost_rig", s2.build_echo, "ink", ghost_clips, None, uvs)
    (OUT / "visibility.json").write_text(json.dumps(visibility(BOSS_CLIPS), indent=1) + "\n", encoding="utf-8")
    (OUT / "contacts.json").write_text(json.dumps(CONTACTS, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for p in (bpath, epath, gpath):
                    shutil.copyfile(p, folder / p.name)
    print("exported", [(k, len(v[1])) for k, v in btr.items()])
    if "--no-gif" in argv:
        return
    # the strings' tint per clip (the strand patches: the 1-texel columns in the prop area)
    atlas = np.array(Image.open(s6.OUT / "occultech_doppelganger_rig.png"))
    strand_cols = [(u, 0, u + 1, 128) for u in range(64, 128) if
                   (atlas[:, u, 3] > 0).sum() > 30 and (atlas[:, u + 1 if u < 127 else u, 3] == 0).all()]
    tex = {}
    for state, rgb in s6.STATES["strand"].items():
        tex[state] = texture("occultech_doppelganger_rig", stand_in, [(r, rgb) for r in strand_cols],
                             OUT / f"_tex_{state}.png")
    eye = s6.STATES["ink_eye"]["hunting"]
    tex["echo"] = texture("occultech_doppelganger_echo_rig", None, [((64, 0, 128, 128), eye)], OUT / "_tex_echo.png")
    tex["ghost"] = texture("occultech_doppelganger_echo_ghost_rig", None, [((64, 0, 128, 128), eye)], OUT / "_tex_ghost.png")
    views = {"near": {"location": (2.6, 4.6, 2.0), "target": (0, 0, 1.0), "scale": 3.4, "player": False},
             "high": {"location": (3.6, 6.4, 3.4), "target": (0, 0, 3.0), "scale": 7.4, "player": False}}
    strips = []
    for clip, (length, tr) in btr.items():
        state = BOSS_CLIPS[clip][5](0)
        v = views["high"] if clip in ("spawn", "death") else views["near"]
        strips.append((gif(m, bb, tr, length, tex[state], OUT, v, f"boss_{clip}"), f"boss: {clip}"))
    for clip, (length, tr) in etr.items():
        strips.append((gif(e, ebb, tr, length, tex["echo"], OUT, views["near"], f"echo_{clip}"), f"echo: {clip}"))
    for clip, (length, tr) in gtr.items():
        strips.append((gif(g, gbb, tr, length, tex["ghost"], OUT, views["near"], f"ghost_{clip}"), f"afterimage: {clip}"))
    for p in OUT.glob("_tex_*.png"):
        p.unlink()
    pad, top = 10, 56
    img = Image.new("RGB", (pad + 1440 + pad, top + len(strips) * (180 + 26)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 7: every clip, eight frames each", font=sheet._font(24), fill=sheet.INK)
    for i, (p, label) in enumerate(strips):
        y = top + i * 206
        dr.text((pad, y), label, font=sheet._font(15), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + 20))
    img.save(OUT / "clips.png")


if __name__ == "__main__":
    main(sys.argv[1:])
