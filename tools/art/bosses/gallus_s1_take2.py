"""Gallus, session 1, take 2: the user's mix of the three takes (2026-11-28).

- Phase 1: closer to vanilla's chicken: its boxes and proportions untouched, with more detail and feathers on them
  (shingled flanks, chest and rump tiers, layered wings, a neck ruff, a small hen's tail), and lighter tack.
- Phase 2: take B's rooster: gold hackles (the mane), red-brown body, dark green sickles with gilt tips.
- Phase 3: take C's black feathers on take A's skeleton: a black rooster with parts missing, the bones showing through
  (an open flank with a violet fire in the ribcage, half the skull bare, one wing stripped to the bone, broken
  sickles), shedding as it flies.
- The Rider wears take A's steel helmet with the red plume all fight.

Run from the repository root: python tools/art/bosses/gallus_s1_take2.py
"""
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import gallus_concepts as G  # noqa: E402
from bosses.gallus_concepts import (EYE, arc, frame, lb, lc, oball, rx, ry, rz, seg, sub, world)  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s1_take2"
T = "T"
G.OUT = OUT
G.GEAR[T] = G.GEAR["A"]
G.ROOSTER[T] = G.ROOSTER["B"]
G.HOLLOW_EGG[T] = ("egg_void", "voidglow")
G.PALETTE.update({"void_core": (170, 90, 255, 150), "bone_black": (52, 46, 58), "feather3": (196, 194, 188)})


# ==== phase 1: vanilla's chicken, more detail =========================================================================

def vchicken(g, name, at, yaw=0.0, s=5.0, pitch=0.0, head=0.0, beak=0.0, wings="fold", lit=0, stride=0.0,
             clumps=True, tack=True, bind=True, seed=None):
    """Vanilla's boxes and proportions at scale s (one model unit = 0.2 of vanilla's), detail at most a fifth of a
    vanilla pixel proud of them. Same arguments as gallus_concepts.vchicken."""
    F = frame(at, ry(yaw), s)
    Fb = sub(F, (0, 5, 0), rx(pitch))
    lb(g, f"{name}_body", Fb, (-3, 0, -4), (3, 6, 4), "feather")
    if clumps:
        for sd in (-1, 1):                            # shingled flank rows (the wing covers the upper ones)
            for r in range(3):
                y0 = 0.3 + r * 1.2
                lb(g, f"{name}_flank{sd}{r}", Fb, (sd * 3, y0, -3.4 + r * 0.4), (sd * 3.2, y0 + 1.4, 3.7 - r * 0.2),
                   ("feather2", "feather3", "feather")[r])
        lb(g, f"{name}_belly", Fb, (-2.6, -0.3, -3.2), (2.6, 0, 3.2), "feather3")
        lb(g, f"{name}_chest1", Fb, (-2.8, 0.2, -4.4), (2.8, 1.8, -4.0), "feather3")
        lb(g, f"{name}_chest2", Fb, (-2.4, 1.8, -4.3), (2.4, 3.6, -4.0), "feather")
        for r, z in enumerate((2.2, 3.4)):              # back rows behind the saddle
            lb(g, f"{name}_back{r}", Fb, (-2.8, 6, z), (2.8, 6.2, z + 1.4), ("feather", "feather3")[r])
        lb(g, f"{name}_rump1", Fb, (-2.6, 0.8, 4), (2.6, 3.0, 4.4), "feather3")
        lb(g, f"{name}_rump2", Fb, (-2.2, 3.0, 4), (2.2, 5.4, 4.6), "feather")
        lb(g, f"{name}_tail1", Fb, (-1.6, 4.6, 4.4), (1.6, 7.2, 5.4), "feather")
        lb(g, f"{name}_tail2", Fb, (-1.0, 6.4, 5.0), (1.0, 8.2, 5.8), "feather3")
        lb(g, f"{name}_tail3", Fb, (-0.6, 7.6, 5.4), (0.6, 8.8, 6.2), "feather2")
    Fh = sub(Fb, (0, 4, -3.5), rx(head))
    lb(g, f"{name}_head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
    G.LAST.head = world(Fh, (0, 4, -1))
    if clumps:
        lb(g, f"{name}_ruff", Fh, (-2.2, -0.4, -2.7), (2.2, 1.2, 0.7), "feather3")
        lb(g, f"{name}_crown", Fh, (-1.6, 5.8, -1.0), (1.6, 6.2, 0.6), "feather3")
    Fu = sub(Fh, (0, 3, -2.5), rx(beak * 0.6))
    Fl = sub(Fh, (0, 3, -2.5), rx(-beak * 0.4))
    lb(g, f"{name}_bill_up", Fu, (-2, 0, -2), (2, 1, 0), "beak")
    lb(g, f"{name}_bill_lo", Fl, (-2, -1, -2), (2, 0, 0), "beak")
    Fw = sub(Fh, (0, 2, -2.5), rx(-beak * 0.4))
    lb(g, f"{name}_wattle", Fw, (-1, -2, -1), (1, 0, 1), "wattle")
    for sd in (-1, 1):
        lb(g, f"{name}_eye{sd}", Fh, (sd * 1.0, 4, -2.56), (sd * 2.0, 5, -2.5), "eye")
        lb(g, f"{name}_eyes{sd}", Fh, (sd * 2.0, 4, -2.2), (sd * 2.06, 5, -1.2), "eye")
    for k, h in enumerate((1.5, 2.1, 1.5)):
        lb(g, f"{name}_comb{k}", Fh, (-0.5, 6, -2.2 + k * 0.9), (0.5, 6 + h, -1.5 + k * 0.9),
           "comb_lit" if k < lit else "comb")
    if bind:
        lb(g, f"{name}_bind_f", Fh, (-2.3, 1.2, -2.8), (2.3, 1.6, -2.5), "bind")
        lb(g, f"{name}_bind_b", Fh, (-2.3, 1.2, 0.5), (2.3, 1.6, 0.8), "bind")
        for sd in (-1, 1):
            lb(g, f"{name}_bind{sd}", Fh, (sd * 2.0, 1.2, -2.8), (sd * 2.3, 1.6, 0.8), "bind")
    for sd in (-1, 1):
        Fl = sub(F, (sd * 1.5, 5, -0.5), rx(stride * sd))
        lb(g, f"{name}_leg{sd}", Fl, (-0.5, -5, -0.5), (0.5, 0, 0.5), "leg")
        lb(g, f"{name}_hock{sd}", Fl, (-0.6, -2.2, -0.6), (0.6, -1.8, 0.6), "beak")
        lb(g, f"{name}_thighf{sd}", Fl, (-0.9, -0.8, -0.9), (0.9, 0.2, 0.9), "feather3")
        for t, x in enumerate((-1.2, 0, 1.2)):
            lb(g, f"{name}_toe{sd}{t}", Fl, (x - 0.35, -5, -2.6), (x + 0.35, -4.6, 0), "leg")
        lb(g, f"{name}_heel{sd}", Fl, (-0.35, -5, 0), (0.35, -4.6, 1.2), "leg")
    for sd in (-1, 1):
        Rw = {"spread": rz(sd * 100), "flap": rz(sd * 60)}.get(wings, EYE)
        Fw = sub(Fb, (sd * 3, 6, -3), Rw)
        x0, x1 = (0, 1) if sd > 0 else (-1, 0)
        o0, o1 = (1, 1.2) if sd > 0 else (-1.2, -1)
        lb(g, f"{name}_wing{sd}", Fw, (x0, -4, 0), (x1, 0, 6), "feather")
        if clumps:
            lb(g, f"{name}_covert{sd}", Fw, (o0, -1.6, 0.2), (o1, 0, 5.2), "feather3")
            lb(g, f"{name}_covert2{sd}", Fw, (o0, -2.8, 0.8), (o1, -1.6, 5.6), "feather")
            lb(g, f"{name}_prim{sd}", Fw, (x0 + sd * 0.1, -4.6, 1.6), (x1 - sd * 0.1, -3.8, 6.4), "feather2")
            lb(g, f"{name}_prim2{sd}", Fw, (x0 + sd * 0.1, -3.8, 6.0), (x1 - sd * 0.1, -1.4, 6.8), "feather2")
    if tack:
        lb(g, f"{name}_cloth", Fb, (-3.1, 6, -1.8), (3.1, 6.2, 2.2), "cloth")
        lb(g, f"{name}_saddle", Fb, (-2.4, 6.2, -1.3), (2.4, 6.6, 1.8), "leather")
        lb(g, f"{name}_cantle", Fb, (-1.8, 6.6, 1.3), (1.8, 7.4, 1.9), "leather_dk")
        lb(g, f"{name}_pommel", Fb, (-0.8, 6.6, -1.4), (0.8, 7.0, -0.9), "leather_dk")
        lb(g, f"{name}_girth", Fb, (-3.2, -0.2, 0.0), (3.2, 0, 0.5), "leather_dk")
        for sd in (-1, 1):
            lb(g, f"{name}_flap{sd}", Fb, (sd * 3.0, 4.2, -1.6), (sd * 3.2, 6.2, 2.0), "cloth")
            lb(g, f"{name}_sigil{sd}", Fb, (sd * 3.2, 4.6, -0.4), (sd * 3.3, 5.8, 0.8), "sigil")
            lb(g, f"{name}_girth{sd}", Fb, (sd * 3.2, -0.2, 0.0), (sd * 3.35, 4.2, 0.5), "leather_dk")
            lb(g, f"{name}_stirrup{sd}", Fb, (sd * 3.2, 2.8, -0.5), (sd * 3.8, 3.2, 0.9), "iron")
    return world(Fb, (0, 6.6, 0.3)), F[1] @ rx(pitch)


# ==== phase 3: the black rooster, rotted to the bone in places =========================================================

def rotten(g, name, at, yaw=0.0, lit=0):
    """A flying black rooster with parts missing: the right flank open on its ribs and a violet fire, the right half of
    the skull bare, the left wing stripped to the bone, two sickles broken off, bone legs tucked. at = as rooster()'s
    feet, raised."""
    F = frame(at, ry(yaw))
    oball(g, f"{name}_breast", F, (0, 44, -15), (24, 28, 18), "black_f")
    oball(g, f"{name}_back", F, (0, 57, 6), (22, 9, 30), "black_f")
    oball(g, f"{name}_rump", F, (0, 46, 20), (24, 22, 14), "black_f")
    oball(g, f"{name}_lflank", F, (-8, 44, 5), (11, 22, 22), "black_f2")       # the left side still covered
    oball(g, f"{name}_core", F, (2, 44, 4), (16, 15, 18), "void_core")
    for i in range(5):                                                           # the bare right side
        z = -4 + i * 4.4
        seg(g, f"{name}_rib{i}a", F, (3, 53, z), (15, 45, z + 1), 2.6, 2.6, "bone")
        seg(g, f"{name}_rib{i}b", F, (15, 45, z + 1), (4, 32, z - 1), 2.6, 2.6, "bone")
    lc(g, f"{name}_keel", F, (0, 31, 2), (2.4, 7, 22), "bone")
    lc(g, f"{name}_spine", F, (0, 54, 4), (3.5, 3, 30), "bone_dark")
    # torn feather edges round the hole
    for k, (c, r) in enumerate((((13, 54, -4), 30), ((14, 36, 12), -20), ((12, 52, 16), 10))):
        lc(g, f"{name}_tear{k}", F, c, (3, 3, 8), "black_f2", rx(r))
    # neck: ragged hackles, a bare stretch of vertebrae under the head
    nb, hb = np.array([0, 56, -14]), np.array([0, 72, -24])
    oball(g, f"{name}_neck", F, nb + (hb - nb) * 0.25, (15, 13, 14), "black_f")
    for k in range(3):
        lc(g, f"{name}_vert{k}", F, nb + (hb - nb) * (0.5 + 0.17 * k), (4.4, 3.4, 3.4), "bone", rx(-30))
    for k in range(8):
        if k in (2, 5):
            continue
        a = math.radians(-150 + k * 300 / 7)
        base = nb + (hb - nb) * 0.35
        r0, r1 = np.array([math.sin(a) * 6, 0, math.cos(a) * 6]), np.array([math.sin(a) * 12, 0, math.cos(a) * 12])
        seg(g, f"{name}_hackle{k}", F, base + r0 + [0, 4, 0], base + r1 + [0, -10 + (k % 3) * 2, 3], 7, 2.2,
            "black_f2")
    Fh = sub(F, hb + np.array([0, 5, -2]), rx(8))
    lc(g, f"{name}_head", Fh, (-2.5, 0, 0), (5, 11, 13), "black_f")          # the left half feathered
    lc(g, f"{name}_skull", Fh, (2.4, 0, 0.3), (5, 10, 12), "bone")              # the right half bare
    lc(g, f"{name}_socket", Fh, (4.95, 0.8, -3.8), (0.4, 3.6, 3.6), "socket")
    lc(g, f"{name}_eyeR", Fh, (5.2, 0.8, -3.8), (0.4, 1.6, 1.6), "voidglow")
    lc(g, f"{name}_eyeL", Fh, (-5.1, 0.8, -4.2), (0.4, 2, 2), "voidglow")
    lc(g, f"{name}_wattleL", Fh, (-1.4, -8.5, -6.5), (2.4, 7, 4), "comb_dark")
    Fu = sub(Fh, (0, -1, -6.5), rx(8))
    lc(g, f"{name}_beak", Fu, (0, 1.2, -3), (5, 3.2, 6), "bone_black")
    lc(g, f"{name}_beak_tip", Fu, (0, 0.4, -7), (3.4, 2.4, 3.4), "bone_black")
    lc(g, f"{name}_jaw", Fh, (0, -1.9, -9), (4, 1.6, 5), "bone")
    lc(g, f"{name}_comb", Fh, (0, 6.5, 0), (2.4, 2, 14), "comb_dark")
    for k, (z, h) in enumerate(((-5, 8), (0, 10), (5, 7))):
        lc(g, f"{name}_tooth{k}", Fh, (0, 6.5 + h / 2, z), (2.4, h, 4.4), "voidglow" if k < lit else "comb_dark")
    # wings: the right one black and ragged, the left one stripped to the bone with a few feathers left
    for sd in (-1, 1):
        S, E, W, Tp = (np.array([sd * 12, 56, -6]), np.array([sd * 32, 62, 0]), np.array([sd * 52, 64, -6]),
                       np.array([sd * 72, 60, 0]))
        if sd > 0:
            Fw = sub(F, S, rz(-14) @ ry(-8))
            lb(g, f"{name}_wpanel", Fw, (0, -1, -4), (30, 1, 10), "black_f")
            lb(g, f"{name}_wlead", Fw, (0, -1.3, -5.5), (32, 1.3, -3), "black_f2")
            for k in range(6):
                if k == 3:
                    continue                                                    # a gap
                L = (14 + k * 2.6) * (0.55 if k == 1 else 1)
                lc(g, f"{name}_wprim{k}", Fw, (8 + k * 5, -0.2 + 0.25 * k, 3 + L / 2 + k * 1.6), (4.6, 1.4, L),
                   "black_f2" if k > 3 else "black_f", ry(6 + k * 5))
            continue
        seg(g, f"{name}_humerus", F, S, E, 3.2, 3.2, "bone")
        seg(g, f"{name}_ulna", F, E, W, 2.6, 2.6, "bone")
        seg(g, f"{name}_radius", F, E + [0, -2.6, 0], W + [0, -2.6, 0], 1.6, 1.6, "bone_dark")
        seg(g, f"{name}_digit", F, W, Tp, 2.2, 2.2, "bone")
        lc(g, f"{name}_patch", F, (S + E) / 2 + [0, -2, 4], (16, 2, 9), "black_f")
        for k, (p, L) in enumerate(((0.35, 16), (0.8, 20), (1.4, 18))):
            q = E + (W - E) * p if p <= 1 else W + (Tp - W) * (p - 1) * 1.6
            seg(g, f"{name}_quill{k}", F, q, q + [-2, -3, L], 4.4, 1.2, "black_f")
    # tail: black sickles, two snapped short, the bone stub showing
    base = np.array([0, 56, 22])
    lc(g, f"{name}_pygo", F, base + [0, -2, 2], (4, 4, 6), "bone")
    for k in range(5):
        dx = (k - 2) * 2.6
        L = 9 - abs(k - 2) * 1.1
        steps = [(L, 78, dx * 0.2), (L, 62, dx * 0.3), (L, 40, dx * 0.4), (L, 12, dx * 0.4), (L, -22, dx * 0.3),
                 (L * 0.9, -52, dx * 0.2)]
        if k in (1, 3):
            steps = steps[:2 + (k == 3)]
        arc(g, f"{name}_sickle{k}", F, base + [dx, 0, 0], steps, 3.6, 1.4, "black_f", "black_f2")
    # legs tucked, bone
    for sd in (-1, 1):
        seg(g, f"{name}_femur{sd}", F, (sd * 8, 38, 10), (sd * 9, 30, 14), 3, 3, "bone")
        seg(g, f"{name}_shank{sd}", F, (sd * 9, 30, 14), (sd * 9, 28, 32), 2.6, 2.6, "bone")
        for t, dx in enumerate((-3, 0, 3)):
            seg(g, f"{name}_toe{sd}{t}", F, (sd * 9, 28, 32), (sd * 9 + dx, 22, 37), 1.8, 1.8, "bone_dark")
    # shed feathers drifting off
    rng = np.random.default_rng(11)
    for k in range(12):
        p = world(F, (rng.uniform(-40, 50), rng.uniform(0, 70), rng.uniform(-10, 70)))
        g.box(f"{name}_shed{k}", tuple(p), (5, 0.8, 2.2), "black_f2", rotation=tuple(rng.uniform(-80, 80, 3)))
    return F


def last_form(g, t, at, yaw, lit=0, pose="couch"):
    F = rotten(g, "gallus", at, yaw, lit)
    G.rider_on(g, "rider", world(F, (0, 63, 4)), F[1], t, pose)


G.last_form = last_form
G.vchicken = vchicken


def f_hollowing(m, t):
    g = m.group("root", (0, 0, 0))
    G.arena(g)
    last_form(g, t, (0, 50, 0), 60, pose="couch")
    mat, band = G.HOLLOW_EGG[t]
    for k, (x, z) in enumerate(G.EGG_RING):
        G.egg(g, f"hegg{k}", (x, 0, z), mat, h=22, band=band)
    G.player(g, "p1", (-30, 0, -46), G.facing((-30, 0, -46), (G.EGG_RING[3][0], 0, G.EGG_RING[3][1])), "swing")
    G.player(g, "p2", (44, 0, -20), G.facing((44, 0, -20), (0, 0, 0)), "ready")
    G.player(g, "p3", (10, 0, 60), G.facing((10, 0, 60), (0, 0, 0)), "run")
    return (0, 70, 0), dict(yaw=28, dist=13.0, height=0.6, lens=22)


def f_dawn(m, t):
    g = m.group("root", (0, 0, 0))
    G.arena(g)
    at = (-10, 58, -20)
    last_form(g, t, at, 128, lit=3, pose="point")
    mat, band = G.HOLLOW_EGG[t]
    for k, (x, z) in enumerate([(30, -50), (-20, 40), (40, 60)]):
        G.egg(g, f"hegg{k}", (x, 0, z), mat, h=22, band=band)
        g.box(f"shade{k}", (x - 46, 0.2, z), (80, 0.4, 16), "shade")
    G.egg(g, "broken", (-50, 0, -30), mat, h=22, broken=True)
    g.box("dawn", (82, 50, 0), (2, 100, 230), "dawn")
    g.box("dawn_floor", (98, 0.3, 0), (32, 0.6, 230), "dawn_floor")
    G.player(g, "p1", (14, 0, -50), G.facing((14, 0, -50), (82, 0, -50)), "crouch")
    G.player(g, "p2", (-34, 0, 40), G.facing((-34, 0, 40), (82, 0, 40)), "crouch")
    G.player(g, "p3", (-62, 0, -30), G.facing((-62, 0, -30), at), "ready")
    G.boon(g, "boon", (-62, 0, -30))
    return (0, 46, 0), dict(yaw=-38, dist=15.0, height=3.2, lens=22)


# ==== close-ups of each form ===========================================================================================

def c_p1(view):
    def fn(m, t):
        g = m.group("root", (0, 0, 0))
        seat, Rb = vchicken(g, "gallus", (0, 0, 0), yaw=0)
        G.rider_on(g, "rider", seat, Rb, t, "couch")
        G.player(g, "p", (34, 0, -30), 200, "ready")
        return (0, 40, 0), view
    return fn


def c_p2(view):
    def fn(m, t):
        g = m.group("root", (0, 0, 0))
        G.rooster(g, "gallus", (0, 0, 0), 0, G.ROOSTER[t], wings="fold", lit=1)
        G.player(g, "p", (34, 0, -30), 200, "ready")
        return (0, 44, 0), view
    return fn


def c_p3(view):
    def fn(m, t):
        g = m.group("root", (0, 0, 0))
        last_form(g, t, (0, 0, 0), 0, lit=2)
        G.player(g, "p", (40, 0, -50), 200, "ready")
        return (0, 46, 4), view
    return fn


FRONT = dict(yaw=34, dist=8.6, height=0.6, lens=30)
SIDE = dict(yaw=105, dist=8.6, height=1.2, lens=30)
BACK = dict(yaw=230, dist=9.6, height=1.6, lens=30)
FORMS = [("p1_front", "phase 1: vanilla's chicken, more feathers", c_p1(FRONT)),
         ("p1_side", "phase 1 from the side, lighter tack", c_p1(SIDE)),
         ("p2_front", "phase 2: gold mane, green sickles", c_p2(FRONT)),
         ("p2_side", "phase 2 from the side", c_p2(SIDE)),
         ("p3_side", "phase 3: black, rotted to the bone", c_p3(dict(yaw=78, dist=10.5, height=0.8, lens=30))),
         ("p3_back", "phase 3: the stripped wing, broken sickles", c_p3(BACK))]
FIGHT = [(k, cap, fn) for k, cap, fn in G.FRAMES]
FIGHT[3] = ("hollowing", "4. the Hollowing over the Hollow Eggs", f_hollowing)
FIGHT[4] = ("dawn", "5. the False Dawn: shade behind each egg", f_dawn)


def main():
    G.v2.PALETTE.update(G.DOPPEL)
    G.v2.PALETTE.update(G.PALETTE)
    jobs = FORMS + FIGHT
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: G.render(T, j[0], j[2]), jobs))
    tw, th, pad, top = 440, 342, 10, 56
    for name, title, rows in (("forms", "the three forms", FORMS), ("fight", "the fight, frame by frame", FIGHT)):
        img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Gallus, session 1, take 2: {title}", font=sheet._font(26), fill=sheet.INK)
        for k, (f, cap, _) in enumerate(rows):
            x, y = pad + (k % 3) * (tw + pad), top + (k // 3) * (th + 30 + pad)
            img.paste(sheet._tile(OUT / T / f / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 5), cap, font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"{name}.png")


if __name__ == "__main__":
    main()
