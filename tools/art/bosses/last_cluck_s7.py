"""Gallus, the Last Cluck (model 4 of 4), session 7: animation (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 6 rigs (last_cluck_s6.py), with the Broiler's method (broiler_s7.py): motion authored as eased
curves per channel, damped springs for follow-through, ballistic arcs for every jump and fall, planted feet turned
back flat against the pitch above them, and every frame set on the floor (loose parts solved on their own).

A real-size hen is quick and light where the Broiler was heavy: short, fast moves, a head that holds still and then
snaps, and a Rider who is along for the ride.

The jockey (`occultech_gallus_last_cluck`):
| Clip | Length | What happens |
|---|---|---|
| pop | 1.6 s once | The arrival: it pops up out of a squash to full size, ta-da (wings out, the Rider's arms up), then settles. |
| idle | 2.4 s loop | Ready to bolt: weight shifting, quick breaths, the head snapping from look to look; the Rider points on. |
| trot | 0.7 s loop | Walking up to the seeds: a quick high-stepping walk with the head bob. |
| run | 0.48 s loop | Flat out: a sprint with a flight phase, the head held level, wings out; the Rider holds his crown on. |
| double_back | 0.9 s once | A skid on the planted leg, the bank, a look back over its shoulder, and off again. |
| flutter | 1.1 s once | Every hit: a squawk and a jolt, a flapping jump a block up with the feathers puffing out, and the landing. |
| ruffled | 1.0 s once | The low-health hit: a jolt and a full-body shake; the ruffles show and the tail is plucked. |
| peck | 1.2 s loop | Lured: pecking at the seeds and a scratch; the Rider leans back, bored. |
| chicken_out | 1.0 s once | Near the lurer: it startles, rears back with the wings flared and squawks, hops back two steps. |
| caught | 2.8 s hold | It stumbles and sits down like a roosting hen; the Rider slides off, sits beside it and sulks; the last feather drifts down. |
| sulk | 3.0 s loop | Sat: the hen breathes and looks about; the Rider sulks, glances back once, huffs, the crown slipping. |
| lay_golden | 2.6 s hold | It rises into a squat, strains, and the golden egg pops out under it; the Rider looks, then turns away again. |

The chick (`occultech_gallus_chick`): hatch (1.4 s once: hunkered in its egg, two wobbles, it bursts up and the hat
flies off), idle (1.6 s loop), run (0.36 s loop: the pack run), bite (0.6 s once: a lunge and two snaps).
The eggs (`occultech_gallus_egg`): land (0.6 s), wobble (3.0 s: the hatch timer, three bouts that grow), splat (0.7 s:
the yolk spreads, the shards fly), smash (0.6 s: a hatch egg broken, shards only), golden_idle (2.0 s loop),
crack_open (1.2 s: the loot egg rocks, hops and bursts gold).

Run from tools/art after last_cluck_s6.py: python bosses/last_cluck_s7.py [clip ...] [--server] [--gifs | --keys]
"""
import json
import math
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import ancestor_s7 as a7  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, jumps, true_jump  # noqa: E402
from bosses import ancestor_s4 as as4  # noqa: E402
from bosses import last_cluck_s2 as s2, last_cluck_s3 as s3, last_cluck_s4 as s4, last_cluck_s6 as s6  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s7_animation"
DT = 1 / 30
TAU = a7.TAU
curve, smooth, ease_in, ease_out, back_out, decay = (a7.curve, a7.smooth, a7.ease_in, a7.ease_out, a7.back_out,
                                                    a7.decay)
SIDE_N = {-1: "left", 1: "right"}
NAMES = {k: v.replace("_rig", "") for k, v in s3.RIGS.items()}
ROOTS = {"cluck": "cluck", "chick": "chick", "egg": "egg"}
G = {}                                   # from the pose table: where the Rider sits on the floor, the feather's lift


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
        self.air = 0.0                   # height above the floor for the whole rig (a hop, a drop)
        self.floor = {}                  # loose part -> "min" (never under the floor) or "on" (resting on it)
        self.pin = {}                    # bone -> (offset, rotation): held at its rest place + offset in the root's
                                         # frame whatever its parents do (the hat shut on the egg)

    def add(self, spec, w=1.0, skip=()):
        for bone, r in spec.items():
            if bone not in skip:
                self.r(bone, *(np.array(r, float) * w))
        return self


def key(P, name, w=1.0, skip=(), poses=None):
    """A session 2 key pose's rotations, weighted."""
    P.add((poses or s2.POSES)[name].get("rot", {}), w, skip)


def wings(P, up, fwd=0.0, sides=(-1, 1)):
    P.add(s2.wings(up, sides, fwd))


_SPR = {}


def spring(name, fn, length, freq=2.0, zeta=0.35):
    """A damped spring following fn over the clip (cached per name): a lagging, overshooting copy."""
    if name not in _SPR:
        _SPR[name] = a7.Spring(fn, length + 0.5, freq, zeta)
    return _SPR[name]


def lag(name, fn, length, t, freq=2.0, zeta=0.35):
    """How far a loose part (the Rider, the crown, the tail) is left behind by fn: spring(fn) - fn."""
    return spring(name, fn, length, freq, zeta)(t) - fn(t)


def head_look(t, keys, snap=0.07):
    """A chicken's head: held still, then snapped to the next look (keys: (time, yaw, tilt))."""
    yaw, tilt = [(0, keys[0][1])], [(0, keys[0][2])]
    for (t0, y0, z0), (t1, y1, z1) in zip(keys, keys[1:]):
        yaw += [(t1 - snap, y0), (t1, y1, smooth)]
        tilt += [(t1 - snap, z0), (t1, z1, smooth)]
    return curve(t, yaw), curve(t, tilt)


# ==== the hen ==========================================================================================================

def pitch_of(P):
    return P.rot.get("cluck", np.zeros(3))[0] + P.rot.get("body", np.zeros(3))[0]


def plant(P, sd, thigh, shin, toe=0.0):
    """One leg; the foot turned back flat against the pitch above it (root + body), plus `toe` (curl). Call after the
    root and body pitch are set."""
    side = SIDE_N[sd]
    P.r(f"thigh_{side}", x=thigh)
    P.r(f"shin_{side}", x=shin)
    P.r(f"foot_{side}", x=-(thigh + shin + pitch_of(P)) + toe)


def both(P, th, sh, toe=0.0):
    plant(P, -1, th, sh, toe)
    plant(P, 1, th, sh, toe)


SIT = (-84.0, 124.0)                     # the roosting sit (session 2's caught): drumsticks folded, on its hocks
SQUAT = (-40.0, 70.0)                    # the golden egg's squat


def gait(t, L, stride, lift, duty, absorb=1.0):
    """Leg angles per side (thigh, shin, toe). Swing: the hock folds, the toes curl, the leg reaches forward. Stance:
    the leg sweeps back under the body, giving a little at the knee just after the foot lands."""
    sw = 1 - duty
    out = {}
    for sd in (-1, 1):
        ph = (t / L + (0.0 if sd > 0 else 0.5)) % 1.0
        if ph < sw:
            u = ph / sw
            out[sd] = (-stride + 2 * stride * smooth(u), -lift * math.sin(math.pi * u),
                       0.7 * lift * math.sin(math.pi * u) ** 2)
        else:
            v = (ph - sw) / duty
            give = absorb * math.exp(-((v - 0.15) / 0.13) ** 2)
            out[sd] = (stride - 2 * stride * v - 8 * give, 12 * give, 0.0)
    return out


def level_head(P, amount=1.0):
    """A chicken holds its head level whatever the body does: the head turned back against the pitch above it."""
    P.r("ck_head", x=-amount * (pitch_of(P) + P.rot.get("neck", np.zeros(3))[0]))


def breathe(P, t, rate=1.2, depth=1.0):
    b = wave(t, rate)
    P.s("body", 1 + 0.02 * depth * b, 1 + 0.025 * depth * b, 1 + 0.01 * depth * b)
    P.r("neck", x=1.0 * depth * wave(t, rate, 0.5))
    P.r("tail", x=-1.5 * depth * wave(t, rate, 0.9))
    P.r("rider", x=0.8 * depth * wave(t, rate, 1.2))


def crown_follow(P, name, fn, L, t, k=0.5, freq=2.6, zeta=0.3):
    """The crown, too wide for his head, lags his head's turns and nods: a loose spring."""
    P.r("crown", z=-k * lag(name, fn, L, t, freq, zeta))


def shake_out(P, t, t0, t1, amp=1.0):
    """A chicken's whole-body shake: a fast twist from the body out to the head and the tail, the feet planted."""
    k = bump(t, t0, t1) * amp
    s = lambda ph: math.sin(TAU * 8 * t - ph)                         # noqa: E731
    P.r("body", z=10 * s(0) * k)
    for side in ("left", "right"):
        P.r(f"thigh_{side}", z=-10 * s(0) * k)
    P.r("neck", z=-8 * s(0.6) * k)
    P.r("ck_head", z=-7 * s(1.2) * k)
    P.r("tail", z=-12 * s(0.9) * k)
    P.s("body", 1 + 0.06 * k, 1 + 0.03 * k, 1 + 0.04 * k)
    P.r("rider", z=-6 * s(1.6) * k)
    P.r("rider_head", z=-5 * s(2.2) * k)
    P.r("crown", z=-8 * s(2.8) * k)


# ---- the jockey's clips ---------------------------------------------------------------------------------------------

POP_L = 1.6


def pop(t, L=POP_L):
    """Out of the poof: squashed small, it pops up to full size with an overshoot, stands tall (ta-da), then the wings
    fold and it drops into the ready stance."""
    P = Pose()
    g = curve(t, [(0, 0.35), (0.22, 1.0, a7.rise(1.8))])               # the pop: overshoots its size, settles
    sq = decay(t, 0.22, 0.12, 3.0, 4.0)
    P.s("cluck", g * (1 + sq), g * (1 - sq), g * (1 + sq))
    tada = curve(t, [(0, 0), (0.22, 1.0, smooth), (1.05, 1.0), (1.45, 0, smooth)])
    key(P, "pop", tada, skip=("rider_arm_left", "rider_arm_right", "crown"))
    arms = spring("pop_arms", lambda s: curve(s, [(0, 0), (0.18, 1.0, ease_out), (1.0, 1.0), (1.35, 0, smooth)]),
                  L, 2.6, 0.4)(t)
    P.r("rider_arm_left", x=118 * arms, z=-16 * arms)
    P.r("rider_arm_right", x=58 * arms, z=16 * arms)
    P.r("wing_left", z=-14 * math.sin(TAU * 6 * t) * bump(t, 0.1, 0.6))   # a flap of triumph
    P.r("wing_right", z=14 * math.sin(TAU * 6 * t) * bump(t, 0.1, 0.6))
    P.r("jaw", x=-18 * bump(t, 0.35, 0.6))                            # a crow-squawk
    P.r("crown", z=-12 * tada + decay(t, 0.22, 10, 2.4, 2.5))
    P.r("rider_head", x=decay(t, 0.22, 8, 2.6, 3.0))
    P.r("tail", x=decay(t, 0.25, 14, 3.0, 3.0))
    ready = curve(t, [(0, 0), (1.1, 0), (1.5, 1.0, smooth)])
    both(P, -8 * ready, 12 * ready)
    level_head(P, 0.5 * tada)
    return P


def idle(t, L=2.4):
    """Ready to bolt: quick breaths, the weight shifting foot to foot, the head snapping from look to look and
    holding; the Rider points on and looks about the other way."""
    P = Pose()
    w = wave(t, L)                                                    # > 0: the weight on the left foot
    P.r("cluck", z=1.6 * w)
    breathe(P, t, L / 3)
    yaw, tilt = head_look(t, [(0, 0, 0), (0.35, 22, 0), (0.85, -16, 8), (1.3, 6, -10), (1.75, -6, 0),
                              (2.15, 0, 0), (2.4, 0, 0)])
    P.r("ck_head", y=yaw, z=tilt)
    P.r("neck", y=0.25 * yaw)
    P.r("jaw", x=-8 * bump(t, 1.4, 1.52) - 6 * bump(t, 1.55, 1.66))   # a soft bok
    P.r("tail", y=decay(t, 0.9, 7, 3.5, 4.0))                         # a tail flick
    wings(P, 2 * wave(t, L / 2, 0.4))
    for sd in (-1, 1):                                                # the unweighted leg relaxes
        free = 0.5 + 0.5 * sd * w
        plant(P, sd, -4 * free, 7 * free)
    ry = lambda s: curve(s, [(0, 0), (0.6, 0), (0.85, -26, smooth), (1.5, -26), (1.75, 14, smooth),   # noqa: E731
                             (2.1, 14), (2.4, 0, smooth)])
    P.r("rider_head", y=ry(t))
    crown_follow(P, "idle_c", ry, L, t, 0.35)
    P.r("rider_arm_right", x=6 * bump(t, 0.2, 0.5) + 6 * bump(t, 1.9, 2.2))   # "that way!"
    P.r("rider", z=-1.0 * w)
    return P


def walk(P, t, L, stride, lift, duty, roll, pitch=0.0):
    sR = math.sin(TAU * t / L)
    P.r("cluck", x=pitch, z=roll * sR)
    land = math.cos(TAU * t / L) ** 2                                 # 1 at each foot strike
    for sd, (th, sh, toe) in gait(t, L, stride, lift, duty).items():
        plant(P, sd, th, sh, toe)
    lagged = lambda k: math.sin(TAU * (t / L - k))                   # noqa: E731
    P.r("tail", z=-0.9 * roll * lagged(0.12))
    P.r("rider", z=-0.6 * roll * lagged(0.16))
    return sR, land


def head_bob(P, t, L, amount=1.0):
    """Held still, then thrust forward: once per step."""
    ph = (2 * t / L) % 1.0
    bob = curve(ph, [(0, 0), (0.6, 1.0, ease_in), (0.72, -0.35, ease_out), (1.0, 0, smooth)])
    P.r("neck", x=-9 * bob * amount)
    P.r("ck_head", x=9 * bob * amount)


def trot(t, L=0.7):
    P = Pose()
    sR, land = walk(P, t, L, 20, 46, 0.56, 3.0, -6)
    head_bob(P, t, L)
    P.r("body", x=-1.5 * land)
    wings(P, 3 + 2 * land)
    P.p("rider", y=-0.4 * land)
    P.r("rider_head", x=2 * land)
    P.r("crown", z=-3 * math.sin(2 * TAU * t / L - 1.2))
    return P


RUN_L = 0.48


def run(t, L=RUN_L):
    """A sprint: the body pitched forward, long strides with a flight phase (both feet up, the whole bird a little off
    the floor), the head held level and thrust out, the wings out for balance; the Rider tucked in, one hand on his
    crown, bounced a beat late."""
    P = Pose()
    key(P, "run", skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + ("cluck", "ck_head"))
    sR, land = walk(P, t, L, 36, 64, 0.42, 3.0, -18)
    flight = lambda s: 1.8 * max(0.0, math.sin(2 * TAU * s / L - 0.9)) ** 1.5     # noqa: E731
    P.air = flight(t)
    P.r("cluck", x=-3 * land)
    level_head(P, 0.85)
    P.r("ck_head", x=-4 * math.sin(2 * TAU * t / L - 1.6))
    w2 = math.sin(2 * TAU * t / L - 1.0)
    wings(P, 10 * w2, 6 * math.sin(2 * TAU * t / L - 1.6))
    P.r("tail", x=7 * math.sin(2 * TAU * t / L - 1.3))
    P.p("rider", y=0.8 * lag("run_r", flight, L * 4, (t % L) + 2 * L, 3.2, 0.35))
    P.r("rider", x=4 * math.sin(2 * TAU * t / L - 1.7))
    P.r("rider_head", x=-3 * math.sin(2 * TAU * t / L - 2.1))
    P.r("rider_leg_left", z=8 * math.sin(2 * TAU * t / L - 1.9))
    P.r("rider_leg_right", z=-8 * math.sin(2 * TAU * t / L - 1.9))
    P.r("crown", z=2.5 * math.sin(2 * TAU * t / L - 2.4))             # held on, it still rattles
    return P


DB_L = 0.9


def double_back(t, L=DB_L):
    """From the run: it skids on the planted left leg, banks hard and swings round, the head turned first to look back
    at the players; then it lowers back into the run. (Mythic turns the entity round between 0.3 and 0.6 s.)"""
    P = Pose()
    runw = curve(t, [(0, 1.0), (0.12, 0, smooth), (0.66, 0), (0.9, 1.0, smooth)])
    bank = curve(t, [(0, 0), (0.14, 1.0, smooth), (0.55, 1.0), (0.82, 0, smooth)])
    P.r("cluck", x=-18 * runw + 6 * bank * curve(t, [(0, 1), (0.25, 0.3)]), z=-14 * bank,
        y=52 * bank * curve(t, [(0, 0.3), (0.3, 1.0, smooth), (0.6, 0.4, smooth)]))
    look = curve(t, [(0, 0), (0.08, 1.0, ease_out), (0.6, 1.0), (0.8, 0, smooth)])
    P.r("neck", y=-34 * look, x=-22 * runw)
    P.r("ck_head", y=-48 * look)
    level_head(P, 0.7)
    # the skid: the left leg braced out to the side, the right tucked and kicking round
    g = gait(t % RUN_L, RUN_L, 36, 64, 0.42)
    P.r("thigh_left", z=-26 * bank)
    plant(P, -1, g[-1][0] * runw - 6 * bank, g[-1][1] * runw, g[-1][2] * runw)
    plant(P, 1, g[1][0] * runw + 42 * bank, g[1][1] * runw - 62 * bank, g[1][2] * runw + 26 * bank)
    wings(P, 40 * bank + 28 * runw)
    P.r("tail", y=30 * bank)
    bank_fn = lambda s: 14 * curve(s, [(0, 0), (0.14, 1.0, smooth), (0.55, 1.0), (0.82, 0, smooth)])  # noqa: E731
    P.r("rider", y=-10 * bank, z=18 * bank + 0.8 * lag("db_r", bank_fn, L, t, 2.4, 0.35), x=-14 * runw)
    P.r("rider_head", y=-26 * look)
    P.r("rider_arm_right", x=52 * max(runw, bank), z=-14 * max(runw, bank))
    crown_follow(P, "db_c", bank_fn, L, t, 0.8)
    return P


FL_L = 1.1
T_UP, T_DOWN = 0.12, 0.78


def _air(t):
    if T_UP < t < T_DOWN:
        f = (t - T_UP) / (T_DOWN - T_UP)
        return 4 * 16 * f * (1 - f)                                    # a ballistic arc, a block at the top
    return 0.0


def flutter(t, L=FL_L):
    """A hit: the squawk and a jolt, a crouch, a flapping jump a block up with the legs dangling and the feathers
    bursting out round it, then it drops back, the knees soaking up the landing."""
    P = Pose()
    P.air = _air(t)
    jolt = curve(t, [(0, 0), (0.04, 1.0, ease_out), (0.2, 0, smooth)])
    crouch = curve(t, [(0, 0), (0.05, 1.0, ease_out), (T_UP, 0, ease_in)])
    up = curve(t, [(0, 0), (T_UP - 0.06, 0), (T_UP + 0.08, 1.0, smooth), (T_DOWN - 0.06, 1.0), (T_DOWN, 0.2),
                   (FL_L, 0, smooth)])
    land = curve(t, [(0, 0), (T_DOWN - 0.01, 0), (T_DOWN + 0.06, 1.0, ease_out), (FL_L, 0, smooth)])
    key(P, "flutter", up, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + ("wing_left", "wing_right"))
    P.r("cluck", x=6 * jolt)
    beat = math.sin(TAU * 6 * (t - T_UP))
    wings(P, (112 + 40 * beat) * up + 30 * jolt, 10 * beat * up)
    if t < T_UP:
        both(P, -30 * crouch, 46 * crouch)
    elif t < T_DOWN:                                                   # in the air: the legs dangle, toes curled
        dang = up * (1 + 0.08 * math.sin(TAU * 4.5 * t))
        P.add(s2.leg(-1, -14, 34, 40), dang)
        P.add(s2.leg(1, -24, 40, 44), dang)
    else:
        both(P, -26 * land, 40 * land)
    P.s("body", 1 + 0.05 * land, 1 - 0.06 * land, 1 + 0.04 * land)
    P.r("jaw", x=-30 * curve(t, [(0, 0), (0.03, 1.0, ease_out), (0.4, 1.0), (0.55, 0.3), (0.62, 0.8),
                                 (0.75, 0, smooth)]))
    P.r("ck_head", y=-12 * jolt, x=decay(t, T_DOWN, 8, 3.0, 4.0))
    P.r("tail", x=decay(t, T_DOWN, 12, 3.0, 3.5))
    # the feathers burst out round it and drift down, then are gone (the bone hidden from 0.8 s)
    sw = curve(t, [(0, 0.85), (0.06, 0.85), (0.5, 1.6, ease_out), (0.8, 1.75)])
    P.s("puff", sw, sw, sw)
    P.p("puff", y=-6 * curve(t, [(0, 0), (0.25, 0), (0.8, 1.0, ease_in)]) - P.air * curve(t, [(0, 0), (0.3, 0),
                                                                                                (0.8, 0.6)]))
    P.r("puff", y=40 * t)
    P.floor["puff"] = "min"
    # the Rider: bounced off the saddle by the jump, a beat late, his crown knocked askew
    P.p("rider", y=0.35 * lag("fl_r", _air, L, t, 2.6, 0.35))
    P.r("rider", x=-8 * jolt + 6 * up)
    P.r("crown", z=-10 * jolt + decay(t, 0.05, 12, 2.2, 2.4) + decay(t, T_DOWN, 8, 2.6, 3.0))
    P.r("rider_head", x=decay(t, T_DOWN, 8, 3.0, 3.5))
    return P


def ruffled(t, L=1.0):
    """The low-health hit: a bigger jolt, then a full-body shake that throws the loose feathers out (the puff) and
    leaves it ruffled, the tail plucked."""
    P = Pose()
    j = curve(t, [(0, 0), (0.05, 1.0, ease_out), (0.35, 0, smooth)])
    P.r("cluck", x=8 * j)
    P.r("neck", x=10 * j)
    P.r("ck_head", y=-16 * j, z=8 * j)
    P.r("jaw", x=-24 * j)
    wings(P, 26 * j)
    both(P, -16 * j, 24 * j)
    shake_out(P, t, 0.22, 0.85)
    sw = curve(t, [(0, 0.9), (0.25, 0.9), (0.7, 1.7, ease_out)])
    P.s("puff", sw, sw, sw)
    P.p("puff", y=-5 * curve(t, [(0, 0), (0.4, 0), (0.75, 1.0, ease_in)]))
    P.floor["puff"] = "min"
    P.r("rider", x=-0.6 * lag("ruf_r", lambda s: 8 * curve(s, [(0, 0), (0.05, 1.0, ease_out), (0.35, 0, smooth)]),
                              L, t, 2.5, 0.4))
    P.r("crown", z=decay(t, 0.05, 14, 2.2, 2.2))
    return P


PECK_L = 1.2


def peck(t, L=PECK_L):
    """Lured: pitched over the seeds, three quick pecks (strike, hold, back), a scratch with the right foot; the
    Rider leans back on the tail, arms folded, bored."""
    P = Pose()
    key(P, "peck", 0.75, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right")))
    strikes = sum(curve(t, [(0, 0), (a, 0), (a + 0.06, 1.0, ease_in), (a + 0.12, 1.0), (a + 0.24, 0, smooth)])
                  for a in (0.05, 0.38, 0.6))
    P.r("neck", x=-16 * strikes)
    P.r("ck_head", x=-22 * strikes)
    P.r("cluck", x=-5 * strikes)
    P.r("tail", x=-6 * strikes + decay(t, 0.9, 5, 4.0, 4.0))
    scratch = curve(t, [(0, 0), (0.82, 0), (0.92, 1.0, smooth), (1.02, -0.6, ease_in), (1.12, 0, smooth)])
    plant(P, -1, 26, -16)
    plant(P, 1, 24 + 20 * scratch, -14 - 34 * abs(scratch), 18 * abs(scratch))
    P.r("rider", x=2 * wave(t, L))                                    # a long sigh per loop
    P.r("rider_head", z=6 + 3 * wave(t, L, 1.0), y=10)
    P.r("crown", z=-4 * wave(t, L, 1.6))
    return P


def chicken_out(t, L=1.0):
    """It snaps up out of a peck at the lurer, rears back with the wings flared and squawks, hops back two steps; the
    Rider stares at the lurer; then it settles into the ready stance."""
    P = Pose()
    peckw = curve(t, [(0, 0.75), (0.16, 0, smooth)])
    key(P, "peck", peckw, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right")))
    rear = curve(t, [(0, 0), (0.04, 0), (0.22, 1.0, a7.rise(1.6)), (0.65, 1.0), (1.0, 0, smooth)])
    key(P, "chicken_out", rear, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + ("wing_left", "wing_right"))
    flap = math.sin(TAU * 5 * t) * bump(t, 0.12, 0.6)
    wings(P, (70 + 30 * flap) * rear)
    hops = [(0.2, 0.42), (0.46, 0.66)]
    P.air = sum(4 * 3.0 * f * (1 - f) for a, b in hops for f in [(t - a) / (b - a)] if a < t < b)
    for i, (a, b) in enumerate(hops):
        tuck = bump(t, a - 0.02, b + 0.02)
        both(P, 14 * tuck, -24 * tuck, 10 * tuck)
    land = sum(decay(t, b, 1.0, 3.0, 5.0) for _, b in hops if t >= b)
    P.s("body", 1 + 0.03 * land, 1 - 0.04 * land, 1 + 0.03 * land)
    P.r("jaw", x=-12 * bump(t, 0.4, 0.62) * rear)                     # a second squawk
    P.r("ck_head", y=decay(t, 0.18, 10, 3.0, 3.0))
    P.r("rider", x=-0.6 * lag("co_r", lambda s: 22 * curve(s, [(0, 0), (0.06, 0), (0.18, 1.0, a7.rise(1.6)),
                                                                (0.65, 1.0), (1.0, 0, smooth)]), L, t, 2.4, 0.4))
    P.r("crown", z=decay(t, 0.18, 10, 2.4, 2.6))
    return P


CAUGHT_L = 2.8
T_SIT = 0.95


def caught(t, L=CAUGHT_L):
    """Cornered: it stumbles, the knees go and it drops onto its hocks; the jolt tips the Rider off the left side to
    sit on the floor, where he folds his arms and turns his head away, the crown slipping; the last feather drifts
    down from above and lands."""
    P = Pose()
    jolt = curve(t, [(0, 0), (0.06, 1.0, ease_out), (0.35, 0.2, smooth), (0.55, 0, smooth)])
    P.r("cluck", x=6 * jolt, z=-4 * bump(t, 0.1, 0.6))
    stp = bump(t, 0.1, 0.4)
    fall = curve(t, [(0, 0), (0.45, 0), (T_SIT, 1.0, ease_in)])       # the knees go: gravity, not easing
    sat = curve(t, [(0, 0), (0.6, 0), (1.3, 1.0, smooth)])
    key(P, "caught", sat, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + tuple(s2.SULK) + ("ck_head",))
    plant(P, -1, SIT[0] * fall, SIT[1] * fall)
    plant(P, 1, SIT[0] * fall - 14 * stp * (1 - fall), SIT[1] * fall - 24 * stp, 16 * stp)
    hit = decay(t, T_SIT, 1.0, 2.8, 3.4) if t >= T_SIT else 0.0
    P.s("body", 1 + 0.06 * hit, 1 - 0.07 * hit, 1 + 0.05 * hit)
    P.r("ck_head", x=-12 * sat + decay(t, T_SIT, 10, 2.0, 2.6), z=12 * sat)
    P.r("tail", x=decay(t, T_SIT, 12, 2.6, 3.0))
    wings(P, 18 * jolt + decay(t, T_SIT, 10, 2.6, 3.0))
    # the Rider: pitched forward by the stumble, slides off the left side and lands on his seat, then sulks
    off = curve(t, [(0, 0), (0.7, 0), (1.2, 1.0, ease_in)])
    arc = math.sin(math.pi * off) * 8
    P.p("rider", *(np.array(G["rider_down"]) * off + np.array([0, arc, 0])))
    P.r("rider", x=-10 * jolt, z=24 * math.sin(math.pi * off))
    sulk = curve(t, [(0, 0), (1.35, 0), (1.85, 1.0, smooth)])
    P.add(s2.SULK, sulk, skip=("crown",))
    flail = bump(t, 0.7, 1.3)
    P.r("rider_arm_right", x=-60 * flail, z=30 * flail)
    P.r("rider_arm_left", x=-40 * flail, z=-30 * flail)
    P.r("rider_head", x=decay(t, 1.2, 8, 2.6, 3.0))
    P.r("crown", z=-14 * sulk + decay(t, 1.2, 14, 2.0, 2.2) - 6 * curve(t, [(0, 0), (2.0, 0), (2.6, 1.0, smooth)]))
    if off > 0:
        P.floor["rider"] = "on" if off >= 1.0 else "min"
    # the last feather: from high above, rocking side to side as it falls, settling on the floor
    f = curve(t, [(0, 0), (0.9, 0), (2.7, 1.0, a7.linear)])
    P.p("last_feather", x=3 * math.sin(TAU * 1.1 * (t - 0.9)) * (1 - f), y=G["feather_up"] * (1 - f) - 20 * f,
        z=1.5 * math.cos(TAU * 1.1 * (t - 0.9)) * (1 - f))
    P.r("last_feather", z=26 * math.sin(TAU * 1.1 * (t - 0.9) + 0.6) * (1 - f), y=40 * f)
    P.floor["last_feather"] = "on" if f >= 1.0 else "min"
    return P


def sat_hen(P, t, L):
    both(P, *SIT)
    key(P, "caught", skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + tuple(s2.SULK) + ("ck_head",))
    b = wave(t, L / 3)
    P.s("body", 1 + 0.02 * b, 1 + 0.025 * b, 1 + 0.01 * b)


def sat_rider(P):
    P.p("rider", *G["rider_down"])
    P.floor["rider"] = "on"
    P.add(s2.SULK, skip=("crown",))
    P.r("crown", z=-14)


def sulk(t, L=3.0):
    """Sat: the hen breathes and snaps its head from look to look; the Rider sulks with his arms folded, glances back
    once over his shoulder, huffs and turns away again; the crown slips and slides back."""
    P = Pose()
    sat_hen(P, t, L)
    yaw, tilt = head_look(t, [(0, 0, 0), (0.5, 18, -6), (1.4, -12, 4), (2.2, 6, 10), (2.8, 0, 0), (3.0, 0, 0)])
    P.r("ck_head", x=-12, z=12 + tilt, y=yaw)
    P.r("jaw", x=-6 * bump(t, 1.8, 1.95))
    sat_rider(P)
    glance = curve(t, [(0, 0), (1.0, 0), (1.25, 1.0, smooth), (1.6, 1.0), (1.85, 0, smooth)])
    P.r("rider_head", y=-30 * glance, x=10 * glance)
    huff = bump(t, 1.95, 2.35)
    P.p("rider", y=0.6 * huff)
    P.r("rider_arm_left", x=-8 * huff)
    P.r("rider_arm_right", x=-8 * huff)
    gl = lambda s: -30 * curve(s, [(0, 0), (1.0, 0), (1.25, 1.0, smooth), (1.6, 1.0), (1.85, 0, smooth)])  # noqa
    crown_follow(P, "sulk_c", gl, L, t, 0.3)
    P.r("crown", z=-3 * curve(t, [(0, 0), (2.3, 0), (2.5, 1.0, ease_in), (3.0, 0, smooth)]))
    P.p("last_feather", *G["feather_down"])
    P.r("last_feather", y=40)
    P.floor["last_feather"] = "on"
    return P


LAY_L = 2.6


def lay_golden(t, L=LAY_L):
    """From the sit it rises into a squat, tail up, and strains in two trembling pushes; the golden egg pops out under
    it (1.55 s) and lands; a sigh. The Rider looks over at the egg, then turns away again."""
    P = Pose()
    sq = curve(t, [(0, 0), (0.15, 0), (0.75, 1.0, smooth)])
    th = SIT[0] + (SQUAT[0] - SIT[0]) * sq
    sh = SIT[1] + (SQUAT[1] - SIT[1]) * sq
    key(P, "caught", 1 - sq, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + tuple(s2.SULK) + ("ck_head",))
    key(P, "lay_golden", sq, skip=tuple(f"{p}_{s}" for p in ("thigh", "shin", "foot") for s in ("left", "right"))
        + tuple(s2.SULK))
    pushes = bump(t, 0.85, 1.15) + 1.3 * bump(t, 1.2, 1.5)
    strain = curve(t, [(0, 0), (0.8, 0), (0.88, 1.0), (1.5, 1.0), (1.56, 0, ease_out)])
    P.r("body", x=4 * pushes, z=1.6 * math.sin(TAU * 10 * t) * strain * (0.4 + 0.6 * pushes))
    P.r("ck_head", x=-12 * (1 - sq) - 6 * pushes, z=12 * (1 - sq) + 1.2 * math.sin(TAU * 13 * t) * strain)
    P.r("jaw", x=-6 * strain - 20 * bump(t, 1.55, 1.95))              # the cluck of relief
    P.r("tail", x=decay(t, 1.55, 10, 3.0, 3.0))
    P.s("body", 1 + 0.03 * pushes, 1 - 0.035 * pushes, 1 + 0.03 * pushes)
    relief = curve(t, [(0, 0), (1.55, 0), (1.9, 1.0, smooth), (2.4, 0.4)])
    P.s("body", 1 - 0.02 * relief, 1 - 0.02 * relief, 1 - 0.01 * relief)
    both(P, th, sh)
    pop_ = 0.0 if t < 1.55 else spring("lay_pop", lambda s: 1.0 if s >= 1.55 else 0.4, L, 4.0, 0.35)(t)
    P.s("golden_egg", 0.4 + 0.6 * pop_, 0.4 + 0.6 * pop_, 0.4 + 0.6 * pop_)
    P.floor["golden_egg"] = "on"
    sat_rider(P)
    look = curve(t, [(0, 0), (1.6, 0), (1.85, 1.0, smooth), (2.2, 1.0), (2.5, 0.2, smooth)])
    P.r("rider_head", y=-36 * look, x=14 * look)
    P.p("rider", y=0.5 * bump(t, 2.25, 2.55))                         # a huff as he turns away
    P.p("last_feather", *G["feather_down"])
    P.r("last_feather", y=40)
    P.floor["last_feather"] = "on"
    return P


# ==== the chick ========================================================================================================

def chick_idle(t, L=2.4):
    """Standing in its shell: a slow breath that lifts the fluff in the trousers, a slow look round with one sharp
    head-tilt (a bird's), the tail swaying as a counterweight, the wings tucked."""
    P = Pose()
    b = wave(t, L / 2)
    P.p("body", y=0.25 * b)
    P.s("body", 1 + 0.015 * b, 1 + 0.02 * b, 1 + 0.015 * b)
    yaw = curve(t, [(0, 0), (0.3, 0), (0.75, 22, smooth), (1.2, 22), (1.65, -14, smooth), (2.05, -14), (2.4, 0, smooth)])
    tilt = curve(t, [(0, 0), (0.85, 0), (0.92, 16, ease_out), (1.2, 16), (1.32, 0, smooth)])
    P.r("head", y=yaw, z=tilt)
    P.r("body", y=0.25 * yaw)
    P.r("tail", y=-6 * wave(t, L, 0.4), x=1.5 * b)
    P.r("jaw", x=-10 * bump(t, 1.0, 1.12))                            # a single peep at the tilt
    return P


HATCH_L = 2.2
EGG_K, EGG_DY = 0.6, -2.5                # the chick tucked into the closed egg: shrunk and sunk inside the shell
LEG_K = 0.3                              # the legs folded up inside the trousers (never below ~0.3: checklist)
HAT_SHUT = np.array([0.0, -5.5, 1.0])     # the hat (built over the head) moved down onto the trousers: the egg closed


def hatch(t, L=HATCH_L):
    """From the closed egg (the plugin swaps it in for the egg rig at the end of `wobble`): two small knocks from
    inside; the hat lifts and the chick peeks out under the rim, looks left and right; it stands up out of the
    trousers, the legs unfolding, and the hat slides off the back and drops to the floor; it shakes its fluff out."""
    P = Pose()
    knock = sum(math.sin(TAU * 7 * (t - a)) * bump(t, a, a + 0.22) for a in (0.12, 0.5))
    P.r("chick", z=4 * knock)
    peek = curve(t, [(0, 0), (0.85, 0), (1.05, 1.0, ease_out)])
    stand = curve(t, [(0, 0), (1.35, 0), (1.7, 1.0, a7.rise(1.4))])
    k = EGG_K + (0.78 - EGG_K) * peek + (1 - 0.78) * stand
    dy = EGG_DY * (1 - 0.45 * peek) * (1 - stand)
    P.s("body", k, k, k)
    P.p("body", y=dy)
    lk = LEG_K + (1 - LEG_K) * stand
    for side in ("left", "right"):
        P.s(f"leg_{side}", lk, lk, lk)
    P.r("tail", x=14 * (1 - stand))                                   # tucked down against the shell
    look = curve(t, [(0, 0), (1.05, 0), (1.12, 24, smooth), (1.22, 24), (1.29, -24, smooth), (1.36, -24),
                     (1.45, 0, smooth)])
    P.r("head", y=look * peek)
    # the hat: shut on the trousers, lifted on the head as it peeks, then pushed off the back as it stands
    lift = 2.0 * peek
    off = curve(t, [(0, 0), (1.4, 0), (2.0, 1.0, a7.linear)])
    fall = max(0.0, (t - 1.55) / 0.45) if t > 1.55 else 0.0
    hat_off = HAT_SHUT + np.array([0, lift + 3 * off - 9 * min(1.0, fall) ** 2, 7 * off])
    P.pin["shell_hat"] = (hat_off, (-18 * peek - 70 * off, 0, 0))
    if t > 1.55:
        P.floor["shell_hat"] = "on" if t >= 2.0 else "min"
    # once out: a fluff shake, the wings stretched, a peep
    sh = bump(t, 1.75, 2.15)
    P.r("body", z=8 * math.sin(TAU * 9 * t) * sh)
    P.r("head", z=-6 * math.sin(TAU * 9 * t - 0.8) * sh)
    for sd, side in SIDE_N.items():
        P.r(f"wing_{side}", z=sd * 24 * bump(t, 1.65, 2.05))
    P.r("jaw", x=-16 * bump(t, 1.7, 1.85))
    return P


RUN_C = 0.42


def chick_run(t, L=RUN_C):
    """The pack run, a little raptor's scurry: leaning forward, quick short steps, the trousers rolling from side to
    side with each step, the head held steady and level, the tail swinging against the hips, the wings held out a
    little for balance."""
    P = Pose()
    s = math.sin(TAU * t / L)
    P.r("chick", x=-12)
    P.r("leg_left", x=26 * s)
    P.r("leg_right", x=-26 * s)
    P.air = 0.8 * abs(math.cos(TAU * t / L)) ** 3
    P.r("hips", z=5 * s)
    P.r("body", z=-3 * s, x=-4)
    P.r("head", x=16 - 2 * math.sin(2 * TAU * t / L - 1.0), z=-2 * s)    # held level against the lean
    P.r("tail", y=-10 * math.sin(TAU * t / L - 0.6), x=6)
    for sd, side in SIDE_N.items():
        P.r(f"wing_{side}", z=sd * (14 + 4 * math.sin(2 * TAU * t / L - 1.2)))
    return P


BITE_L = 0.75


def bite(t, L=BITE_L):
    """It coils back on its legs, lunges with the jaw opening wide, snaps it shut hard at full stretch (0.3 s), holds
    a beat and draws back."""
    P = Pose()
    coil = curve(t, [(0, 0), (0.14, 1.0, smooth), (0.22, 0, ease_in)])
    lunge = curve(t, [(0, 0), (0.14, 0), (0.28, 1.0, ease_out), (0.45, 1.0), (0.72, 0, smooth)])
    # the feet and the trousers stay planted: the lunge is the body and the head stretching out over them
    P.r("hips", x=-8 * lunge + 4 * coil)
    P.r("body", x=-26 * lunge + 6 * coil)
    P.r("head", x=-4 * lunge + 10 * coil)
    P.r("tail", x=-18 * lunge)
    P.r("leg_left", x=8 * lunge)
    P.r("leg_right", x=8 * lunge)
    P.p("body", y=-0.6 * coil, z=-1.0 * lunge)
    jaw = curve(t, [(0, 0), (0.12, 0), (0.26, 1.0, ease_out), (0.3, 0, ease_in), (0.45, 0), (0.55, 0.2), (0.7, 0)])
    P.r("jaw", x=-42 * jaw)
    P.r("head", x=decay(t, 0.3, 6, 4.0, 5.0))                         # the snap jars the head
    for sd, side in SIDE_N.items():
        P.r(f"wing_{side}", z=sd * 26 * lunge)
    P.r("tail", x=decay(t, 0.3, 10, 3.5, 4.0))
    return P


# ==== the eggs =========================================================================================================

def land(t, L=0.6):
    """Dropped (laid on the run): it falls the last block, lands with a squash and rocks to a stop."""
    P = Pose()
    T = 0.22
    P.air = 16 * (1 - (t / T) ** 2) if t < T else 0.0
    hit = decay(t, T, 1.0, 3.0, 4.0) if t >= T else 0.0
    P.s("egg", 1 + 0.12 * hit, 1 - 0.16 * hit, 1 + 0.12 * hit)
    P.r("egg", z=decay(t, T + 0.02, 12, 2.5, 4.0), x=decay(t, T + 0.05, 6, 2.5, 4.0))
    return P


WOB_L = 3.0


def wobble(t, L=WOB_L):
    """The hatch timer: three bouts of rocking, each longer, faster and wider, the last one frantic; something knocks
    inside (a hop at the end). A player can read how close it is."""
    P = Pose()
    a = 0.0
    for t0, t1, amp, hz in ((0.1, 0.6, 6, 4), (1.0, 1.7, 10, 5), (2.0, 2.95, 15, 7)):
        a += amp * bump(t, t0, t1) * math.sin(TAU * hz * (t - t0))
    P.r("egg", z=a, x=0.35 * a * math.sin(TAU * 1.3 * t))
    P.air = 1.5 * max(0.0, math.sin(TAU * 7 * t)) * bump(t, 2.4, 2.95)
    P.s("egg", 1 + 0.03 * bump(t, 2.6, 2.95), 1 + 0.05 * bump(t, 2.6, 2.95), 1 + 0.03 * bump(t, 2.6, 2.95))
    return P


def burst(P, t, t0, bone_name):
    """The shards: they fly out from round the egg and fall (the bone hidden after)."""
    f = curve(t, [(0, 0), (t0, 0), (t0 + 0.35, 1.0, ease_out)])
    P.s(bone_name, 1 + 0.9 * f, 1 + 0.5 * f, 1 + 0.9 * f)
    if t > t0:
        u = t - t0
        P.p(bone_name, y=10 * u - 0.5 * 120 * u * u)
    P.r(bone_name, y=60 * f)
    P.floor[bone_name] = "min"


def splat(t, L=0.7):
    """The splat egg breaks: a squash, then the shell is gone (0.1 s), the shards fly and the yolk puddle spreads."""
    P = Pose()
    sq = curve(t, [(0, 0), (0.1, 1.0, ease_in)])
    P.s("splat", 1 + 0.25 * sq, 1 - 0.45 * sq, 1 + 0.25 * sq)
    burst(P, t, 0.1, "burst")
    sp = curve(t, [(0, 0.3), (0.1, 0.3), (0.6, 1.0, ease_out)])
    P.s("yolk", sp, 1.0, sp)
    P.s("yolk", 1 + 0.03 * decay(t, 0.4, 1.0, 3.0, 4.0), 1, 1 + 0.03 * decay(t, 0.4, 1.0, 3.0, 4.0))
    return P


def smash(t, L=0.6):
    """A hatch egg broken before it hatches: a squash and the shards, no puddle."""
    P = Pose()
    sq = curve(t, [(0, 0), (0.08, 1.0, ease_in)])
    P.s("hatch", 1 + 0.2 * sq, 1 - 0.35 * sq, 1 + 0.2 * sq)
    burst(P, t, 0.08, "burst")
    return P


def golden_idle(t, L=2.0):
    """The loot egg, waiting: a slow rock and a breath."""
    P = Pose()
    P.r("egg", z=3 * wave(t, L), x=1.5 * wave(t, L, 1.2))
    b = wave(t, L / 2)
    P.s("egg", 1 + 0.015 * b, 1 + 0.02 * b, 1 + 0.015 * b)
    return P


def crack_open(t, L=1.2):
    """The loot egg: it rocks harder and harder, hops, and bursts into gold shards (0.82 s)."""
    P = Pose()
    a = 12 * bump(t, 0.0, 0.7) * math.sin(TAU * 6 * t) * curve(t, [(0, 0.3), (0.55, 1.0)])
    P.r("egg", z=a)
    T0, T1 = 0.6, 0.8
    P.air = 4 * 6 * ((t - T0) / (T1 - T0)) * (1 - (t - T0) / (T1 - T0)) if T0 < t < T1 else 0.0
    sw = curve(t, [(0, 0), (0.55, 0), (0.82, 1.0, ease_in)])
    P.s("golden", 1 + 0.12 * sw, 1 + 0.08 * sw, 1 + 0.12 * sw)
    burst(P, t, 0.82, "gold_burst")
    return P


# ==== the clip lists ===================================================================================================

def clips(kind):
    """name -> (length, loop, fn, variants shown (or "-bone" hidden) over time)."""
    low = ("ruffle", "ruffle_neck", "-loose_tail")
    if kind == "cluck":
        return {
            "pop": (POP_L, "once", pop, lambda t: ()),
            "idle": (2.4, "loop", idle, lambda t: ()),
            "trot": (0.7, "loop", trot, lambda t: ()),
            "run": (RUN_L, "loop", run, lambda t: ()),
            "double_back": (DB_L, "once", double_back, lambda t: ()),
            "flutter": (FL_L, "once", flutter, lambda t: ("puff",) if 0.04 <= t < 0.8 else ()),
            "ruffled": (1.0, "once", ruffled, lambda t: (low if t >= 0.2 else ())
                        + (("puff",) if 0.22 <= t < 0.75 else ())),
            "peck": (PECK_L, "loop", peck, lambda t: ()),
            "chicken_out": (1.0, "once", chicken_out, lambda t: ()),
            "caught": (CAUGHT_L, "hold", caught, lambda t: ("last_feather",) if t >= 0.9 else ()),
            "sulk": (3.0, "loop", sulk, lambda t: ("last_feather",)),
            "lay_golden": (LAY_L, "hold", lay_golden, lambda t: ("last_feather",)
                           + (("golden_egg",) if t >= 1.55 else ())),
        }
    if kind == "chick":
        return {
            "hatch": (HATCH_L, "once", hatch, lambda t: ("shell_hat",)),
            "idle": (2.4, "loop", chick_idle, lambda t: ()),
            "run": (RUN_C, "loop", chick_run, lambda t: ()),
            "bite": (BITE_L, "once", bite, lambda t: ()),
        }
    hatch_ = ("hatch", "-splat")
    gold = ("golden", "-splat")
    return {
        "land": (0.6, "once", land, lambda t: ()),
        "wobble": (WOB_L, "once", wobble, lambda t: hatch_),
        "splat": (0.7, "once", splat, lambda t: (("-splat",) if t >= 0.1 else ()) + (("burst",) if 0.1 <= t < 0.55
                                                                                      else ()) +
                  (("yolk",) if t >= 0.1 else ())),
        "smash": (0.6, "once", smash, lambda t: ("-splat",) + (("hatch",) if t < 0.08 else ())
                  + (("burst",) if 0.08 <= t < 0.5 else ())),
        "golden_idle": (2.0, "loop", golden_idle, lambda t: gold),
        "crack_open": (1.2, "once", crack_open, lambda t: ("-splat",) + (("golden",) if t < 0.82 else ())
                       + (("gold_burst",) if t >= 0.82 else ())),
    }


# ==== tracks ===========================================================================================================

LOOSE = {"cluck": ("rider", "golden_egg", "last_feather", "puff"), "chick": ("shell_hat",),
         "egg": ("burst", "gold_burst")}


def chain(g):
    out = []
    while g is not None and hasattr(g, "name"):
        out.append(g.name)
        g = g.parent
    return out


def hidden_at(m, shown):
    show = {s for s in shown if not s.startswith("-")}
    hide_extra = {s[1:] for s in shown if s.startswith("-")}
    default = {g.name for g in m.groups if not g.visible}
    out = set()
    for c in m.cubes:
        names = chain(c.group)
        if any(n in hide_extra for n in names) or any(n in default and n not in show for n in names):
            out.add(c)
    return out


def frame_tracks(P):
    return {b: {**({"rotation": [(0.0, tuple(P.rot[b]), "linear")]} if b in P.rot else {}),
                **({"position": [(0.0, tuple(P.pos[b]), "linear")]} if b in P.pos else {}),
                **({"scale": [(0.0, tuple(P.scale[b]), "linear")]} if b in P.scale else {})}
            for b in set(P.rot) | set(P.pos) | set(P.scale)}


def lowest(m, P, hide, loose, part=None):
    """The lowest point of the rig (part None: everything but the loose parts) or of one loose part."""
    mats = matrices(m, frame_tracks(P), 0.0)
    low = 1e9
    for c in m.cubes:
        if c in hide:
            continue
        names = chain(c.group)
        if part is None and any(n in loose for n in names):
            continue
        if part is not None and part not in names:
            continue
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        low = min(low, float((M @ pts)[1].min()))
    return low


def pin(m, P, B, root, bone, off, rot):
    """Hold a bone at its rest place + off (in the root's frame), turned by rot, cancelling its parents' scale."""
    P.rot[bone] = np.array(rot, float)
    P.pos.pop(bone, None)
    o = np.array([*B[bone].origin, 1.0])
    for _ in range(4):
        mats = matrices(m, frame_tracks(P), 0.0)
        par = mats[B[bone].parent.name]
        k = float(np.linalg.norm(par[:3, 0]))
        P.scale[bone] = np.full(3, 1.0 / k)
        target = mats[root] @ (o + np.array([*off, 0.0]))
        cur = mats[bone] @ o
        d = target[:3] - cur[:3]
        if np.abs(d).max() < 0.01:
            break
        P.p(bone, *np.linalg.solve(par[:3, :3], d))


def tracks(kind, m, length, loop, fn, shown):
    _SPR.clear()
    B = s2.bones_of(m)
    root = ROOTS[kind]
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, DT)] + [length]
    out = {}
    for t in times:
        P = fn(t)
        unknown = (set(P.rot) | set(P.pos) | set(P.scale)) - set(B)
        assert not unknown, unknown
        hide = hidden_at(m, shown(t))
        P.p(root, y=-lowest(m, P, hide, LOOSE[kind]) + P.air)          # on the floor, then lifted by `air`
        for bone, (off, rot) in P.pin.items():
            pin(m, P, B, root, bone, off, rot)
        for part, mode in P.floor.items():           # loose parts land on the floor, never in it
            for _ in range(5):
                low = lowest(m, P, set(), (), part)        # solved while hidden too: no jump as it shows
                if low > 1e8:
                    break
                dy = -low if mode == "on" else max(0.0, -low)
                if abs(dy) < 0.05:
                    break
                parent = matrices(m, frame_tracks(P), 0.0)[B[part].parent.name]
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


def floor_check(kind, m, tr, length, shown_fn, dt=0.05):
    """The lowest point over the clip, in blocks (the floor is 0): of the rig and of its loose parts."""
    low, loose = 1e9, 1e9
    for t in np.arange(0, length + 1e-6, dt):
        hide = hidden_at(m, shown_fn(float(t)))
        for c, pts in posed(m, tr, float(t)):
            if c in hide:
                continue
            y = float(pts[:, 1].min())
            if any(n in LOOSE[kind] for n in chain(c.group)):
                loose = min(loose, y)
            else:
                low = min(low, y)
    return {"lowest": round(low / 16, 2), "loose_lowest": round(loose / 16, 2) if loose < 1e8 else None}


def scale_check(tr):
    """The smallest scale key on any axis (the ship checklist: no near-zero scales)."""
    s = [min(v) for ch in tr.values() for _, v, _ in ch.get("scale", [])]
    return round(min(s), 3) if s else 1.0


# ==== lit GIFs =========================================================================================================

FPS = 15
VIEWS = {
    "hero": {"location": (4.4, 5.2, 2.6), "target": (-0.3, 0, 0.85), "scale": 3.6},
    "side": {"location": (6.5, 0.4, 1.4), "target": (-0.3, 0, 0.85), "scale": 3.4},
    "front": {"location": (1.2, 6.5, 1.6), "target": (-0.3, 0, 0.85), "scale": 3.4},
    "tall": {"location": (4.4, 5.2, 3.0), "target": (-0.3, 0, 1.2), "scale": 4.0},
    "wide": {"location": (4.4, 5.2, 2.6), "target": (-0.5, 0, 0.8), "scale": 4.0},
    "chick": {"location": (3.0, 3.6, 1.8), "target": (-0.3, 0, 0.6), "scale": 2.6},
    "egg": {"location": (2.4, 3.0, 1.6), "target": (0, 0, 0.25), "scale": 2.2, "player": False},
}
VIEW_OF = {"cluck": {"run": "side", "trot": "side", "double_back": "hero", "flutter": "tall", "peck": "side",
                     "chicken_out": "side", "caught": "wide", "sulk": "wide", "lay_golden": "wide", "pop": "hero",
                     "idle": "hero", "ruffled": "hero"},
           "chick": {}, "egg": {}}
PLAYER_AT = (1.1, -1.7)                # beside the rig, to the left in every view


def gif(kind, m, bb, name, length, tr, shown_fn, atlas_path, view):
    tmp = OUT / "lit" / "_tmp" / f"{kind}_{name}"
    times = [float(t) for t in np.arange(0, length + 1e-6, 1 / FPS)]
    faces = {e["name"]: e["faces"] for e in bb["elements"]}

    def frame(it):
        i, t = it
        hide = hidden_at(m, shown_fn(t))
        boxes = [{"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": faces[c.name]}
                 for c, pts in posed(m, tr, t) if c not in hide]
        out = tmp / f"f{i:03d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes,
                                   "views": [dict(dict(player=True), **view, name="frame", res=(600, 480))],
                                   "player_at": PLAYER_AT}), encoding="utf-8")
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
    stem = name if kind == "cluck" else f"{kind}_{name}"
    path = OUT / "lit" / f"{stem}.gif"
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0, disposal=2)
    strip = Image.new("RGB", (frames[0].width // 2 * 6, frames[0].height // 2))
    for k in range(6):
        fr = frames[min(len(frames) - 1, round(k * (len(frames) - 1) / 5))]
        strip.paste(fr.resize((fr.width // 2, fr.height // 2)), (k * fr.width // 2, 0))
    strip.save(OUT / "lit" / f"{stem}_strip.png")
    for p in sorted(tmp.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    return path


def contact_sheet(stems):
    strips = [OUT / "lit" / f"{n}_strip.png" for n in stems if (OUT / "lit" / f"{n}_strip.png").exists()]
    if not strips:
        return
    w, h = Image.open(strips[0]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(strips) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Last Cluck: every clip, six frames each (session 7)", font=sheet._font(26),
            fill=sheet.INK)
    for k, p in enumerate(strips):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), p.stem.replace("_strip", ""), font=sheet._font(18), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + lab))
    img.save(OUT / "sheet.png")


# ==== main =============================================================================================================

def rig(kind):
    """The session 6 rig, cube for cube as its .bbmodel was exported."""
    s3.build = s6.build
    try:
        m, _ = s4.rig(kind)
    finally:
        s3.build = s6._build
    return m


def main(argv):
    wanted = [a for a in argv if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    rigs = {k: rig(k) for k in NAMES}
    table = s3.pose_table(rigs["cluck"], s3.POSES["cluck"])
    G["rider_down"] = table["caught"][1]["rider"]
    G["feather_up"] = 18.0
    rp = OUT / "report.json"
    full = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() and wanted else {}
    stems, made = [], []
    built_all = {}
    for kind, m in rigs.items():
        all_clips = clips(kind)
        chosen = {k: v for k, v in all_clips.items() if not wanted or k in wanted or f"{kind}_{k}" in wanted}
        stems += [k if kind == "cluck" else f"{kind}_{k}" for k in all_clips]
        if kind == "cluck" and "caught" in all_clips:          # where the feather lies once it has landed
            tr = tracks(kind, m, CAUGHT_L, "hold", caught, all_clips["caught"][3])
            G["feather_down"] = tr["last_feather"]["position"][-1][1]
        built = {}
        for name, (length, loop, fn, shown) in chosen.items():
            tr = tracks(kind, m, length, loop, fn, shown)
            built[name] = (length, loop, tr, shown)
            rep = {"length": length, "loop": loop, "largest_euler_step": jumps(tr),
                   "largest_true_step": true_jump(tr, m), "smallest_scale": scale_check(tr),
                   **floor_check(kind, m, tr, length, shown)}
            full.setdefault(kind, {})[name] = rep
            print(kind, name, json.dumps(rep), flush=True)
        built_all[kind] = built
        name = NAMES[kind]
        bb = json.loads((s6.OUT / f"{name}.bbmodel").read_text(encoding="utf-8"))
        old = json.loads((OUT / f"{name}.bbmodel").read_text(encoding="utf-8")) \
            if (OUT / f"{name}.bbmodel").exists() and wanted else None
        anims = [a for a in (old or {}).get("animations", []) if a["name"] not in built and a["name"] in all_clips]
        for cname, (length, loop, tr, _) in built.items():
            anims += animations(name, {cname: (length, loop, {"m": tr})}, "m")
        order = list(all_clips)
        anims.sort(key=lambda a: order.index(a["name"]))
        bb["animations"] = anims
        path = OUT / f"{name}.bbmodel"
        path.write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
        shutil.copyfile(s6.OUT / f"{name}.png", OUT / f"{name}.png")
        made.append(path)
    rp.write_text(json.dumps(full, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for p in made:
                    shutil.copyfile(p, folder / p.name)
                hurt = folder / f"{NAMES['cluck']}_hurt.bbmodel"
                if hurt.exists():
                    hurt.unlink()                     # the review copy was for session 6 only
    if "--keys" in argv:                              # quick review: a few frames a second
        global FPS
        FPS = 5
    if "--gifs" in argv or "--keys" in argv:
        for kind, built in built_all.items():
            m = rigs[kind]
            name = NAMES[kind]
            bb = json.loads((OUT / f"{name}.bbmodel").read_text(encoding="utf-8"))
            for cname, (length, loop, tr, shown) in built.items():
                view = VIEWS[VIEW_OF[kind].get(cname, {"cluck": "hero", "chick": "chick", "egg": "egg"}[kind])]
                print("gif", gif(kind, m, bb, cname, length, tr, shown, s6.OUT / f"{name}.png", view), flush=True)
        contact_sheet(stems)


if __name__ == "__main__":
    main(sys.argv[1:])
