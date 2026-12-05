"""Gallus, the Ancestor (model 1 of 4), session 7: animation (plan: docs/art/bosses/gallus/ancestor/plan.md).

Authored as motion, not poses blended in joint space:
- **Curves per channel.** Every channel is its own eased curve, with anticipation before each move, overshoot after
  it and a settle, so the timing is cartoon timing: slow in, snap, hold.
- **Planted feet.** The legs are solved (two-bone IK in the leg's plane, the bird's knee kept forward) to put each foot
  where the clip says. The feet stay planted while the body bobs, crouches, rears and turns above them; the walk and
  the run are real stance and swing cycles, with the toes drooping in the swing.
- **Follow-through from springs.** In the one-shot clips the tail, the Rider and the hat follow the body through
  damped springs, so they lag, overshoot and wobble to rest. The loops use phase-lagged waves, so they repeat
  seamlessly.
- **The chicken's head.** At the walk the head holds still in the world and snaps forward each step (a position key
  on `hi_head`), the way a chicken's does; at rest it glances in snaps and holds.
- **The joke is in the timing.** The Roar's huge breath ends in a tiny bawk; the hat's flight is watched all the way
  down; the Rider covers his ears, waves his club, and gets bounced off the saddle by the stomp.

Clips (session 8 puts the hits on the contact times):

| Clip | Length | What happens |
|---|---|---|
| idle | 3.2 s loop | Breathing; the head glances in snaps and cocks; a beak clack; a foot tap; the tail sways; the Rider looks the other way, tapping his club. |
| walk | 1.3 s loop | A high-stepping strut, about 2.8 blocks a second, the head bobbing like a chicken's. |
| run | 0.8 s loop | The charge at a seed-holder: long strides, leaning in, head thrust forward, tiny arms flapping, the Rider hanging on. |
| stomp | 2.3 s once | The sign goes up; the weight shifts; the right foot lifts high and trembles; it slams down at 1.2 s (contact) with a squash, the Rider bounced off the saddle; it settles and steps back. |
| roar | 2.6 s once | The sign; a crouch; a huge breath that rears it up and swells its chest; a held, trembling peak; at 1.27 s (the cone) a tiny bawk and the chest goes down like a balloon; an embarrassed head shake. The Rider covers his ears. |
| peck | 2.4 s once | The sign; it rears back, beak up; five jackhammer pecks into the lane (contacts 0.73, 0.97, 1.21, 1.45, 1.69 s); it comes up with a dizzy wobble. |
| tail_whip | 2.2 s once | The sign; it winds up, looking back over its shoulder; the body whips round and the tail lashes after it (the sweep 0.8-1.0 s), overshoots and settles. |
| bonk | 0.9 s once | The Rider leans over and brings the club down on a climber (contact 0.42 s); the Ancestor glances round, annoyed. |
| throw | 1.0 s once | The Rider winds up and throws a pebble overarm (release 0.45 s). |
| peck_seeds | 1.0 s loop | Bent to the floor, pecking at seeds, tail wagging; the Rider bored, chin in hand. |
| flinch | 0.45 s once | A hit: a jolt back, the head snapping aside. |
| hat_crack | 0.7 s once | The first warning hit (the cracked hat swaps in): a bigger jolt, the head shaking, the hat wobbling. |
| hat_off | 1.6 s once | The first big hit: the head knocked aside, the hat spinning up and away; it watches it fly and land, and its tiny arms reach for its bald head and can't. Mythic hides `hat` at the end. |
| spawn | 2.6 s once | Curled up small in the egg; it wriggles; it pops out (stretch, squash, settle), shakes its head, puffs out its chest. The Rider pops up after it and waves his club. |
| dazed | 2.8 s hold | The end of the phase: it staggers, wobbles round in a circle, its legs give, and it plops down with its head lolling; the Rider topples sideways. |

Run from tools/art after ancestor_s6.py: python bosses/ancestor_s7.py [clip ...] [--server] [--gifs]
"""
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, jumps, pick, true_jump  # noqa: E402
from bosses import ancestor_s2 as s2, ancestor_s3 as s3, ancestor_s4 as s4, ancestor_s6 as s6  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s7_animation"
NAME = s4.NAME
DT = 1 / 30
TAU = 2 * math.pi
SIDES = {"left": -1, "right": 1}
HOLD_SIGN = (-10.0, 0.0, 20.0)          # rider_arm_left holding the sign up (session 6)


# ==== easing and curves ================================================================================================

def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_in(x):
    x = clamp01(x)
    return x * x * x


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def back_out(x, s=1.7):
    x = clamp01(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def rise(s=1.4):
    return lambda x: back_out(smooth(x), s)


def linear(x):
    return clamp01(x)


def span(t, a, b):
    return clamp01((t - a) / (b - a))


def curve(t, keys):
    """keys: [(t0, v0), (t1, v1[, ease]), ...] -> the value at t, each segment eased by its own curve."""
    if t <= keys[0][0]:
        return keys[0][1]
    for k0, k1 in zip(keys, keys[1:]):
        if k0[0] <= t <= k1[0]:
            e = k1[2] if len(k1) > 2 else smooth
            return k0[1] + (k1[1] - k0[1]) * e((t - k0[0]) / max(1e-9, k1[0] - k0[0]))
    return keys[-1][1]


def vcurve(t, keys):
    """curve() for 3-vectors."""
    return np.array([curve(t, [(k[0], k[1][i]) + tuple(k[2:]) for k in keys]) for i in range(3)])


def decay(t, t0, amp, freq, damp):
    """A damped wobble starting at t0 (a shake, a settle)."""
    if t < t0:
        return 0.0
    d = t - t0
    return amp * math.exp(-damp * d) * math.sin(TAU * freq * d)


class Spring:
    """A damped spring that follows fn(t) (a lagging, overshooting copy): precomputed over the clip."""

    def __init__(self, fn, length, freq=2.4, zeta=0.32, dt=1 / 240):
        w = TAU * freq
        x, v = fn(0.0), 0.0
        self.dt, self.xs = dt, []
        for i in range(int(length / dt) + 2):
            t = i * dt
            a = w * w * (fn(t) - x) - 2 * zeta * w * v
            v += a * dt
            x += v * dt
            self.xs.append(x)

    def __call__(self, t):
        return self.xs[min(len(self.xs) - 1, max(0, int(round(t / self.dt))))]


# ==== a pose ===========================================================================================================

class Pose:
    def __init__(self):
        self.rot, self.pos, self.scale = {}, {}, {}
        self.feet = {s: [0.0, 0.0, 0.0] for s in SIDES}     # ball offset (dy, dz) from the bind pose, toe pitch
        self.ik = True

    def r(self, bone, x=0.0, y=0.0, z=0.0):
        self.rot[bone] = self.rot.get(bone, np.zeros(3)) + np.array([x, y, z], float)
        return self

    def p(self, bone, x=0.0, y=0.0, z=0.0):
        self.pos[bone] = self.pos.get(bone, np.zeros(3)) + np.array([x, y, z], float)
        return self

    def s(self, bone, x=1.0, y=1.0, z=1.0):
        old = self.scale.get(bone, np.ones(3))
        self.scale[bone] = old * np.array([x, y, z], float)
        return self

    def foot(self, side, dy=0.0, dz=0.0, pitch=0.0):
        f = self.feet[side]
        f[0] += dy
        f[1] += dz
        f[2] += pitch
        return self


# ==== the legs =========================================================================================================

def _ang(v):
    return math.atan2(v[1], v[0])        # v = (y, z): the angle a +x turn increases


def _rot2(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])


class Leg:
    def __init__(self, m, side):
        B = s2.bones_of(m)
        yz = lambda g: np.array([B[g].origin[1], B[g].origin[2]], float)
        self.hip, self.knee, self.hock = yz(f"thigh_{side}"), yz(f"shin_{side}"), yz(f"foot_{side}")
        self.ball = np.array([6.0, 2.0])
        self.u, self.w = self.knee - self.hip, self.hock - self.knee
        self.L1, self.L2 = np.linalg.norm(self.u), np.linalg.norm(self.w)
        self.a0, self.b0 = _ang(self.u), _ang(self.w)

    def solve(self, root, dy, dz, pitch):
        """Thigh, shin and foot turns (degrees about x) that put the ball of the foot at its bind spot + (dy, dz), in
        the world, with the root moved by root (y, z), the foot pitched by `pitch` from flat."""
        ball = self.ball + np.array([dy, dz])
        p = math.radians(pitch)
        hock = ball - _rot2(self.ball - self.hock, p) - root
        D = hock - self.hip
        d = float(np.clip(np.linalg.norm(D), abs(self.L1 - self.L2) + 1e-3, self.L1 + self.L2 - 1e-3))
        delta = _ang(D)
        g = math.acos(np.clip((self.L1 ** 2 + d * d - self.L2 ** 2) / (2 * self.L1 * d), -1, 1))
        best = None
        for th1 in (delta + g, delta - g):
            K = self.hip + self.L1 * np.array([math.cos(th1), math.sin(th1)])
            if best is None or K[1] < best[1][1]:          # the knee forward (-z), as built
                best = (th1, K)
        th1, K = best
        th2 = _ang(self.hip + D / np.linalg.norm(D) * d - K)
        a = th1 - self.a0
        b = th2 - self.b0 - a
        return [(math.degrees(v) + 180) % 360 - 180 for v in (a, b, p - a - b)]


# ==== the clips ========================================================================================================

def wave(t, period, phase=0.0):
    return math.sin(TAU * t / period - phase)


def sign_arm(P, t, up, down):
    """rider_arm_left raising the sign (overshooting) at `up`, lowering it at `down`."""
    w = curve(t, [(up, 0.0), (up + 0.28, 1.0, rise(2.0)), (down, 1.0), (down + 0.3, 0.0)])
    P.r("rider_arm_left", *(np.array(HOLD_SIGN) * w))
    P.r("rider_arm_left", z=2.5 * math.sin(TAU * 3.0 * t) * w)   # waggled while it's up


def tail_follow(P, t, yaw, pitch, lag=0.0):
    """The tail chain: per segment a share of yaw/pitch (functions of time), each a step later than the last."""
    for k, (bone, share) in enumerate((("tail0", 0.6), ("tail1", 0.8), ("tail2", 1.0), ("tail_fan", 1.2))):
        tk = t - lag * k
        P.r(bone, x=pitch(tk) * share, y=yaw(tk) * share)


def idle(t, L=3.2):
    P = Pose()
    br = (1 - math.cos(TAU * t / L)) / 2
    P.p("ancestor", y=-2.0 * br)
    P.r("body", x=1.5 * wave(t, L))
    P.s("body", 1 + 0.025 * br, 1 + 0.015 * br, 1 + 0.025 * br)
    # the chicken's glances: snap, hold
    snap = lambda x: back_out(x, 2.2)
    yaw = curve(t, [(0, 0), (0.55, 0), (0.65, 24, snap), (1.45, 24), (1.55, -16, snap), (2.35, -16),
                    (2.45, 6, snap), (3.05, 6), (3.2, 0)])
    cock = curve(t, [(0, 0), (1.45, 0), (1.55, 12, snap), (2.35, 12), (2.45, 0, snap)])
    P.r("hi_head", y=yaw, z=cock)
    P.r("neck", x=1.0 * wave(t, L, 0.5), y=yaw * 0.25)
    P.r("jaw", x=curve(t, [(0, 0), (2.0, 0), (2.06, -12, ease_out), (2.16, 0, ease_in)]))
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=4 * wave(t, L / 2, sd))
    tap = curve(t, [(0, 0), (2.55, 0), (2.65, 1.0, ease_out), (2.75, 0, ease_in), (2.85, 1.0, ease_out),
                    (2.95, 0, ease_in)])
    P.foot("right", dy=2.6 * tap, pitch=12 * tap)     # the toes up, the heel kept off the floor
    tail_follow(P, t, lambda u: 5 * wave(u, L), lambda u: 2 * wave(u, L / 2), lag=0.12)
    # the Rider: looks the other way, taps the club on his shoulder
    P.r("rider", x=1.5 * wave(t, L, 0.6))
    P.r("rider_head", y=-yaw * 0.8, x=3 * wave(t, L, 1.2))
    P.r("rider_arm_right", x=8 * max(0.0, wave(t, L / 4)))
    return P


def gait(P, t, T, stride, duty, lift, droop):
    """Both feet: stance sweeping back along the floor, swing lifting and reaching forward."""
    for side, phase in (("left", 0.0), ("right", 0.5)):
        p = (t / T + phase) % 1.0
        if p < duty:
            s = p / duty
            P.foot(side, dz=-stride / 2 + stride * s)
        else:
            s = (p - duty) / (1 - duty)
            e = smooth(s)
            P.foot(side, dy=lift * math.sin(math.pi * s), dz=stride / 2 - stride * e,
                   pitch=-droop * math.sin(math.pi * s) ** 2)          # toes droop once clear of the floor


def head_bob(t, T, amp):
    """The chicken's head: held still in the world while the body walks on, then snapped forward: two per cycle."""
    step = T / 2
    q = (t % step) / step
    hold = 0.7
    if q < hold:
        return -amp / 2 + amp * (q / hold)
    return amp / 2 - amp * back_out((q - hold) / (1 - hold), 1.2)


def walk(t, T=1.3):
    P = Pose()
    gait(P, t, T, stride=36, duty=0.6, lift=18, droop=35)
    P.p("ancestor", y=-3 * math.cos(2 * TAU * t / T))
    P.r("body", x=-6 + 2 * math.cos(2 * TAU * t / T), y=4 * wave(t, T), z=4 * math.cos(TAU * t / T))
    P.r("neck", x=4 - 2 * math.cos(2 * TAU * t / T - 0.6))
    P.p("hi_head", z=head_bob(t, T, 10), y=-1.5 * math.cos(2 * TAU * t / T - 0.8))
    P.r("hi_head", x=2, y=-3 * wave(t, T))
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=14 * sd * wave(t, T))
    tail_follow(P, t, lambda u: -6 * wave(u, T, 0.6), lambda u: 3 * math.cos(2 * TAU * u / T - 0.8), lag=0.07)
    P.r("rider", x=3 * math.cos(2 * TAU * t / T - 1.0), z=-2 * math.cos(TAU * t / T - 0.6))
    P.r("rider_head", x=4 * math.cos(2 * TAU * t / T - 1.6), y=3 * wave(t, T, 1.0))
    P.r("rider_arm_right", x=6 * wave(t, T / 2, 0.5))
    return P


def run(t, T=0.8):
    P = Pose()
    gait(P, t, T, stride=48, duty=0.45, lift=24, droop=45)
    P.p("ancestor", y=-2 - 5 * math.cos(2 * TAU * t / T))
    P.r("body", x=-15 + 3 * math.cos(2 * TAU * t / T), y=5 * wave(t, T), z=5 * math.cos(TAU * t / T))
    P.r("neck", x=-8 - 3 * math.cos(2 * TAU * t / T - 0.7))
    P.p("hi_head", z=-6, y=-2 * math.cos(2 * TAU * t / T - 1.0))
    P.r("hi_head", x=6)
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=-30, z=-sd * (25 + 25 * wave(t, T / 4)))    # flapping like mad
    tail_follow(P, t, lambda u: -7 * wave(u, T, 0.6), lambda u: -6 + 5 * math.cos(2 * TAU * u / T - 1.0), lag=0.05)
    P.r("rider", x=14 + 4 * math.cos(2 * TAU * t / T - 1.2), z=-3 * math.cos(TAU * t / T - 0.6))
    P.r("rider_head", x=-6 + 6 * math.cos(2 * TAU * t / T - 1.8))
    P.r("rider_arm_right", x=-20 + 10 * wave(t, T / 2))
    return P


def make_stomp(L=2.3):
    root_y = lambda t: curve(t, [(0, 0), (0.35, -3), (0.7, 2, rise()), (1.05, 2), (1.2, -10, ease_in),
                                 (1.7, 0, rise(1.2))])
    rider = Spring(root_y, L, freq=2.2, zeta=0.25)
    hat = Spring(root_y, L, freq=4.0, zeta=0.3)
    pitch = lambda t: curve(t, [(0, 0), (0.35, -2), (0.7, 9, rise()), (1.05, 9), (1.2, -8, ease_in),
                                (1.8, 0, rise(1.0))])
    tail = Spring(lambda t: -pitch(t), L, freq=1.8, zeta=0.28)

    def fn(t):
        P = Pose()
        sign_arm(P, t, 0.0, 1.3)
        lift = curve(t, [(0, 0), (0.2, 0), (0.7, 1.0, rise(1.3)), (1.05, 1.0), (1.2, 0, ease_in)])
        P.foot("right", dy=44 * lift + 2 * math.sin(TAU * 9 * t) * (0.7 < t < 1.05),
               dz=curve(t, [(0, 0), (0.7, -16), (1.2, -10, ease_in), (1.7, -10), (1.95, 0)]),
               pitch=-25 * lift)
        P.foot("right", dy=6 * math.sin(math.pi * span(t, 1.7, 1.95)))       # the step back
        P.p("ancestor", y=root_y(t))
        tremble = 1.2 * math.sin(TAU * 11 * t) * (0.7 < t < 1.05)
        P.r("body", x=pitch(t) + tremble, z=curve(t, [(0, 0), (0.35, 6), (1.05, 6), (1.3, 0)]))
        sq = curve(t, [(0, 0), (1.18, 0), (1.22, 1.0, ease_out), (1.65, 0, back_out)])
        P.s("body", 1 + 0.1 * sq, 1 - 0.14 * sq, 1 + 0.1 * sq)
        P.r("neck", x=curve(t, [(0, 0), (0.7, 6), (1.2, -14, ease_in), (1.7, 0, rise())]))
        P.r("hi_head", x=curve(t, [(0, 0), (0.7, 8), (1.2, -10, ease_in), (1.75, 0, rise())]))
        P.r("jaw", x=curve(t, [(0, 0), (1.2, 0), (1.25, -14, ease_out), (1.6, 0)]))
        for side, sd in SIDES.items():
            P.r(f"arm_{side}", x=curve(t, [(0, 0), (0.7, -30, rise()), (1.2, 10), (1.7, 0)]),
                z=-sd * curve(t, [(0, 0), (0.7, 30, rise()), (1.2, 10), (1.7, 0)]))
        tail_follow(P, t, lambda u: 0.0, tail, lag=0.04)
        bounce = rider(t) - root_y(t)
        P.p("rider", y=-bounce * 1.4)
        P.r("rider", x=-bounce * 0.8)
        P.r("rider_head", x=-bounce * 1.2)
        P.p("hat", y=-(hat(t) - root_y(t)) * 0.6)
        return P
    return fn


def make_roar(L=2.6):
    rear = lambda t: curve(t, [(0, 0), (0.4, -10, smooth), (1.1, 24, rise(1.1)), (1.25, 24), (1.32, 16, ease_out),
                               (1.5, 16), (2.2, 0, smooth)])
    tail = Spring(lambda t: -rear(t) * 0.6, L, freq=1.6, zeta=0.3)
    rider = Spring(rear, L, freq=2.0, zeta=0.35)

    def fn(t):
        P = Pose()
        sign_arm(P, t, 0.0, 0.85)
        P.p("ancestor", y=curve(t, [(0, 0), (0.4, -8), (1.1, 3, rise()), (1.5, 2), (2.2, 0)]))
        trem = 1.0 * math.sin(TAU * 13 * t) * (1.1 < t < 1.26)
        P.r("body", x=rear(t) + trem)
        swell = curve(t, [(0, 0), (0.4, 0), (1.1, 1.0, smooth), (1.26, 1.0), (1.4, -0.35, ease_out),
                          (1.9, 0, back_out)])
        P.s("body", 1 + 0.1 * swell, 1 + 0.07 * swell, 1 + 0.1 * swell)
        P.s("neck", 1 + 0.08 * max(0.0, swell), 1, 1 + 0.08 * max(0.0, swell))
        P.r("neck", x=curve(t, [(0, 0), (0.4, -10), (1.1, 24, rise()), (1.25, 24), (1.3, 4, ease_out),
                                (2.2, 0)]))
        P.r("hi_head", x=curve(t, [(0, 0), (0.4, -8), (1.1, 16, rise()), (1.25, 16), (1.3, -6, ease_out),
                                   (2.2, 0)]) + 0.6 * trem,
            y=decay(t, 1.6, 14, 3.2, 3.0))                                         # the embarrassed shake
        P.p("hi_head", z=curve(t, [(0, 0), (1.25, 0), (1.29, -7, ease_out), (1.6, 0)]))
        P.r("jaw", x=curve(t, [(0, 0), (1.26, 0), (1.29, -20, ease_out), (1.36, -20), (1.46, 0, ease_in)]))
        for side, sd in SIDES.items():
            P.r(f"arm_{side}", x=curve(t, [(0, 0), (0.4, 10), (1.1, -30, rise()), (1.3, -30), (1.8, 0)]),
                z=-sd * curve(t, [(0, 0), (1.1, 35, rise()), (1.3, 35), (1.5, 5, ease_out), (1.9, 0)]))
        tail_follow(P, t, lambda u: 0.0, tail, lag=0.05)
        P.r("rider", x=(rider(t) - rear(t)) * 0.7 + curve(t, [(0, 0), (1.0, 10), (1.3, 14), (2.0, 0)]))
        P.r("rider_head", x=curve(t, [(0, 0), (1.0, 8), (1.3, -12, ease_out), (2.0, 0)]))
        # hands over his ears at the bawk
        ears = curve(t, [(0, 0), (1.0, 0), (1.22, 1.0, rise(1.5)), (1.8, 1.0), (2.2, 0)])
        P.r("rider_arm_left", x=-150 * ears, z=25 * ears)
        P.r("rider_arm_right", x=-120 * ears, z=-35 * ears)
        return P
    return fn


PECKS = [0.6 + 0.24 * k for k in range(5)]


def make_peck(L=2.4):
    def amount(t):
        """0 at the top, 1 with the beak in the ground."""
        for t0 in PECKS:
            if t0 <= t < t0 + 0.24:
                d = t - t0
                if d < 0.13:
                    return ease_in(d / 0.13)
                if d < 0.16:
                    return 1.0
                return 1 - ease_out((d - 0.16) / 0.08)
        return 0.0
    rear = lambda t: curve(t, [(0, 0), (0.55, 1.0, rise(1.2)), (0.6, 1.0), (0.62, 0.3), (1.85, 0.3),
                               (2.3, 0.0)])
    root_y = lambda t: -3 * rear(t) - 17 * amount(t)
    rider = Spring(root_y, L, freq=3.0, zeta=0.3)
    tail = Spring(lambda t: 8 * amount(t) - 6 * rear(t), L, freq=2.5, zeta=0.3)

    def fn(t):
        P = Pose()
        sign_arm(P, t, 0.0, 0.75)
        a, r = amount(t), rear(t)
        P.p("ancestor", y=root_y(t))
        P.r("body", x=6 * r - 48 * a)                    # the beak in the floor 3 blocks ahead, beak first
        P.r("neck", x=20 * r - 60 * a)
        P.r("hi_head", x=15 * r - 0.5 * a, y=decay(t, 1.85, 10, 2.2, 2.2), z=decay(t, 1.9, 8, 1.7, 2.0))
        P.r("jaw", x=-6 * r)
        for side, sd in SIDES.items():
            P.r(f"arm_{side}", x=-10 * r + 25 * a)
        tail_follow(P, t, lambda u: 0.0, tail, lag=0.03)
        P.p("rider", y=-(rider(t) - root_y(t)) * 1.2)
        P.r("rider", x=-12 * r + 18 * a)
        P.r("rider_head", x=6 * a, y=decay(t, 1.85, -12, 2.0, 2.0))
        P.r("rider_arm_right", x=-20 * r)
        return P
    return fn


def make_tail_whip(L=2.2):
    yaw = lambda t: curve(t, [(0, 0), (0.7, 22, rise(1.0)), (0.8, 22), (1.0, -42, ease_in), (1.3, -30, ease_out),
                              (2.1, 0, smooth)])
    lagged = Spring(lambda t: -yaw(t) * 0.9, L, freq=1.7, zeta=0.22)
    rider = Spring(yaw, L, freq=2.0, zeta=0.3)

    def fn(t):
        P = Pose()
        sign_arm(P, t, 0.0, 0.75)
        P.p("ancestor", y=curve(t, [(0, 0), (0.7, -5), (1.0, -2), (1.4, 1, rise()), (2.0, 0)]))
        P.r("body", y=yaw(t), z=curve(t, [(0, 0), (0.7, -5), (1.0, 8, ease_in), (1.6, 0)]),
            x=curve(t, [(0, 0), (0.7, -4), (1.0, 2), (1.6, 0)]))
        look = curve(t, [(0, 0), (0.6, -1.0, rise()), (0.85, -1.0), (1.05, 0.4, ease_out), (1.8, 0)])
        P.r("neck", y=30 * look)
        P.r("hi_head", y=24 * look, z=-6 * look)
        tail_follow(P, t, lambda u: lagged(u) - yaw(u) * 0.2, lambda u: 0.0, lag=0.06)
        P.r("tail_fan", z=curve(t, [(0, 0), (0.8, 0), (1.1, -30, ease_out), (1.9, 0)]))
        for side, sd in SIDES.items():
            P.r(f"arm_{side}", z=-sd * curve(t, [(0, 0), (0.85, 0), (1.0, 25, ease_out), (1.6, 0)]))
        P.r("rider", y=(rider(t) - yaw(t)) * 0.8, z=curve(t, [(0, 0), (1.0, -10), (1.6, 0)]))
        P.r("rider_head", y=-30 * look)
        return P
    return fn


def bonk(t, L=0.9):
    P = Pose()
    swing = curve(t, [(0, 0), (0.25, -40, rise(1.0)), (0.42, 110, ease_in), (0.52, 85, ease_out), (0.9, 0)])
    P.r("rider_arm_right", x=swing)
    P.r("rider", x=curve(t, [(0, 0), (0.25, -6), (0.42, 16, ease_in), (0.9, 0)]),
        z=curve(t, [(0, 0), (0.42, -6), (0.9, 0)]))
    P.r("rider_head", x=curve(t, [(0, 0), (0.25, -8), (0.42, 12, ease_in), (0.9, 0)]))
    P.r("hi_head", y=curve(t, [(0, 0), (0.45, 0), (0.55, 20, ease_out), (0.9, 6)]),
        z=curve(t, [(0, 0), (0.45, 0), (0.55, -6, ease_out), (0.9, 0)]))
    P.r("body", z=decay(t, 0.42, 1.5, 6.0, 6.0))
    return P


def throw(t, L=1.0):
    P = Pose()
    P.r("rider_arm_right", x=curve(t, [(0, 0), (0.3, -150, rise(1.2)), (0.45, 60, ease_in), (0.6, 40), (1.0, 0)]),
        z=curve(t, [(0, 0), (0.3, -15), (0.5, 0), (1.0, 0)]))
    P.r("rider", y=curve(t, [(0, 0), (0.3, -20), (0.45, 18, ease_in), (1.0, 0)]),
        x=curve(t, [(0, 0), (0.3, -8), (0.45, 12, ease_in), (1.0, 0)]))
    P.r("rider_head", x=curve(t, [(0, 0), (0.3, -10), (0.5, 4), (1.0, 0)]))
    return P


def peck_seeds(t, L=1.0):
    P = Pose()
    a = 0.0
    for t0 in (0.15, 0.55):
        d = t - t0
        if 0 <= d < 0.2:
            a = ease_in(d / 0.09) if d < 0.09 else 1 - smooth((d - 0.09) / 0.11)
    P.p("ancestor", y=-14 - 4 * a)
    P.r("body", x=-40 - 6 * a)
    P.r("neck", x=-48 - 6 * a)
    P.r("hi_head", x=4, z=4 * wave(t, L))
    tail_follow(P, t, lambda u: 9 * wave(u, L / 2), lambda u: -14 + 2 * wave(u, L / 2), lag=0.05)
    P.r("tail_fan", y=14 * wave(t, L / 4))
    P.r("rider", x=10, z=2 * wave(t, L))
    P.r("rider_head", x=14, z=10)
    P.r("rider_arm_right", x=-95, z=-20)                       # chin in his hand, bored
    P.r("rider_arm_left", x=-10 + 6 * wave(t, L))
    return P


def flinch(t, L=0.45):
    P = Pose()
    j = curve(t, [(0, 0), (0.06, 1.0, ease_out), (0.45, 0, smooth)])
    P.r("body", x=7 * j)
    P.p("ancestor", y=-2 * j)
    P.r("neck", x=10 * j)
    P.r("hi_head", y=-14 * j, z=8 * j)
    P.r("jaw", x=-10 * j)
    P.r("rider", x=-8 * j)
    tail_follow(P, t, lambda u: 0.0, lambda u: -6 * curve(u, [(0, 0), (0.1, 1.0, ease_out), (0.45, 0)]), lag=0.03)
    return P


def hat_crack(t, L=0.7):
    P = flinch(min(t, 0.45) * 0.8)
    P.r("hi_head", y=decay(t, 0.1, 14, 4.0, 4.0))
    P.r("hat", z=decay(t, 0.05, 9, 5.0, 5.0), x=decay(t, 0.08, 5, 4.0, 5.0))
    P.r("jaw", x=curve(t, [(0, 0), (0.08, -16, ease_out), (0.4, 0)]))
    return P


RELEASE = 0.08                       # the blow lands and the hat leaves the head
GRAVITY = 520.0                      # texels per second squared: about Minecraft's 32 blocks/s2
HAT_V = np.array([-95.0, 125.0, -45.0])   # thrown up and off to the bird's left, a little forward
HAT_CENTRE = 9.0                     # the shell's middle above its rim (the pivot)
HAT_HEIGHT = 20.8                    # the dome top to the rim, with the shards (it rests on its dome)


def _axis_rot(k, deg):
    k = np.asarray(k, float) / np.linalg.norm(k)
    a = math.radians(deg)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


HAT_PIVOT = None                     # the hat bone's origin (set from the rig)


def hat_flight(H0, t):
    """The hat's world matrix at t: a ballistic arc from where the blow caught it, tumbling half a turn (forward along
    its flight) so it lands upside down on its dome; two bounces, a short slide, and it rocks to rest."""
    local_c = np.append(HAT_PIVOT + np.array([0, HAT_CENTRE, 0]), 1.0)
    C0 = (H0 @ local_c)[:3]
    axis = np.cross([0, 1.0, 0], [HAT_V[0], 0, HAT_V[2]])
    rest_y = HAT_HEIGHT - HAT_CENTRE
    a, b, c = 0.5 * GRAVITY, -HAT_V[1], rest_y - C0[1]           # solve y(t) = rest_y
    t_land = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
    d = max(0.0, t - RELEASE)
    if d < t_land:
        C = C0 + HAT_V * d + np.array([0, -0.5 * GRAVITY * d * d, 0])
        th = 180.0 * smooth(d / t_land) * 0.35 + 180.0 * (d / t_land) * 0.65
    else:
        e = d - t_land
        land = C0 + HAT_V * t_land + np.array([0, -0.5 * GRAVITY * t_land ** 2, 0])
        slide = np.array([HAT_V[0], 0, HAT_V[2]]) * 0.12 * (1 - math.exp(-7 * e))
        hop = 0.0
        if e < 0.2:
            hop = 6 * math.sin(math.pi * e / 0.2)
        elif e < 0.32:
            hop = 1.5 * math.sin(math.pi * (e - 0.2) / 0.12)
        C = np.array([land[0], rest_y + hop, land[2]]) + slide
        th = 180.0 + 16 * math.exp(-5 * e) * math.sin(TAU * 2.2 * e)
    R = _axis_rot(axis, th) @ H0[:3, :3]
    H = np.eye(4)
    H[:3, :3] = R
    H[:3, 3] = C - R @ local_c[:3]
    return H


def hat_off(t, L=1.9):
    """The first big hit. The blow (from its right) snaps the head aside and the hat flies (hat_flight); it recoils,
    follows the hat with its eyes all the way down, glares at it with two indignant clacks, shakes it off."""
    P = Pose()
    P.flight, P.release = hat_flight, RELEASE
    k = curve(t, [(0, 0), (0.06, 1.0, ease_out), (0.5, 0.15, smooth), (0.9, 0)])
    watch = curve(t, [(0, 0), (0.35, 0), (0.6, 1.0, rise(1.2)), (1.45, 1.0), (1.8, 0)])
    follow = curve(t, [(0, 0), (0.45, 0), (0.6, 14), (1.05, -20, smooth), (1.45, -20), (1.8, 0)])
    P.r("hi_head", y=22 * k + 30 * watch + decay(t, 1.55, 8, 3.0, 4.0), z=16 * k + 4 * watch, x=10 * k + follow)
    P.r("neck", x=8 * k + curve(t, [(0, 0), (1.0, 0), (1.15, -8), (1.45, -8), (1.8, 0)]), y=10 * watch)
    P.r("body", z=-5 * k + decay(t, 0.06, 2.0, 2.5, 4.0), x=4 * k)
    P.p("ancestor", y=-3 * k)
    P.r("jaw", x=curve(t, [(0, 0), (0.06, -16, ease_out), (0.4, 0), (1.15, 0), (1.2, -10, ease_out), (1.27, 0, ease_in),
                           (1.33, -10, ease_out), (1.4, 0, ease_in)]))
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=-12 * k, z=-sd * 10 * k)
    tail_follow(P, t, lambda u: -8 * curve(u, [(0, 0), (0.1, 1.0, ease_out), (0.7, 0)]),
                lambda u: -5 * curve(u, [(0, 0), (0.1, 1.0, ease_out), (0.7, 0)]), lag=0.05)
    P.r("rider", x=curve(t, [(0, 0), (0.06, 14, ease_out), (0.5, 0)]))
    P.r("rider_head", x=curve(t, [(0, 0), (0.06, 18, ease_out), (0.5, 0), (0.75, 12), (1.1, -10), (1.6, 0)]),
        y=curve(t, [(0, 0), (0.45, 0), (0.65, 45, rise()), (1.4, 45), (1.8, 0)]))
    return P


def spawn(t, L=2.6):
    P = Pose()
    P.ik = False
    pop = curve(t, [(0, 0), (0.5, 0), (0.75, 1.0, ease_out)])
    sq = curve(t, [(0, 0), (0.5, 0), (0.72, 1.0, ease_out), (0.88, -1.0, smooth), (1.3, 0, back_out)])
    size = 0.55 + 0.45 * back_out(span(t, 0.5, 1.2), 1.6)
    P.s("ancestor", size * (1 - 0.1 * sq), size * (1 + 0.22 * sq), size * (1 - 0.1 * sq))
    curl = 1 - smooth(span(t, 0.55, 1.1))
    wig = 3 * math.sin(TAU * 7 * t) * (0.25 < t < 0.5)
    P.r("body", x=-25 * curl + wig + curve(t, [(0, 0), (1.9, 0), (2.15, 8, rise()), (2.6, 3)]),
        z=wig * 0.6)
    P.r("neck", x=-40 * curl + curve(t, [(0, 0), (1.9, 0), (2.15, 10, rise()), (2.6, 3)]))
    P.r("hi_head", x=-30 * curl, y=decay(t, 1.3, 26, 3.0, 2.4))
    P.r("hat", z=decay(t, 1.35, 10, 3.0, 2.6))
    for k, b in enumerate(("tail0", "tail1", "tail2", "tail_fan")):
        P.r(b, x=20 * curl + decay(t, 0.75 + 0.05 * k, 10, 2.2, 3.0))
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=30 * curl, z=-sd * curve(t, [(0, 0), (1.9, 0), (2.1, 20, rise()), (2.6, 0)]))
    # the Rider pops up after
    ry = curve(t, [(0, -24), (1.3, -24), (1.5, 0, rise(2.0))])
    P.p("rider", y=ry)
    P.s("rider", 1, 1 + 0.25 * curve(t, [(0, 0), (1.3, 0), (1.42, 1.0, ease_out), (1.65, 0, back_out)]), 1)
    P.r("rider_arm_right", x=curve(t, [(0, 0), (1.5, 0), (1.7, -150, rise()), (2.4, -150), (2.6, 0)]),
        z=-20 * math.sin(TAU * 4 * t) * (1.7 < t < 2.4))
    P.r("rider_head", y=decay(t, 1.5, 15, 2.0, 2.0))
    return P


def dazed(t, L=2.8):
    P = Pose()
    orb = smooth(span(t, 0.0, 0.4)) * (1 - 0.6 * smooth(span(t, 1.6, 2.2)))
    ang = TAU * 0.9 * t
    sit = curve(t, [(0, 0), (1.3, 0), (1.55, 0.15), (2.0, 1.0, ease_in), (2.15, 0.93, ease_out), (2.4, 1.0)])
    P.p("ancestor", y=-40 * sit)
    for side, sd in SIDES.items():                          # two unsteady little steps
        P.foot(side, dy=8 * math.sin(math.pi * span(t, 0.5 + 0.3 * (sd > 0), 0.75 + 0.3 * (sd > 0))),
               dz=sd * 4 * smooth(span(t, 0.5, 1.1)))
    P.r("body", x=6 * orb * math.cos(ang) - 10 * sit, z=8 * orb * math.sin(ang) + 6 * sit)
    sq = curve(t, [(0, 0), (1.98, 0), (2.03, 1.0, ease_out), (2.4, 0, back_out)])
    P.s("body", 1 + 0.08 * sq, 1 - 0.1 * sq, 1 + 0.08 * sq)
    P.r("neck", x=-8 * orb * math.cos(ang - 0.7) - 28 * sit, z=10 * orb * math.sin(ang - 0.7) + 14 * sit)
    P.r("hi_head", x=-8 * orb * math.cos(ang - 1.4) - 14 * sit, z=14 * orb * math.sin(ang - 1.4) + 28 * sit,
        y=10 * sit)
    P.r("jaw", x=-6 * orb - 14 * sit)
    for side, sd in SIDES.items():
        P.r(f"arm_{side}", x=-15 + 20 * sit, z=-sd * (20 * orb + 30 * sit))
    for k, b in enumerate(("tail0", "tail1", "tail2", "tail_fan")):
        P.r(b, y=12 * orb * math.sin(ang - 0.6 * (k + 1)), x=6 * sit + decay(t, 2.0 + 0.04 * k, 10, 2.4, 3.5))
    P.r("rider", z=curve(t, [(0, 0), (1.9, 6), (2.15, 34, ease_in), (2.3, 30, ease_out), (2.8, 31)]),
        x=6 * orb * math.cos(ang - 1.0))
    P.r("rider_head", z=curve(t, [(0, 0), (2.1, 0), (2.3, 18, ease_out)]) + 6 * orb * math.sin(ang - 1.6))
    P.r("rider_arm_right", x=curve(t, [(0, 0), (2.0, 0), (2.25, -60, ease_out), (2.8, -55)]))
    return P


def clips():
    """name -> (length, loop, fn, variant shown over time)."""
    tell = lambda pic, up, down: (lambda t: ("rider_sign", f"sign_{pic}") if up <= t < down + 0.15 else ())
    return {
        "idle": (3.2, "loop", idle, lambda t: ()),
        "walk": (1.3, "loop", walk, lambda t: ()),
        "run": (0.8, "loop", run, lambda t: ()),
        "stomp": (2.3, "once", make_stomp(), tell("stomp", 0.0, 1.3)),
        "roar": (2.6, "once", make_roar(), tell("roar", 0.0, 0.85)),
        "peck": (2.4, "once", make_peck(), tell("peck", 0.0, 0.75)),
        "tail_whip": (2.2, "once", make_tail_whip(), tell("whip", 0.0, 0.75)),
        "bonk": (0.9, "once", bonk, lambda t: ()),
        "throw": (1.0, "once", throw, lambda t: ()),
        "peck_seeds": (1.0, "loop", peck_seeds, lambda t: ()),
        "flinch": (0.45, "once", flinch, lambda t: ()),
        "hat_crack": (0.7, "once", hat_crack, lambda t: ("hat_cracked",)),
        "hat_off": (1.9, "once", hat_off, lambda t: ("hat_cracked",) + (("crest_bare",) if t >= 0.08 else ())),
        "spawn": (2.6, "once", spawn, lambda t: ()),
        "dazed": (2.8, "hold", dazed, lambda t: ("ruffle", "ruffle_neck", "rider_sign", "sign_dazed", "-hat", "crest_bare")),
    }


# ==== tracks ===========================================================================================================

def apply_pose(m, legs, P):
    B = s2.bones_of(m)
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    for b, r in P.rot.items():
        B[b].rotation = [float(v) for v in r]
    if P.ik:
        root = P.pos.get("ancestor", np.zeros(3))
        for side, leg in legs.items():
            dy, dz, pitch = P.feet[side]
            a, b, f = leg.solve(np.array([root[1], root[2]]), dy, dz, pitch)
            B[f"thigh_{side}"].rotation = [a, 0.0, 0.0]
            B[f"shin_{side}"].rotation = [b, 0.0, 0.0]
            B[f"foot_{side}"].rotation = [f, 0.0, 0.0]


def tracks(m, legs, length, loop, fn):
    global HAT_PIVOT
    HAT_PIVOT = np.array(s2.bones_of(m)["hat"].origin, float)
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, DT)] + [length]
    out, prev = {}, {}
    H0 = None
    for t in times:
        P = fn(t)
        apply_pose(m, legs, P)
        if getattr(P, "flight", None) is not None and t >= P.release:
            if H0 is None:                       # where the blow caught the hat
                Pr = fn(P.release)
                apply_pose(m, legs, Pr)
                H0 = pose_matrices(m, Pr)["hat"]
                apply_pose(m, legs, P)
            set_world(m, P, "hat", P.flight(H0, t))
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
            if any(any(abs(v - rest) > (0.05 if name == "rotation" else 1e-3) for v in k[1]) for k in keys):
                if loop == "loop":
                    keys = keys[:-1] + [(keys[-1][0], keys[0][1])]
                c2[name] = [(t, v, "catmullrom") for t, v in keys]
        if c2:
            clean[b] = c2
    return clean


def pose_matrices(m, P):
    """World matrices of every bone for the rig as posed now (rotations on the bones, P's positions and scales)."""
    bones = {}
    for g in m.groups:
        ch = {}                                  # the sampler adds the bones' own rotation (set by apply_pose)
        if g.name in P.pos:
            ch["position"] = [(0.0, tuple(P.pos[g.name]), "linear"), (1.0, tuple(P.pos[g.name]), "linear")]
        if g.name in P.scale:
            ch["scale"] = [(0.0, tuple(P.scale[g.name]), "linear"), (1.0, tuple(P.scale[g.name]), "linear")]
        bones[g.name] = ch
    return matrices(m, bones, 0.0)


def euler_of(R):
    """Degrees (x, y, z) with R = Rz Ry Rx, bosskit's order."""
    y = -math.asin(max(-1.0, min(1.0, R[2, 0])))
    x = math.atan2(R[2, 1], R[2, 2])
    z = math.atan2(R[1, 0], R[0, 0])
    return np.degrees([x, y, z])


def set_world(m, P, name, H):
    """Poses one bone so its world matrix is H: its rotation and its position key, from its parent's matrix."""
    B = s2.bones_of(m)
    g = B[name]
    P.pos.pop(name, None)
    parent = pose_matrices(m, P)[g.parent.name]
    Ml = np.linalg.inv(parent) @ H
    r = euler_of(Ml[:3, :3])
    o = np.array(g.origin, float)
    g.rotation = [float(v) for v in r]
    P.rot[name] = r
    P.pos[name] = Ml[:3, 3] - o + Ml[:3, :3] @ o


# ==== checks ===========================================================================================================

FOOT_BONES = {f"foot_{s}" for s in SIDES}


def posed(m, tr, t):
    mats = matrices(m, as_tracks(tr), t)
    for c in m.cubes:
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        yield c, (M @ pts)[:3].T


def floor_check(m, tr, length, shown_fn, dt=0.05):
    """The lowest point of the body (not the feet) and the feet's lowest and highest planted heights, in blocks."""
    body, feet = 1e9, 1e9
    for t in np.arange(0, length + 1e-6, dt):
        hide = hidden_at(m, shown_fn(float(t)))
        for c, pts in posed(m, tr, float(t)):
            if c in hide:
                continue
            y = float(pts[:, 1].min())
            if c.group.name in FOOT_BONES:
                feet = min(feet, y)
            elif not any(g.name == "hat" for g in s2.subtree_up(c.group)):
                body = min(body, y)
    return {"body_lowest": round(body / 16, 2), "feet_lowest": round(feet / 16, 2)}


def hidden_at(m, shown):
    show = {s for s in shown if not s.startswith("-")}
    hide_extra = {s[1:] for s in shown if s.startswith("-")}
    if "hat_cracked" in show:
        hide_extra.add("hat_whole")
    if "crest_bare" in show:
        hide_extra.add("crest_hat")
    out = set()
    for c in m.cubes:
        names = []
        g = c.group
        while g is not None and hasattr(g, "name") and g.name != "root":
            names.append(g.name)
            g = g.parent
        if any(n in hide_extra for n in names):
            out.add(c)
        elif any(n in s6.HIDDEN_BONES and n not in show for n in names):
            out.add(c)
    return out


# ==== lit GIFs =========================================================================================================

FPS = 15
VIEWS = {
    "hero": {"location": (13, 15, 10), "target": (0, -0.6, 4.6), "scale": 17.5},
    "front_left": {"location": (-12, 15, 9), "target": (0, -0.6, 4.6), "scale": 17.5},
    "side": {"location": (22, 0, 5), "target": (0, -1.0, 4.6), "scale": 19.0},
    "back": {"location": (-10, -15, 11), "target": (0, -0.6, 4.6), "scale": 18.0},
}
VIEW_OF = {"walk": "side", "run": "side", "peck": "side", "tail_whip": "back", "stomp": "front_left",
           "roar": "front_left", "hat_off": "front_left", "throw": "front_left", "dazed": "front_left"}


def gif(m, bb, name, length, tr, shown_fn, atlas_path, view):
    tmp = OUT / "lit" / "_tmp" / name
    times = [float(t) for t in np.arange(0, length + 1e-6, 1 / FPS)]

    def frame(it):
        i, t = it
        hide = hidden_at(m, shown_fn(t))
        boxes = [{"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False,
                  "uv": bb["elements"][j]["faces"]}
                 for j, (c, pts) in enumerate(posed(m, tr, t)) if c not in hide]
        out = tmp / f"f{i:03d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes,
                                   "views": [dict(view, name="frame", player=True, res=(600, 480))],
                                   "player_at": (5.0, 3.0)}), encoding="utf-8")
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
    for p in tmp.rglob("*"):
        if p.is_file():
            p.unlink()
    return path


# ==== main =============================================================================================================

def main(argv):
    wanted = [a for a in argv if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    m, _, _ = s6.rig()
    legs = {s: Leg(m, s) for s in SIDES}
    # the solver must put the feet back where they were built
    a, b, f = legs["left"].solve(np.zeros(2), 0, 0, 0)
    assert max(abs(a), abs(b), abs(f)) < 1e-6, (a, b, f)
    all_clips = clips()
    chosen = {k: v for k, v in all_clips.items() if not wanted or k in wanted}
    built, report = {}, {}
    for name, (length, loop, fn, shown) in chosen.items():
        tr = tracks(m, legs, length, loop, fn)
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
    rp = OUT / "report.json"
    full = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() and wanted else {}
    full.update(report)
    rp.write_text(json.dumps(full, indent=1) + "\n", encoding="utf-8")
    if "--gifs" in argv:
        atlas_path = s6.OUT / f"{NAME}.png"
        for name, (length, loop, tr, shown) in built.items():
            view = VIEWS[VIEW_OF.get(name, "hero")]
            print("gif", gif(m, rig, name, length, tr, shown, atlas_path, view), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
