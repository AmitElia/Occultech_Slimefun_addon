"""Gallus, the Broiler (model 3 of 4), session 7: animation (plan: docs/art/bosses/gallus/ancestor/plan.md).

Authored as motion, with model 1's toolkit (ancestor_s7.py: eased curves per channel, damped springs, decays):
- **A strongman's waddle.** Each step rolls the whole barrel over the planted foot; the free foot swings up and forward,
  the body dips and squashes a touch as it lands; the head bobs the way a chicken's does (held, then snapped forward);
  the tail and the Rider follow a beat late.
- **On the floor, every frame.** Session 2's poses are added on as weighted offsets from the bones' rest turns. After
  each frame is posed, the whole bird is set on the floor (its lowest point at 0), so crouches, squats and the
  belly-flop never sink in or float; the hop and the spawn's drop add height on top.
- **The joke is in the timing.** The Rider waves his sign out to the side before each attack, pinches his nose at the
  egg, is bounced off by the belly-flop and thrown off by the sit-down, and holds the dazed sign up from the floor.

| Clip | Length | What happens |
|---|---|---|
| idle | 3.2 s loop | Breathing, chest heaving; the head jerks to look round; a cluck; a tail flick; the Rider looks about, hat waving. |
| waddle | 1.1 s loop | Two steps: the barrel rolls over each planted foot, the head bobs, the tail swings, the Rider sways. |
| charge | 0.7 s loop | Head down, wings swept back, big pounding strides; the Rider holds his hat on. |
| flex | 2.4 s once | The taunt: a crouch, then a double-biceps pop with the chest swelling, two pumps and a crow; the Rider yee-haws. |
| slap | 1.8 s once | The slap sign; the wing drawn back high, trembling; the swat across the front (1.05 s); follow-through, recover. |
| belly_flop | 2.6 s once | The flop sign; a crouch, a flapping hop 2 blocks up, the dive and the splat (1.45 s); the Rider bounced off and back. |
| lay_egg | 2.8 s once | The egg sign; a squat, straining and trembling; the egg pops out (1.85 s); relief; the Rider pinches his nose. |
| flinch | 0.45 s once | A hit: a jolt back, the head snapping aside, the wings jerking. |
| feathers_lost | 0.9 s once | The low-health hit: a bigger jolt and a shudder; the ruffles show and the tail is plucked (from 0.08 s). |
| winded | 1.8 s hold | The damage window starts: a stagger, then it sits down hard (0.75 s), bounces; the Rider is thrown to the floor. |
| dazed | 2.4 s loop | Sat down: the head lolling in circles, a foot twitching, puffing; the Rider dizzy with the dazed sign up. |
| get_up | 1.6 s once | Rocks, heaves itself up, shakes off; the Rider hops back on. |
| spawn | 2.8 s once | Drops in from 3 blocks, lands in a deep crouch, rises into a flex and crows. |

Run from tools/art after broiler_s6.py: python bosses/broiler_s7.py [clip ...] [--server] [--gifs]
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
from bosses import broiler_s6 as s6  # noqa: E402  (first: it sets up the painters and the tell hold)
from bosses import ancestor_s7 as a7  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, jumps, true_jump  # noqa: E402
from bosses import ancestor_s2 as as2  # noqa: E402
from bosses import broiler_s2 as s2, broiler_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s7_animation"
NAME = s6.NAME
DT = 1 / 30
TAU = a7.TAU
curve, smooth, ease_in, ease_out, back_out, rise, decay = (
    a7.curve, a7.smooth, a7.ease_in, a7.ease_out, a7.back_out, a7.rise, a7.decay)
Spring = a7.Spring
SIDE = {"left": -1, "right": 1}
HOLD_ARM = np.array(s2.POSES["slap_tell"]["rot"]["rider_arm_left"], float)     # session 6's side-on sign hold
HOLD_SIGN = np.array(s2.POSES["slap_tell"]["rot"]["rider_sign"], float)
DROP = 48.0                              # texels: the spawn drops in from 3 blocks
G = {}                                   # from the rig's pose table: the flop's z shift
DEFAULT_HIDDEN = set(s6.HIDDEN_BONES) | {"rider_hat_worn", "laid_egg"}


def wave(t, period, phase=0.0):
    return math.sin(TAU * t / period - phase)


def bump(t, t0, t1):
    """0 -> 1 -> 0 between t0 and t1, smooth."""
    if t <= t0 or t >= t1:
        return 0.0
    return math.sin(math.pi * (t - t0) / (t1 - t0)) ** 2


class Pose(a7.Pose):
    def __init__(self):
        super().__init__()
        self.air = 0.0                   # height above the floor for the whole bird (the hop, the drop)
        self.grounded = True
        self.floor = {}                  # loose part -> "min" (never under the floor) or "on" (resting on it)

    def add(self, spec, w=1.0, skip=()):
        for bone, r in spec.items():
            if bone not in skip:
                self.r(bone, *(np.array(r, float) * w))
        return self


def key(P, name, w=1.0, skip=()):
    """A session 2 key pose's rotations and scale keys, weighted."""
    P.add(s2.POSES[name].get("rot", {}), w, skip)
    for bone, s in s2.POSES[name].get("scale", {}).items():
        if bone not in skip:
            P.s(bone, *(1 + (np.array(s, float) - 1) * w))


def wings(P, up, fore=0.0, swing=0.0, sides=(-1, 1)):
    P.add(s2.wings(up, fore, swing, sides))


SIDE_N = {-1: "left", 1: "right"}


def plant(P, sd, thigh, shin, toe=0.0):
    """One leg; the foot is turned back flat against the parents' pitch (root + body), plus `toe` (curl). Call after
    the root and body pitch are set."""
    side = SIDE_N[sd]
    pitch = P.rot.get("broiler", np.zeros(3))[0] + P.rot.get("body", np.zeros(3))[0]
    P.r(f"thigh_{side}", x=thigh)
    P.r(f"shin_{side}", x=shin)
    P.r(f"foot_{side}", x=-(thigh + shin + pitch) + toe)


SIT = (-84.0, 124.0)                     # the roosting sit: drumstick folded back, shank flat, hocks on the floor
SQUAT = (-58.0, 86.0)                    # the egg squat and the landing crouch


def both(P, th, sh, toe=0.0):
    plant(P, -1, th, sh, toe)
    plant(P, 1, th, sh, toe)


def gait(t, L, stride=16.0, lift=40.0, absorb=1.0, duty=0.56):
    """Leg angles of a heavy walk, per side (thigh, shin, toe). Swing: the hock folds, the toes curl, the leg reaches
    forward. Stance: the leg sweeps back under the body, giving a little at the knee just after the foot lands."""
    sw = 1 - duty
    out = {}
    for sd in (-1, 1):
        ph = (t / L + (0.0 if sd > 0 else 0.5)) % 1.0
        if ph < sw:
            u = ph / sw
            out[sd] = (-stride + 2 * stride * smooth(u), -lift * math.sin(math.pi * u),
                       0.6 * lift * math.sin(math.pi * u) ** 2)
        else:
            v = (ph - sw) / duty
            give = absorb * math.exp(-((v - 0.14) / 0.12) ** 2)
            out[sd] = (stride - 2 * stride * v - 7 * give, 13 * give, 0.0)
    return out


def sign_arm(P, t, up, down):
    """The Rider holds the sign out to his left (session 6's hold), from `up` to `down`."""
    w = curve(t, [(0, 0), (up, 0), (up + 0.28, 1.0, smooth), (down, 1.0), (down + 0.2, 0, smooth)])
    P.r("rider_arm_left", *(HOLD_ARM * w))
    P.r("rider_sign", *(HOLD_SIGN * w))
    P.r("rider_arm_left", z=3 * math.sin(TAU * 2.5 * t) * w)
    P.r("rider_head", y=-12 * w)
    return w


def breathe(P, t, rate=3.2, depth=1.0):
    b = wave(t, rate)
    P.s("chest", 1 + 0.016 * depth * b, 1 + 0.02 * depth * b, 1 + 0.016 * depth * b)
    P.r("chest", x=-1.2 * depth * b)
    P.r("neck", x=1.0 * depth * wave(t, rate, 0.5))
    P.r("tail", x=-1.2 * depth * wave(t, rate, 0.9))
    P.r("rider", x=0.8 * depth * wave(t, rate, 1.2))


_SPR = {}


def spring(name, fn, length, freq=2.0, zeta=0.35):
    """A damped spring following fn over the clip (cached per name): a lagging, overshooting copy."""
    if name not in _SPR:
        _SPR[name] = Spring(fn, length + 0.5, freq, zeta)
    return _SPR[name]


def lag(name, fn, length, t, freq=2.0, zeta=0.35):
    """How far a loose part (the Rider, the tail) is left behind by fn: spring(fn) - fn."""
    return spring(name, fn, length, freq, zeta)(t) - fn(t)


def head_look(t, keys):
    """A chicken's head: held still, then snapped to the next look in 0.08 s (keys: (time, yaw, tilt))."""
    yaw = [(0, keys[0][1])]
    tilt = [(0, keys[0][2])]
    for (t0, y0, z0), (t1, y1, z1) in zip(keys, keys[1:]):
        yaw += [(t1 - 0.08, y0), (t1, y1, smooth)]
        tilt += [(t1 - 0.08, z0), (t1, z1, smooth)]
    return curve(t, yaw), curve(t, tilt)


def shake_out(P, t, t0, t1, amp=1.0):
    """The chicken's whole-body shake: a fast twist that runs from the body out to the head and tail, feathers
    fluffed."""
    k = bump(t, t0, t1) * amp
    P.r("body", z=9 * math.sin(TAU * 7 * t) * k)
    for side in ("left", "right"):                                    # the feet stay planted
        P.r(f"thigh_{side}", z=-9 * math.sin(TAU * 7 * t) * k)
    P.r("neck", z=-6 * math.sin(TAU * 7 * t - 0.6) * k)
    P.r("br_head", z=-5 * math.sin(TAU * 7 * t - 1.2) * k)
    P.r("tail", z=-10 * math.sin(TAU * 7 * t - 0.9) * k)
    P.s("body", 1 + 0.04 * k, 1 + 0.02 * k, 1 + 0.04 * k)
    P.r("rider", z=-4 * math.sin(TAU * 7 * t - 1.6) * k)


# ==== the clips ========================================================================================================

def idle(t, L=4.0):
    """Standing, the weight drifting from foot to foot, breathing; the head snaps from look to look; the Rider
    idles."""
    P = Pose()
    w = wave(t, L)                                                    # > 0: the weight on the left foot
    P.r("broiler", z=1.8 * w)
    P.r("body", z=1.2 * wave(t, L, 0.5))
    breathe(P, t, L / 2)
    yaw, tilt = head_look(t, [(0, 0, 0), (0.7, 14, 0), (1.7, -10, 4), (2.7, 2, -9), (3.5, 0, 0), (4.0, 0, 0)])
    P.r("br_head", y=yaw, z=tilt)
    P.r("neck", y=0.3 * curve(t, [(0, 0), (0.6, 0), (0.95, 14, smooth), (1.6, 14), (1.95, -10, smooth),
                                  (2.6, -10), (3.0, 2, smooth), (3.4, 2), (3.8, 0, smooth)]))
    P.r("jaw", x=-10 * bump(t, 2.15, 2.3) - 8 * bump(t, 2.32, 2.45))           # a soft cluck
    P.r("tail", y=decay(t, 1.25, 7, 3.2, 3.5), z=decay(t, 1.27, 3, 3.2, 3.5))   # a tail flick
    wings(P, 2 * wave(t, L / 2, 0.4))
    for sd in (-1, 1):                                                # the unweighted leg relaxes a little
        free = 0.5 + 0.5 * sd * w
        plant(P, sd, -5 * free, 8 * free)
    P.r("rider_head", y=curve(t, [(0, 0), (0.9, 0), (1.5, -24, smooth), (2.3, -24), (2.9, 12, smooth), (3.5, 12),
                                  (4.0, 0, smooth)]), x=1.5 * wave(t, L / 2, 1.0))
    P.r("rider", z=-1.2 * w)
    P.r("rider_arm_right", z=2 * wave(t, L / 2, 1.4))
    return P


def walk(P, t, L, stride, lift, roll, yaw, pitch=0.0):
    sR = math.sin(TAU * t / L)                                       # > 0 while the right foot is up
    P.r("broiler", x=pitch, z=roll * sR, y=-yaw * sR)
    land = math.cos(TAU * t / L) ** 2                                 # 1 at each foot strike
    P.s("body", 1 + 0.025 * land ** 4, 1 - 0.035 * land ** 4, 1 + 0.025 * land ** 4)
    for sd, (th, sh, toe) in gait(t, L, stride, lift).items():
        plant(P, sd, th, sh, toe)
    lagged = lambda k: math.sin(TAU * (t / L - k))                   # noqa: E731
    P.r("tail", z=-0.9 * roll * lagged(0.12), y=0.5 * yaw * lagged(0.2))
    P.r("wing_left", z=-0.3 * roll * lagged(0.1))
    P.r("wing_right", z=-0.3 * roll * lagged(0.1))
    P.r("rider", z=-0.6 * roll * lagged(0.16), x=-1.5 * land)
    P.r("rider_head", z=0.5 * roll * lagged(0.05))
    return sR, land


def chicken_bob(P, t, L, amount=1.0):
    """Held still, then thrust forward: once per step."""
    ph = (2 * t / L) % 1.0
    bob = curve(ph, [(0, 0), (0.6, 1.0, ease_in), (0.72, -0.35, ease_out), (1.0, 0, smooth)])
    P.r("neck", x=-8 * bob * amount)
    P.r("br_head", x=8 * bob * amount)


def waddle(t, L=1.2):
    P = Pose()
    sR, land = walk(P, t, L, 15, 36, 6.5, 4)
    chicken_bob(P, t, L)
    P.r("neck", z=-4 * sR)
    P.r("br_head", z=-3 * sR)
    breathe(P, t, L, 0.5)
    return P


def charge(t, L=0.72):
    P = Pose()
    key(P, "charge", skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in SIDE) + ("broiler",))
    sR, land = walk(P, t, L, 24, 48, 5, 3, pitch=-24)
    P.r("broiler", x=-3 * land)
    chicken_bob(P, t, L, 0.6)
    w2 = math.sin(2 * TAU * t / L)
    wings(P, 6 * math.sin(2 * TAU * t / L - 0.9), 8 * math.sin(2 * TAU * t / L - 1.5))
    P.r("tail", x=6 * math.sin(2 * TAU * t / L - 1.2))
    P.r("rider", x=5 * math.sin(2 * TAU * t / L - 1.6))
    P.r("rider_head", x=-3 * math.sin(2 * TAU * t / L - 2.0))
    P.r("jaw", x=-4 * (0.5 + 0.5 * w2))
    return P


FLEX_L = 2.6


def flex_moves(P, t, t0, dip=True):
    """From the akimbo stance: a gathering dip, the rise into the double-biceps with the chest filling, two squeezes,
    a crow, and the release (the upper wings come down first, then the hands go back to the hips)."""
    u = t - t0
    d = curve(u, [(0, 0), (0.32, 1.0, smooth), (0.62, 0, smooth)]) if dip else 0.0
    up = curve(u, [(0, 0), (0.3, 0), (0.78, 1.0, smooth), (1.95, 1.0), (2.35, 0, smooth)])
    fore = curve(u, [(0, 0), (0.26, 0), (0.62, 1.0, smooth), (2.15, 1.0), (2.55, 0, smooth)])
    sq = bump(u, 0.9, 1.2) + bump(u, 1.3, 1.62)
    wings(P, 120 * up - 10 * d - 6 * sq, 150 * fore + 12 * sq)
    tremble = up * fore * (0.85 < u < 1.9)
    P.r("forearm_left", z=1.2 * math.sin(TAU * 11 * t) * tremble)
    P.r("forearm_right", z=-1.2 * math.sin(TAU * 11 * t + 1) * tremble)
    full = curve(u, [(0, 0), (0.35, 0), (0.8, 1.0, smooth), (1.95, 1.0), (2.45, -0.3, smooth), (2.6, 0, smooth)])
    P.s("chest", 1 + 0.05 * full + 0.025 * sq, 1 + 0.05 * full + 0.02 * sq, 1 + 0.05 * full + 0.025 * sq)
    P.r("chest", x=-5 * full)
    P.r("body", x=3 * sq - 2 * d)
    P.r("neck", x=6 * full)
    crow = curve(u, [(0, 0), (1.42, 0), (1.55, 1.0, smooth), (1.88, 1.0), (2.02, 0, smooth)])
    P.r("neck", x=-10 * crow)
    P.r("br_head", x=4 * full + 20 * crow)
    P.r("jaw", x=-8 * full - 24 * crow - 3 * math.sin(TAU * 12 * t) * crow)
    both(P, -22 * d, 32 * d)
    # the Rider: leans back as it rises, pumps his fist (hat in hand) on the second squeeze
    P.r("rider", x=4 * full - 3 * d)
    pump = curve(u, [(0, 0), (1.25, 0), (1.42, 1.0, smooth), (1.75, 1.0), (2.1, 0, smooth)])
    P.r("rider_arm_right", x=-130 * pump + 14 * bump(u, 1.42, 1.62), z=10 * pump)
    P.r("rider_head", x=-6 * pump)
    return up


def flex(t, L=FLEX_L):
    P = Pose()
    flex_moves(P, t, 0.0)
    breathe(P, t, 2.6, 0.4)
    return P


SLAP_L = 1.9


def _slap_w(t):
    tell = curve(t, [(0, 0), (0.12, 0), (0.72, 1.0, smooth), (0.9, 1.0), (1.02, 0, ease_in)])
    swat = curve(t, [(0, 0), (0.9, 0), (1.04, 1.0, ease_in), (1.3, 1.0), (1.85, 0, smooth)])
    return tell, swat


def slap(t, L=SLAP_L):
    """The wind-up loads the left leg and twists the body away; the swat is led by the hips, the wing follows and
    the hand whips through last; the weight lands on the right leg."""
    P = Pose()
    sign_arm(P, t, 0.0, 0.85)
    tell, swat = _slap_w(t)
    body_y = lambda s: 18 * _slap_w(s)[0] - 26 * _slap_w(s)[1]       # noqa: E731
    P.r("body", y=body_y(t))
    P.r("neck", y=-24 * tell + 16 * swat)
    P.r("br_head", y=-10 * tell + 10 * swat)
    P.r("jaw", x=-20 * swat * curve(t, [(0, 1), (1.3, 1), (1.6, 0)]))
    up_t = lambda s: 110 * _slap_w(s)[0] + 80 * _slap_w(s)[1]        # noqa: E731
    sw_t = lambda s: 40 * _slap_w(s)[0] - 60 * _slap_w(s)[1]         # noqa: E731
    fo_t = lambda s: 60 * _slap_w(s)[0] + 90 * _slap_w(s)[1]         # noqa: E731
    up = spring("slap_up", up_t, L, 4.5, 0.55)(t)
    sw = spring("slap_sw", sw_t, L, 4.0, 0.45)(t)
    fo = spring("slap_fo", fo_t, L, 3.2, 0.3)(t)                       # the hand lags and whips through
    wings(P, up, fo, sw, (1,))
    wings(P, 20 * swat - 6 * tell, 0, 0, (-1,))
    P.r("wing_right", z=1.5 * math.sin(TAU * 9 * t) * bump(t, 0.6, 0.95))
    weight = curve(t, [(0, 0), (0.15, 0), (0.7, 1.0, smooth), (0.92, 1.0), (1.06, -1.0, smooth), (1.35, -1.0),
                       (1.85, 0, smooth)])                            # +1 on the left foot, -1 on the right
    P.r("broiler", z=4 * weight)
    P.r("tail", y=lag("slap_tail", body_y, L, t, 2.2, 0.35) * 0.8)
    coil = curve(t, [(0, 0), (0.15, 0), (0.7, 1.0, smooth), (0.95, 1.0), (1.1, 0.6), (1.85, 0, smooth)])
    for sd in (-1, 1):
        load = 0.5 + 0.5 * (-sd) * weight
        plant(P, sd, -16 * coil * load, 24 * coil * load)
    # the Rider holds on: thrown about by the twist, a beat late
    P.r("rider", y=-0.7 * lag("slap_rider", body_y, L, t, 1.8, 0.4), z=-1.6 * weight)
    P.r("rider_head", y=-0.5 * lag("slap_rhead", body_y, L, t, 1.5, 0.45))
    return P


FLOP_L = 2.8
T_OFF, T_LAND = 0.94, 1.5


def _flop_pitch(t):
    return curve(t, [(0, 0), (0.55, 0), (0.86, -10, smooth), (T_OFF, 6, smooth), (1.18, 4), (T_LAND, -72, ease_in),
                     (2.12, -72), (2.62, 0, smooth)])


def belly_flop(t, L=FLOP_L):
    """A deep crouch with the wings swung back, a jump driven by the wings, a ballistic arc pitching over onto the
    belly, the splat (1.5 s) with the whole mass jiggling, a beat flat, then it pushes itself back up."""
    P = Pose()
    sign_arm(P, t, 0.0, 0.8)
    pitch = _flop_pitch(t)
    P.r("broiler", x=pitch)
    crouch = curve(t, [(0, 0), (0.5, 0), (0.82, 1.0, smooth), (T_OFF, 0, smooth)])
    if T_OFF < t < T_LAND:
        f = (t - T_OFF) / (T_LAND - T_OFF)
        P.air = 4 * s2.LIFT * f * (1 - f)                             # a ballistic arc, 2 blocks at the top
        P.p("broiler", z=G["flop_z"] * smooth(f))
    elif t >= T_LAND:
        P.p("broiler", z=G["flop_z"] * curve(t, [(0, 1.0), (2.12, 1.0), (2.62, 0, smooth)]))
    hop = curve(t, [(0, 0), (0.8, 0), (T_OFF + 0.04, 1.0, smooth), (1.2, 1.0), (T_LAND - 0.04, 0.3, smooth),
                    (T_LAND + 0.1, 0)])
    flat_w = curve(t, [(0, 0), (1.15, 0), (T_LAND, 1.0, ease_in), (2.12, 1.0), (2.62, 0, smooth)])
    # wings: swung back in the crouch, beating up into the jump, flung forward for the landing, pushing up after
    wings(P, -24 * crouch + 105 * hop + 70 * flat_w, -10 * crouch + 90 * hop + 70 * flat_w, 30 * crouch)
    for sd in (-1, 1):
        P.r(f"wing_{SIDE_N[sd]}", z=sd * 18 * math.sin(TAU * 5 * (t - T_OFF)) * bump(t, T_OFF, T_LAND - 0.08))
    push = bump(t, 2.05, 2.6)
    wings(P, -30 * push, -40 * push)
    P.r("neck", x=-8 * crouch + 12 * hop + 34 * flat_w)
    P.r("br_head", x=-6 * crouch + 40 * flat_w)
    P.r("jaw", x=-26 * hop - 24 * flat_w * curve(t, [(0, 1), (2.0, 1), (2.3, 0)]))
    P.r("tail", x=8 * crouch - 14 * hop - 70 * flat_w)
    # legs: deep crouch, extended at take-off, tucked in the air, trailing back on the belly
    if t < T_OFF:
        both(P, -62 * crouch, 92 * crouch)
    else:
        tuck = hop * curve(t, [(0, 0), (T_OFF, 0), (T_OFF + 0.14, 1.0, smooth)])
        P.r("thigh_left", x=20 * tuck - 50 * flat_w)
        P.r("shin_left", x=-30 * tuck + 40 * flat_w)
        P.r("foot_left", x=30 * tuck + 40 * flat_w)
        P.r("thigh_right", x=14 * tuck - 60 * flat_w)
        P.r("shin_right", x=-24 * tuck + 50 * flat_w)
        P.r("foot_right", x=30 * tuck + 40 * flat_w)
    # the splat: a squash that rings out through the whole body
    ring = decay(t, T_LAND, 1.0, 3.2, 3.2) if t >= T_LAND else 0.0
    P.s("body", 1 + 0.2 * flat_w + 0.08 * ring, 1 + 0.08 * flat_w - 0.06 * ring, 1 - 0.3 * flat_w - 0.06 * ring)
    P.r("tail", x=decay(t, T_LAND, 14, 2.8, 3.0))
    P.r("br_head", z=decay(t, T_LAND + 0.02, 10, 2.5, 3.0))
    for sd in (-1, 1):
        P.r(f"forearm_{SIDE_N[sd]}", z=sd * decay(t, T_LAND + 0.02, 14, 3.0, 3.0))
    # the Rider rides the jump, is bounced up off the saddle at the splat and comes back down, leaning into the reins
    P.r("rider", x=-pitch * 0.25 - 10 * flat_w)
    P.r("rider", x=-0.6 * lag("flop_r", _flop_pitch, L, t, 2.0, 0.4))
    jolt = curve(t, [(0, 0), (T_LAND, 0), (T_LAND + 0.14, 1.0, ease_out), (T_LAND + 0.32, 0, ease_in)])
    P.p("rider", y=12 * jolt - 4 * crouch)
    P.r("rider_arm_right", x=-50 * flat_w - 30 * jolt)
    P.r("rider_head", x=decay(t, T_LAND + 0.32, 10, 3.0, 4.0))
    return P


EGG_L = 3.0


def _pushes(t):
    return bump(t, 1.1, 1.4) + bump(t, 1.42, 1.7) + 1.3 * bump(t, 1.72, 1.92)


def lay_egg(t, L=EGG_L):
    """It settles into a squat, tail up; strains in three pushes, trembling; the egg drops (1.9 s); it sighs and
    stands. The Rider leans away and looks back down at the egg."""
    P = Pose()
    sign_arm(P, t, 0.0, 0.8)
    sq = curve(t, [(0, 0), (0.4, 0), (1.05, 1.0, smooth), (2.4, 1.0), (2.95, 0, smooth)])
    pushes = _pushes(t)
    strain = curve(t, [(0, 0), (1.05, 0), (1.15, 1.0), (1.88, 1.0), (1.93, 0, ease_out)])
    relief = curve(t, [(0, 0), (1.92, 0), (2.25, 1.0, smooth), (2.6, 0.4)])
    P.r("body", x=10 * sq + 4 * pushes - 5 * relief, z=1.6 * math.sin(TAU * 9 * t) * strain * (0.4 + 0.6 * pushes))
    P.r("tail", x=-30 * sq + decay(t, 1.9, 12, 3.0, 3.0))
    P.r("neck", x=-8 * sq)
    wings(P, 10 * sq, 8 * sq)
    P.s("body", 1 + 0.025 * pushes, 1 - 0.03 * pushes, 1 + 0.025 * pushes)
    P.r("br_head", x=-6 * pushes, z=1.2 * math.sin(TAU * 13 * t) * strain + decay(t, 2.3, 9, 4.0, 3.0))
    P.r("jaw", x=-6 * strain + curve(t, [(0, 0), (1.9, 0), (1.96, -22, ease_out), (2.2, -22), (2.45, 0, smooth)]))
    pop = 0.0 if t < 1.9 else spring("egg_pop", lambda s: 1.0 if s >= 1.9 else 0.3, L, 4.0, 0.35)(t)
    P.s("laid_egg", 0.3 + 0.7 * pop, 0.3 + 0.7 * pop, 0.3 + 0.7 * pop)
    P.floor["laid_egg"] = "on"
    P.s("chest", 1 - 0.03 * relief, 1 - 0.02 * relief, 1 - 0.03 * relief)        # the long exhale
    both(P, SQUAT[0] * sq, SQUAT[1] * sq)
    # the Rider: leans away from the smell, then looks back and down at the egg
    away = curve(t, [(0, 0), (1.1, 0), (1.5, 1.0, smooth), (2.0, 1.0), (2.3, 0.4, smooth)])
    P.r("rider", x=-8 * away + lag("egg_r", lambda s: 4 * _pushes(s), L, t, 2.0, 0.4), z=6 * away)
    P.r("rider_head", y=curve(t, [(0, 0), (1.95, 0), (2.25, 40, smooth), (2.7, 40), (3.0, 0, smooth)]),
        x=curve(t, [(0, 0), (1.95, 0), (2.25, 20, smooth), (2.7, 20), (3.0, 0, smooth)]) - 6 * away)
    P.r("rider_arm_right", x=-20 * away)
    return P


def _flinch_j(t):
    return curve(t, [(0, 0), (0.05, 1.0, ease_out), (0.5, 0, smooth)])


def flinch(t, L=0.5):
    P = Pose()
    j = _flinch_j(t)
    P.r("broiler", x=5 * j)
    P.r("neck", x=8 * j)
    P.r("br_head", y=-14 * j, z=6 * j)
    P.r("jaw", x=-12 * j)
    wings(P, 10 * j, 8 * decay(t, 0.03, 1.0, 3.0, 4.0))
    P.r("tail", x=-6 * curve(t - 0.03, [(0, 0), (0.1, 1.0, ease_out), (0.47, 0, smooth)]))
    both(P, -10 * j, 15 * j)
    P.r("rider", x=-0.6 * lag("flinch_r", lambda s: 5 * _flinch_j(s), L, t, 2.5, 0.4))
    P.r("rider_head", x=decay(t, 0.05, 8, 4.0, 5.0))
    return P


def feathers_lost(t, L=1.0):
    """A bigger hit, then a full-body shake that throws the loose feathers out."""
    P = flinch(min(t, 0.5))
    shake_out(P, t, 0.18, 0.8)
    return P


RIDER_DOWN = (-96.0, -150.0, -34.0)      # where the thrown Rider sits: front left of the bird (the floor solve sets
                                         # his height)
SLUMP = (-22.0, 46.0)                    # the sat bird's wings (up, fore): hanging open, the tips near the floor


def winded(t, L=2.0):
    """A hit knocks it back a step, the knees go, and it drops heavily onto its hocks; the jolt pitches the Rider off
    the left side onto the floor, where he puts the dazed sign up."""
    P = Pose()
    jolt = curve(t, [(0, 0), (0.06, 1.0, ease_out), (0.4, 0.3, smooth), (0.6, 0, smooth)])
    P.r("broiler", x=7 * jolt, z=-3 * bump(t, 0.1, 0.6))
    P.r("br_head", x=14 * jolt, y=-10 * jolt)
    wings(P, 26 * jolt, 18 * jolt)
    stp = curve(t, [(0, 0), (0.12, 0), (0.42, 1.0, smooth)])          # a step back with the right foot
    lift = bump(t, 0.12, 0.42)
    fall = curve(t, [(0, 0), (0.5, 0), (0.98, 1.0, ease_in)])         # the knees go: gravity, not easing
    plant(P, -1, SIT[0] * fall - 6 * jolt, SIT[1] * fall + 10 * jolt)
    plant(P, 1, SIT[0] * fall - 18 * stp * (1 - fall), SIT[1] * fall - 30 * lift, 20 * lift)
    land = decay(t, 0.98, 1.0, 2.6, 3.2) if t >= 0.98 else 0.0
    P.s("body", 1 + 0.07 * land, 1 - 0.08 * land, 1 + 0.07 * land)
    wings(P, SLUMP[0] * fall, SLUMP[1] * fall)
    droop = curve(t, [(0, 0), (0.9, 0), (1.5, 1.0, smooth)])
    P.r("neck", x=-22 * droop + 10 * fall * (1 - droop))
    P.r("br_head", x=-14 * droop, z=decay(t, 1.0, 10, 1.6, 2.2))
    P.r("tail", x=12 * fall + decay(t, 0.98, 12, 2.6, 3.0))
    P.r("jaw", x=-10 * droop)
    b = wave(t, 0.9) * droop
    P.s("chest", 1 + 0.035 * b, 1 + 0.04 * b, 1 + 0.035 * b)
    for sd in (-1, 1):
        P.r(f"forearm_{SIDE_N[sd]}", z=sd * decay(t, 1.0, 10, 2.6, 3.0))
    # the Rider: thrown forward by the hit, then pitched off the left side as it drops
    P.r("rider", x=-12 * jolt)
    off = curve(t, [(0, 0), (0.85, 0), (1.3, 1.0, ease_in)])
    arc = math.sin(math.pi * off) * 12
    P.p("rider", RIDER_DOWN[0] * off, RIDER_DOWN[1] * off + arc, RIDER_DOWN[2] * off)
    P.r("rider", z=26 * math.sin(math.pi * off), x=8 * curve(t, [(0, 0), (1.3, 0), (1.45, 1.0, smooth)]))
    flail = bump(t, 0.82, 1.45)
    P.r("rider_arm_right", x=-70 * flail, z=40 * flail)
    P.r("rider_head", x=decay(t, 1.3, 10, 2.5, 3.5) if t >= 1.3 else 0.0)
    if off > 0:
        P.floor["rider"] = "on" if off >= 1.0 else "min"
    sign_arm(P, t, 1.5, 99)
    return P


def dazed(t, L=2.4):
    """Sat down and done in: the head hangs and sways, the chest heaves; the Rider sits on the floor, dizzy, the sign
    up."""
    P = Pose()
    both(P, *SIT)
    wings(P, *SLUMP)
    ang = TAU * t / L
    P.r("neck", x=-22 + 2 * math.sin(2 * ang), z=5 * math.sin(ang))
    P.r("br_head", x=-14 + 3 * math.sin(2 * ang - 0.7), z=7 * math.sin(ang - 0.7))
    P.r("tail", x=12, y=3 * math.sin(ang - 1.0))
    P.r("jaw", x=-10)
    b = wave(t, L / 3)
    P.s("chest", 1 + 0.035 * b, 1 + 0.04 * b, 1 + 0.035 * b)
    P.r("body", x=-1.5 * b)
    P.p("rider", *RIDER_DOWN)
    P.r("rider", x=8, z=3 * math.sin(ang + 1.2))
    P.r("rider_head", z=6 * math.sin(ang + 0.6), x=3 * math.sin(2 * ang), y=-12)
    P.r("rider_arm_left", *HOLD_ARM)
    P.r("rider_sign", *HOLD_SIGN)
    P.r("rider_arm_left", z=3 * math.sin(2 * ang))
    P.floor["rider"] = "on"
    return P


def get_up(t, L=1.9):
    """It gathers itself, rocks forward onto the wings, heaves up one leg then the other and shakes its feathers
    out; the Rider gets up and jumps back into the saddle."""
    P = Pose()
    gather = curve(t, [(0, 0), (0.3, 1.0, smooth), (0.6, 0, smooth)])
    rock = curve(t, [(0, 0), (0.25, 0), (0.55, 1.0, smooth), (1.0, 0, smooth)])
    rise_l = curve(t, [(0, 0), (0.45, 0), (1.0, 1.0, smooth)])
    rise_r = curve(t, [(0, 0), (0.58, 0), (1.12, 1.0, smooth)])
    P.r("broiler", x=-9 * rock)
    plant(P, -1, SIT[0] * (1 - rise_l), SIT[1] * (1 - rise_l))
    plant(P, 1, SIT[0] * (1 - rise_r), SIT[1] * (1 - rise_r))
    sitw = 1 - 0.5 * (rise_l + rise_r)
    wings(P, SLUMP[0] * sitw - 16 * rock, SLUMP[1] * sitw - 10 * rock)
    lifted = curve(t, [(0, 0), (0.1, 0), (0.5, 1.0, smooth)])
    P.r("neck", x=-22 * (1 - lifted) + 8 * gather)
    P.r("br_head", x=-14 * (1 - lifted))
    P.r("jaw", x=-10 * (1 - lifted))
    P.r("tail", x=12 * sitw)
    P.s("chest", 1 + 0.04 * gather, 1 + 0.05 * gather, 1 + 0.04 * gather)
    shake_out(P, t, 1.18, 1.72)
    # the Rider: stands, then one jump back up into the saddle
    back = curve(t, [(0, 0), (0.45, 0), (0.95, 1.0, smooth)])
    off = 1 - back
    arc = 26 * math.sin(math.pi * back)
    P.p("rider", RIDER_DOWN[0] * off, RIDER_DOWN[1] * off + arc, RIDER_DOWN[2] * off)
    P.r("rider", x=8 * off - 10 * bump(t, 0.4, 0.6), z=-14 * math.sin(math.pi * back))
    P.r("rider_arm_right", x=-60 * math.sin(math.pi * back))
    P.r("rider_arm_left", x=-40 * math.sin(math.pi * back))
    if back < 1:
        P.floor["rider"] = "on" if back <= 0 else "min"
    return P


def spawn(t, L=3.0):
    """It drops in from 3 blocks, wings braking, lands in a deep crouch that soaks up the fall, powers up out of it
    and goes straight into the flex."""
    P = Pose()
    T = 0.45
    drop = lambda s: DROP * (1 - (s / T) ** 2) if s < T else 0.0      # noqa: E731  (falling: gravity, not easing)
    P.air = drop(t)
    beat = math.sin(TAU * 4 * t) if t < T else 0.0
    wings(P, (70 + 30 * beat) * (t < T), (50 + 20 * beat) * (t < T))
    land = curve(t, [(0, 0), (T, 0), (T + 0.12, 1.0, ease_out), (0.75, 1.0), (1.15, 0, smooth)])
    reach = 1.0 if t < T - 0.02 else 0.0
    P.r("broiler", x=-6 * land)
    both(P, SQUAT[0] * land + 10 * reach, SQUAT[1] * land - 20 * reach, 10 * reach)
    hit = decay(t, T, 1.0, 2.8, 3.0) if t >= T else 0.0
    P.s("body", 1 + 0.08 * hit, 1 - 0.1 * hit, 1 + 0.08 * hit)
    P.r("neck", x=-14 * land + decay(t, T, 10, 2.5, 3.0))
    P.r("br_head", x=decay(t, T + 0.02, 12, 2.5, 3.0))
    P.r("tail", x=-12 * (t < T) + decay(t, T, 16, 2.6, 3.0))
    P.r("rider", x=-0.25 * lag("spawn_r", drop, L, t, 2.2, 0.4))
    P.r("rider_arm_right", x=-120 * curve(t, [(0, 0.6), (T, 1.0), (0.8, 1.0), (1.1, 0, smooth)]))   # hat held on
    P.p("rider", y=-5 * land)
    if t > 1.0:
        flex_moves(P, t, 1.0, dip=False)
    return P


def clips():
    """name -> (length, loop, fn, variants shown (or "-bone" hidden) over time)."""
    tell = lambda pic, up, down: (lambda t: ("rider_sign", f"sign_{pic}") if up <= t < down + 0.2 else ())  # noqa
    worn = ("rider_hat_worn", "-rider_hat")
    low = ("ruffle", "ruffle_neck", "-loose_tail")
    return {
        "idle": (4.0, "loop", idle, lambda t: ()),
        "waddle": (1.2, "loop", waddle, lambda t: ()),
        "charge": (0.72, "loop", charge, lambda t: worn),
        "flex": (FLEX_L, "once", flex, lambda t: ()),
        "slap": (SLAP_L, "once", slap, lambda t: tell("slap", 0.0, 0.85)(t) + (worn if t >= 0.95 else ())),
        "belly_flop": (FLOP_L, "once", belly_flop, lambda t: tell("flop", 0.0, 0.8)(t) + (worn if t >= 0.9 else ())),
        "lay_egg": (EGG_L, "once", lay_egg, lambda t: tell("egg", 0.0, 0.8)(t) + worn
                    + (("laid_egg",) if t >= 1.9 else ())),
        "flinch": (0.5, "once", flinch, lambda t: ()),
        "feathers_lost": (1.0, "once", feathers_lost, lambda t: low if t >= 0.2 else ()),
        "winded": (2.0, "hold", winded, lambda t: worn + (("rider_sign", "sign_dazed") if t >= 1.5 else ())),
        "dazed": (2.4, "loop", dazed, lambda t: worn + ("rider_sign", "sign_dazed")),
        "get_up": (1.9, "once", get_up, lambda t: worn),
        "spawn": (3.0, "once", spawn, lambda t: ()),
    }


# ==== tracks ===========================================================================================================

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
        if any(n in hide_extra for n in names) or any(n in DEFAULT_HIDDEN and n not in show for n in names):
            out.add(c)
    return out


RIDER = set()
LOOSE = {"rider": RIDER, "laid_egg": {"laid_egg"}}     # parts that leave the bird: not used to set it on the floor


def frame_tracks(P):
    return {b: {**({"rotation": [(0.0, tuple(P.rot[b]), "linear")]} if b in P.rot else {}),
                **({"position": [(0.0, tuple(P.pos[b]), "linear")]} if b in P.pos else {}),
                **({"scale": [(0.0, tuple(P.scale[b]), "linear")]} if b in P.scale else {})}
            for b in set(P.rot) | set(P.pos) | set(P.scale)}


def lowest(m, P, hide, part=None):
    """The lowest point of the bird (part None: everything but the loose parts) or of one loose part."""
    mats = matrices(m, frame_tracks(P), 0.0)
    loose = set().union(*LOOSE.values())
    low = 1e9
    for c in m.cubes:
        if c in hide:
            continue
        if (part is None and c.group.name in loose) or (part is not None and c.group.name not in LOOSE[part]):
            continue
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        low = min(low, float((M @ pts)[1].min()))
    return low


def tracks(m, length, loop, fn, shown):
    _SPR.clear()
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, DT)] + [length]
    out = {}
    for t in times:
        P = fn(t)
        hide = hidden_at(m, shown(t))
        if P.grounded:                    # set on the floor (its lowest point at 0), then lifted by `air`
            P.p("broiler", y=-lowest(m, P, hide) + P.air)
        for part, mode in P.floor.items():           # loose parts land on the floor, never in it
            for _ in range(5):
                low = lowest(m, P, hide, part)
                if low > 1e8:
                    break
                dy = -low if mode == "on" else max(0.0, -low)
                if abs(dy) < 0.05:
                    break
                parent = matrices(m, frame_tracks(P), 0.0)["body"]
                P.p(part, *np.linalg.solve(parent[:3, :3], np.array([0.0, dy, 0.0])))
        for b, v in P.rot.items():
            out.setdefault(b, {}).setdefault("rotation", []).append((t, tuple(round(float(x), 2) for x in v)))
        for b, v in P.pos.items():
            out.setdefault(b, {}).setdefault("position", []).append((t, tuple(round(float(x), 3) for x in v)))
        for b, v in P.scale.items():
            out.setdefault(b, {}).setdefault("scale", []).append((t, tuple(round(float(x), 4) for x in v)))
    clean = {}
    for b, ch in out.items():
        c2 = {}
        for name, keys in ch.items():
            rest = 1.0 if name == "scale" else 0.0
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


def floor_check(m, tr, length, shown_fn, dt=0.05):
    """The lowest point over the clip of the bird and of the Rider, in blocks (the floor is 0)."""
    low, rider = 1e9, 1e9
    for t in np.arange(0, length + 1e-6, dt):
        hide = hidden_at(m, shown_fn(float(t)))
        for c, pts in posed(m, tr, float(t)):
            if c in hide:
                continue
            y = float(pts[:, 1].min())
            if c.group.name in RIDER:
                rider = min(rider, y)
            else:
                low = min(low, y)
    return {"lowest": round(low / 16, 2), "rider_lowest": round(rider / 16, 2)}


# ==== lit GIFs =========================================================================================================

FPS = 15
VIEWS = {
    "hero": {"location": (14, 16, 8), "target": (0, 0, 4.6), "scale": 19.0},
    "front": {"location": (-4, 18, 5), "target": (0, 0, 4.6), "scale": 19.0},
    "side": {"location": (22, 0, 5), "target": (0, -0.5, 4.6), "scale": 21.0},
    "wide": {"location": (16, 18, 9), "target": (0, -1.5, 5.5), "scale": 24.0},
    "tall": {"location": (16, 18, 9), "target": (0, -1.5, 7.0), "scale": 28.0},
}
VIEW_OF = {"waddle": "hero", "charge": "side", "flex": "front", "slap": "front", "belly_flop": "tall",
           "lay_egg": "side", "winded": "wide", "dazed": "wide", "get_up": "wide", "spawn": "tall", "idle": "hero",
           "flinch": "front", "feathers_lost": "hero"}


def gif(m, bb, name, length, tr, shown_fn, atlas_path, view):
    tmp = OUT / "lit" / "_tmp" / name
    times = [float(t) for t in np.arange(0, length + 1e-6, 1 / FPS)]

    def frame(it):
        i, t = it
        hide = hidden_at(m, shown_fn(t))
        boxes = [{"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": bb["elements"][j]["faces"]}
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
    dr.text((pad, 12), "Gallus, the Broiler: every clip, six frames each (session 7)", font=sheet._font(26),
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
    m = s6.rig()
    table = s3.pose_table(m)
    s2.reset(m)
    G["flop_z"] = float(table["belly_flop"][1]["broiler"][2])
    RIDER.update(g.name for g in m.groups if any(x.name.startswith("rider") for x in s2.a2.subtree_up(g))
                 or g.name.startswith("sign_"))
    all_clips = clips()
    chosen = {k: v for k, v in all_clips.items() if not wanted or k in wanted}
    built, report = {}, {}
    for name, (length, loop, fn, shown) in chosen.items():
        tr = tracks(m, length, loop, fn, shown)
        built[name] = (length, loop, tr, shown)
        report[name] = {"length": length, "loop": loop, "largest_euler_step": jumps(tr),
                        "largest_true_step": true_jump(tr, m), **floor_check(m, tr, length, shown)}
        print(name, json.dumps(report[name]), flush=True)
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
                hurt = folder / f"{NAME}_hurt.bbmodel"
                if hurt.exists():
                    hurt.unlink()                     # the review copy was for session 6 only
    rp = OUT / "report.json"
    full = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() and wanted else {}
    full.update(report)
    rp.write_text(json.dumps(full, indent=1) + "\n", encoding="utf-8")
    if "--keys" in argv:                              # quick review: a few frames a second
        global FPS
        FPS = 5
    if "--gifs" in argv or "--keys" in argv:
        atlas_path = s6.OUT / f"{NAME}.png"
        for name, (length, loop, tr, shown) in built.items():
            print("gif", gif(m, rig, name, length, tr, shown, atlas_path, VIEWS[VIEW_OF.get(name, "hero")]),
                  flush=True)
        contact_sheet(list(all_clips))


if __name__ == "__main__":
    main(sys.argv[1:])
