"""Corrupted Colossus, session 7: animation (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

Authored as motion, not a few poses blended in joint space:
- **Limbs aimed in the world.** Every key pose is turned into world directions for each upper limb and lower limb,
  plus the fist's or foot's own turn. Clips blend those (directions along the sphere, the turns as quaternions) with
  anticipation, overshoot and settle, and each frame's bone turn carries on from the last frame's, so no arm ever
  flips its roll, even swung overhead.
- **Grounded.** Each frame the whole model is set down on its lowest point (a position key on the root), so the planted
  knuckles and feet stay on the floor and the body's bob comes out of the gait itself.
- **A gait from limb phases.** The knuckle-walk is a lateral sequence: left foot, left hand, right foot, right hand, a
  quarter apart. Each limb has a stance that sweeps back along the floor and a swing that tucks and reaches forward.
  The body rolls onto the planted side and the head counter-turns.
- **The V8 runs.** Each of the eight pistons follows its own crank phase in a V8 firing order (1-8-4-3-6-5-7-2), at an
  engine speed set per clip:
  - idling at rest;
  - faster at the walk;
  - revving up through the slam's wind-up, stalled by the impact;
  - racing in the overload;
  - coughing to a stop at death, and spluttering into life at the spawn.
  The loops' speeds are whole cycles per loop, so they repeat seamlessly.

Clips, timed to CorruptedColossus.java (session 8 puts the hits on the contacts):

| Clip | Length | What happens |
|---|---|---|
| idle | 3.2 s loop | Breathing that heaves the hump, weight shifting from fist to fist, the head looking about, the engine idling. |
| walk | 1.6 s loop | The knuckle-walk; the engine pulling. |
| slam | 2.6 s once | The 25-tick telegraph. A crouch, then it rears up with both fists locked overhead, trembling, the engine screaming (0.25-1.05 s). It drives both fists into the ground at 1.25 s (contact, the slam), sinks deeper, settles, stands. |
| smash | 1.2 s once | Melee: the right arm drawn back and up, a backhand haymaker across the front (contact 0.5 s), the follow-through, the recovery. |
| overload | 3.2 s once | Below 30%: a crouch, it rears up and roars (head thrown back), beats its chest four times, roars again, drops back to its knuckles. The engine races. |
| flinch | 0.45 s once | A hit: it jolts back, the head snaps aside. |
| spawn | 3.4 s once | The ritual arrival: it starts slumped and dark; the engine splutters, catches and runs; it pushes up, rears and roars, drops to its knuckles. |
| death | 3.4 s hold | It staggers and lists, the engine coughing and slowing. The knees give and it slumps onto its side; the last pistons stop. |

Run from the repository root, after colossus_s6.py, with the folder holding assets/ from the 26.2 client as the
argument: `python tools/art/bosses/colossus_s7.py <client folder> [clip ...] [--server] [--gifs]`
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
from bosses import archevoker_s6 as a6, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3, colossus_s4 as s4, colossus_s6 as s6  # noqa: E402
from bosses.dread_s2 import bones_of  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s7 import animations, as_tracks, jumps, pick, true_jump  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.heartwood_s2 import euler, turn_to  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s7_animation"
NAME = s4.NAME
SIDES = s2.SIDES
DT = 1 / 40                                              # key spacing (dense: the motion is authored, not blended)


# ==== easing ===========================================================================================================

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


def back_out(x, s=1.6):
    x = clamp01(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def rise(s=1.4):
    """Eases in from rest and overshoots at the end: a heavy body heaving itself up."""
    return lambda x: back_out(smooth(x), s)


def span(t, a, b):
    return clamp01((t - a) / (b - a))


# ==== quaternions ======================================================================================================

def quat(R):
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return np.array([0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s])
    i = int(np.argmax([R[0, 0], R[1, 1], R[2, 2]]))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1 + R[i, i] - R[j, j] - R[k, k]) * 2
    q = np.zeros(4)
    q[0] = (R[k, j] - R[j, k]) / s
    q[1 + i] = 0.25 * s
    q[1 + j] = (R[j, i] + R[i, j]) / s
    q[1 + k] = (R[k, i] + R[i, k]) / s
    return q


def mat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(A, B, w):
    qa, qb = quat(A), quat(B)
    if qa @ qb < 0:
        qb = -qb
    return mat(qa * (1 - w) + qb * w)                   # nlerp: close keys, so it is as good as a slerp


# ==== poses as world directions ========================================================================================

LIMBS = (("arms", ("arm", "forearm", "fist")), ("legs", ("thigh", "shin", "foot")))


def explicit(m, info, spec):
    """A session 2 pose spec (swings or world directions) as world directions: the spine, the turns, the head, and per
    limb the upper and lower bones' directions and the end bone's own turn (a matrix)."""
    s2.pose(m, info, spec)
    B = bones_of(m)
    out = {"spine": _n(spec.get("spine", info["spine"])), "yaw": float(spec.get("yaw", 0)),
           "roll": float(spec.get("roll", 0)), "head": np.array(spec.get("head", (0, 0, 0)), float)}
    for kind, (n0, n1, n2) in LIMBS:
        out[kind] = {}
        for sd, side in SIDES.items():
            a, b, c = info[kind][sd]
            Wu = B[f"{n0}_{side}"].world_matrix()[:3, :3]
            Wf = B[f"{n1}_{side}"].world_matrix()[:3, :3]
            We = B[f"{n2}_{side}"].world_matrix()[:3, :3]
            out[kind][sd] = {"up": Wu @ _n(b - a), "low": Wf @ _n(c - b), "end": Wf.T @ We}
    return out


def sdir(a, b, w):
    """Directions blended along the sphere at an even angular speed. When a and b almost oppose, the swing goes
    through the front (-z), the way an arm is raised or a body pitched."""
    a, b = _n(a), _n(b)
    c = float(np.clip(a @ b, -1, 1))
    th = math.acos(c)
    if th < 1e-4:
        return a
    if th > math.radians(168):
        axis = np.cross(a, np.array([0, 0, -1.0]))
        if np.linalg.norm(axis) < 1e-3:
            axis = np.array([1.0, 0, 0])
        axis = _n(axis)
        perp = _n(np.cross(axis, a))
        return _n(a * math.cos(th * w) + perp * math.sin(th * w))
    return _n((a * math.sin((1 - w) * th) + b * math.sin(w * th)) / math.sin(th))


def mix(A, B, w):
    out = {"spine": sdir(A["spine"], B["spine"], w), "yaw": A["yaw"] + (B["yaw"] - A["yaw"]) * w,
           "roll": A["roll"] + (B["roll"] - A["roll"]) * w, "head": A["head"] + (B["head"] - A["head"]) * w}
    for kind, _ in LIMBS:
        out[kind] = {sd: {"up": sdir(A[kind][sd]["up"], B[kind][sd]["up"], w),
                          "low": sdir(A[kind][sd]["low"], B[kind][sd]["low"], w),
                          "end": slerp(A[kind][sd]["end"], B[kind][sd]["end"], w)} for sd in SIDES}
    return out


def nudge(X, yaw=0.0, roll=0.0, head=(0, 0, 0), pitch=0.0, topple=None):
    """Small additive overlays (breathing, trembling, the counter-turned head), and the whole body's topple (death)."""
    Y = dict(X)
    if topple is not None:
        Y["topple"] = topple
    Y["yaw"] = X["yaw"] + yaw
    Y["roll"] = X["roll"] + roll
    Y["head"] = X["head"] + np.array(head, float)
    if pitch:
        Y["spine"] = _n(s2.rx(pitch) @ X["spine"])
    return Y


def place(m, info, X, state):
    """Sets the rig's bones to X. Each limb's turn carries on from the previous frame's (state), so it never flips."""
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    B = bones_of(m)
    B["colossus"].rotation = [float(X.get("topple", 0.0)), 0.0, 0.0]          # the whole body tipping forward
    Rb = s2.ry(X["yaw"]) @ s2.rz(X["roll"]) @ turn_to(info["spine"], X["spine"])
    B["body"].rotation = [float(v) for v in euler(Rb)]
    h = X["head"]
    B["hi_head"].rotation = [float(v) for v in euler(s2.rz(h[2]) @ s2.ry(h[1]) @ s2.rx(h[0]))]
    for kind, (n0, n1, n2) in LIMBS:
        P = Rb if kind == "arms" else np.eye(3)
        for sd, side in SIDES.items():
            a, b, c = info[kind][sd]
            u0, f0 = _n(b - a), _n(c - b)
            L = X[kind][sd]
            key = (kind, sd)
            if key in state:
                pu, pRu, pf, pRf = state[key]
                Ru = turn_to(pu, L["up"]) @ pRu
                Rf = turn_to(pf, L["low"]) @ pRf
            else:
                Ru = turn_to(P @ u0, L["up"]) @ P
                Rf = turn_to(Ru @ f0, L["low"]) @ Ru
            state[key] = (L["up"], Ru, L["low"], Rf)
            B[f"{n0}_{side}"].rotation = [float(v) for v in euler(P.T @ Ru)]
            B[f"{n1}_{side}"].rotation = [float(v) for v in euler(Ru.T @ Rf)]
            B[f"{n2}_{side}"].rotation = [float(v) for v in euler(L["end"])]


# ==== key poses ========================================================================================================

def mirror_arms(up, low, end=(0, 0, 0)):
    """{-1: ..., 1: ...} from the left arm's directions (x flips for the right; the end turn's y and z flip too)."""
    return {-1: {"up": up, "low": low, "end": end},
            1: {"up": (-up[0], up[1], up[2]), "low": (-low[0], low[1], low[2]), "end": (end[0], -end[1], -end[2])}}


KEYS = dict(s2.POSES, **{
    # session 7: the slam's fists angled forward so they meet the floor with the feet (measured: within a unit), and
    # its overshoot within the quarter-block the fists may drive into the ground
    "slam": dict(s2.POSES["slam"], arms=mirror_arms((0.075, -0.415, -0.905), (0.07, -0.56, -0.825))),
    "crouch": {"spine": (0, 0.52, -0.85), "head": (-10, 0, 0),
               "arms": {-1: {"swing": -6, "bend": 14}, 1: {"swing": -6, "bend": 14}},
               "legs": {-1: {"swing": 16, "bend": -22}, 1: {"swing": 16, "bend": -22}}},
    "slam_over": {"spine": (0, 0.14, -0.99), "head": (-24, 0, 0),
                  "arms": mirror_arms((0.09, -0.32, -0.94), (0.08, -0.54, -0.84)),
                  "legs": {-1: {"swing": 24, "bend": -30}, 1: {"swing": 24, "bend": -30}}},
    "smash_wind": {"yaw": -26, "roll": -4, "head": (0, 14, 0),
                   "arms": {1: {"up": (0.6, 0.6, 0.5), "low": (0.3, 0.85, 0.42), "end": (0, 0, 30)}, -1: {"swing": -4}},
                   "legs": {-1: {"swing": 10}, 1: {"swing": -12}}},
    # session 8: the haymaker comes down from the raised wind-up and cuts across at a player's chest (it passed 5.5
    # blocks up, over everyone's head)
    "smash": dict(s2.POSES["smash"], arms={1: {"up": (-0.4, -0.74, -0.54), "low": (-0.5, -0.76, -0.41), "end": (0, 0, 45)},
                                           -1: {"swing": -6}}),
    "smash_follow": {"yaw": 44, "roll": 8, "head": (0, -24, 0),
                     "arms": {1: {"up": (-0.75, -0.55, -0.37), "low": (-0.9, -0.42, -0.1), "end": (0, 0, 60)},
                              -1: {"swing": -8}},
                     "legs": {-1: {"swing": 12}, 1: {"swing": -14}}},
    "roar": {"spine": (0, 0.97, -0.22), "head": (38, 0, 0),
             "arms": mirror_arms((-0.85, 0.2, -0.45), (-0.5, 0.75, -0.42), (0, 0, -30)),
             "legs": {-1: {"swing": 12, "bend": -4}, 1: {"swing": 12, "bend": -4}}},
    "beat_l": {"spine": (0, 0.95, -0.3), "head": (24, 8, 0),
               "arms": {-1: {"up": (-0.62, -0.5, -0.6), "low": (0.78, 0.45, -0.44), "end": (0, 0, -40)},
                        1: {"up": (0.75, -0.15, -0.64), "low": (0.35, 0.45, -0.82), "end": (0, 0, 30)}},
               "legs": {-1: {"swing": 12, "bend": -4}, 1: {"swing": 12, "bend": -4}}},
    "beat_r": {"spine": (0, 0.95, -0.3), "head": (24, -8, 0),
               "arms": {1: {"up": (0.62, -0.5, -0.6), "low": (-0.78, 0.45, -0.44), "end": (0, 0, 40)},
                        -1: {"up": (-0.75, -0.15, -0.64), "low": (-0.35, 0.45, -0.82), "end": (0, 0, -30)}},
               "legs": {-1: {"swing": 12, "bend": -4}, 1: {"swing": 12, "bend": -4}}},
    "flinch": {"spine": (0, 0.8, -0.6), "head": (14, -22, 6),
               "arms": {-1: {"swing": -8}, 1: {"swing": -10}}, "legs": {-1: {"swing": 4}, 1: {"swing": 4}}},
    "stagger": {"spine": (0.2, 0.62, -0.76), "roll": 12, "head": (-18, 18, 14),
                "arms": {-1: {"swing": -20, "bend": 20}, 1: {"swing": 10, "splay": 10}},
                "legs": {-1: {"swing": 25, "bend": -35}, 1: {"swing": 5}}},
    # searched (session 7): the lowest chest with the face, fists and folded knees on the floor
    "dead": {"spine": (0.08, 0.1, -0.99), "roll": 10, "head": (30, 30, 22),
             "arms": {-1: {"up": (-0.72, -0.25, -0.64), "low": (-0.35, -0.2, -0.92), "end": (0, 0, -40)},
                      1: {"up": (0.62, -0.35, -0.7), "low": (0.5, -0.25, -0.83), "end": (0, 0, 30)}},
             "legs": {-1: {"swing": 15, "bend": -60}, 1: {"swing": 9, "bend": -52}}},
    "slump": {"spine": (0, 0.12, -0.99), "head": (-34, 0, 0),
              "arms": {-1: {"swing": -34, "bend": 40}, 1: {"swing": -34, "bend": 40}},
              "legs": {-1: {"swing": 40, "bend": -60}, 1: {"swing": 40, "bend": -60}}},
})


def keyposes(m, info):
    return {k: explicit(m, info, spec) for k, spec in KEYS.items()}


def timeline(K, t, keys):
    """keys: [(t0, pose), (t1, pose, ease), ...]; the pose at t (each segment eased by its own curve)."""
    if t <= keys[0][0]:
        return K[keys[0][1]]
    for k0, k1 in zip(keys, keys[1:]):
        if k0[0] <= t <= k1[0]:
            ease = k1[2] if len(k1) > 2 else smooth
            return mix(K[k0[1]], K[k1[1]], ease((t - k0[0]) / max(1e-9, k1[0] - k0[0])))
    return K[keys[-1][1]]


# ==== the engine =======================================================================================================

FIRING = {"piston_l0": 0, "piston_r3": 1, "piston_r0": 2, "piston_l3": 3, "piston_r2": 4, "piston_l1": 5,
          "piston_r1": 6, "piston_l2": 7}             # 1-8-4-3-6-5-7-2 over the two banks
STROKE = 6.0


def crank(rpm_fn, t, dt=1 / 240):
    """Revolutions turned by time t: the integral of the engine speed (revolutions a second)."""
    n = max(1, int(t / dt))
    return sum(rpm_fn(i * t / n) for i in range(n)) * t / n


def piston_offsets(info, rev):
    """Each piston's slide along its bank (bind frame) at `rev` crank revolutions."""
    out = {}
    for name, (top, d) in info["pistons"].items():
        k = STROKE * (0.5 - 0.5 * math.cos(2 * math.pi * (rev + FIRING[name] / 8)))
        out[name] = d * (k - info["piston_stroke"][name])
    return out


# ==== the clips ========================================================================================================

def walk_spec(t, length=1.6):
    """The knuckle-walk at time t: a lateral sequence, each limb in stance or swing; the body rolls onto its planted
    side, the head counter-turns."""
    p = t / length
    phase = {("legs", -1): 0.0, ("arms", -1): 0.25, ("legs", 1): 0.5, ("arms", 1): 0.75}
    amp = {"arms": (24, 40), "legs": (20, 42)}
    spec = {"arms": {}, "legs": {}}
    for (kind, sd), ph in phase.items():
        u = (p - ph) % 1
        A, lift = amp[kind]
        duty = 0.62
        if u < duty:
            sw, bend = A * (1 - 2 * u / duty), 0.0
        else:
            s = (u - duty) / (1 - duty)
            sw, bend = -A + 2 * A * smooth(s), -lift * math.sin(math.pi * s)
        spec[kind][sd] = {"swing": sw, "bend": bend}
    roll = 5.5 * math.sin(2 * math.pi * p)
    yaw = 6 * math.sin(2 * math.pi * (p + 0.25))
    spec["spine"] = tuple(s2.rx(3.5 * math.sin(4 * math.pi * p)) @ np.array([0, 1, -1.0]) / math.sqrt(2))
    spec["roll"], spec["yaw"] = roll, yaw
    spec["head"] = (2 * math.sin(4 * math.pi * p + 1), -yaw * 0.8, -roll * 0.5)
    return spec


def idle_spec(t, length=3.2):
    p = t / length
    breath = math.sin(2 * math.pi * p * 2)
    look = math.sin(2 * math.pi * p)
    return {"spine": tuple(s2.rx(1.6 * breath) @ np.array([0, 1, -1.0]) / math.sqrt(2)), "roll": 1.2 * look,
            "head": (3 * breath, 14 * smooth(0.5 + 0.5 * look) - 7, 2 * look),
            "arms": {-1: {"swing": 2 * look, "bend": -2 * breath}, 1: {"swing": -2 * look, "bend": 2 * breath}},
            "legs": {-1: {"swing": 1.5 * breath}, 1: {"swing": 1.5 * breath}}}


def tremble(t, amount):
    return amount * (math.sin(t * 2 * math.pi * 13) * 0.6 + math.sin(t * 2 * math.pi * 21 + 1) * 0.4)


def clips(m, info):
    K = keyposes(m, info)
    idle0 = K["idle"]

    def from_spec(fn):
        return lambda t: explicit(m, info, fn(t))

    def slam(t):
        X = timeline(K, t, [(0, "idle"), (0.25, "crouch"), (0.7, "rear", rise(1.3)), (1.02, "rear"),
                            (1.25, "slam", lambda x: clamp01(x) ** 2), (1.38, "slam_over", ease_out), (1.62, "slam"), (2.6, "idle")])
        k = tremble(t, 2.2) * (span(t, 0.7, 0.8) - span(t, 1.0, 1.06))
        return nudge(X, roll=k, head=(k, k * 1.5, 0))

    def smash(t):
        return timeline(K, t, [(0, "idle"), (0.28, "smash_wind"), (0.5, "smash", lambda x: clamp01(x) ** 2),
                               (0.72, "smash_follow", ease_out), (1.2, "idle")])

    def overload(t):
        X = timeline(K, t, [(0, "idle"), (0.45, "crouch"), (0.9, "roar", rise(1.4)), (1.1, "roar"),
                            (1.35, "beat_l"), (1.6, "beat_r"), (1.85, "beat_l"), (2.1, "beat_r"), (2.4, "roar"),
                            (3.2, "idle")])
        k = tremble(t, 1.6) * (span(t, 0.9, 1.0) - span(t, 1.15, 1.25) + span(t, 2.3, 2.4) - span(t, 2.6, 2.7))
        return nudge(X, roll=k, head=(k * 2, k, 0))

    def flinch(t):
        return timeline(K, t, [(0, "idle"), (0.12, "flinch", ease_out), (0.45, "idle")])

    def spawn(t):
        X = timeline(K, t, [(0, "slump"), (0.7, "slump"), (1.6, "idle", ease_out), (2.1, "roar", rise(1.4)),
                            (2.5, "roar"), (3.4, "idle")])
        k = tremble(t, 1.2) * (span(t, 0.45, 0.55) - span(t, 0.75, 0.85))        # the jolt as the engine catches
        return nudge(X, roll=k, head=(k * 3, 0, 0))

    def death(t):
        X = timeline(K, t, [(0, "idle"), (0.35, "flinch", ease_out), (1.0, "stagger"), (1.8, "crouch"),
                            (2.5, "dead", ease_in), (3.4, "dead")])
        k = tremble(t, 1.4) * (span(t, 1.0, 1.2) - span(t, 1.7, 1.9))
        # the collapse: gravity tips it forward onto its chest and face (ease in), it lands, rocks back once, settles
        fall = 10 * ease_in(span(t, 1.85, 2.5))
        bounce = -7 * math.sin(math.pi * span(t, 2.5, 2.8)) - 2.5 * math.sin(math.pi * span(t, 2.8, 3.05))
        return nudge(X, roll=k, topple=-(fall + bounce * (t > 2.5)))

    # engine speeds (revolutions a second); loops are whole cycles
    rpm = {"idle": lambda t: 1.25, "walk": lambda t: 2.5,
           "slam": lambda t: 1.25 + 4.5 * smooth(span(t, 0.2, 1.0)) - 4.9 * smooth(span(t, 1.22, 1.32))
           + 1.0 * smooth(span(t, 1.5, 2.4)),
           "smash": lambda t: 1.25 + 1.5 * math.sin(math.pi * span(t, 0.2, 0.8)),
           "overload": lambda t: 1.25 + 5.0 * smooth(span(t, 0.3, 1.0)),
           "flinch": lambda t: 1.25 + 1.5 * math.sin(math.pi * span(t, 0, 0.45)),
           "spawn": lambda t: (0.0 if t < 0.45 else 0.6 * (1 + math.sin(t * 40)) * (t < 0.8)
                               + 1.25 * smooth(span(t, 0.75, 1.1)) + 1.5 * span(t, 1.9, 2.3) * (1 - span(t, 2.6, 3.2))),
           "death": lambda t: max(0.0, 1.25 * (1 - smooth(span(t, 0.3, 2.7))) + 0.5 * math.sin(t * 30) * span(t, 1.0, 2.0)
                                  * (1 - span(t, 2.0, 2.6)))}
    return {
        "idle": (3.2, "loop", from_spec(idle_spec), rpm["idle"]),
        "walk": (1.6, "loop", from_spec(walk_spec), rpm["walk"]),
        "slam": (2.6, "once", slam, rpm["slam"], "feet"),
        "smash": (1.2, "once", smash, rpm["smash"], "feet"),
        "overload": (3.2, "once", overload, rpm["overload"], "feet"),
        "flinch": (0.45, "once", flinch, rpm["flinch"], "feet"),
        "spawn": (3.4, "once", spawn, rpm["spawn"]),
        "death": (3.4, "hold", death, rpm["death"]),
    }, idle0


def lowest(m, extra):
    """The lowest point of the posed rig (pistons slid), in model units."""
    low = 1e9
    for c in m.cubes:
        y = c.corners()[:, 1].min()
        for g in s2.subtree_up(c.group):
            if g.name in extra:
                y += extra[g.name][1]
        low = min(low, y)
    return low


FEET = ("foot", "toe_cap")
SINK = 4.0                                     # how far a fist may drive into the ground (a quarter block) on a slam


def ground(m, mode):
    """The root's lift that sets the rig on the floor. "all": the lowest point touches. "feet": the feet stay planted,
    anything else may sink up to SINK (the slam's fists driven into the ground)."""
    low_all = lowest(m, {})
    if mode != "feet":
        return -low_all
    low_feet = min(c.corners()[:, 1].min() for c in m.cubes if c.name.startswith(FEET))
    return -(low_all + SINK) if low_feet - low_all > SINK else -low_feet


def tracks(m, info, clip):
    length, loop, fn, rpm = clip[:4]
    mode = clip[4] if len(clip) > 4 else "all"
    times = [round(float(t), 4) for t in np.arange(0, length - 1e-6, DT)] + [length]
    out, prev, state = {}, {}, {}
    for t in times:
        X = fn(t)
        place(m, info, X, state)
        rev = crank(rpm, t)
        slide = piston_offsets(info, rev)
        for g in m.groups:
            d = pick(np.array(g.rotation, float), np.zeros(3), prev.get(g.name))
            prev[g.name] = d
            out.setdefault(g.name, {}).setdefault("rotation", []).append((t, tuple(round(float(v), 2) for v in d)))
        for name, v in slide.items():
            out.setdefault(name, {}).setdefault("position", []).append((t, tuple(round(float(x), 3) for x in v)))
        # set the rig down on its lowest point (a piston's slide can't reach the floor, so the rig alone counts)
        lift = ground(m, mode)
        out.setdefault("colossus", {}).setdefault("position", []).append((t, (0.0, round(float(lift), 3), 0.0)))
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    clean = {}
    for b, ch in out.items():
        c2 = {}
        for name, keys in ch.items():
            if any(any(abs(v) > (0.05 if name == "rotation" else 1e-3) for v in k[1]) for k in keys):
                if loop == "loop":
                    keys = keys[:-1] + [(keys[-1][0], keys[0][1])]
                c2[name] = [(t, v, "catmullrom") for t, v in keys]
        if c2:
            clean[b] = c2
    return clean


# ==== checks ===========================================================================================================

def floor_check(m, bones, length, dt=0.05):
    low = 1e9
    for t in np.arange(0, length + 1e-6, dt):
        mats = matrices(m, as_tracks(bones), float(t))
        for c in m.cubes:
            M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
            lo, hi = np.array(c.frm), np.array(c.to)
            pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
            low = min(low, float((M @ pts)[1].min()))
    return round(low / 16, 2)


def piston_travel(bones):
    """Each piston's travel through the clip (blocks): proof the engine runs."""
    out = {}
    for name, ch in bones.items():
        if name.startswith("piston_") and "position" in ch:
            v = np.array([k[1] for k in ch["position"]])
            out[name] = round(float(np.linalg.norm(v.max(0) - v.min(0))) / 16, 3)
    return out


# ==== lit GIFs =========================================================================================================

FPS = 12


def tint_at(clip, t):
    S = {k: np.array(v[0], float) for k, v in s6.STATES.items()}
    L = {k: np.array(v[1], float) for k, v in s6.STATES.items()}
    mixc = lambda a, b, k: a + (b - a) * k
    if clip == "slam":
        w = smooth(span(t, 0.2, 0.5)) * (1 - smooth(span(t, 1.3, 1.9)))
        return mixc(S["calm"], S["tell"], w), L["calm"]
    if clip == "overload":
        flick = 0.15 * math.sin(t * 2 * math.pi * 6)
        return mixc(S["calm"], S["overload"], clamp01(smooth(span(t, 0.4, 1.0)) + flick)), L["calm"]
    if clip == "death":
        w = smooth(span(t, 1.2, 3.0))
        return mixc(S["calm"], S["dead"], w), mixc(L["calm"], L["dead"], w)
    if clip == "spawn":
        w = smooth(span(t, 0.5, 1.4))
        return mixc(S["dead"], S["calm"], w), mixc(L["dead"], L["calm"], w)
    return S["calm"], L["calm"]


def gif(m, bb, clip_name, length, tr, base, red, lamp, view, tag=None):
    tag = tag or clip_name
    tmp = OUT / "lit" / "_tmp" / tag
    times = [float(t) for t in np.arange(0, length + 1e-6, 1 / FPS)]

    def frame(it):
        i, t = it
        mats = matrices(m, as_tracks(tr), t)
        boxes = []
        for j, c in enumerate(m.cubes):
            M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
            lo, hi = np.array(c.frm), np.array(c.to)
            pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
            boxes.append({"corners": (M @ pts)[:3].T.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in s4.GLOWING,
                          "uv": bb["elements"][j]["faces"]})
        rc, lc = tint_at(clip_name, t)
        img = base.copy()
        img[red, :3] *= rc / 255
        img[lamp, :3] *= lc / 255
        tex = a6.save(img, tmp / f"atlas_{i:03d}.png")
        out = tmp / f"f{i:03d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes,
                                   "views": [dict(view, name="frame", player=False, res=(640, 500))]}), encoding="utf-8")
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
    path = OUT / "lit" / f"{tag}.gif"
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0, disposal=2)
    for p in tmp.rglob("*"):
        if p.is_file():
            p.unlink()
    return path


VIEWS = {
    "front": {"location": (9, 10, 4.5), "target": (0, 0, 2.8), "scale": 11.5},
    "side": {"location": (16, 1, 3.6), "target": (0, 0, 3.0), "scale": 12.5},
    "back": {"location": (-7, -10, 9), "target": (0, -0.4, 3.0), "scale": 11.0},
}
ENGINE = {"location": (-10, -4, 7.5), "target": (0, -0.6, 3.6), "scale": 5.6}
VIEW_OF = {"idle": "back", "walk": "side", "slam": "side", "smash": "front", "overload": "front", "flinch": "front",
           "spawn": "front", "death": "front"}


# ==== main =============================================================================================================

def main(argv):
    wanted = [a for a in argv[1:] if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    m, info = s2.build_rig()
    s3.add_glow_bones(m)
    s3.finish(m)
    all_clips, _ = clips(m, info)
    chosen = {k: v for k, v in all_clips.items() if not wanted or k in wanted}
    built, report = {}, {}
    for name, clip in chosen.items():
        tr = tracks(m, info, clip)
        built[name] = (clip[0], clip[1], tr)
        report[name] = {"length": clip[0], "loop": clip[1], "largest_euler_step": jumps(tr),
                        "largest_true_step": true_jump(tr, m), "lowest_blocks": floor_check(m, tr, clip[0]),
                        "piston_travel_blocks": piston_travel(tr)}
        print(name, json.dumps(report[name]), flush=True)
    rig = json.loads((s6.OUT / f"{NAME}.bbmodel").read_text(encoding="utf-8"))
    anims = []
    for name, (length, loop, tr) in built.items():
        anims += animations(NAME, {name: (length, loop, {"m": tr})}, "m")
    rig["animations"] = anims
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(rig, separators=(",", ":")) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    if "--gifs" in argv:
        keys = island_keys(m)
        b4.SIZE = s4.SIZE
        positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
        base = np.array(Image.open(s6.OUT / f"{NAME}.png")).astype(float)
        red, lamp = s6.masks(m, keys, positions, base.shape[:2])
        for name, (length, loop, tr) in built.items():
            print("gif", gif(m, rig, name, length, tr, base, red, lamp, VIEWS[VIEW_OF[name]]), flush=True)
    if "--engine" in argv:                             # the V8 close up from behind: idling, then racing
        keys = island_keys(m)
        b4.SIZE = s4.SIZE
        positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
        base = np.array(Image.open(s6.OUT / f"{NAME}.png")).astype(float)
        red, lamp = s6.masks(m, keys, positions, base.shape[:2])
        for name in ("idle", "overload"):
            if name in built:
                length, loop, tr = built[name]
                print("gif", gif(m, rig, name, length, tr, base, red, lamp, ENGINE, tag=f"engine_{name}"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
