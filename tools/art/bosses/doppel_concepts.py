"""Doppelganger, session 1: three takes on the marionette, the dark echo and the battle effects.

The fight (boss/tier3/Doppelganger.java) stays: it wears the face, gear and name of the player hurting it most and
fights like their weapon; the Echo (a dark copy runs its target's last 5 s of path), Reflection (3 s of thrown-back
hits) and the Shattered Mirror at half health (one reflection per player, each breaks their own).

The user's brief: the body stays a convincing player (BetterModel's player-limb bones draw the copied player's skin,
with elbows and knees, on any entity). It arrives as a mannequin floating slowly down on strings and can't be hurt
while it descends. Most of the effort goes into the dark echo and the battle effects.

- A, the Looking-Glass: a gilt mirror hangs face down over the arena. The mannequin is lowered out of its glass; the
  mirror stays overhead all fight and tilts to face its prey. The echo drops out of the blackened glass on one string
  and is dragged along your path. Reflection: the mirror stands up behind it. Shatter: the mirror bursts, a shard lands
  by each player and the reflection climbs out of it.
- B, the Cut Strings: no prop. Glowing strings come out of thin air; a blank figure spirals down, cuts free on landing
  and your skin develops over it from the head down. Every blow starts with a flash of string yanking its wrist. The
  echo leaves a trail of fading afterimages, a gallery of your own poses. Reflection: a shell of glass shards locks
  round it. Shatter: the shell bursts and the shards assemble a glass copy behind each player.
- C, Shadow Play: two huge bone-white hands reach out of a rift and work it. Their fingers are the tells (a fist
  before a blow). The echo is a flat shadow cut-out on rods, slid along your path by one hand. Reflection: the hands
  cup it. Shatter: the hands clap and the glass rains down on everyone.

Model units: 16 = one block, y up, a figure faces -z at yaw 0, its right side is +x.
Run from the repository root: python tools/art/bosses/doppel_concepts.py [A] [B] [C]
"""
import math
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import json
import subprocess

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.dread_concepts import fbox, limb  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s1_concepts"
PALETTE = {
    # the copied player (any skin: this one stands in for "you")
    "skin": (198, 150, 112), "hair": (72, 50, 34), "eye_w": (236, 236, 236), "eye_b": (60, 80, 170),
    "shirt": (38, 146, 158), "pants": (52, 58, 138), "shoe": (72, 72, 76), "blade": (120, 222, 222),
    "hilt": (92, 62, 30),
    # the mannequin before it takes a face
    "wood": (214, 192, 146), "wood_j": (150, 118, 80), "blank": (118, 112, 132), "blank_j": (84, 78, 98),
    # the echo
    "ink": (28, 22, 38), "ink_eye": (196, 110, 255), "ink_f1": (24, 16, 36, 190), "ink_f2": (34, 22, 52, 140),
    "ink_f3": (46, 30, 70, 95), "ink_f4": (58, 40, 88, 60), "shadow": (40, 30, 52), "puddle": (8, 6, 14),
    # glass and mirror
    "glass": (205, 232, 244, 120), "glass_hi": (236, 250, 255, 190), "mirror": (206, 222, 234),
    "mirror_ink": (22, 16, 30), "gilt": (160, 126, 56), "gilt_dark": (98, 76, 36),
    # strings
    "string": (238, 234, 222), "string_v": (228, 208, 255), "string_v2": (228, 208, 255, 150),
    "string_v3": (228, 208, 255, 70), "flash": (255, 246, 220),
    # the hands
    "bone": (232, 226, 212), "bone_dark": (186, 176, 156), "band": (26, 24, 30), "sleeve": (30, 26, 36),
    "rift": (8, 6, 12), "rift_rim": (150, 82, 232),
    # the circle on the floor
    "glyph": (92, 70, 120),
}
SKIN = {"head": "skin", "hair": "hair", "eyes": True, "torso": "shirt", "arm_up": "shirt", "arm_fore": "skin",
        "leg_up": "pants", "leg_fore": "pants", "shoe": "shoe", "joint": None}


def flat(mat, joint=None, eyes=False):
    return {"head": mat, "hair": None, "eyes": eyes, "torso": mat, "arm_up": mat, "arm_fore": mat, "leg_up": mat,
            "leg_fore": mat, "shoe": mat, "joint": joint}


WOOD = flat("wood", "wood_j")
BLANK = flat("blank", "blank_j")
INK = flat("ink", eyes="ink_eye")
GLASS = flat("glass")


def half(top, bottom):
    """The skin poured from the head down: the top's head, torso and upper arms, the rest still the bottom's."""
    s = dict(bottom)
    for k in ("head", "hair", "eyes", "torso", "arm_up"):
        s[k] = top[k]
    return s


# ==== rotations ========================================================================================================

def rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def dirv(p, ab, side):
    """A limb's direction from hanging straight down: p degrees forward (-z), ab degrees out to its side."""
    p, ab = math.radians(p), math.radians(ab)
    return np.array([side * math.sin(ab), -math.cos(ab) * math.cos(p), -math.cos(ab) * math.sin(p)])


# ==== a player ========================================================================================================

def figure(g, name, at, yaw=0.0, tilt=0.0, roll=0.0, lean=0.0, head=(0, 0, 0), arm_l=(0, 6, 0), arm_r=(0, 6, 0),
           leg_l=(0, 0, 0), leg_r=(0, 0, 0), scheme=SKIN, sword=None, parts=None, thin=False):
    """A player, 1.8 blocks: at is its feet's middle. tilt/roll tip the whole body (forward / to its right), lean only
    the torso. head = (droop, roll, turn). arm = (forward, out, elbow bend), leg = (forward, out, knee bend).
    sword: (forward, out) of the blade in the right hand. parts: only these limbs are drawn (assembling copies).
    thin: a flat profile cut-out, a sheet across its right (C's shadow puppet).
    Returns the string points: head top, back, wrists, elbows, knees, ankles."""
    at = np.array(at, float)
    X = (lambda v: 0.5) if thin else (lambda v: v)  # noqa: E731
    R = ry(yaw) @ rz(-roll) @ rx(-tilt)
    Ru = R @ rx(-lean)
    w = lambda p, M=R: at + M @ np.array(p, float)  # noqa: E731
    pts = {}
    want = (lambda k: parts is None or k in parts)
    hip = np.array([0, 12, 0.0])
    # torso
    if want("torso"):
        fbox(g, f"{name}_torso", w(hip + rx(-lean) @ np.array([0, 6, 0])), Ru[:, 0], Ru[:, 1], (X(8), 12, 4), scheme["torso"])
    neck = hip + rx(-lean) @ np.array([0, 12, 0])
    pts["back"] = w(hip + rx(-lean) @ np.array([0, 9, 2.2]))
    # head
    Rh = Ru @ ry(head[2]) @ rz(-head[1]) @ rx(-head[0])
    hc = w(neck) + Rh @ np.array([0, 4, 0])
    if want("head"):
        fbox(g, f"{name}_head", hc, Rh[:, 0], Rh[:, 1], (X(8), 8, 8), scheme["head"])
        if scheme["hair"]:
            fbox(g, f"{name}_hair", hc + Rh @ np.array([0, 3.6, 0.5]), Rh[:, 0], Rh[:, 1], (8.6, 1.6, 8.6), scheme["hair"])
            fbox(g, f"{name}_hair_b", hc + Rh @ np.array([0, 1, 4.1]), Rh[:, 0], Rh[:, 1], (8.6, 5.6, 0.8), scheme["hair"])
        if scheme["eyes"]:
            for s in (-1, 1):
                if scheme["eyes"] is True:
                    fbox(g, f"{name}_eye{s}", hc + Rh @ np.array([s * 2, -0.4, -4.05]), Rh[:, 0], Rh[:, 1], (2, 1, 0.3), "eye_w")
                    fbox(g, f"{name}_pupil{s}", hc + Rh @ np.array([s * 1.5, -0.4, -4.15]), Rh[:, 0], Rh[:, 1], (1, 1, 0.3), "eye_b")
                else:
                    fbox(g, f"{name}_eye{s}", hc + Rh @ np.array([s * 2, -0.4, -4.1]), Rh[:, 0], Rh[:, 1], (2.2, 0.8, 0.3), scheme["eyes"])
    pts["head"] = hc + Rh @ np.array([0, 4, 0])
    pts["face"] = hc + Rh @ np.array([0, 0, -4])
    # arms
    for side, (p, ab, bend), key in ((-1, arm_l, "l"), (1, arm_r, "r")):
        S = hip + rx(-lean) @ np.array([side * 6, 10, 0])
        d1 = rx(-lean) @ dirv(p, ab, side)
        d2 = rx(-lean) @ dirv(p + bend, ab, side)
        E, Wr = S + d1 * 6, S + d1 * 6 + d2 * 6.5
        if want("arm_" + key):
            limb(g, f"{name}_arm{key}_up", w(S - d1 * 2), w(E), X(4), 4, scheme["arm_up"], side=Ru[:, 0])
            limb(g, f"{name}_arm{key}_fore", w(E - d2 * 0.5), w(Wr), X(4), 4, scheme["arm_fore"], side=Ru[:, 0])
            if scheme["joint"]:
                fbox(g, f"{name}_elbow{key}", w(E), Ru[:, 0], Ru[:, 1], (4.6, 4.6, 4.6), scheme["joint"])
        pts["elbow_" + key], pts["wrist_" + key] = w(E), w(Wr)
        if side == 1 and sword is not None and want("arm_r"):
            ds = R @ rx(-lean) @ dirv(sword[0], sword[1], 1)
            limb(g, f"{name}_hilt", w(Wr) - ds * 3, w(Wr) + ds * 2, 1.6, 1.6, "hilt")
            limb(g, f"{name}_guard", w(Wr) + ds * 2 - R[:, 0] * 3, w(Wr) + ds * 2 + R[:, 0] * 3, 1.6, 1.6, "hilt",
                 side=ds)
            limb(g, f"{name}_blade", w(Wr) + ds * 2, w(Wr) + ds * 15, 2.4, 1, "blade", side=R[:, 0])
            pts["blade"] = w(Wr) + ds * 15
    # legs
    for side, (p, ab, bend), key in ((-1, leg_l, "l"), (1, leg_r, "r")):
        H = np.array([side * 2, 12, 0])
        d1, d2 = dirv(p, ab, side), dirv(p - bend, ab, side)
        K, A = H + d1 * 6, H + d1 * 6 + d2 * 6
        if want("leg_" + key):
            limb(g, f"{name}_leg{key}_up", w(H + d1 * -0.5), w(K), X(4), 4, scheme["leg_up"], side=R[:, 0])
            limb(g, f"{name}_leg{key}_fore", w(K), w(A - d2 * 1.5), X(4), 4, scheme["leg_fore"], side=R[:, 0])
            limb(g, f"{name}_shoe{key}", w(A - d2 * 1.6), w(A), X(4.2), 4.2, scheme["shoe"], side=R[:, 0])
            if scheme["joint"]:
                fbox(g, f"{name}_knee{key}", w(K), R[:, 0], R[:, 1], (4.6, 4.6, 4.6), scheme["joint"])
        pts["knee_" + key], pts["ankle_" + key] = w(K), w(A)
    return pts


# ==== props ===========================================================================================================

def string(g, name, a, b, mat="string", w=0.6):
    limb(g, name, a, b, w, w, mat)


def slack(g, name, a, b, sag, mat="string"):
    """A string gone slack: it sags in the middle."""
    a, b = np.array(a, float), np.array(b, float)
    m = (a + b) / 2 + np.array([0, -sag, 0]) + _n(np.cross(b - a, [0, 1, 0]) + 1e-6) * sag * 0.4
    string(g, name + "_1", a, m, mat)
    string(g, name + "_2", m, b, mat)


def fading(g, name, a, up, mats=("string_v", "string_v2", "string_v3")):
    """A string rising from a and fading into nothing."""
    a = np.array(a, float)
    n = len(mats)
    for i, mat in enumerate(mats):
        string(g, f"{name}_{i}", a + np.array(up) * i / n, a + np.array(up) * (i + 1) / n + np.array(up) * 0.02, mat)


def ellipse_ring(g, name, c, e1, e2, ra, rb, w, d, mat, segs=14):
    c, e1, e2 = np.array(c, float), _n(e1), _n(e2)
    pts = [c + e1 * ra * math.cos(2 * math.pi * k / segs) + e2 * rb * math.sin(2 * math.pi * k / segs) for k in range(segs)]
    nrm = np.cross(e1, e2)
    for k in range(segs):
        limb(g, f"{name}{k}", pts[k], pts[(k + 1) % segs], w, d, mat, side=nrm, extra=w * 0.6)
    return pts


def ellipse_fill(g, name, c, e1, e2, ra, rb, th, mat):
    """An oval plate from three overlapping boxes."""
    c = np.array(c, float)
    for k, (fa, fb) in enumerate(((1.0, 0.62), (0.82, 0.86), (0.55, 1.0))):
        fbox(g, f"{name}{k}", c, e1, e2, (2 * ra * fa, 2 * rb * fb, th), mat)


def mirror(g, name, c, normal, up, glass="mirror", frame=True, glass_on=True):
    """The gilt hanging mirror (A): 3.5 x 4.5 blocks. normal: the way its glass faces; up: its top."""
    c, nrm = np.array(c, float), _n(normal)
    up = _n(np.array(up, float) - nrm * (np.array(up, float) @ nrm))
    side = np.cross(up, nrm)
    if glass_on:
        ellipse_fill(g, name + "_glass", c + nrm * 0.4, side, up, 26, 34, 1.2, glass)
    if frame:
        ellipse_ring(g, name + "_frame", c, side, up, 28, 36, 4, 3.4, "gilt", segs=16)
        ellipse_fill(g, name + "_back", c - nrm * 1.4, side, up, 27, 35, 1.4, "gilt_dark")
        fbox(g, name + "_crest", c + up * 39 + nrm * 0.2, side, up, (12, 7, 3), "gilt")
        fbox(g, name + "_crest2", c + up * 43 + nrm * 0.2, side, up, (5, 5, 3), "gilt")
        fbox(g, name + "_foot", c - up * 38.5 + nrm * 0.2, side, up, (10, 4, 3), "gilt")
    return lambda u, v: c + nrm * 1.2 + side * u + up * v   # a point on the glass


def shard(g, name, c, rng, size=(7, 11), mat="glass"):
    e1 = _n(rng.normal(size=3))
    e2 = _n(rng.normal(size=3))
    fbox(g, name, c, e1, e2, (size[0], size[1], 0.6), mat)
    fbox(g, name + "_edge", np.array(c) + e1 * size[0] * 0.42, e1, e2, (1, size[1] * 0.9, 0.8), "glass_hi")


def hand(g, name, wrist, f, n, side, curl=0.0, spread=1.0, rings=True):
    """A huge bone-white hand (C), about 4 blocks long. f: the way the fingers point; n: the way the palm faces;
    side: +1 a right hand. curl 0 open .. 1 a fist. Returns the four fingertips and the thumb tip."""
    wrist, f = np.array(wrist, float), _n(f)
    n = _n(np.array(n, float) - f * (np.array(n, float) @ f))
    r = np.cross(f, n) * side                 # towards the little finger for a right hand... thumb on -r
    fbox(g, name + "_palm", wrist + f * 15, r, f, (28, 30, 9), "bone")
    fbox(g, name + "_knuckles", wrist + f * 29 - n * 0.5, r, f, (29, 5, 10), "bone_dark")
    tips = []
    for i, (off, ln) in enumerate(((-10.5, 0.85), (-3.5, 1.0), (3.5, 0.95), (10.5, 0.75))):
        base = wrist + f * 30 + r * off
        fd = _n(f + r * off * 0.012 * spread)
        c1, c2, c3 = (math.radians(curl * a) for a in (60, 125, 185))
        d1 = _n(fd * math.cos(c1) + n * math.sin(c1))
        d2 = _n(fd * math.cos(c2) + n * math.sin(c2))
        d3 = _n(fd * math.cos(c3) + n * math.sin(c3))
        p1 = base + d1 * 14 * ln
        p2 = p1 + d2 * 11 * ln
        p3 = p2 + d3 * 8 * ln
        limb(g, f"{name}_f{i}a", base - d1 * 2, p1, 6.4, 6.4, "bone", side=r, extra=1)
        limb(g, f"{name}_f{i}b", p1, p2, 5.6, 5.6, "bone", side=r, extra=1)
        limb(g, f"{name}_f{i}c", p2, p3, 4.8, 4.8, "bone_dark", side=r, extra=0.5)
        if rings and i in (1, 3):
            limb(g, f"{name}_ring{i}", base + d1 * 6, base + d1 * 9, 7.6, 7.6, "band", side=r)
        tips.append(p3)
    tb = wrist + f * 9 - r * 14
    td = _n(f * 0.55 - r * 0.7 + n * (0.25 + curl * 0.6))
    t1 = tb + td * 12
    t2 = t1 + _n(td + f * 0.5 + n * curl) * 10
    limb(g, name + "_t1", tb, t1, 7, 7, "bone", side=n)
    limb(g, name + "_t2", t1, t2, 6, 6, "bone_dark", side=n)
    tips.append(t2)
    return tips


def sleeve(g, name, wrist, to):
    limb(g, name, np.array(wrist, float), np.array(to, float), 12, 11, "sleeve", extra=4)
    limb(g, name + "_cuff", np.array(wrist, float), np.array(wrist, float) + _n(np.array(to, float) - wrist) * 4,
         15, 14, "band")


def rift(g, name, c, ra=58, rb=34):
    c = np.array(c, float)
    ellipse_fill(g, name, c, (1, 0, 0), (0, 0, 1), ra, rb, 1.5, "rift")
    ellipse_ring(g, name + "_rim", c + (0, -0.6, 0), (1, 0, 0), (0, 0, 1), ra + 1, rb + 1, 2.2, 1.4, "rift_rim", segs=18)


def circle(g):
    """The summoning circle on the floor, for scale."""
    for k in range(24):
        a = 2 * math.pi * k / 24
        g.box(f"glyph{k}", (math.cos(a) * 46, 0.15, math.sin(a) * 46), (5, 0.3, 2), "glyph",
              rotation=(0, -math.degrees(a), 0))


def path(g, pts, mat="shadow", size=11):
    for k, p in enumerate(pts):
        g.box(f"path{k}", (p[0], 0.25, p[1]), (size, 0.5, size * 0.8), mat, rotation=(0, 25 * k, 0))


def curve(n, a=(70, 46), b=(-58, -40), bow=30):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    return [a + d * t + nrm * bow * math.sin(math.pi * t) for t in np.linspace(0, 1, n)]


def yaw_along(pts, k):
    d = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
    return math.degrees(math.atan2(-d[0], -d[1]))


# ==== the three takes =================================================================================================
# Each frame: (key, caption, build(m) -> camera target, view params)

DESCENT_POSE = dict(tilt=4, head=(42, 18, 0), arm_l=(10, 70, 25), arm_r=(25, 60, 35), leg_l=(32, 4, 55),
                    leg_r=(-6, 2, 12))
LUNGE = dict(lean=12, head=(-6, 0, 0), arm_l=(30, 25, 30), arm_r=(80, 10, 15), leg_l=(28, 0, 30),
             leg_r=(-24, 0, 6), sword=(95, 0))
GUARD = dict(yaw=180, lean=4, arm_l=(60, 20, 50), arm_r=(70, 5, 30), leg_l=(14, 0, 18), leg_r=(-12, 0, 8),
             sword=(150, 10))
RUN = dict(lean=16, head=(-4, 0, 0), arm_l=(-45, 8, 40), arm_r=(50, 8, 50), leg_l=(40, 0, 55), leg_r=(-30, 0, 20))
RUN2 = dict(lean=16, head=(-4, 0, 0), arm_l=(50, 8, 50), arm_r=(-45, 8, 40), leg_l=(-30, 0, 20), leg_r=(40, 0, 55))
PLAYERS3 = [(0, -64, 180), (58, 30, -62), (-58, 30, 62)]


def take_a(m, frame):
    g = m.group("scene", (0, 0, 0))
    circle(g)
    rng = np.random.default_rng(7)
    if frame == "descent":
        top = mirror(g, "mirror", (0, 128, 0), (0, -1, 0), (0, 0, -1))
        p = figure(g, "doll", (0, 42, 0), yaw=20, scheme=WOOD, **DESCENT_POSE)
        for key, (u, v) in {"head": (0, -12), "back": (0, 14), "wrist_l": (-22, 0), "wrist_r": (22, 2),
                            "knee_l": (-11, -20), "knee_r": (11, -22)}.items():
            string(g, "s_" + key, top(u, v), p[key])
        return (0, 78, 0), dict(yaw=30, dist=7.6, height=-3.1, lens=22)
    if frame == "landing":
        mirror(g, "mirror", (0, 120, 4), (0, -0.94, -0.34), (0, 0.34, -0.94))
        p = figure(g, "doll", (0, 0, 0), head=(-10, 0, 0), arm_l=(4, 14, 10), arm_r=(10, 12, 16), leg_l=(4, 0, 4),
                   leg_r=(-2, 0, 0), scheme=half(SKIN, WOOD))
        top = np.array([0, 116, 0.0])
        for key, off in (("wrist_l", (-14, 0, 0)), ("wrist_r", (14, 0, 0)), ("head", (0, 0, -6))):
            slack(g, "s_" + key, top + off, p[key] + (0, 30, 0), 6)
        figure(g, "you", (0, 0, -60), yaw=180, arm_l=(10, 8, 10), arm_r=(20, 8, 20), sword=(120, 0))
        return (0, 40, -10), dict(yaw=35, dist=9.5, height=0.6, lens=28)
    if frame == "fight":
        mirror(g, "mirror", (0, 92, 18), (0, -0.6, -0.8), (0, 0.8, -0.6))
        figure(g, "copy", (0, 0, 0), **LUNGE)
        figure(g, "you", (0, 0, -40), **GUARD)
        return (0, 52, -6), dict(yaw=62, dist=9.0, height=-1.6, lens=26)
    if frame == "echo":
        pts = curve(12)
        path(g, pts)
        top = mirror(g, "mirror", (-6, 118, 0), (0, -1, 0), (0, 0, -1), glass="mirror_ink")
        k = 6
        at = pts[k]
        p = figure(g, "echo", (at[0], 2, at[1]), yaw=yaw_along(pts, k), tilt=20, head=(-14, 0, 0),
                   arm_l=(-75, 14, -10), arm_r=(-68, 10, -6), leg_l=(-34, 0, 8), leg_r=(18, 0, 46), scheme=INK)
        string(g, "s_echo", top(4, 0), p["back"], mat="ink", w=0.9)
        for j in range(4):
            q = pts[k - 1] + (pts[k] - pts[k - 1]) * j / 4
            g.box(f"drip{j}", (q[0] + rng.normal() * 2, 0.6, q[1] + rng.normal() * 2), (4 + j, 0.8, 3 + j), "puddle")
        b = pts[-1]
        figure(g, "you", (b[0] - 6, 0, b[1] - 20), yaw=210, **{k2: v for k2, v in RUN.items()})
        return (at[0], 34, at[1]), dict(yaw=40, dist=7.2, height=0.2, lens=22)
    if frame == "reflection":
        mirror(g, "mirror", (0, 44, 14), (0, 0, -1), (0, 1, 0))
        figure(g, "copy", (0, 0, 0), arm_l=(40, 34, 30), arm_r=(40, 34, 30), head=(-8, 0, 0), scheme=GLASS)
        figure(g, "you", (0, 0, -30), yaw=180, lean=14, arm_l=(30, 12, 30), arm_r=(110, 4, 10), leg_l=(20, 0, 20),
               leg_r=(-14, 0, 6), sword=(120, 0))
        for j in range(5):
            shard(g, f"spark{j}", (rng.normal() * 4, 24 + rng.normal() * 4, -16 + rng.normal() * 3), rng, (3, 4),
                  mat="glass_hi")
        return (0, 30, -8), dict(yaw=52, dist=8.0, height=0.3, lens=30)
    if frame == "shatter":
        mirror(g, "mirror", (0, 118, 0), (0, -1, 0), (0, 0, -1), glass_on=False)
        figure(g, "copy", (0, 0, 0), head=(-20, 0, 0), arm_l=(10, 30, 10), arm_r=(10, 30, 10), scheme=SKIN)
        for i, (x, z, yw) in enumerate(PLAYERS3):
            figure(g, f"you{i}", (x, 0, z), yaw=yw, arm_l=(40, 10, 40), arm_r=(60, 8, 30), sword=(120, 0))
            back = np.array([x, 0, z]) + ry(yw) @ np.array([0, 0, 22.0])
            fbox(g, f"pane{i}", back + (0, 14, 0), ry(yw)[:, 0], (0.1, 1, 0.2), (16, 30, 1), "mirror")
            fbox(g, f"pane{i}e", back + (6, 26, 0), ry(yw)[:, 0], (0.2, 1, 0.1), (4, 8, 1.2), "glass_hi")
            figure(g, f"refl{i}", back + ry(yw) @ np.array([0, 0, -4.0]), yaw=yw, tilt=-6, arm_l=(70, 10, 20),
                   arm_r=(50, 10, 40), leg_l=(40, 0, 50), leg_r=(0, 0, 0), scheme=GLASS)
            for j in range(4):
                t = (j + 1) / 5
                c = np.array([0, 112, 0]) * (1 - t) + (back + (0, 40, 0)) * t
                shard(g, f"fall{i}_{j}", c + rng.normal(size=3) * 4, rng)
        return (0, 34, 0), dict(yaw=20, dist=8.6, height=2.0, lens=20)


def take_b(m, frame):
    g = m.group("scene", (0, 0, 0))
    circle(g)
    rng = np.random.default_rng(11)
    if frame == "descent":
        p = figure(g, "blank", (0, 48, 0), yaw=35, tilt=-4, head=(-16, 8, 0), arm_l=(6, 84, 10), arm_r=(-6, 80, 14),
                   leg_l=(4, 2, 8), leg_r=(-4, 2, 2), scheme=BLANK)
        for key in ("head", "wrist_l", "wrist_r", "knee_l", "knee_r", "back"):
            lean = {"wrist_l": -14, "wrist_r": 14}.get(key, 0)
            fading(g, "s_" + key, p[key], (lean, 96, 0))
        # its slow turn, as faint arcs under the feet
        ellipse_ring(g, "spin", (0, 47, 0), (1, 0, 0), (0, 0, 1), 16, 16, 0.6, 0.6, "string_v3", segs=16)
        return (0, 72, 0), dict(yaw=30, dist=7.0, height=-2.6, lens=22)
    if frame == "landing":
        p = figure(g, "copy", (0, 0, 0), yaw=10, head=(-14, 0, 0), arm_l=(-10, 48, 30), arm_r=(20, 40, 50),
                   leg_l=(40, 6, 70), leg_r=(0, 0, 0), scheme=half(SKIN, BLANK))
        for j, key in enumerate(("head", "wrist_l", "wrist_r", "knee_l", "back")):
            a = p[key] + (0, 3, 0)
            curl = np.array([rng.normal() * 6, 10 + j * 2, rng.normal() * 6])
            string(g, f"snap{j}a", a, a + curl, "string_v")
            string(g, f"snap{j}b", a + curl, a + curl * 1.6 + (rng.normal() * 6, 4, 0), "string_v2")
            far = a + (rng.normal() * 10, 52 + j * 6, rng.normal() * 10)
            fading(g, f"recoil{j}", far, (rng.normal() * 4, 30, 0))
        for j in range(6):
            shard(g, f"spark{j}", p["head"] + rng.normal(size=3) * 5 + (0, 4, 0), rng, (2, 2), mat="flash")
        figure(g, "you", (0, 0, -56), yaw=180, arm_l=(10, 8, 10), arm_r=(20, 8, 20), sword=(120, 0))
        return (0, 30, -8), dict(yaw=35, dist=9.0, height=0.6, lens=28)
    if frame == "fight":
        p = figure(g, "copy", (0, 0, 0), lean=4, head=(-6, 0, 0), arm_l=(20, 25, 30), arm_r=(150, 20, 10),
                   leg_l=(12, 0, 14), leg_r=(-10, 0, 4), sword=(175, 10))
        fading(g, "yank", p["wrist_r"], (2, 30, 0), mats=("flash", "string_v", "string_v3"))
        for j in range(5):
            shard(g, f"glint{j}", p["wrist_r"] + rng.normal(size=3) * 3, rng, (1.6, 1.6), mat="flash")
        figure(g, "you", (0, 0, -40), **GUARD)
        return (0, 30, -12), dict(yaw=62, dist=6.6, height=0.3, lens=28)
    if frame == "echo":
        pts = curve(12)
        path(g, pts)
        mats = ["ink_f4", "ink_f3", "ink_f2", "ink_f1"]
        for j, k in enumerate((1, 3, 5, 7)):
            at = pts[k]
            pose = RUN if j % 2 else RUN2
            figure(g, f"after{j}", (at[0], 0, at[1]), yaw=yaw_along(pts, k), scheme=flat(mats[j]), **pose)
        at = pts[9]
        figure(g, "echo", (at[0], 0, at[1]), yaw=yaw_along(pts, 9), scheme=INK, lean=22, head=(-8, 0, 0),
               arm_l=(-40, 10, 30), arm_r=(100, 10, 10), leg_l=(46, 0, 60), leg_r=(-34, 0, 20))
        b = pts[-1]
        figure(g, "you", (b[0] - 8, 0, b[1] - 18), yaw=210, **RUN)
        m5 = pts[5]
        return (m5[0], 14, m5[1]), dict(yaw=36, dist=7.6, height=1.3, lens=24)
    if frame == "reflection":
        figure(g, "copy", (0, 0, 0), arm_l=(10, 20, 20), arm_r=(10, 20, 20), head=(-4, 0, 0))
        for j in range(14):
            a = 2 * math.pi * j / 14
            y = 8 + (j % 3) * 9
            c = np.array([math.cos(a) * 15, y, math.sin(a) * 15])
            out = _n(np.array([math.cos(a), 0, math.sin(a)]))
            up = _n(np.array([0, 1, 0]) + out * 0.25 * ((j % 2) * 2 - 1))
            fbox(g, f"shell{j}", c, np.cross(up, out), up, (10, 13, 0.7), "glass")
            fbox(g, f"shell{j}e", c + np.cross(up, out) * 4.4, np.cross(up, out), up, (1, 12, 0.9), "glass_hi")
        figure(g, "you", (0, 0, -34), yaw=180, lean=14, arm_l=(30, 12, 30), arm_r=(110, 4, 10), leg_l=(20, 0, 20),
               leg_r=(-14, 0, 6), sword=(120, 0))
        return (0, 22, -8), dict(yaw=48, dist=7.5, height=0.6, lens=30)
    if frame == "shatter":
        figure(g, "copy", (0, 0, 0), head=(-20, 0, 0), arm_l=(10, 50, 10), arm_r=(10, 50, 10))
        for i, (x, z, yw) in enumerate(PLAYERS3):
            figure(g, f"you{i}", (x, 0, z), yaw=yw, arm_l=(40, 10, 40), arm_r=(60, 8, 30), sword=(120, 0))
            back = np.array([x, 0, z]) + ry(yw) @ np.array([0, 0, 16.0])
            figure(g, f"refl{i}", back, yaw=yw, arm_l=(60, 10, 30), arm_r=(80, 10, 20), scheme=GLASS,
                   parts={"head", "torso", "arm_r", "leg_l"})
            for j in range(7):
                t = (j + 1) / 8
                c = np.array([0, 22, 0]) * (1 - t) + (back + (0, 18, 0)) * t
                shard(g, f"fly{i}_{j}", c + rng.normal(size=3) * 3, rng, (6, 8))
        return (0, 22, 0), dict(yaw=20, dist=8.2, height=2.6, lens=20)


def take_c(m, frame):
    g = m.group("scene", (0, 0, 0))
    circle(g)
    rng = np.random.default_rng(5)
    rc = np.array([0, 170, 20.0])
    if frame == "descent":
        rift(g, "rift", rc)
        tips = {}
        for side in (-1, 1):
            wr = np.array([side * 30, 132, 18.0])
            sleeve(g, f"sleeve{side}", wr, rc + (side * 24, 0, 0))
            tips[side] = hand(g, f"hand{side}", wr, (side * 0.15, -0.55, -1), (0, -1, 0.2), side, curl=0.15, spread=1.6)
        p = figure(g, "doll", (0, 54, 0), yaw=10, scheme=WOOD, **DESCENT_POSE)
        for (side, i), key in {(-1, 0): "wrist_l", (-1, 1): "elbow_l", (-1, 2): "knee_l", (-1, 3): "ankle_l",
                               (1, 0): "wrist_r", (1, 1): "elbow_r", (1, 2): "knee_r", (1, 3): "ankle_r",
                               (-1, 4): "head", (1, 4): "back"}.items():
            string(g, f"s_{key}", tips[side][i], p[key])
        return (0, 96, 0), dict(yaw=30, dist=12.5, height=-5.0, lens=24)
    if frame == "landing":
        rift(g, "rift", rc)
        p = figure(g, "doll", (0, 0, 0), head=(-6, 0, 0), arm_l=(4, 14, 10), arm_r=(10, 12, 16), scheme=half(SKIN, WOOD))
        wr = np.array([2, 80, -16.0])
        sleeve(g, "sleeve1", wr, rc + (20, 0, 0))
        hand(g, "hand1", wr, (0, -1, 0.05), (0, 0, 1), 1, curl=0.3)          # a palm drawn down over its face
        wr2 = np.array([-40, 110, 10.0])
        sleeve(g, "sleeve2", wr2, rc + (-24, 0, 0))
        tips = hand(g, "hand2", wr2, (0.3, -0.4, -1), (0, -1, 0), -1, curl=0.7)
        for i, key in enumerate(("wrist_l", "knee_l", "knee_r")):
            slack(g, f"s_{key}", tips[i], p[key] + (0, 24, 0), 8)
        figure(g, "you", (6, 0, -62), yaw=180, arm_l=(10, 8, 10), arm_r=(20, 8, 20), sword=(120, 0))
        return (0, 52, -10), dict(yaw=55, dist=10.5, height=-1.4, lens=22)
    if frame == "fight":
        rift(g, "rift", rc + (0, -10, 20))
        for side, curl in ((-1, 0.1), (1, 1.0)):
            wr = np.array([side * 34, 118, 30.0])
            sleeve(g, f"sleeve{side}", wr, rc + (side * 24, -10, 20))
            hand(g, f"hand{side}", wr, (side * 0.1, -0.5, -1), (0, -1, 0.3), side, curl=curl)
        figure(g, "copy", (0, 0, 0), **LUNGE)
        figure(g, "you", (0, 0, -40), **GUARD)
        return (0, 66, 0), dict(yaw=58, dist=12.5, height=-1.2, lens=26)
    if frame == "echo":
        pts = curve(12)
        path(g, pts)
        rift(g, "rift", (-10, 170, 0))
        k = 6
        at = pts[k]
        yw = yaw_along(pts, k)
        q = figure(g, "echo", (at[0], 1, at[1]), yaw=yw, scheme=flat("ink"), thin=True, **RUN)
        wr = np.array([at[0] + 10, 110, at[1] + 6])
        sleeve(g, "sleeve", wr, (-10 + 24, 170, 0))
        tips = hand(g, "hand", wr, (0, -1, 0.2), (0, 0, -1), 1, curl=0.45)
        string(g, "rod1", tips[1], q["head"] + (0, 0.5, 0), mat="ink", w=1.2)
        string(g, "rod2", tips[3], q["wrist_r"], mat="ink", w=1.0)
        b = pts[-1]
        figure(g, "you", (b[0] - 8, 0, b[1] - 18), yaw=210, **RUN)
        return (at[0], 46, at[1]), dict(yaw=40, dist=8.6, height=-0.6, lens=20)
    if frame == "reflection":
        rift(g, "rift", rc)
        figure(g, "copy", (0, 0, 0), arm_l=(40, 34, 30), arm_r=(40, 34, 30), head=(-8, 0, 0), scheme=GLASS)
        for side in (-1, 1):
            wr = np.array([side * 30, 46, 24.0])
            sleeve(g, f"sleeve{side}", wr, rc + (side * 26, 0, 0))
            hand(g, f"hand{side}", wr, (-side * 0.45, -0.25, -0.85), (-side, 0.1, 0), side, curl=0.45)
        figure(g, "you", (26, 0, -34), yaw=205, lean=14, arm_l=(30, 12, 30), arm_r=(110, 4, 10), leg_l=(20, 0, 20),
               leg_r=(-14, 0, 6), sword=(120, 0))
        return (0, 38, -10), dict(yaw=14, dist=10.0, height=-0.4, lens=24)
    if frame == "shatter":
        rift(g, "rift", rc)
        for side in (-1, 1):
            wr = np.array([side * 6, 108, 24.0])
            sleeve(g, f"sleeve{side}", wr, rc + (side * 26, 0, 0))
            hand(g, f"hand{side}", wr, (0, 0.2, -1), (-side, 0, 0), side, curl=0.08, spread=0.4)
        figure(g, "copy", (0, 0, 0), head=(-30, 0, 0), arm_l=(10, 30, 10), arm_r=(10, 30, 10))
        for i, (x, z, yw) in enumerate(PLAYERS3):
            figure(g, f"you{i}", (x, 0, z), yaw=yw, arm_l=(40, 10, 40), arm_r=(60, 8, 30), sword=(120, 0))
            back = np.array([x, 0, z]) + ry(yw) @ np.array([0, 0, 16.0])
            figure(g, f"refl{i}", back, yaw=yw, arm_l=(60, 10, 30), arm_r=(80, 10, 20), scheme=GLASS)
            for j in range(5):
                t = (j + 1) / 6
                c = np.array([0, 100, -10]) * (1 - t) + (back + (0, 34, 0)) * t
                shard(g, f"rain{i}_{j}", c + rng.normal(size=3) * 5, rng)
        return (0, 44, 0), dict(yaw=20, dist=9.6, height=1.2, lens=20)


TAKES = {"A": ("the Looking-Glass", take_a), "B": ("the Cut Strings", take_b), "C": ("Shadow Play", take_c)}
FRAMES = [("descent", "1. the descent (can't be hurt)"), ("landing", "2. touchdown: it takes your face"),
          ("fight", "3. the fight: its tell"), ("echo", "4. the dark echo runs your path"),
          ("reflection", "5. reflection: stop attacking"), ("shatter", "6. half health: the mirror shatters")]


def render(take, frame):
    m = Model(f"doppel_{take}_{frame}")
    target, view = TAKES[take][1](m, frame)
    d = OUT / take / frame
    d.mkdir(parents=True, exist_ok=True)
    v = {"name": "hero", "mode": "flat", "camera": "persp", "target": [float(x) for x in target], "player": False, **view}
    job = d / "render_job.json"
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": [v], "res": [900, 700],
                               "player": False, "sky": (0.12, 0.11, 0.15), "ground": (0.30, 0.29, 0.30)}),
                   encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    return d / "hero.png"


def main(args):
    takes = [t for t in "ABC" if t in args] or list("ABC")
    v2.PALETTE.update(PALETTE)
    jobs = [(t, f) for t in takes for f, _ in FRAMES]
    for t in takes:
        if (OUT / t).exists():
            shutil.rmtree(OUT / t)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: render(*j), jobs))
    tw, th, pad, top = 440, 342, 10, 56
    for t in takes:
        img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Doppelganger, session 1: take {t}, {TAKES[t][0]}", font=sheet._font(26), fill=sheet.INK)
        for k, (f, cap) in enumerate(FRAMES):
            x, y = pad + (k % 3) * (tw + pad), top + (k // 3) * (th + 30 + pad)
            img.paste(sheet._tile(OUT / t / f / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 5), cap, font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{t}.png")
    if len(takes) == 3:
        tw, th = 300, 233
        img = Image.new("RGB", (pad + 6 * (tw + pad) + 150, top + 3 * (th + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), "Doppelganger, session 1: three takes, frame by frame", font=sheet._font(26), fill=sheet.INK)
        for r, t in enumerate("ABC"):
            y = top + r * (th + pad)
            dr.text((pad, y + th // 2 - 10), f"{t}\n{TAKES[t][0]}", font=sheet._font(17), fill=sheet.INK)
            for k, (f, _) in enumerate(FRAMES):
                img.paste(sheet._tile(OUT / t / f / "hero.png", tw, th), (pad + 150 + k * (tw + pad), y))
        img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
