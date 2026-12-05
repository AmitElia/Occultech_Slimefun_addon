"""Gallus, the Missing Link (model 2 of 4), session 7: animation (plan: docs/art/bosses/gallus/ancestor/plan.md).

Authored as motion, with model 1's toolkit (ancestor_s7.py: eased curves per channel, damped springs, decays):
- **A real wing beat.** The arm, the forearm and the hand each swing on the same beat a step later than the one before,
  so the tip trails and whips; on the upstroke the hand folds back to slip through the air, on the downstroke it opens
  wide. The body rises on each downstroke and dips on the upstroke, the head stays steadier than the body (a bird's
  head is gyro-stable), the tail and the Rider's scarf follow a beat behind.
- **One altitude rule.** In the flight clips the entity flies and the model sits at its origin. The floor clips (crash,
  dazed, takeoff, spawn) run with the entity on the floor: the crash starts 3 blocks up and falls, takeoff and spawn end
  3 blocks up, and Mythic moves the entity those 3 blocks in the same tick it switches clips, so nothing jumps.
- **The joke is in the timing.** The Rider holds up the sign, fishes an egg out of the basket and shows it off before he
  drops it; the screech cracks into a hiccup; the crash throws the Rider off and he holds the dazed sign up from the
  floor.

| Clip | Length | What happens |
|---|---|---|
| glide | 3.0 s loop | Wings held, tips flexing in the air; a slow rise and fall; the head glances; the Rider looks round. |
| fly | 0.9 s loop | Full wing beats, tips trailing; the body bobs on the downstroke; scarf and tail flutter. |
| bank_left, bank_right | 2.0 s loop | Rolled into the turn, head held level, tail steering, the Rider leaning against it. |
| bomb_run | 2.6 s once | The bomb sign; he reaches back into the basket, holds the egg up, leans out and drops it (release 1.95 s); he watches it fall. |
| swoop | 2.8 s once | The swoop sign; it pulls up, claws forward, trembling; tucks and dives (the dive 1.1-1.8 s), the Rider ducking; pulls out with two big beats. |
| screech | 2.4 s once | The screech sign; a huge breath that rears it up; the screech at 1.0 s, beak trembling, the Rider covering his ears; it cracks into a hiccup. |
| flinch | 0.45 s once | A hit in the air: a jolt, the wings jerking up, the head snapping aside. |
| feathers_lost | 0.9 s once | The low-health hit: a bigger jolt and a wing shudder; two feathers go out of each wing and the ruffles show (from 0.08 s). |
| crash | 2.8 s hold | It stalls, flaps frantically, falls 3 blocks, hits (1.15 s), bounces and sprawls; the Rider is thrown off and holds the dazed sign up from the floor. |
| dazed | 2.4 s loop | The damage window: sprawled, the head lolling in circles, a wing twitching, the Rider dizzy. |
| takeoff | 1.8 s once | Scrambles up, the Rider hops back on; crouch, a jump and three big beats up to 3 blocks, the legs tucking. |
| spawn | 2.6 s once | Hunched under its wrapped wings; a shiver; the wings fling open with a squawk; the Rider pops up and salutes; it leaps into the air. |

Run from tools/art after missing_link_s6.py: python bosses/missing_link_s7.py [clip ...] [--server] [--gifs]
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
from bosses import missing_link_s6 as s6  # noqa: E402  (first: it sets up the picture painter)
from bosses import ancestor_s7 as a7  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, jumps, pick, true_jump  # noqa: E402
from bosses import ancestor_s2 as as2  # noqa: E402
from bosses import missing_link_s2 as s2, missing_link_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s7_animation"
NAME = s6.NAME
DT = 1 / 30
TAU = a7.TAU
SIDES = a7.SIDES
curve, smooth, ease_in, ease_out, back_out, rise, span, decay, wave = (
    a7.curve, a7.smooth, a7.ease_in, a7.ease_out, a7.back_out, a7.rise, a7.span, a7.decay, a7.wave)
Pose, sign_arm = a7.Pose, a7.sign_arm
HANDOVER = 48.0                          # texels: the 3 blocks between a floor clip and flight
G = {}                                   # the floor poses' ground keys and the thrown Rider (set from the rig)
TAIL = ("tail0", "tail1", "tail2", "tail_fan")
THROWN = (-22.0, -44.0, -72.0)           # where the crash throws the Rider: out in front of the bird, in sight
LYING_SIGN = (-10.0, 0.0, -75.0)         # rider_arm_left holding the sign up while he lies on his side (crash, dazed)


# ==== building blocks ==================================================================================================

def wings(P, up, fore=0.0, hand=0.0, sweep=0.0, fold=0.0):
    """Session 2's wing pose, added on: `up` raises the arm, `fore`/`hand` bend further out, `sweep` swings the arm
    back, `fold` folds the hand back along the forearm."""
    for side, sd in SIDES.items():
        P.r(f"wing_{side}", y=-sd * sweep, z=sd * up)
        P.r(f"forearm_{side}", y=-sd * fold * 0.4, z=sd * fore)
        P.r(f"hand_{side}", y=-sd * fold, z=sd * hand)


def pose(P, key, w=1.0, skip=()):
    """A session 2 key pose, weighted (its rotations only)."""
    for bone, r in s2.POSES[key]["rot"].items():
        if bone not in skip:
            P.r(bone, *(np.array(r, float) * w))


def beat(P, t, T, amp=1.0, phase=0.0, low=None):
    """One wing-beat cycle at period T: arm, forearm and hand on the same beat, each a step later; the hand folds on
    the upstroke and spreads on the downstroke; the body rides the beat, the head steadier than the body."""
    if amp == 0:
        return
    w = TAU * t / T - phase
    up = 36 * math.sin(w) + 4
    fore = 16 * math.sin(w - 0.7)
    hand = 22 * math.sin(w - 1.4)
    fold = 20 * max(0.0, math.cos(w - 0.5))            # the upstroke: the hand tucks back
    sweep = 6 * math.cos(w)                            # the arm swings forward on the downstroke
    up, fore, hand = amp * up, amp * fore, amp * hand
    droop = -(up + min(0.0, fore) + min(0.0, hand))
    if low is not None and droop > low:                # near the floor: a shallower downstroke, the tips clear it
        k = low / droop
        up, fore, hand = up * k if up < 0 else up, fore * k if fore < 0 else fore, hand * k if hand < 0 else hand
    wings(P, up, fore, hand, sweep=amp * sweep, fold=amp * fold)
    P.p("missing_link", y=-4 * amp * math.sin(w - 0.6))
    P.r("body", x=3 * amp * math.cos(w - 0.3))
    P.r("neck", x=-2 * amp * math.cos(w - 0.6))
    P.r("hi_head", x=-1.5 * amp * math.cos(w - 0.9))
    for k, b in enumerate(TAIL):
        P.r(b, x=3 * amp * math.sin(w - 1.2 - 0.5 * k))
    P.r("rider", x=4 * amp * math.sin(w - 1.6))
    P.r("rider_head", x=-2.5 * amp * math.sin(w - 2.0))


def scarf(P, t, base, strength=1.0):
    """The scarf streaming in the wind: two waves at periods that divide the loop (`base`)."""
    P.r("rider_scarf", y=7 * strength * wave(t, base / 8), x=5 * strength * wave(t, base / 5, 1.0))


def tail_sway(P, t, period, amp_yaw, amp_pitch=0.0):
    for k, b in enumerate(TAIL):
        P.r(b, y=amp_yaw * (0.6 + 0.2 * k) * wave(t, period, 0.6 * k),
            x=amp_pitch * (0.6 + 0.2 * k) * wave(t, period / 2, 0.6 * k + 1))


def glide_base(P, t, L=3.0):
    """The glide's held wings: a slow rise and fall, the tips flexing (loops at L)."""
    s = wave(t, L)
    wings(P, 6 + 3 * s, 2 + 2 * wave(t, L, 0.6), 2 + 3 * wave(t, L / 6, 0.4))
    P.p("missing_link", y=2.5 * wave(t, L, 1.2))
    P.r("body", x=1.5 * wave(t, L, 0.3))
    tail_sway(P, t, L, 3, 2)


def ground(P, key, w=1.0):
    """A floor pose's ground key (and the thrown Rider for the crash), weighted."""
    P.p("missing_link", *(np.array(G[key], float) * w))


# ==== the clips ========================================================================================================

def glide(t, L=3.0):
    P = Pose()
    glide_base(P, t, L)
    P.r("hi_head", y=curve(t, [(0, 0), (0.7, 0), (0.82, 16, rise()), (1.5, 16), (1.62, -10, rise()), (2.3, -10),
                               (2.45, 0, rise()), (3.0, 0)]))
    P.r("neck", y=0.4 * curve(t, [(0, 0), (0.7, 0), (0.9, 16), (1.5, 16), (1.7, -10), (2.3, -10), (2.5, 0)]))
    P.r("rider_head", y=curve(t, [(0, 0), (1.1, 0), (1.25, -30, rise()), (2.0, -30), (2.2, 0)]),
        x=2 * wave(t, L / 2))
    P.r("rider_arm_right", x=-4 * wave(t, L / 2, 0.5))
    scarf(P, t, L)
    return P


def fly(t, L=0.9):
    P = Pose()
    beat(P, t, L)
    scarf(P, t, L * 4, 1.3)
    P.r("rider_scarf", y=5 * wave(t, L / 2))
    return P


def make_bank(s):
    def fn(t, L=2.0):
        P = Pose()
        P.r("missing_link", y=-10 * s, z=28 * s)
        P.r("neck", y=-8 * s, z=-14 * s)
        P.r("hi_head", y=-10 * s, z=-10 * s)
        for k, b in enumerate(TAIL):                    # the tail steering into the turn
            P.r(b, y=(6 + 2 * k) * s + 2 * wave(t, L, 0.5 * k))
        wings(P, 8 + 2 * wave(t, L), 2, 2 + 2 * wave(t, L / 4))
        for side, sd in SIDES.items():                  # the inner wing a little lower, the outer one higher
            P.r(f"wing_{side}", z=sd * 4 * s)
        P.p("missing_link", y=2 * wave(t, L, 1.0))
        P.r("rider", z=-14 * s + 2 * wave(t, L, 0.8))
        P.r("rider_head", z=-6 * s)
        scarf(P, t, L * 2, 1.2)
        return P
    return fn


def bomb_run(t, L=2.6):
    P = Pose()
    glide_base(P, t, 3.0)
    sign_arm(P, t, 0.0, 0.75)
    # reaching back into the basket
    reach = curve(t, [(0, 0), (0.85, 0), (1.1, 1.0, rise()), (1.2, 1.0), (1.45, 0)])
    P.r("rider", y=30 * reach)
    P.r("rider_head", y=40 * reach, x=10 * reach)
    P.r("rider_arm_right", x=-60 * reach, z=-10 * reach)
    # the egg held up to show it off, then the lean out over the side and the drop
    show = curve(t, [(0, 0), (1.2, 0), (1.45, 1.0, rise(1.3)), (1.6, 1.0), (1.78, 0)])
    P.r("rider_arm_right", x=-150 * show, z=12 * math.sin(TAU * 4 * t) * show)
    lean = curve(t, [(0, 0), (1.6, 0), (1.85, 1.0, ease_out), (2.25, 1.0), (2.6, 0)])
    pose(P, "bomb_drop", lean)
    flick = curve(t, [(0, 0), (1.9, 0), (1.95, 1.0, ease_out), (2.15, 0)])
    P.r("rider_arm_right", x=-25 * flick)
    P.r("rider_head", x=curve(t, [(0, 0), (1.95, 0), (2.15, 18, ease_out), (2.6, 0)]))   # watching it fall
    scarf(P, t, 3.0)
    return P


def swoop(t, L=2.8):
    P = Pose()
    sign_arm(P, t, 0.0, 0.85)
    tell = curve(t, [(0, 0), (0.15, 0), (0.75, 1.0, rise(1.2)), (0.95, 1.0), (1.08, 0, ease_in)])
    pose(P, "swoop_tell", tell, skip=("rider_arm_left",))
    P.r("missing_link", x=1.5 * math.sin(TAU * 9 * t) * tell)       # trembling at the top
    dive = curve(t, [(0, 0), (0.95, 0), (1.12, 1.0, ease_out), (1.8, 1.0), (2.05, 0, smooth)])
    pose(P, "swoop", dive)
    P.r("missing_link", x=curve(t, [(0, 0), (1.8, 0), (2.0, 16, ease_out), (2.4, 0)]))   # pulling out
    P.r("rider", x=decay(t, 1.12, 8, 3.0, 3.0))
    P.r("body", z=decay(t, 1.2, 3, 6.0, 2.0))
    flap = curve(t, [(0, 0), (1.85, 0), (1.95, 1.3), (2.6, 1.3), (2.8, 0)])
    beat(P, t - 1.95, 0.45, flap * (t > 1.85), phase=-math.pi / 2)
    scarf(P, t, 2.8, 1.0 + dive)
    return P


def screech(t, L=2.4):
    P = Pose()
    glide_base(P, t, 3.0)
    sign_arm(P, t, 0.0, 0.6)
    breath = curve(t, [(0, 0), (0.45, 0), (0.95, 1.0, rise(1.1)), (1.6, 1.0), (1.75, 0.4, ease_out), (2.3, 0)])
    pose(P, "screech", breath, skip=("jaw", "rider_arm_left", "rider_arm_right"))
    P.s("body", 1 + 0.05 * breath, 1 + 0.07 * breath, 1 + 0.05 * breath)
    open_ = curve(t, [(0, 0), (0.95, 0), (1.0, 1.0, ease_out), (1.62, 1.0), (1.66, 0, ease_in)])
    P.r("jaw", x=-36 * open_ - 5 * math.sin(TAU * 13 * t) * open_)
    P.r("hi_head", z=3 * math.sin(TAU * 11 * t) * open_, x=2 * math.sin(TAU * 7 * t) * open_)
    # it cracks: the beak snaps shut, a hiccup jerks the head up twice
    hic = decay(t, 1.68, 1.0, 2.6, 3.5)
    P.r("neck", x=10 * max(0.0, hic))
    P.r("hi_head", x=12 * max(0.0, hic))
    P.r("jaw", x=curve(t, [(0, 0), (1.82, 0), (1.86, -10, ease_out), (1.95, 0), (2.08, -8, ease_out), (2.16, 0)]))
    # the Rider covers his ears, then peeks out
    ears = curve(t, [(0, 0), (0.7, 0), (0.98, 1.0, rise(1.2)), (1.9, 1.0), (2.3, 0)])
    P.r("rider_arm_right", *(np.array([-120.0, 0, -30]) * ears))
    P.r("rider_arm_left", *(np.array([-140.0, 0, 30]) * ears))
    P.r("rider", x=-12 * breath, z=2.5 * math.sin(TAU * 9 * t) * open_)
    scarf(P, t, 2.4, 1.0 + open_)
    return P


def flinch(t, L=0.45):
    P = Pose()
    glide_base(P, t, 3.0)
    j = curve(t, [(0, 0), (0.06, 1.0, ease_out), (0.45, 0, smooth)])
    P.p("missing_link", y=-4 * j)
    P.r("missing_link", x=8 * j)
    wings(P, 16 * j, 8 * decay(t, 0.03, 1.0, 3.0, 4.0), 12 * decay(t, 0.05, 1.0, 3.0, 4.0))
    P.r("neck", x=8 * j)
    P.r("hi_head", y=-16 * j, z=8 * j)
    P.r("jaw", x=-12 * j)
    P.r("rider", x=-8 * j)
    for k, b in enumerate(TAIL):
        P.r(b, x=-6 * curve(t - 0.03 * k, [(0, 0), (0.1, 1.0, ease_out), (0.45, 0)]))
    scarf(P, t, 3.0)
    return P


def feathers_lost(t, L=0.9):
    P = flinch(min(t, 0.45))
    P.r("missing_link", z=decay(t, 0.05, 10, 2.5, 3.0))
    for side, sd in SIDES.items():
        P.r(f"forearm_{side}", z=sd * decay(t, 0.06, 14, 7.0, 4.5))
        P.r(f"hand_{side}", z=sd * decay(t, 0.09, 20, 7.0, 4.0))
    P.r("hi_head", y=decay(t, 0.12, 14, 3.5, 4.0))
    if t > 0.45:
        glide_base(P, t, 3.0)
    return P


def crash(t, L=2.8):
    P = Pose()
    # stall: frantic beats, nose up, legs flailing
    stall = curve(t, [(0, 1.0), (0.55, 1.0), (0.8, 0.5), (1.15, 0)])
    beat(P, t, 0.24, 1.15 * stall)
    P.r("missing_link", x=20 * curve(t, [(0, 0), (0.2, 1.0, ease_out), (0.55, 1.0), (1.0, -0.3), (1.15, 0)]))
    for side, sd in SIDES.items():
        P.r(f"thigh_{side}", x=stall * (50 + 30 * math.sin(TAU * 5 * t + sd)))
        P.r(f"shin_{side}", x=-stall * (30 + 20 * math.sin(TAU * 5 * t + sd + 1)))
    P.r("jaw", x=-24 * stall)
    # the fall: 3 blocks, accelerating; the impact at 1.15 s with a bounce
    fall = curve(t, [(0, 0), (0.5, 0), (1.15, 1.0, ease_in), (1.28, 0.92, ease_out), (1.42, 1.0, ease_in)])
    end = curve(t, [(0, 0), (0.9, 0), (1.15, 1.0, ease_out)])
    P.p("missing_link", y=HANDOVER * (1 - fall))
    ground(P, "crash", fall)
    pose(P, "crash", end, skip=("rider", "rider_head"))
    P.r("missing_link", z=decay(t, 1.15, 3, 1.8, 3.0))
    sq = curve(t, [(0, 0), (1.13, 0), (1.18, 1.0, ease_out), (1.6, 0, back_out)])
    P.s("body", 1 + 0.1 * sq, 1 - 0.14 * sq, 1 + 0.06 * sq)
    P.r("hi_head", z=decay(t, 1.17, 30, 1.6, 2.6), x=decay(t, 1.2, 14, 2.0, 3.0))
    for k, b in enumerate(TAIL):
        P.r(b, x=decay(t, 1.17 + 0.05 * k, 14, 2.2, 3.0))
    for side, sd in SIDES.items():
        P.r(f"hand_{side}", z=sd * abs(decay(t, 1.2, 10, 2.5, 3.0)) + sd * abs(decay(t, 2.15, 8, 5.0, 4.0)))
    # the Rider is thrown off in an arc, tumbling, and lands on his back
    th = curve(t, [(0, 0), (1.15, 0), (1.7, 1.0, ease_out)])
    off = np.array(G["crash_rider"], float)
    P.p("rider", *(off * th + np.array([0, 30 * math.sin(math.pi * th) + 6 * th, 0])))
    P.r("rider", z=curve(t, [(0, 0), (1.15, 0), (1.45, 100, ease_out), (1.65, 70, smooth)]),
        x=-20 * math.sin(math.pi * th))
    P.r("rider_head", z=curve(t, [(0, 0), (1.6, 0), (1.85, 20, rise())]))
    P.r("rider_arm_right", x=curve(t, [(0, 0), (1.15, 0), (1.4, -150, ease_out), (1.8, -40)]))
    lie = curve(t, [(0, 0), (1.95, 0), (2.25, 1.0, rise(2.0))])
    P.r("rider_arm_left", *(np.array(LYING_SIGN) * lie))
    P.r("rider_arm_left", z=2.5 * math.sin(TAU * 3.0 * t) * lie)
    scarf(P, t, 2.8, 1.0 - end * 0.7)
    return P


def dazed(t, L=2.4):
    P = Pose()
    pose(P, "crash")
    ground(P, "crash")
    P.p("rider", *G["crash_rider"])
    ang = TAU * t / (L / 2)
    P.r("neck", x=4 * math.cos(ang), z=5 * math.sin(ang))
    P.r("hi_head", x=6 * math.cos(ang - 0.8), z=9 * math.sin(ang - 0.8))
    P.r("jaw", x=-6 * (0.5 + 0.5 * math.sin(ang - 1.2)))
    P.r("hand_right", z=decay(t, 0.9, 12, 4.0, 4.0))                  # one twitch per loop
    P.r("hand_left", z=-decay(t, 1.9, 9, 4.0, 5.0))
    P.r("tail_fan", y=8 * wave(t, L / 2, 0.4))
    P.r("rider_head", x=5 * math.cos(ang + 1.0), z=6 * math.sin(ang + 1.0))
    P.r("rider_arm_left", *LYING_SIGN)
    P.r("rider_arm_left", z=3 * wave(t, L / 3))
    P.r("rider_scarf", y=3 * wave(t, L / 2))
    P.r("body", x=1.5 * wave(t, L / 2))                 # breathing hard
    return P


def lift_off(P, t, t0, legs_only=False):
    """The jump and climb from the takeoff crouch at t0: three big beats up to HANDOVER, the takeoff pose (or only its
    legs) easing out into flight."""
    u = t - t0
    up = curve(u, [(0, 0), (0.1, 0.12, ease_out), (1.15, 1.0, ease_out)])
    ground(P, "takeoff", 1 - curve(u, [(0, 0), (0.1, 1.0, ease_out)]))
    P.p("missing_link", y=HANDOVER * up)
    legs = 1 - curve(u, [(0, 0), (0.15, 0), (0.55, 1.0)])
    rest = 1 - curve(u, [(0, 0), (0.05, 0), (0.7, 1.0)])
    for bone, r in s2.POSES["takeoff"]["rot"].items():
        leg = bone.startswith(("thigh", "shin", "foot"))
        if leg or not legs_only:
            P.r(bone, *(np.array(r, float) * (legs if leg else rest)))
    P.r("body", x=-8 * (1 - curve(u, [(0, 0), (0.1, 1.0, ease_out)])))        # out of the deep crouch
    amp = curve(u, [(0, 0.6), (0.05, 1.35), (0.9, 1.2), (1.15, 0)])
    h = 22 + HANDOVER * up                             # the shoulders' height off the floor, about
    beat(P, u, 0.42, amp, phase=-math.pi / 2, low=math.degrees(math.asin(min(1.0, (h - 4) / 86))))


def takeoff(t, L=1.8):
    P = Pose()
    if t < 0.65:                       # scramble up out of the crash, then crouch
        get_up = curve(t, [(0, 0), (0.5, 1.0, rise(1.1))])
        pose(P, "crash", 1 - get_up, skip=("rider", "rider_head"))
        pose(P, "takeoff", get_up)
        ground(P, "crash", 1 - get_up)
        ground(P, "takeoff", get_up)
        P.r("body", x=-8 * curve(t, [(0, 0), (0.45, 0), (0.62, 1.0)]))
    else:
        lift_off(P, t, 0.65)
    hop = curve(t, [(0, 0), (0.5, 1.0, ease_out)])                     # the Rider hops back on
    P.r("rider", z=70 * (1 - hop))
    P.r("rider_head", z=20 * (1 - hop))
    P.p("rider", *(np.array(G["crash_rider"], float) * (1 - hop) + np.array([0, 6 * (1 - hop) + 22 * math.sin(math.pi * hop), 0])))
    scarf(P, t, 1.8)
    return P


def spawn(t, L=2.6):
    P = Pose()
    if t < 1.45:
        ground(P, "takeoff")
        pose(P, "takeoff", skip=("body", "neck", "hi_head") + tuple(f"{p}_{s}" for p in ("wing", "forearm", "hand")
                                                                    for s in SIDES))
    # hunched under wrapped wings, a shiver, then the wings fling open
    wrap = 1 - curve(t, [(0, 0), (0.7, 0), (0.82, 1.0, ease_out)])
    wings(P, 8 * wrap, -4 * wrap, 0, sweep=75 * wrap)
    P.r("neck", x=-30 * wrap)
    P.r("hi_head", x=-25 * wrap)
    shiver = 2.5 * math.sin(TAU * 9 * t) * (0.3 < t < 0.68)
    P.r("body", z=shiver, x=shiver * 0.5)
    fling = curve(t, [(0, 0), (0.7, 0), (0.85, 1.0, rise(2.2)), (1.3, 1.0), (1.5, 0)])
    wings(P, 40 * fling, 14 * fling, 4 * fling, sweep=-18 * fling)
    P.s("body", 1 - 0.06 * fling, 1 + 0.1 * fling, 1 - 0.06 * fling)
    P.p("missing_link", y=3 * fling)
    P.r("neck", x=18 * fling)
    P.r("jaw", x=curve(t, [(0, 0), (0.82, 0), (0.88, -28, ease_out), (1.15, -28), (1.25, 0)]))
    P.r("hi_head", x=12 * fling + 3 * math.sin(TAU * 12 * t) * (0.88 < t < 1.15))
    # the Rider pops up and salutes
    ry = curve(t, [(0, -18), (0.95, -18), (1.12, 0, rise(2.0))])
    P.p("rider", y=ry)
    P.r("rider_arm_right", x=curve(t, [(0, 0), (1.08, 0), (1.32, -130, rise(1.2)), (1.5, -130), (1.75, 0)]),
        z=curve(t, [(0, 0), (1.08, 0), (1.32, 40), (1.5, 40), (1.75, 0)]))
    if t >= 1.45:
        lift_off(P, t, 1.45, legs_only=True)
    scarf(P, t, 2.6)
    return P


def clips():
    """name -> (length, loop, fn, variants shown over time)."""
    tell = lambda pic, up, down: (lambda t: ("rider_sign", f"sign_{pic}") if up <= t < down + 0.15 else ())
    low = ("ruffle", "ruffle_neck", "-loose_left", "-loose_right")
    return {
        "glide": (3.0, "loop", glide, lambda t: ()),
        "fly": (0.9, "loop", fly, lambda t: ()),
        "bank_left": (2.0, "loop", make_bank(1), lambda t: ()),
        "bank_right": (2.0, "loop", make_bank(-1), lambda t: ()),
        "bomb_run": (2.6, "once", bomb_run,
                     lambda t: tell("bomb", 0.0, 0.75)(t) + (("rider_egg",) if 1.15 <= t < 1.95 else ())),
        "swoop": (2.8, "once", swoop, tell("swoop", 0.0, 0.85)),
        "screech": (2.4, "once", screech, tell("screech", 0.0, 0.6)),
        "flinch": (0.45, "once", flinch, lambda t: ()),
        "feathers_lost": (0.9, "once", feathers_lost, lambda t: low if t >= 0.08 else ()),
        "crash": (2.8, "hold", crash, lambda t: ("rider_sign", "sign_dazed") if t >= 1.95 else ()),
        "dazed": (2.4, "loop", dazed, lambda t: low[:2] + ("rider_sign", "sign_dazed")),
        "takeoff": (1.8, "once", takeoff, lambda t: ()),
        "spawn": (2.6, "once", spawn, lambda t: ()),
    }


# ==== tracks ===========================================================================================================

def apply_pose(m, P):
    B = as2.bones_of(m)
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    for b, r in P.rot.items():
        B[b].rotation = [float(v) for v in r]


def tracks(m, length, loop, fn):
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, DT)] + [length]
    out, prev = {}, {}
    for t in times:
        P = fn(t)
        apply_pose(m, P)
        for g in m.groups:
            d = pick(np.array(g.rotation, float), np.zeros(3), prev.get(g.name))
            prev[g.name] = d
            out.setdefault(g.name, {}).setdefault("rotation", []).append((t, tuple(round(float(v), 2) for v in d)))
        for b, v in P.pos.items():
            out.setdefault(b, {}).setdefault("position", []).append((t, tuple(round(float(x), 3) for x in v)))
        for b, v in P.scale.items():
            out.setdefault(b, {}).setdefault("scale", []).append((t, tuple(round(float(x), 4) for x in v)))
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    clean = {}
    for b, ch in out.items():
        c2 = {}
        for name, keys in ch.items():
            rest = 1.0 if name == "scale" else 0.0
            # a channel only keyed at some times gets its rest value at the others
            full = dict(keys)
            keys = [(t, full.get(t, (rest,) * 3)) for t in times]
            if any(any(abs(v - rest) > (0.05 if name == "rotation" else 1e-3) for v in k[1]) for k in keys):
                if loop == "loop":
                    keys = keys[:-1] + [(keys[-1][0], keys[0][1])]
                c2[name] = [(t, v, "catmullrom") for t, v in keys]
        if c2:
            clean[b] = c2
    return clean


# ==== checks ===========================================================================================================

def posed(m, tr, t):
    mats = matrices(m, as_tracks(tr), t)
    for c in m.cubes:
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        yield c, (M @ pts)[:3].T


def hidden_at(m, shown):
    show = {s for s in shown if not s.startswith("-")}
    hide_extra = {s[1:] for s in shown if s.startswith("-")}
    out = set()
    for c in m.cubes:
        names = []
        g = c.group
        while g is not None and hasattr(g, "name"):
            names.append(g.name)
            g = g.parent
        if any(n in hide_extra for n in names) or any(n in s6.HIDDEN_BONES and n not in show for n in names):
            out.add(c)
    return out


def floor_check(m, tr, length, shown_fn, dt=0.05):
    """The lowest point over the clip, in blocks above the entity (the floor clips must not go under 0)."""
    low = 1e9
    for t in np.arange(0, length + 1e-6, dt):
        hide = hidden_at(m, shown_fn(float(t)))
        for c, pts in posed(m, tr, float(t)):
            if c not in hide:
                low = min(low, float(pts[:, 1].min()))
    return {"lowest": round(low / 16, 2)}


# ==== lit GIFs =========================================================================================================

FPS = 15
FLOOR = ("crash", "dazed", "takeoff", "spawn")
LIFT = 24                                 # flight clips drawn 1.5 blocks up (the floor clips sit on the floor)
VIEWS = {
    "hero": {"location": (14, 16, 9), "target": (0, -0.4, 3.2), "scale": 19.0},
    "front": {"location": (-6, 18, 6), "target": (0, -0.4, 3.0), "scale": 19.0},
    "side": {"location": (22, 0, 5), "target": (0, -1.0, 3.0), "scale": 20.0},
    "under": {"location": (-6, 10, 0.4), "target": (0, -0.5, 3.0), "scale": 19.0},
}
VIEW_OF = {"swoop": "side", "screech": "front", "bomb_run": "hero", "crash": "hero", "dazed": "front",
           "takeoff": "hero", "spawn": "front", "fly": "front", "bank_left": "front", "bank_right": "front",
           "feathers_lost": "under"}


def gif(m, bb, name, length, tr, shown_fn, atlas_path, view):
    tmp = OUT / "lit" / "_tmp" / name
    times = [float(t) for t in np.arange(0, length + 1e-6, 1 / FPS)]
    lift = 0 if name in FLOOR else LIFT

    def frame(it):
        i, t = it
        hide = hidden_at(m, shown_fn(t))
        boxes = [{"corners": (pts + np.array([0, lift, 0])).tolist(), "from": c.frm, "to": c.to, "glow": False,
                  "uv": bb["elements"][j]["faces"]}
                 for j, (c, pts) in enumerate(posed(m, tr, t)) if c not in hide]
        out = tmp / f"f{i:03d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes,
                                   "views": [dict(view, name="frame", player=True, res=(600, 480))],
                                   "player_at": (6.0, 4.0)}), encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return out / "frame.png"

    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(frame, enumerate(times)))
    frames = [Image.open(p).convert("RGB") for p in paths]
    pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
    path = OUT / "lit" / f"{name}.gif"
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0, disposal=2)
    strip = Image.new("RGB", (frames[0].width // 2 * 6, frames[0].height // 2))
    for k in range(6):
        fr = frames[min(len(frames) - 1, round(k * (len(frames) - 1) / 5))]
        strip.paste(fr.resize((fr.width // 2, fr.height // 2)), (k * fr.width // 2, 0))
    strip.save(OUT / "lit" / f"{name}_strip.png")
    for p in sorted(tmp.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    return path


def contact_sheet(names):
    strips = [OUT / "lit" / f"{n}_strip.png" for n in names if (OUT / "lit" / f"{n}_strip.png").exists()]
    if not strips:
        return
    w, h = Image.open(strips[0]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(strips) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Missing Link: every clip, six frames each (session 7)", font=sheet._font(26),
            fill=sheet.INK)
    for k, p in enumerate(strips):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), p.stem.replace("_strip", ""), font=sheet._font(18), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + lab))
    img.save(OUT / "sheet.png")


# ==== main =============================================================================================================

def main(argv):
    wanted = [a for a in argv if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    as2.PALETTE.update(s2.PALETTE)
    as2.PALETTE.update(s6.s4.ZONES)
    as2.PALETTE.update({k: v[4] for k, v in s6.s5.RAMP.items() if k not in as2.PALETTE})
    m, _, _ = s6.rig()
    table = s3.pose_table(m)
    G["crash"] = table["crash"][1]["missing_link"]
    G["takeoff"] = table["takeoff"][1]["missing_link"]
    G["crash_rider"] = THROWN
    all_clips = clips()
    chosen = {k: v for k, v in all_clips.items() if not wanted or k in wanted}
    built, report = {}, {}
    for name, (length, loop, fn, shown) in chosen.items():
        tr = tracks(m, length, loop, fn)
        built[name] = (length, loop, tr, shown)
        report[name] = {"length": length, "loop": loop, "largest_euler_step": jumps(tr),
                        "largest_true_step": true_jump(tr, m), **floor_check(m, tr, length, shown)}
        print(name, json.dumps(report[name]), flush=True)
        if "--floor" in argv and name in FLOOR:
            for t in np.arange(0, length + 1e-6, 0.1):
                hide = hidden_at(m, shown(float(t)))
                y, part = min((float(pts[:, 1].min()), c.group.name + "/" + c.name)
                              for c, pts in posed(m, tr, float(t)) if c not in hide)
                if y < -1:
                    print(f"   {t:.1f} s: {part} {y / 16:.2f} blocks")
    rig = json.loads((s6.OUT / f"{NAME}.bbmodel").read_text(encoding="utf-8"))
    old = json.loads((OUT / f"{NAME}.bbmodel").read_text(encoding="utf-8")) if (OUT / f"{NAME}.bbmodel").exists() \
        and wanted else None
    anims = [a for a in (old or {}).get("animations", []) if a["name"] not in built]
    for name, (length, loop, tr, _) in built.items():
        anims += animations(NAME, {name: (length, loop, {"m": tr})}, "m")
    order = list(all_clips)
    anims.sort(key=lambda a: order.index(a["name"]) if a["name"] in order else 99)
    rig["animations"] = anims
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(rig, separators=(",", ":")) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    rp = OUT / "report.json"
    full = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() and wanted else {}
    full.update(report)
    rp.write_text(json.dumps(full, indent=1) + "\n", encoding="utf-8")
    if "--gifs" in argv:
        atlas_path = s6.OUT / f"{NAME}.png"
        for name, (length, loop, tr, shown) in built.items():
            view = VIEWS[VIEW_OF.get(name, "hero")]
            print("gif", gif(m, rig, name, length, tr, shown, atlas_path, view), flush=True)
        contact_sheet(list(all_clips))


if __name__ == "__main__":
    main(sys.argv[1:])
