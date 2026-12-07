"""Brood Mother bug-fix session (docs/boss-fixes/brood-mother.md): animation pass 2.

The user found the session 7 clips "good but could be more realistic, dynamic, and show some character". This pass
authors motion instead of poses:

- planted feet: a small leg IK (hip yaw, femur, tibia, metatarsus; damped least squares, warm-started from the last
  frame, pulled towards a style pose) keeps every foot that stands on the floor exactly where it stands while the body
  rears, crouches, sways or lunges over it. A stepping foot follows a lifted arc to its next spot;
- the walk is sized to her real speed: BroodMother.java chases at 1.0 x her 0.37 movement speed, which Minecraft's
  mob physics turn into 2.16 x 0.37^2 = 0.296 blocks a tick (5.9 blocks/s). A planted foot slides back at exactly
  that, so the feet don't skate. A fast tetrapod with a front-to-back ripple, the body dipping at each footfall, the
  abdomen trailing on a spring;
- character: a spider's stillness broken by quick twitches (the head scans in snaps, a front leg tastes the air, a
  leg re-plants, the palps groom), anticipation and overshoot on every attack, follow-through on the abdomen;
- every clip is sampled at 20 frames a second into linear keys, so the preview is exactly what BetterModel plays.

Clips and the server timings they follow (BroodMother.java):
  idle     loop 4.0 s  breathing, weight shifts over planted feet, a re-plant, air-tasting, head snaps, chewing
  walk     loop 0.45 s the chase gait at 5.9 blocks/s
  spawn    once 2.4 s  folded tight, the legs unfold rear to front, the threat display, settle (SPAWN_CLIP 45)
  bite     once 0.8 s  override; rear back with the jaws wide (the tell), snap at 0.25 s (BITE_WINDUP 5), a worrying
                       head shake, settle
  slam     once 2.0 s  rears up on her hind legs (front legs high and spread, the jaws open, a tremble) through
                       SLAM_WARNING (25 ticks), slams her front legs down at 1.25 s, bounces, recovers (SLAM_RECOVER 15)
  pounce   once 2.4 s  crouch and coil through POUNCE_WARNING (20 ticks), launch at 1.0 s, 0.9 s in the air
                       (LEAP_TICKS 18) front legs reaching, land at 1.9 s and absorb it, recover by 2.4 (LAND_RECOVER 10)
  web      once 1.8 s  override; the abdomen tips up and pumps silk through WEB_WARNING (30 ticks), jerks at 1.5 s
  egg_sac  once 1.6 s  override; two heavy pumps of the abdomen, the body dipping with them
  snuff    once 0.8 s  override; a flinch as candles go out
  frenzy   once 1.6 s  override; below 40%: she rears her head, gnashes and flails her front legs
  death    hold 2.8 s  a last spasm, she drops onto her belly, the legs curl in one after another and twitch

Output: docs/art/bosses/brood_mother/fixes/animation/ (the rig with the new clips, flat-shaded key frame sheet);
brood_gif.py renders the lit, textured GIFs for review and brood_ship.py ships the clips.

Run from the repository root: python tools/art/bosses/brood_s9.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import brood_s4 as s4, brood_s7 as s7  # noqa: E402
from bosses.volley_crone_s7 import rotation_matrix  # noqa: E402

OUT = ROOT / "docs/art/bosses/brood_mother/fixes/animation"
RIG = s7.OUT / f"{s7.s3.MODEL_ID}.bbmodel"
FPS = 20
DT = 1 / FPS
LEGS = s7.LEGS
SET_A, SET_B = s7.SET_A, s7.SET_B
FRONT = ("leg_r0", "leg_l0")
SECOND = ("leg_r1", "leg_l1")
THIRD = ("leg_r2", "leg_l2")
REAR = ("leg_r3", "leg_l3")
ZERO = (0.0, 0.0, 0.0)
FLOOR = -0.5                              # texels: where her feet stand
PARTIAL = ("bite", "web", "egg_sac", "snuff", "frenzy")

# ---- the walk, sized to her chase speed (see the docstring)
SPEED = 2.1585 * 0.37 ** 2 * 20 * 16     # model units (texels) a second: 94.6
WALK = 0.45                               # one stride
DUTY = 0.62                               # the share of a stride a foot stands on the floor


# ------------------------------------------------------------------------------------------------ curves

def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def span(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(1.0, max(0.0, x))
    return x ** 3


def spline(*keys):
    """A Catmull-Rom curve through (t, value) keys (value: a number or a tuple), held flat past the ends."""
    ts = [k[0] for k in keys]
    vs = [np.array(k[1], float) for k in keys]

    def f(t):
        if t <= ts[0]:
            return vs[0].copy()
        if t >= ts[-1]:
            return vs[-1].copy()
        i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
        t0, t1 = ts[i], ts[i + 1]
        p0, p1, p2, p3 = vs[max(0, i - 1)], vs[i], vs[i + 1], vs[min(len(vs) - 1, i + 2)]
        u = (t - t0) / (t1 - t0)
        # tangents scaled to uneven key spacing; the end keys have flat tangents (ease in and out)
        d0 = ts[i + 1] - ts[max(0, i - 1)] if i > 0 else None
        d1 = ts[min(len(ts) - 1, i + 2)] - ts[i] if i + 2 < len(ts) else None
        m1 = (p2 - p0) / d0 * (t1 - t0) if d0 else np.zeros_like(p1)
        m2 = (p3 - p1) / d1 * (t1 - t0) if d1 else np.zeros_like(p1)
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        return h00 * p1 + h10 * m1 + h01 * p2 + h11 * m2
    return f


def spring(driver, length, freq=3.0, damping=0.35, loop=False):
    """Secondary motion: a damped spring chasing driver(t) (a vector), sampled every frame. Looping clips run three
    times over so the start matches the end."""
    w = 2 * math.pi * freq
    x = np.array(driver(0.0), float)
    v = np.zeros_like(x)
    sub = 8
    out = {}
    laps = 3 if loop else 1
    n = int(round(length * FPS))
    for lap in range(laps):
        for k in range(n + (1 if lap == laps - 1 else 0)):
            t = k * DT
            if lap == laps - 1:
                out[k] = x.copy()
            for _ in range(sub):
                h = DT / sub
                target = np.array(driver((t % length) if loop else t), float)
                a = w * w * (target - x) - 2 * damping * w * v
                v += a * h
                x += v * h
    return lambda t: out[min(n, int(round(t * FPS)))]


def tremble(t, amp, hz=9.0, seed=0.0):
    return amp * (math.sin(2 * math.pi * hz * t + seed) * 0.7 + math.sin(2 * math.pi * hz * 1.7 * t + 2 * seed) * 0.3)


# ------------------------------------------------------------------------------------------------ the rig and IK

class Rig:
    """The posable model plus a fast evaluator for one leg's chain."""

    def __init__(self):
        self.model = s4.rig()
        self.g = {x.name: x for x in self.model.groups}
        self.tip_local = {}
        self.rest_tip = {}
        mats = s7.v7.matrices(self.model, {}, 0)
        for leg in LEGS:
            pts = []
            for c in self.model.cubes:
                if c.group.name == f"{leg}_5":
                    m = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
                    lo, hi = np.array(c.frm), np.array(c.to)
                    p = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
                    pts.append((m @ p).T)
            pts = np.vstack(pts)
            tip = pts[pts[:, 1].argmin()]
            self.rest_tip[leg] = tip[:3].copy()
            self.tip_local[leg] = np.linalg.inv(mats[f"{leg}_5"]) @ tip

    def local(self, name, rot=ZERO, pos=ZERO):
        g = self.g[name]
        m = np.eye(4)
        m[:3, :3] = rotation_matrix(np.array(g.rotation) + np.array(rot))
        o = np.array(g.origin)
        m[:3, 3] = o + np.array(pos) - m[:3, :3] @ o
        return m

    def body(self, channels):
        """World matrix of the thorax under the body channels."""
        def ch(n, k):
            return channels.get(n, {}).get(k, ZERO)
        root = self.local("root_body", ch("root_body", "rotation"), ch("root_body", "position"))
        return root @ self.local("thorax", ch("thorax", "rotation"), ch("thorax", "position"))

    def head_low(self, channels):
        """Lowest point of the head and everything on it (jaws, palps) under the body channels, texels."""
        if not hasattr(self, "_head_pts"):
            mats = s7.v7.matrices(self.model, {}, 0)
            names = ("h_head", "mandible_l", "mandible_r", "palp_l", "palp_r")
            self._head_pts = {}
            for c in self.model.cubes:
                if c.group.name in names and c.mat not in ("hair", "hitbox"):
                    m = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
                    lo, hi = np.array(c.frm), np.array(c.to)
                    p = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
                    self._head_pts.setdefault(c.group.name, []).append(np.linalg.inv(mats[c.group.name]) @ (m @ p))
        mats = s7.v7.matrices(self.model, {b: {k: [(0, v, "linear")] for k, v in ch.items()} for b, ch in channels.items()}, 0)
        return min(float((mats[g] @ p)[1].min()) for g, ps in self._head_pts.items() for p in ps)

    def clear_jaws(self, body, limit=FLOOR - 1.0):
        """Lifts the head (pitch up) just enough that the jaws stay above the floor."""
        base = np.array(body.get("h_head", {}).get("rotation", ZERO), float)
        if self.head_low(body) >= limit:
            return body
        for extra in range(1, 41):
            trial = dict(body)
            trial["h_head"] = dict(body.get("h_head", {}), rotation=tuple(base + np.array([extra, 0, 0])))
            if self.head_low(trial) >= limit:
                return trial
        return trial

    def tip(self, leg, q, thorax):
        """q = (hip yaw, femur, patella, tibia, metatarsus, tarsus) deltas, degrees."""
        m = thorax @ self.local(f"{leg}_hip", (0, q[0], 0))
        m = m @ self.local(f"{leg}_0")
        for i, a in zip(range(1, 6), q[1:]):
            m = m @ self.local(f"{leg}_{i}", (0, 0, a))
        return (m @ self.tip_local[leg])[:3]


SOLVED = (0, 1, 3, 4)          # hip yaw, femur, tibia, metatarsus; patella and tarsus hold their style value


def solve(rig, leg, target, thorax, q0, pref, iters=10, lam=0.004):
    q = np.array(q0, float)
    pref = np.array(pref, float)
    for _ in range(iters):
        p = rig.tip(leg, q, thorax)
        err = np.array(target) - p
        if err @ err < 0.01:
            break
        jac = np.zeros((3, len(SOLVED)))
        for j, idx in enumerate(SOLVED):
            dq = q.copy()
            dq[idx] += 0.5
            jac[:, j] = (rig.tip(leg, dq, thorax) - p) / 0.5
        reg = np.array([pref[i] - q[i] for i in SOLVED])
        a = jac.T @ jac + lam * np.eye(len(SOLVED)) + 0.02 * np.eye(len(SOLVED))
        step = np.linalg.solve(a, jac.T @ err + lam * reg)
        step = np.clip(step, -12, 12)
        for j, idx in enumerate(SOLVED):
            q[idx] += step[j]
    return q, float(np.linalg.norm(np.array(target) - rig.tip(leg, q, thorax)))


def fwd(leg, a):
    """Hip yaw that swings this leg forward by a degrees."""
    return a if leg.startswith("leg_r") else -a


def fk(leg, swing=0.0, femur=0.0, patella=0.0, tibia=0.0, meta=0.0, tarsus=0.0):
    return np.array([fwd(leg, swing), femur, patella, tibia, meta, tarsus], float)


# ------------------------------------------------------------------------------------------------ clip assembly

class Clip:
    """A clip as functions of time: body(t) -> {bone: {channel: vec}}; legs(t) -> {leg: ("ik", target, pref) |
    ("fk", q)}. Sampled every frame into linear keys."""

    def __init__(self, name, length, loop, body, legs=None, keyed_legs=LEGS):
        self.name, self.length, self.loop = name, length, loop
        self.body_fn, self.legs_fn, self.keyed_legs = body, legs, keyed_legs

    def sample(self, rig):
        n = int(round(self.length * FPS))
        tracks = {}
        q_prev = {leg: np.zeros(6) for leg in LEGS}
        worst = 0.0
        for k in range(n + 1):
            t = min(self.length, k * DT)
            body = self.body_fn(t)
            if self.name not in ("web", "egg_sac") and "h_head" in body or self.name in ("spawn", "pounce", "slam", "death", "bite", "snuff", "idle", "walk"):
                body = rig.clear_jaws(body)
            for bone, channels in body.items():
                for chn, v in channels.items():
                    tracks.setdefault(bone, {}).setdefault(chn, []).append((round(t, 3), tuple(float(x) for x in v), "linear"))
            if self.legs_fn is None:
                continue
            thorax = rig.body(body)
            for leg, spec in self.legs_fn(t).items():
                if spec[0] == "ik":
                    q, e = solve(rig, leg, spec[1], thorax, q_prev[leg] if k else spec[2], spec[2])
                    worst = max(worst, e)
                else:
                    q = np.array(spec[1], float)
                    tip = rig.tip(leg, q, thorax)
                    if tip[1] < FLOOR:          # a posed foot never goes through the floor: it lands on it
                        q, _ = solve(rig, leg, np.array([tip[0], FLOOR, tip[2]]), thorax, q, q, iters=8)
                q_prev[leg] = q
                for bone, v in ((f"{leg}_hip", (0, q[0], 0)), (f"{leg}_1", (0, 0, q[1])), (f"{leg}_2", (0, 0, q[2])),
                                (f"{leg}_3", (0, 0, q[3])), (f"{leg}_4", (0, 0, q[4])), (f"{leg}_5", (0, 0, q[5]))):
                    tracks.setdefault(bone, {}).setdefault("rotation", []).append((round(t, 3), tuple(float(x) for x in v), "linear"))
        if self.loop == "loop":                     # the last key is the first: no hitch at the wrap
            for bone, channels in tracks.items():
                for chn, keys in channels.items():
                    keys[-1] = (keys[-1][0], keys[0][1], "linear")
        # drop tracks that never leave rest (an override clip must not freeze bones it doesn't move)
        rest = {"rotation": ZERO, "position": ZERO, "scale": (1.0, 1.0, 1.0)}
        for bone in list(tracks):
            for chn in list(tracks[bone]):
                if all(np.allclose(v, rest[chn], atol=0.05) for _, v, _ in tracks[bone][chn]) and self.name in PARTIAL:
                    del tracks[bone][chn]
            if not tracks[bone]:
                del tracks[bone]
        return tracks, worst


def planted(rig, leg, dx=0.0, dz=0.0, dy=0.0):
    r = rig.rest_tip[leg]
    return np.array([r[0] + dx, r[1] + dy, r[2] + dz])


def outward(leg, d):
    return d if leg.startswith("leg_r") else -d


def merge(*parts):
    out = {}
    for p in parts:
        for bone, ch in p.items():
            out.setdefault(bone, {}).update(ch)
    return out


def flames(t, length):
    """The small flames flicker (s7's pattern, sampled)."""
    out = {}
    for bone, ch in s7.flicker(length).items():
        out[bone] = {"scale": s7.v7.sample(ch["scale"], t)}
    return out


# ------------------------------------------------------------------------------------------------ the clips

def idle_clip(rig):
    L = 4.0
    breathe = lambda t: 1 + 0.035 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 2.0))
    sway = lambda t: (0.8 * math.sin(2 * math.pi * t / L), -0.35 + 0.35 * math.cos(4 * math.pi * t / L),
                      0.5 * math.sin(2 * math.pi * t / L + 1.2))
    # the head scans in snaps: held, then a quick turn (a spider's stillness and twitch)
    head = spline((0, (0, 0, 0)), (1.25, (0, 0, 0)), (1.37, (-3, 9, 1)), (2.55, (-3, 9, 1)), (2.67, (2, -7, -1)),
                  (3.55, (2, -7, -1)), (3.72, (0, 0, 0)), (4.0, (0, 0, 0)))
    taste = spline((0, (0, 0, 0)), (0.25, (0, 0, 0)), (0.55, (6, 30, -20)), (0.75, (8, 26, -12)), (0.9, (6, 30, -20)),
                   (1.05, (8, 26, -12)), (1.35, (0, 0, 0)), (4.0, (0, 0, 0)))
    abd = spring(lambda t: np.array([1.8 * sway(t)[1] * -1, -2.0 * sway(t)[0], 0]), L, freq=1.6, damping=0.3, loop=True)

    def body(t):
        sx, sy, sz = sway(t)
        chew = lambda t0: math.exp(-((t - t0) / 0.06) ** 2)
        jaw = 7 * (chew(0.5) + chew(0.72) + chew(3.0) + 0.6 * chew(3.18))
        groom_l = 14 * math.exp(-((t - 1.9) / 0.12) ** 2) + 10 * math.exp(-((t - 2.15) / 0.1) ** 2)
        groom_r = 14 * math.exp(-((t - 3.3) / 0.12) ** 2)
        b = {"root_body": {"position": (sx, sy, sz), "rotation": (0.4 * math.sin(2 * math.pi * t / L), 0, -0.8 * sx)},
             "abdomen": {"scale": (breathe(t), breathe(t) * 1.01, breathe(t)), "rotation": tuple(abd(t))},
             "h_head": {"rotation": tuple(head(t))},
             "mandible_r": {"rotation": (0, -jaw, 0)}, "mandible_l": {"rotation": (0, jaw, 0)},
             "palp_r": {"rotation": (groom_r * 0.5, 0, groom_r)}, "palp_l": {"rotation": (groom_l * 0.5, 0, groom_l)}}
        return merge(b, flames(t, L))

    def legs(t):
        out = {}
        for leg in LEGS:
            out[leg] = ("ik", planted(rig, leg), np.zeros(6))
        # the left front leg lifts and tastes the air
        a = taste(t)
        if a[1] > 0.5:
            out["leg_l0"] = ("fk", fk("leg_l0", swing=a[0], femur=a[1], tibia=a[2]))
        # re-plants: a leg lifts and sets down a little further on
        for leg, t0, dz in (("leg_r1", 1.0, -3), ("leg_l2", 2.7, 3), ("leg_r3", 3.5, -2)):
            f = span(t, t0, t0 + 0.22)
            if 0 < f < 1:
                lift = 7 * math.sin(math.pi * f)
                out[leg] = ("ik", planted(rig, leg, dz=dz * smooth(f), dy=lift), np.zeros(6))
            elif f >= 1 and t < 3.95:
                back = span(t, 3.75, 3.95)
                out[leg] = ("ik", planted(rig, leg, dz=dz * (1 - smooth(back)), dy=5 * math.sin(math.pi * back)), np.zeros(6))
        return out
    return Clip("idle", L, "loop", body, legs)


def walk_clip(rig):
    L = WALK
    stride = SPEED * DUTY * L           # how far a planted foot slides back relative to her body
    height = {0: 13, 1: 10, 2: 9, 3: 9}
    bob = lambda t: -0.9 + 0.9 * math.cos(4 * math.pi * t / L)
    abd = spring(lambda t: np.array([2.2 * bob(t), -3.0 * math.sin(2 * math.pi * t / L), 0]), L, freq=3.2,
                 damping=0.3, loop=True)

    def phase(leg):
        pair = int(leg[-1])
        return ((0.0 if leg in SET_A else 0.5) + 0.07 * (3 - pair)) % 1.0

    def body(t):
        w = 2 * math.pi * t / L
        b = {"root_body": {"position": (0.5 * math.sin(w), bob(t), 0), "rotation": (-2.5, 0, 1.2 * math.sin(w))},
             "abdomen": {"rotation": tuple(abd(t))},
             # the head stays level and steady while the body rolls under it: she keeps her eyes on her prey
             "h_head": {"rotation": (2.5 - 0.9 * bob(t), -1.2 * math.sin(w), -1.2 * math.sin(w))},
             "palp_r": {"rotation": (0, 0, 6 * max(0, math.sin(w)))}, "palp_l": {"rotation": (0, 0, 6 * max(0, -math.sin(w)))}}
        return merge(b, flames(t, L))

    def legs(t):
        out = {}
        for leg in LEGS:
            u = (t / L - phase(leg)) % 1.0
            pair = int(leg[-1])
            if u < DUTY:                   # standing: slides back with the ground
                f = u / DUTY
                dz, dy = -stride / 2 + stride * f, 0.0
            else:                          # stepping: lifted on an arc, swung forward, reaching a touch out
                f = (u - DUTY) / (1 - DUTY)
                e = smooth(f)
                dz = stride / 2 - stride * e
                dy = height[pair] * math.sin(math.pi * f) ** 0.8
            dx = outward(leg, 1.5 * math.sin(math.pi * f) if u >= DUTY else 0)
            out[leg] = ("ik", planted(rig, leg, dx=dx, dz=dz, dy=dy), np.zeros(6))
        return out
    return Clip("walk", L, "loop", body, legs)


THREAT_FRONT = {"swing": 22, "femur": 46, "patella": 0, "tibia": 36, "meta": -10}
THREAT_SECOND = {"swing": 8, "femur": 24, "patella": 0, "tibia": 14, "meta": 0}


def spawn_clip(rig):
    L = 2.4
    order = {leg: n for n, leg in enumerate(("leg_r3", "leg_l3", "leg_r2", "leg_l2", "leg_r1", "leg_l1", "leg_r0", "leg_l0"))}
    lift = spline((0, -5.0), (0.25, -5.0), (0.95, 1.0), (1.15, 0.0), (1.45, 3.0), (1.95, 3.0), (2.4, 0.0))
    pitch = spline((0, 2.0), (0.3, 2.0), (1.0, 2.0), (1.45, 16.0), (1.95, 16.0), (2.25, -1.5), (2.4, 0.0))
    abd = spline((0, (10, 0, 0)), (0.4, (10, 0, 0)), (1.1, (0, 0, 0)), (1.45, (-14, 0, 0)), (1.95, (-14, 0, 0)), (2.4, (0, 0, 0)))
    jaws = spline((0, 0.0), (1.3, 0.0), (1.5, 30.0), (1.95, 30.0), (2.15, -4.0), (2.4, 0.0))
    head = spline((0, (0, 0, 0)), (0.6, (0, 0, 0)), (1.2, (0, 0, 0)), (1.5, (10, 0, 0)), (1.95, (10, 0, 0)), (2.4, (0, 0, 0)))

    def body(t):
        tr = tremble(t, 1.0) * span(t, 1.5, 1.6) * (1 - span(t, 1.9, 2.0))
        return merge({"root_body": {"position": (0, float(lift(t)), 2 * span(t, 1.2, 1.45) * (1 - span(t, 1.95, 2.4))),
                                    "rotation": (float(pitch(t)) + tr, 0, 0)},
                      "abdomen": {"rotation": tuple(abd(t))},
                      "h_head": {"rotation": tuple(head(t) + np.array([tr, 0, 0]))},
                      "mandible_r": {"rotation": (0, -float(jaws(t)), 0)}, "mandible_l": {"rotation": (0, float(jaws(t)), 0)},
                      "palp_r": {"rotation": (0, 0, 0.5 * float(jaws(t)))}, "palp_l": {"rotation": (0, 0, 0.5 * float(jaws(t)))}},
                     flames(t, L))

    def legs(t):
        out = {}
        for leg in LEGS:
            start = 0.25 + 0.085 * order[leg]
            f = smooth(span(t, start, start + 0.45))
            folded = fk(leg, swing=-6 if int(leg[-1]) < 2 else 6, femur=40, patella=10, tibia=-60, meta=-40)
            if f < 1:
                # unfolding: from the fold into a planted foot (the IK takes over once it reaches the floor)
                q, _ = solve(rig, leg, planted(rig, leg), rig.body(body(t)), np.zeros(6), np.zeros(6), iters=8)
                out[leg] = ("fk", folded * (1 - f) + q * f + fk(leg, femur=14 * math.sin(math.pi * f)))
            elif leg in FRONT and 1.3 < t < 2.2:
                k = smooth(span(t, 1.3, 1.5)) * (1 - smooth(span(t, 1.95, 2.2)))
                q, _ = solve(rig, leg, planted(rig, leg), rig.body(body(t)), np.zeros(6), np.zeros(6), iters=8)
                threat = fk(leg, **THREAT_FRONT) + fk(leg, femur=tremble(t, 3, 7, 1 if leg == "leg_r0" else 2))
                out[leg] = ("fk", q * (1 - k) + threat * k)
            else:
                out[leg] = ("ik", planted(rig, leg), np.zeros(6))
        return out
    return Clip("spawn", L, "once", body, legs)


def bite_clip(rig):
    L = 0.8
    pos = spline((0, (0, 0, 0)), (0.2, (0, 1.5, 3.0)), (0.25, (0, -0.5, -5.0)), (0.3, (0, -1.2, -6.0)),
                 (0.5, (0, -0.6, -4.0)), (0.8, (0, 0, 0)))
    pitch = spline((0, 0.0), (0.2, 3.5), (0.27, -3.0), (0.5, -1.5), (0.8, 0.0))
    head = spline((0, (0, 0, 0)), (0.2, (12, 0, 0)), (0.26, (-9, 0, 0)), (0.33, (-7, 8, 4)), (0.4, (-7, -7, -4)),
                  (0.47, (-6, 5, 2)), (0.56, (-4, 0, 0)), (0.8, (0, 0, 0)))
    jaws = spline((0, 0.0), (0.18, 34.0), (0.24, -8.0), (0.32, -4.0), (0.5, -6.0), (0.8, 0.0))
    abd = spring(lambda t: np.array([-pitch(t) * 1.4, 0, 0]), L, freq=4.0, damping=0.3)

    def body(t):
        j = float(jaws(t))
        return {"root_body": {"position": tuple(pos(t)), "rotation": (float(pitch(t)), 0, 0)},
                "h_head": {"rotation": tuple(head(t))}, "abdomen": {"rotation": tuple(abd(t))},
                "mandible_r": {"rotation": (0, -j, 0)}, "mandible_l": {"rotation": (0, j, 0)},
                "palp_r": {"rotation": (0, 0, max(0, j) * 0.4)}, "palp_l": {"rotation": (0, 0, max(0, j) * 0.4)}}

    raise_ = spline((0, (0, 0, 0)), (0.2, (8, 24, 30)), (0.26, (14, -6, -12)), (0.34, (12, -4, -8)), (0.8, (0, 0, 0)))

    def legs(t):
        out = {}
        for leg in FRONT:                       # the front legs rise with the rear-back and stab down at the snap
            a = raise_(t)
            out[leg] = ("fk", fk(leg, swing=a[0], femur=a[1], tibia=a[2], meta=-0.3 * a[2]))
        return out
    return Clip("bite", L, "once", body, legs, keyed_legs=FRONT)


def slam_clip(rig):
    L = 2.0
    IMPACT = 1.25
    rise = spline((0, (0, 0, 0)), (0.55, (0, 9, 6)), (1.12, (0, 10, 6.5)), (IMPACT - 0.02, (0, -1, -5)),
                  (IMPACT + 0.1, (0, -2.5, -6)), (IMPACT + 0.3, (0, -0.8, -4)), (2.0, (0, 0, 0)))
    pitch = spline((0, 0.0), (0.55, 24.0), (1.12, 26.0), (IMPACT, -9.0), (IMPACT + 0.12, -11.0), (IMPACT + 0.32, -4.0),
                   (2.0, 0.0))
    head = spline((0, (0, 0, 0)), (0.55, (-8, 0, 0)), (1.12, (-10, 0, 0)), (IMPACT, (6, 0, 0)), (IMPACT + 0.25, (2, 0, 0)),
                  (2.0, (0, 0, 0)))
    jaws = spline((0, 0.0), (0.5, 34.0), (1.15, 36.0), (IMPACT, -6.0), (IMPACT + 0.2, 4.0), (2.0, 0.0))
    abd = spring(lambda t: np.array([-1.3 * float(pitch(t)), 0, 0]), L, freq=2.6, damping=0.28)
    front_reach = 24.0                           # how far ahead of rest the front feet strike

    def body(t):
        tr = tremble(t, 1.2) * span(t, 0.5, 0.65) * (1 - span(t, 1.05, 1.15))
        j = float(jaws(t))
        return merge({"root_body": {"position": tuple(rise(t)), "rotation": (float(pitch(t)) + tr, 0, 0)},
                      "h_head": {"rotation": tuple(head(t) + np.array([tr, 0, 0]))}, "abdomen": {"rotation": tuple(abd(t))},
                      "mandible_r": {"rotation": (0, -j, 0)}, "mandible_l": {"rotation": (0, j, 0)},
                      "palp_r": {"rotation": (0, 0, 0.6 * max(0, j))}, "palp_l": {"rotation": (0, 0, 0.6 * max(0, j))}},
                     flames(t, L))

    def legs(t):
        out = {}
        for leg in REAR + THIRD:
            out[leg] = ("ik", planted(rig, leg), np.zeros(6))      # she rears on her planted hind legs
        thorax = rig.body(body(t))
        for leg, pose in ((FRONT, THREAT_FRONT), (SECOND, THREAT_SECOND)):
            for side in leg:
                up = smooth(span(t, 0.05, 0.5))
                strike = span(t, 1.12, IMPACT)
                threat = fk(side, **pose) + fk(side, femur=tremble(t, 4 if side in FRONT else 2, 8, int(side[-1]) + (side < "leg_m")))
                rest_q, _ = solve(rig, side, planted(rig, side), thorax, np.zeros(6), np.zeros(6), iters=6)
                if t < 1.12:
                    out[side] = ("fk", rest_q * (1 - up) + threat * up)
                elif t < IMPACT:
                    # the stab: straight from the raised pose to the floor far ahead
                    target = planted(rig, side, dz=-front_reach * (1 if side in FRONT else 0.6))
                    hit_q, _ = solve(rig, side, target, thorax, threat, np.zeros(6), iters=10)
                    out[side] = ("fk", threat * (1 - ease_in(strike)) + hit_q * ease_in(strike))
                elif t < 1.55:
                    out[side] = ("ik", planted(rig, side, dz=-front_reach * (1 if side in FRONT else 0.6)), np.zeros(6))
                else:                            # steps back to its stance
                    f = smooth(span(t, 1.55 + (0.1 if side in SECOND else 0), 1.85 + (0.1 if side in SECOND else 0)))
                    dz = -front_reach * (1 if side in FRONT else 0.6) * (1 - f)
                    out[side] = ("ik", planted(rig, side, dz=dz, dy=8 * math.sin(math.pi * f)), np.zeros(6))
        return out
    return Clip("slam", L, "once", body, legs)


def pounce_clip(rig):
    L = 2.4
    LAUNCH, LAND = 1.0, 1.9
    pos = spline((0, (0, 0, 0)), (0.35, (0, -5, 3)), (0.95, (0, -5.5, 3.5)), (LAUNCH + 0.05, (0, 3, -2)),
                 (LAND - 0.1, (0, 1, 0)), (LAND + 0.08, (0, -5.5, -2)), (LAND + 0.22, (0, -3, -1)), (2.4, (0, 0, 0)))
    pitch = spline((0, 0.0), (0.35, 7.0), (0.95, 8.0), (LAUNCH + 0.08, 12.0), (1.45, 2.0), (LAND - 0.05, -9.0),
                   (LAND + 0.1, -5.0), (LAND + 0.3, 1.5), (2.4, 0.0))
    jaws = spline((0, 0.0), (0.3, 32.0), (LAND - 0.05, 34.0), (LAND + 0.03, -8.0), (LAND + 0.2, 2.0), (2.4, 0.0))
    head = spline((0, (0, 0, 0)), (0.35, (12, 0, 0)), (0.95, (12, 0, 0)), (LAUNCH + 0.1, (6, 0, 0)), (LAND - 0.1, (-4, 0, 0)),
                  (LAND + 0.1, (-8, 0, 0)), (2.4, (0, 0, 0)))
    abd = spring(lambda t: np.array([-1.6 * float(pitch(t)) + (10 if LAUNCH < t < LAND else 0), 0, 0]), L,
                 freq=2.8, damping=0.3)
    tell = s7.deltas("pounce")

    def body(t):
        tr = tremble(t, 1.4, 11) * span(t, 0.35, 0.45) * (1 - span(t, 0.9, 0.95))
        j = float(jaws(t))
        return merge({"root_body": {"position": tuple(pos(t)), "rotation": (float(pitch(t)), 0, 0)},
                      "h_head": {"rotation": tuple(head(t) + np.array([tr, 0.5 * tr, 0]))},
                      "abdomen": {"rotation": tuple(abd(t))},
                      "mandible_r": {"rotation": (0, -j, 0)}, "mandible_l": {"rotation": (0, j, 0)},
                      "palp_r": {"rotation": (0, 0, 0.5 * max(0, j))}, "palp_l": {"rotation": (0, 0, 0.5 * max(0, j))}},
                     flames(t, L))

    def tell_q(leg):
        return np.array([tell.get(f"{leg}_hip", ZERO)[1], tell.get(f"{leg}_1", ZERO)[2], 0, tell.get(f"{leg}_3", ZERO)[2],
                         tell.get(f"{leg}_4", ZERO)[2], 0], float)

    def flight(leg):
        pair = int(leg[-1])
        if pair == 0:
            return fk(leg, swing=20, femur=10, tibia=10, meta=-4)       # reaching for the mark
        if pair == 1:
            return fk(leg, swing=8, femur=6, tibia=-4)
        return fk(leg, swing=-16 if pair == 3 else -8, femur=-8, tibia=14, meta=10)   # trailing, stretched

    def legs(t):
        out = {}
        thorax = rig.body(body(t))
        for leg in LEGS:
            pair = int(leg[-1])
            if t < LAUNCH:
                if pair == 0:
                    k = smooth(span(t, 0.0, 0.35))
                    q0, _ = solve(rig, leg, planted(rig, leg), thorax, np.zeros(6), np.zeros(6), iters=6)
                    q = q0 * (1 - k) + (tell_q(leg) + fk(leg, femur=tremble(t, 3, 10, pair))) * k
                    out[leg] = ("fk", q)
                else:
                    out[leg] = ("ik", planted(rig, leg), np.zeros(6))
            elif t < LAND:
                k = smooth(span(t, LAUNCH, LAUNCH + 0.18))
                q_ground, _ = solve(rig, leg, planted(rig, leg), rig.body(body(LAUNCH - 0.05)), np.zeros(6), np.zeros(6), iters=6)
                start = tell_q(leg) if pair == 0 else q_ground
                # the legs fall into the landing pose in the last stretch of the arc
                land = smooth(span(t, LAND - 0.25, LAND))
                q_land, _ = solve(rig, leg, planted(rig, leg, dx=outward(leg, 4)), thorax, np.zeros(6), np.zeros(6), iters=6)
                q = start * (1 - k) + flight(leg) * k
                out[leg] = ("fk", q * (1 - land) + q_land * land)
            else:
                out[leg] = ("ik", planted(rig, leg, dx=outward(leg, 4 * (1 - smooth(span(t, LAND + 0.15, 2.4))))), np.zeros(6))
        return out
    return Clip("pounce", L, "once", body, legs)


def web_clip(rig):
    L = 1.8
    tip = spline((0, 0.0), (0.35, -26.0), (1.4, -28.0), (1.5, -36.0), (1.58, -20.0), (1.8, 0.0))

    def body(t):
        pump = 3 * math.sin(2 * math.pi * 3.0 * t) * span(t, 0.35, 0.45) * (1 - span(t, 1.35, 1.45))
        squeeze = 1 + 0.04 * math.sin(2 * math.pi * 3.0 * t) * span(t, 0.35, 0.45) * (1 - span(t, 1.35, 1.45))
        return {"abdomen": {"rotation": (float(tip(t)) + pump, 2 * math.sin(2 * math.pi * 1.1 * t) * span(t, 0.3, 0.5), 0),
                            "scale": (squeeze, 2 - squeeze, squeeze)},
                "h_head": {"rotation": (4 * smooth(span(t, 0, 0.35)) * (1 - smooth(span(t, 1.5, 1.8))), 0, 0)}}
    return Clip("web", L, "once", body)


def egg_clip(rig):
    L = 1.6
    pumps = lambda t: math.exp(-((t - 0.42) / 0.12) ** 2) + math.exp(-((t - 0.95) / 0.12) ** 2)

    def body(t):
        p = pumps(t)
        return {"abdomen": {"rotation": (16 * p + 3 * smooth(span(t, 0, 0.2)) * (1 - smooth(span(t, 1.3, 1.6))), 0, 0),
                            "scale": (1 + 0.06 * p, 1 - 0.06 * p, 1 + 0.06 * p)},
                "root_body": {"position": (0, -1.6 * p, 0.8 * p)},
                "h_head": {"rotation": (4 * p, 0, 0)}}
    return Clip("egg_sac", L, "once", body)


def snuff_clip(rig):
    L = 0.8

    def body(t):
        d = math.exp(-t / 0.25)
        return {"thorax": {"rotation": (tremble(t, 2.5 * d, 12), 0, tremble(t, 2 * d, 10, 1))},
                "h_head": {"rotation": (-10 * math.sin(math.pi * span(t, 0, 0.8)) ** 0.7, 0, 0)},
                "abdomen": {"rotation": (tremble(t, 3 * d, 9, 2), 0, 0)}}
    return Clip("snuff", L, "once", body)


def frenzy_clip(rig):
    L = 1.6
    up = lambda t: smooth(span(t, 0, 0.2)) * (1 - smooth(span(t, 1.3, 1.6)))

    def body(t):
        k = up(t)
        gnash = 30 * (0.5 + 0.5 * math.sin(2 * math.pi * 6 * t)) * k
        shake = 7 * math.sin(2 * math.pi * 7 * t) * k
        return {"h_head": {"rotation": (14 * k, shake, 0.5 * shake)},
                "mandible_r": {"rotation": (0, -gnash, 0)}, "mandible_l": {"rotation": (0, gnash, 0)},
                "palp_r": {"rotation": (0, 0, 0.5 * gnash)}, "palp_l": {"rotation": (0, 0, 0.5 * gnash)},
                "abdomen": {"rotation": (-6 * k, 6 * math.sin(2 * math.pi * 8 * t) * k, 0)}}

    def legs(t):
        k = up(t)
        out = {}
        for n, leg in enumerate(FRONT):     # the front legs flail, out of step with each other
            w = math.sin(2 * math.pi * 3.2 * t + n * math.pi)
            out[leg] = ("fk", fk(leg, swing=12 * k, femur=(34 + 14 * w) * k, tibia=(24 - 18 * w) * k, meta=-8 * k))
        return out
    return Clip("frenzy", L, "once", body, legs, keyed_legs=FRONT)


def death_clip(rig):
    L = 2.8
    drop = spline((0, (0, 0, 0)), (0.25, (0, 3, 1)), (0.7, (0, -1.0, 0)), (0.85, (0, -1.8, 0)), (1.0, (0, -1.5, 0)), (2.8, (0, -1.5, 0)))
    pitch = spline((0, 0.0), (0.25, 14.0), (0.75, -3.0), (0.95, 1.0), (2.8, 1.0))
    jaws = spline((0, 0.0), (0.25, 34.0), (0.9, 20.0), (2.8, 14.0))
    head = spline((0, (0, 0, 0)), (0.25, (16, 6, 0)), (0.8, (2, 0, 0)), (1.2, (4, 0, 0)), (2.8, (3, 0, 0)))
    abd = spring(lambda t: np.array([-1.2 * float(pitch(t)) + 8 * span(t, 0.7, 1.6), 0, 0]), L, freq=2.2, damping=0.35)

    def body(t):
        j = float(jaws(t))
        return {"root_body": {"position": tuple(drop(t)), "rotation": (float(pitch(t)), 0, 0)},
                "h_head": {"rotation": tuple(head(t))}, "abdomen": {"rotation": tuple(abd(t))},
                "mandible_r": {"rotation": (0, -j, 0)}, "mandible_l": {"rotation": (0, j, 0)}}

    curled = lambda leg: fk(leg, swing=6 if int(leg[-1]) < 2 else -6, femur=26, patella=8, tibia=-74, meta=-44, tarsus=-10)
    twitch = {"leg_r1": 1.95, "leg_l2": 2.25, "leg_r3": 2.45}

    def legs(t):
        out = {}
        thorax = rig.body(body(t))
        for n, leg in enumerate(LEGS):
            start = 0.35 + 0.07 * n
            f = smooth(span(t, start, start + 0.9))
            spasm = fk(leg, femur=18 * math.sin(math.pi * span(t, 0.05, 0.45)))
            q0, _ = solve(rig, leg, planted(rig, leg), thorax, np.zeros(6), np.zeros(6), iters=6)
            q = (q0 + spasm) * (1 - f) + curled(leg) * f
            if leg in twitch:
                tw = math.exp(-((t - twitch[leg]) / 0.06) ** 2)
                q = q + fk(leg, femur=10 * tw, tibia=14 * tw)
            out[leg] = ("fk", q)
        return out
    return Clip("death", L, "hold", body, legs)


def clip_set(rig):
    return [idle_clip(rig), walk_clip(rig), spawn_clip(rig), bite_clip(rig), slam_clip(rig), pounce_clip(rig),
            web_clip(rig), egg_clip(rig), snuff_clip(rig), frenzy_clip(rig), death_clip(rig)]


def clips(rig=None):
    """name -> (length, loop, tracks) for every clip, sampled. Cached on disk by brood_gif/brood_ship via the rig."""
    rig = rig or Rig()
    out = {}
    for clip in clip_set(rig):
        tracks, worst = clip.sample(rig)
        out[clip.name] = (clip.length, clip.loop, tracks)
        print(f"  {clip.name}: {len(tracks)} bones, worst planted-foot miss {worst:.2f} texels", flush=True)
    return out


def floor_check(rig, clip_tracks):
    """Lowest point of each clip (texels; the floor is y 0, feet stand at about -0.5): nothing may sink far below."""
    report = {}
    for name, (length, loop, tracks) in clip_tracks.items():
        low = 1e9
        for t in np.arange(0, length + 1e-6, 0.1):
            mats = s7.v7.matrices(rig.model, tracks, t)
            for c in rig.model.cubes:
                if c.mat in ("hair", "hitbox"):
                    continue
                m = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
                lo, hi = np.array(c.frm), np.array(c.to)
                p = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
                y = float((m @ p)[1].min())
                if y < low:
                    low, who = y, (c.group.name, round(float(t), 2))
        report[name] = (round(low, 1), who)
    return report


def blockbench_animations(clip_tracks):
    return s7.blockbench_animations(clip_tracks)


def main():
    rig = Rig()
    clip_tracks = clips(rig)
    s7.PARTIAL = PARTIAL                       # which clips play over the walk (BetterModel override)
    OUT.mkdir(parents=True, exist_ok=True)
    model = json.loads(RIG.read_text(encoding="utf-8"))
    model["animations"] = blockbench_animations(clip_tracks)
    (OUT / f"{s7.s3.MODEL_ID}.bbmodel").write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    floors = floor_check(rig, clip_tracks)
    print(json.dumps({"lowest_point_texels": floors}))

    # a flat-shaded key frame sheet (the lit GIFs come from brood_gif.py)
    picks = {"idle": [0, 0.6, 1.35, 2.7, 3.4], "walk": [0, 0.09, 0.18, 0.27, 0.36], "spawn": [0, 0.7, 1.2, 1.7, 2.3],
             "bite": [0, 0.2, 0.26, 0.4, 0.8], "slam": [0, 0.5, 1.1, 1.27, 1.7], "pounce": [0, 0.5, 1.2, 1.88, 2.0],
             "web": [0, 0.5, 1.45, 1.55, 1.8], "egg_sac": [0, 0.42, 0.7, 0.95, 1.6], "snuff": [0, 0.1, 0.25, 0.5, 0.8],
             "frenzy": [0, 0.3, 0.6, 0.9, 1.4], "death": [0, 0.25, 0.9, 1.6, 2.8]}
    tw, th, pad, top, left = 300, 260, 8, 54, 100
    img = Image.new("RGB", (left + 5 * (tw + pad), top + len(clip_tracks) * (th + 24 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Brood Mother - animation pass 2 (bug-fix session), key frames; motion in the lit GIFs",
            font=sheet._font(24), fill=sheet.INK)
    for r, (name, (length, loop, tracks)) in enumerate(clip_tracks.items()):
        y = top + r * (th + 24 + pad)
        dr.text((pad, y + th // 2 - 10), name, font=sheet._font(19), fill=sheet.INK)
        for c, t in enumerate(picks[name]):
            im = s7.frame(rig.model, tracks, t, size=(tw, th), scale=1.6)
            img.paste(im, (left + c * (tw + pad), y))
            dr.text((left + c * (tw + pad) + 4, y + th + 2), f"{t:.2f} s", font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "keyframes.png")


if __name__ == "__main__":
    main()
