"""Corrupted Colossus, session 1 take 2 (2026-11-20): the Wired Brute, rebuilt.

The user's notes on take B:
- keep the knuckle-walking gorilla and the opened back full of complex redstone, and improve the back the most;
- the face is vanilla's iron golem face, but made of netherite, copper and redstone instead of iron;
- no flower: corrupted purple sculk infections and cracks;
- the hands are big gorilla fists;
- redstone pieces and circuits all over the body, not only on the back.

Gorilla build: the shoulders are the highest point, and the back slopes down to small hips. The arms are longer than
the legs, with heavy forearms. The head hangs low and forward under the hump. The hands knuckle-walk: the back of the
hand is upright, the knuckle row is in front, and the folded fingers lie on the ground.

The back is a trough between two flank walls, its netherite plates peeled outward. Inside, on a dark board:
- the spine is a chain of observers, each with a torch;
- a redstone-block core sits at the shoulders;
- sticky pistons (one extended), a lamp, repeaters, a comparator and a copper bulb;
- dust runs between them, and copper pipes arch over it like ribs.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from the repository root: python tools/art/bosses/colossus_take2.py [quick]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.monarch_s1 import ball, octo  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402
from bosses.colossus_concepts import head_frame  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s1_take2"
PALETTE = {
    # 2026-11-21 recolour: vanilla golem iron instead of netherite and copper
    "iron": (204, 198, 188), "iron_dark": (126, 122, 118), "iron_deep": (70, 68, 72),
    "redstone": (222, 34, 26), "eye": (255, 70, 56), "redblock": (178, 26, 22), "stone": (156, 156, 152),
    "wood": (150, 116, 74), "slime": (128, 196, 88), "lamp": (255, 214, 120), "bulb": (255, 150, 70),
    "observer": (104, 104, 108), "observer_face": (52, 52, 56), "board": (30, 26, 30), "stick": (112, 82, 52),
    "sculk": (18, 46, 54), "sculk_dark": (8, 28, 34), "corrupt": (178, 66, 238),
    # session 4: painted, cut-out decals (flat stand-ins in the untextured renders)
    "dust_decal": (222, 34, 26), "crack_decal": (178, 66, 238), "circuit_decal": (222, 34, 26),
    "tear_decal": (222, 34, 26), "vein_decal": (40, 14, 58),
}
REST, SLAM = "rest", "slam"
REST_45 = True                      # session 3: the rest spine at 45 degrees, upright torches
X = np.array([1.0, 0, 0])
RNG = np.random.default_rng(7)


class Body:
    """The torso's frame: H the hip centre, s along the spine to the shoulders, n out of the back, x the right."""

    def __init__(self, hip, spine):
        self.H = np.array(hip, float)
        self.s = _n(spine)
        self.n = np.cross(X, self.s)

    def L(self, a, b, c):
        return self.H + X * a + self.s * b + self.n * c

    def B(self, a, b, h):                       # on the back's board (c = 8), h above it
        return self.L(a, b, 8 + h)

    def boxB(self, g, name, a, b, h, size, mat):
        """A box standing on the board: size (across, height off the board, along the spine)."""
        fbox(g, name, self.B(a, b, h + size[1] / 2), X, self.n, size, mat)


# ==== corruption =======================================================================================================

def decal(g, name, at, normal, tangent, length, width, mat, lift=0.15):
    """A paper-thin plate lying on a surface (`lift` above it): its painted, cut-out pattern is the detail (redstone
    wire, a crack, sculk veins). Zero thick, so only its two faces exist; the pattern's clear texels are fully clear."""
    nrm, t = _n(normal), _n(tangent)
    t = _n(t - nrm * (t @ nrm))
    bt = np.cross(nrm, t)
    fbox(g, name, np.array(at, float) + nrm * lift, t, bt, (length, width, 0.0), mat)


def patch(g, name, at, normal, tangent, size=12.0, tendrils=2):
    """A sculk infection (session 4 rework): a lumpy stepped mound (two crossed slabs, a smaller layer, a knob), glowing
    violet nubs at its edges, sculk-sensor tendrils of different heights with glowing tips, and a decal of sculk veins
    spreading out over the surface round it."""
    nrm, t = _n(normal), _n(tangent)
    t = _n(t - nrm * (t @ nrm))
    bt = np.cross(nrm, t)
    at = np.array(at, float)
    j = lambda k: RNG.uniform(-k, k) * size
    decal(g, f"{name}_veins", at, nrm, t, size * 2.0, size * 1.7, "vein_decal")
    layers = [((0.95, 1.6, 0.5), "sculk", 0.0), ((0.5, 1.6, 0.9), "sculk_dark", 0.0), ((0.55, 1.4, 0.45), "sculk", 1.5),
              ((0.26, 1.2, 0.3), "sculk_dark", 2.9)]
    for i, ((w, h, l), mat, up) in enumerate(layers):
        off = t * j(0.08) + bt * j(0.08)
        fbox(g, f"{name}_g{i}", at + off + nrm * (up + h / 2), t, nrm, (w * size, h, l * size), mat)
    for i, (dt, db, up) in enumerate(((0.42, 0.1, 0.8), (-0.3, -0.38, 0.8), (0.05, 0.2, 3.4))):
        fbox(g, f"{name}_spot{i}", at + t * dt * size + bt * db * size + nrm * up, t, nrm, (2, 1.2, 2), "corrupt")
    # sculk-sensor tendrils clustered on the mound's top: a thick base, a thinner stalk, a glowing tip as wide as it
    heights = (5, 3.5, 6.5, 4)
    for i in range(tendrils):
        base = at + t * (i - (tendrils - 1) / 2) * size * 0.16 + bt * (0.08 * size if i % 2 else -0.06 * size) + nrm * 2.6
        h = heights[i % len(heights)] * (size / 12) ** 0.5
        fbox(g, f"{name}_tendril{i}", base + nrm * h * 0.3, t, nrm, (2, h * 0.6, 2), "sculk_dark")
        fbox(g, f"{name}_stalk{i}", base + nrm * h * 0.8, t, nrm, (1.4, h * 0.4, 1.4), "sculk_dark")
        fbox(g, f"{name}_tip{i}", base + nrm * (h + 0.8), t, nrm, (1.4, 1.6, 1.4), "corrupt")


def limb_decal(g, name, a, b, w, sd, f0, f1, width, mat, front=False):
    """A decal along a flat face of an octagonal limb from a to b (w across), from fraction f0 to f1 of it: the outer
    face, or the front one (where a copper pipe already runs down the outside)."""
    a, b = np.array(a, float), np.array(b, float)
    d = _n(b - a)
    xo = _n(X - d * d[0])
    nrm = -_n(np.cross(d, xo)) if front else xo * sd
    if front and nrm[2] > 0:
        nrm = -nrm
    decal(g, name, a + (b - a) * (f0 + f1) / 2 + nrm * w / 2, nrm, d, float(np.linalg.norm(b - a)) * (f1 - f0), width,
          mat)


def crack(g, name, at, normal, tangent, length=14.0, steps=4):
    """A glowing purple crack (session 4 rework): a decal whose painted pattern forks like lightning."""
    decal(g, name, at, normal, tangent, length, max(5.0, length * 0.55), "crack_decal")


# ==== parts ============================================================================================================

def head(g, base, droop=0.0, k=2.0):
    """Vanilla's iron golem head at 2x, in netherite: the copper nose and brow, redstone eyes, redstone tears down the
    cheeks, a short copper sagittal crest, a crack on the forehead and sculk on the left temple."""
    base = np.array(base, float)
    e1, u, f = head_frame(droop, 0)
    fbox(g, "cranium", base + u * 5 * k, e1, u, (8 * k, 10 * k, 8 * k), "iron")
    # session 4: the features sit on vanilla's rows (the brow line on row 4 from the top, the eyes on rows 5-6 in
    # columns 1-2 and 5-6, the nose hanging one texel below the head)
    fbox(g, "nose", base + u * 1 * k + f * 5 * k, e1, u, (2 * k, 4 * k, 2 * k), "iron")
    fbox(g, "brow", base + u * 5.5 * k + f * 4.25 * k, e1, u, (6 * k, 1 * k, 0.5 * k), "iron")
    for s in (-1, 1):
        # only the pupils glow: vanilla's red pixel at each eye's outer bottom corner (the sockets are texture)
        fbox(g, f"eye{s}", base + u * 3.5 * k + f * 4 * k + e1 * s * 2.5 * k, e1, u, (1 * k, 1 * k, 0.5 * k), "eye")
        # a redstone tear dripping down the cheek from each pupil: a painted decal, not a stick
        decal(g, f"vein{s}", base + u * 1.6 * k + f * 4 * k + e1 * s * 2.5 * k, f, -u, 6, 3, "tear_decal")
    # glowing redstone cracks across the forehead and down the left temple
    decal(g, "brow_crack", base + u * 8 * k + f * 4 * k + e1 * 0.5 * k, f, e1, 12, 7, "crack_decal")
    decal(g, "temple_crack", base + u * 6 * k - e1 * 4 * k, -e1, u, 11, 8, "crack_decal")
    mane(g, base + u * 5 * k, e1, u, f, k)
    return base + u * 5 * k


def mane(g, hc, e1, u, f, k):
    """A mane of iron shards round the head and down the sides of the neck (2026-11-21, reworked): the shards sweep
    back from the face's rim at 35 to 55 degrees in uneven lengths, in two layers (a short warm-dark inner one, a long
    cast-iron outer one, so the pale face stands out), and a third hangs down the sides of the neck."""
    lens0 = (11, 14, 10, 13, 15, 12, 14, 10, 13, 11, 14, 12, 10)
    lens1 = (17, 13, 19, 15, 18, 14, 20, 16, 13, 18, 15, 17)
    layers = [([22.5 * st for st in range(-2, 11)], 8.5, 1.0, 35, lens0, 6, "iron_dark"),
              ([22.5 * (st + 0.5) for st in range(-2, 10)], 9.0, 3.5, 52, lens1, 7, "iron_deep")]
    for li, (angles, R, back, tilt, lens, W, mat) in enumerate(layers):
        for j, deg in enumerate(angles):
            th = math.radians(deg)
            r = e1 * math.cos(th) + u * math.sin(th)
            t = -e1 * math.sin(th) + u * math.cos(th)
            tl = math.radians(tilt + (6 if j % 3 == 1 else (-5 if j % 3 == 2 else 0)))
            d = _n(r * math.cos(tl) - f * math.sin(tl))
            ln = lens[j % len(lens)]
            root = hc + r * R - f * back
            fbox(g, f"mane{li}_{j}", root + d * ln / 2, d, t, (ln, W, 3), mat)
            fbox(g, f"mane{li}_{j}_tip", root + d * (ln + 1.6), d, t, (3.2, W * 0.5, 2.4), mat)
    # down the sides of the neck: shards hanging from under the jaw line, back and down
    for j, (sd, drop, ln) in enumerate(((-1, 0.0, 14), (1, 0.0, 14), (-1, 6.0, 11), (1, 6.0, 11))):
        root = hc + e1 * sd * 8 - u * (4 + drop) - f * 2
        d = _n(-u * 0.8 - f * 0.6 + e1 * sd * 0.35)
        fbox(g, f"mane2_{j}", root + d * ln / 2, d, _n(np.cross(d, e1) if abs(d @ e1) < 0.9 else u), (ln, 7, 3), "iron_deep")


def fist(g, name, wrist, down=(0, -1.0, 0), fwd=(0, 0, -1.0), side=1, scale=1.0):
    """A gorilla's knuckle-walking fist under the wrist: the back of the hand upright, the four knuckles in front with
    copper caps, the folded fingers lying back under the palm, the thumb curled on the inside. 24 wide, 21 tall."""
    W = np.array(wrist, float)
    u = -_n(down)
    f = _n(np.array(fwd, float) - u * (u @ np.array(fwd, float)))
    sx = np.cross(f, u)
    k = scale

    def P(a, v, w):                         # a right, v up from the wrist (the ground at -21), w forward
        return W + sx * a * k + u * v * k + f * w * k

    oseg(g, name + "_back", P(0, 2, 0), P(0, -10, 12 * 0.41421356), 22 * k, 14 * k, "iron", 0.25, extra=2)
    for i, a in enumerate((-8.4, -2.8, 2.8, 8.4)):
        drop = 1.0 if abs(a) > 5 else 0.0
        oseg(g, f"{name}_knuckle{i}", P(a, -8, 6), P(a, -15 + drop, 6 + (7 - drop) * 0.41421356), 6 * k, 8 * k,
             "iron", 0.3, extra=3)
        oseg(g, f"{name}_finger{i}", P(a, -17.5 + drop, 9.5), P(a, -17.5 + drop, -2), 5.6 * k, 7 * k, "iron_dark",
             0.3, extra=2)
        fbox(g, f"{name}_cap{i}", P(a, -10.5 + drop * 0.6, 10.2), sx, u, (4.8 * k, 4.4 * k, 1.4 * k), "iron_dark")
    t = -side
    oseg(g, name + "_thumb", P(t * 11.5, -4, 2), P(t * 11.5, -13, 2 + 9 * 0.41421356), 7 * k, 7 * k, "iron", 0.3,
         extra=2)
    return P(0, -21, 4)


def joint_band(g, name, a, b, w):
    """A copper band around a limb at a, oriented along a -> b."""
    a = np.array(a, float)
    d = _n(np.array(b, float) - a)
    oseg(g, name, a - d * 1.4, a + d * 1.4, w, w, "iron_dark", 0.3)


def torch(g, name, base, up, length=7.0):
    base, up = np.array(base, float), _n(up)
    limb(g, name, base, base + up * length, 1.6, 1.6, "stick")
    g.box(name + "_flame", tuple(base + up * (length + 1.2)), (3, 3, 3), "redstone")


# ==== the open back ====================================================================================================

def open_back(g, b):
    """The torn-open back: a ragged ring of netherite shell plates around an oval hole, bent outward at different
    angles, and the machine inside it on two levels."""
    n, s = b.n, b.s
    ca, cb, ra, rb = 0.0, 19.0, 17.0, 18.5            # the hole: centre and radii (across, along the spine)
    b.boxB(g, "board", 0, cb, -1.5, (2 * ra + 2, 1.5, 2 * rb + 2), "board")
    # the shell (session 3): a ragged rim of plates along the hole's sides and its hip end, each bent outward by 22.5 or
    # 45 degrees only, so they share a few angles (BetterModel draws each distinct angle in a bone as one more display)
    rim = []
    t22, t45 = math.radians(22.5), math.radians(45)
    side_plates = [(9, 11, t22), (8, 9, t45), (10, 13, t22), (7, 10, t45), (8, 12, t22)]       # length, height, bend
    for sd in (-1, 1):
        bb0 = cb - rb + 1
        for i, (ln, h, tl) in enumerate(side_plates if sd < 0 else side_plates[::-1]):
            p = b.B(sd * (ra + 1), bb0 + ln / 2, 0)
            up = n * math.cos(tl) + X * sd * math.sin(tl)
            fbox(g, f"shell{sd}_{i}", p + up * h / 2, s, up, (ln + 0.6, h, 4), "iron" if i % 2 else "iron_dark")
            fbox(g, f"shell_out{sd}_{i}", p + X * sd * 4.5 + n * 2.2, s, _n(n + X * sd), (ln + 0.6, 6, 5), "iron")
            rim.append((p + up * h, up))
            bb0 += ln
    end_plates = [(9, 10, t45), (8, 13, t22), (9, 9, t45), (8, 12, t22)]
    a0 = -ra
    for i, (ln, h, tl) in enumerate(end_plates):
        if i in (0, 3):                                 # torn away: the exhaust pipes leave through these gaps
            a0 += ln
            continue
        p = b.B(a0 + ln / 2 + 0.5, cb - rb - 0.5, 0)
        up = n * math.cos(tl) - s * math.sin(tl)
        fbox(g, f"shell_end{i}", p + up * h / 2, X, up, (ln + 0.6, h, 4), "iron_dark" if i % 2 else "iron")
        a0 += ln
    # the dorsal row: torches standing upright on four of the side plates
    for j, i in enumerate((1, 3, 6, 8)):
        p, up = rim[i]
        torch(g, f"rim_torch{j}", p, (0, 1.0, 0), 6)
    # the engine (2026-11-21, the user's brief: "more complex, maybe looking like a V8 engine with pistons going up and
    # down"): a crankcase down the spine, two banks of four cylinders leaning out at 45 degrees, each with its own
    # piston (a bone of its own, so the clips can pump them), redstone torches for spark plugs, a glowing redstone
    # manifold in the valley, exhaust headers into a pipe down each side ending in two stacks at the hips, and a
    # flywheel with a redstone hub at the shoulders
    b.boxB(g, "crankcase", 0, 19, 0, (14, 8, 36), "iron_deep")
    b.boxB(g, "sump", 0, 19, -1, (18, 2, 32), "iron_dark")
    info = getattr(g.model, "info", None)
    pistons, strokes_by = {}, {}
    strokes = (0.0, 4.0, 2.0, 6.0, 5.0, 1.0, 6.0, 3.0)           # each piston somewhere in its stroke
    for side, sd in (("l", -1), ("r", 1)):
        d = _n(n + X * sd)                                     # the bank's axis: out and up at 45 degrees
        for i, bb in enumerate((6.5, 14.5, 22.5, 30.5)):
            p0 = b.B(sd * 4.5, bb, 7)
            fbox(g, f"cyl_{side}{i}", p0 + d * 5, d, s, (11, 7, 8), "iron_dark")
            fbox(g, f"cyl_fin_{side}{i}", p0 + d * 6.5, d, s, (2, 7.6, 9), "iron_deep")
            fbox(g, f"cyl_head_{side}{i}", p0 + d * 11, d, s, (2, 7.4, 9), "iron_deep")
            k = strokes[i + (0 if sd < 0 else 4)]
            top = p0 + d * 12
            fbox(g, f"pst_{side}{i}_rod", top + d * (1 + k) / 2, d, s, (1 + k, 2.4, 2.4), "iron")
            fbox(g, f"pst_{side}{i}_head", top + d * (1 + k + 1.2), d, s, (2.4, 7, 7), "wood")
            pistons[f"piston_{side}{i}"] = (top, d)
            strokes_by[f"piston_{side}{i}"] = k
            # the spark plug: a redstone torch on the head's outer side
            out = _n(np.cross(s, d)) * (-1 if sd < 0 else 1)
            torch(g, f"plug_{side}{i}", p0 + d * 8.5 + out * 4.5, out, 3)
            # the exhaust header from the cylinder's outer side down into the side pipe
            limb(g, f"header_{side}{i}", p0 + d * 7 + out * 4.5, b.B(sd * 17, bb, 12), 2.4, 2.4, "iron_deep",
                 side=s, extra=1.2)
    if info is not None:
        info["pistons"] = pistons
        info["piston_stroke"] = strokes_by                  # each piston's bind extension (texels past the head)
    for side, sd in (("l", -1), ("r", 1)):
        b.boxB(g, f"exhaust_{side}", sd * 17, 18.5, 10.5, (3.4, 3.4, 30), "iron_deep")
        # the stacks rise from behind the engine, tilted back out of the back like a hot-rod's, clear of the pistons
        stack = b.B(sd * 12.5, -3, 2)
        fbox(g, f"stack_{side}", stack + n * 9, X, n, (4, 18, 4), "iron_deep")
        fbox(g, f"stack_lip_{side}", stack + n * 17.6, X, n, (5, 1.4, 5), "iron_dark")
        fbox(g, f"stack_glow_{side}", stack + n * 18.6, X, n, (3, 1.2, 3), "redblock")
        bend = b.B(sd * 17.5, -3, 7)                     # the side pipe turns down behind the engine, then into the stack
        limb(g, f"stack_join_{side}", b.B(sd * 17.5, 3.5, 10.5), bend, 3.4, 3.4, "iron_deep", extra=1.6)
        limb(g, f"stack_join2_{side}", bend, stack + n * 3, 3.2, 3.2, "iron_deep", extra=1.6)
        fbox(g, f"stack_clamp_{side}", bend, X, n, (5, 5, 5), "iron_dark")
    # the valley between the banks: a glowing redstone manifold, dust branching off to every cylinder
    b.boxB(g, "manifold", 0, 18.5, 8, (4, 3, 30), "redblock")
    for i, bb in enumerate((6.5, 14.5, 22.5, 30.5)):
        b.boxB(g, f"manifold_rib{i}", 0, bb, 8, (7, 2, 2), "iron_dark")
    # the flywheel at the shoulders: a disc facing along the spine, a redstone hub
    fly = b.B(0, 36.5, 7)
    from bosses.dread_concepts import disc
    disc(g, "flywheel", fly, s, 13, 3, "iron_dark")
    disc(g, "flywheel_rim", fly - s * 0.2, s, 15, 2.4, "iron_deep")
    fbox(g, "flywheel_hub", fly - s * 1.8, X, n, (4, 4, 1.4), "redblock")


def conduit(g, name, pts, w=3.4, mat="iron_dark"):
    """A copper pipe through pts, with a clamp at every bend."""
    for i in range(len(pts) - 1):
        limb(g, f"{name}{i}", pts[i], pts[i + 1], w, w, mat, extra=w * 0.8)
    for i, p in enumerate(pts[1:-1]):
        g.box(f"{name}_clamp{i}", tuple(p), (w + 1.6, w + 1.6, w + 1.6), "iron_deep")


# ==== the whole brute ==================================================================================================

def build(m, pose):
    g = m.group("colossus", (0, 0, 0))
    rest = pose == REST
    b = Body((0, 39, 22) if rest else (0, 48, 16), (0, 1, -1) if rest else (0, 1, 0.22))
    L = b.L
    info = m.info = {"H": b.H.copy(), "spine": b.s.copy(), "arms": {}, "legs": {}}
    # the torso, hips to shoulders: pelvis, belly, ribcage, the shoulder yoke and its hump
    oseg(g, "pelvis", L(0, -4, -3), L(0, 12, -3), 28, 20, "iron", 0.3)
    oseg(g, "belly", L(0, 8, -6), L(0, 22, -6), 32, 22, "iron_dark", 0.32)
    oseg(g, "ribs", L(0, 18, -6), L(0, 40, -6), 44, 27, "iron", 0.3)
    oseg(g, "yoke", L(0, 37, 5), L(0, 50, 5), 52, 28, "iron", 0.33)
    oseg(g, "hump", L(0, 40, 13), L(0, 51, 13), 32, 15, "iron", 0.35)
    open_back(g, b)
    # the chest's own lamp, under the yoke between the arms
    for sd in (-1, 1):
        ball(g, f"pec{sd}", tuple(L(sd * 10.5, 37, -13)), (19, 18, 16), "iron", 0.32)
    fbox(g, "chest_lamp", L(0, 27, -22.4), X, b.s, (9, 9, 1.4), "lamp")
    # the head, low and forward under the hump
    hb = np.array([0, 51, -35.0]) if rest else L(0, 44, -8) + (0, -2, -11)
    oseg(g, "neck", L(0, 44, 2), hb + (0, 9, 5), 20, 18, "iron_dark", 0.3)
    hc = head(g, hb, droop=0 if rest else 6)
    info["neck"] = hb + np.array([0, 3, 8.0])
    # legs: short, bent, knees out
    for sd in (-1, 1):
        hp = L(sd * 14, 4, -6)
        if rest:
            kn, an = hp + (sd * 8, -18, -8), np.array([sd * 22, 7, hp[2] + 2])
        else:
            kn, an = hp + (sd * 6, -20, -6), np.array([sd * 22, 7, hp[2] + 4])
        info["legs"][sd] = (hp, kn, an)
        oseg(g, f"thigh{sd}", hp, kn, 19, 18, "iron", 0.3, extra=6)
        conduit(g, f"leg_pipe{sd}", [b.B(sd * 10, 6, 6), b.B(sd * 20, 5, 9), hp + X * sd * 10 + (0, 2, 0),
                                     kn + X * sd * 9.6 + (0, 4, 0)], w=2.6)
        oseg(g, f"shin{sd}", kn, an, 16, 15, "iron", 0.3, extra=5)
        fbox(g, f"foot{sd}", an + (0, -3.5, -5), X, (0, 1, 0), (18, 7, 26), "iron_dark")
        fbox(g, f"toe_cap{sd}", an + (0, -2, -17.5), X, (0, 1, 0), (16, 5, 2), "iron_dark")
        joint_band(g, f"knee{sd}", kn, an, 17)
        limb_decal(g, f"leg_dust{sd}", hp, kn, 18, sd, 0.3, 0.95, 5, "dust_decal", front=True)
    # arms: long and heavy, down to the fists, or locked overhead for the slam
    fists = {}
    for sd in (-1, 1):
        S = L(sd * 26, 40, -4)
        ball(g, f"shoulder{sd}", tuple(S), (21, 21, 21), "iron", 0.3)
        if rest:
            E = S + (sd * 11, -23, -4)
            Wr = np.array([sd * 31, 22, S[2] - 12])
            fdown, ffwd = (0, -1.0, 0), (0, 0, -1.0)
        else:
            E = S + (sd * 16, 16, 8)
            Wr = np.array([sd * 11, S[1] + 40, S[2] + 8])
            fdown, ffwd = (sd * -0.5, 1.0, 0), (0, 0, -1.0)
        info["arms"][sd] = (S, E, Wr)
        oseg(g, f"upper{sd}", S, E, 18, 18, "iron", 0.3, extra=8)
        oseg(g, f"fore{sd}", E, E + (Wr - E) * 0.55, 23, 22, "iron", 0.3, extra=7)
        oseg(g, f"fore_lo{sd}", E + (Wr - E) * 0.45, Wr, 18, 18, "iron", 0.3, extra=4)
        joint_band(g, f"elbow{sd}", E + _n(Wr - E) * 3, Wr, 24.2)
        joint_band(g, f"wrist{sd}", Wr + _n(E - Wr) * 3, Wr, 19.6)
        fists[sd] = fist(g, f"fist{sd}", Wr, fdown, ffwd, side=sd)
        # a copper bulb on the shoulder top, dust down the outside of the arm, a repeater bracer on the forearm
        g.box(f"pauldron_bulb{sd}", tuple(S + (sd * 2, 11.5, 0)), (8, 7, 8), "lamp")
        g.box(f"pauldron_rim{sd}", tuple(S + (sd * 2, 8.5, 0)), (11, 2, 11), "iron_deep")
        limb_decal(g, f"arm_dust_up{sd}", S, E, 18, sd, 0.35, 0.95, 5, "dust_decal", front=True)
        limb_decal(g, f"arm_dust_fore{sd}", E + (Wr - E) * 0.45, Wr, 18, sd, 0.1, 0.9, 5, "dust_decal")
        conduit(g, f"conduit{sd}", [b.B(sd * 6, 36, 8), b.B(sd * 16, 38, 15), S + (sd * 4, 10.5, 1),
                                     S + X * sd * 10.5 + (0, -4, 0), E + X * sd * 10.2 + _n(Wr - E) * 3])
        mid = (E + Wr) / 2 + X * sd * 11.2
        fbox(g, f"bracer{sd}", mid, _n(Wr - E), X * sd, (9, 2, 7), "stone")
        for j, o in enumerate((-2.5, 2.5)):
            torch(g, f"bracer_torch{sd}{j}", mid + _n(Wr - E) * o + X * sd * 1, X * sd, 2.6)
    # the corruption (2026-11-21): glowing redstone cracks running through the iron, in place of the sculk
    crack(g, "rib_crack", L(-22, 30, -6), -X, b.s, length=16)
    crack(g, "yoke_crack", L(-17, 50, 4), b.s, X, length=12)
    crack(g, "flank_crack", L(22, 34, -6), X, b.s, length=14)
    crack(g, "flank_crack2", L(22, 21, -7), X, -b.s, length=11)
    pec = L(10.5, 37, -13)
    crack(g, "pec_crack", pec + (0, 0, -8.0), (0, 0, -1), (0.3, 1, 0), length=11)
    SL = info["arms"][-1]
    crack(g, "shoulder-1_crack", SL[0] + (0, 10.5, 0), (0, 1, 0), (0, 0, 1), length=12)
    limb_decal(g, "fore-1_crack", SL[1], SL[1] + (SL[2] - SL[1]) * 0.55, 23, -1, 0.15, 0.95, 9, "crack_decal", front=True)
    hpL, knL, anL = info["legs"][-1]
    limb_decal(g, "shin-1_crack", knL, anL, 16, -1, 0.15, 0.9, 7, "crack_decal")
    return hc, fists


# ==== render ===========================================================================================================

LABELS = {"hero": "three-quarter", "sil_front": "front, silhouette", "sil_side": "side, silhouette",
          "low": "a player's eye", "back": "the back, from behind", "back_top": "the back, from above",
          "head": "the face", "fist": "the fist"}
POSE_NAMES = {REST: "knuckle-walking", SLAM: "the slam's rear-up"}


def views(m, hc, fists, pose, quick):
    lo, hi = m.bounds()
    tall = (hi[1] - lo[1]) / 16
    mid = tall / 2
    back_c = [0.0, hi[1] * 0.85, 10.0]
    vs = [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 26, "height": mid + 1.0, "dist": 6.5 + tall * 0.8,
         "target_z": mid},
        {"name": "back", "mode": "flat", "camera": "persp", "yaw": 150, "height": tall + 2.2, "dist": 7 + tall * 0.6,
         "target_z": mid + 0.6, "player": False},
    ]
    if quick:
        return vs
    vs += [
        {"name": "sil_front", "mode": "silhouette", "camera": "ortho_front", "player": False},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "low", "mode": "clay", "camera": "persp", "yaw": -32, "height": 1.62, "dist": 8 + tall * 0.6,
         "target_z": mid, "player": False},
    ]
    if pose == REST:
        vs += [
            {"name": "back_top", "mode": "flat", "camera": "persp", "yaw": 170, "dist": 3.2, "height": 3.2,
             "target": back_c, "player": False, "lens": 30},
            {"name": "head", "mode": "flat", "camera": "persp", "yaw": 24, "dist": 3.0, "height": 0.4,
             "target": [float(v) for v in hc], "player": False, "lens": 40},
            {"name": "fist", "mode": "flat", "camera": "persp", "yaw": 30, "dist": 2.8, "height": 0.6,
             "target": [float(v) for v in fists[1] + (0, 10, 0)], "player": False, "lens": 40},
        ]
    return vs


def main(args):
    quick = "quick" in args
    v2.PALETTE.update(PALETTE)
    rows = []
    for pose in (REST,) if quick else (REST, SLAM):
        RNG.bit_generator.state = np.random.default_rng(7).bit_generator.state
        m = Model(f"colossus_take2_{pose}")
        hc, fists = build(m, pose)
        d = OUT / pose
        if d.exists():
            shutil.rmtree(d)
        vs = views(m, hc, fists, pose, quick)
        v2.run_blender(m.render_json(v2.PALETTE), d, vs)
        lo, hi = m.bounds()
        print(pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
        rows.append((pose, [v["name"] for v in vs]))
    tw, th, pad, top = 420, 326, 10, 56
    ncol = 4
    cells = [(pose, name) for pose, names in rows for name in names]
    nrow = math.ceil(len(cells) / ncol)
    img = Image.new("RGB", (pad + ncol * (tw + pad), top + nrow * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Corrupted Colossus, session 1 take 2: the Wired Brute rebuilt", font=sheet._font(26),
            fill=sheet.INK)
    for i, (pose, name) in enumerate(cells):
        x, y = pad + (i % ncol) * (tw + pad), top + (i // ncol) * (th + 30 + pad)
        img.paste(sheet._tile(OUT / pose / f"{name}.png", tw, th), (x, y))
        dr.text((x, y + th + 5), f"{POSE_NAMES[pose]}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / f"sheet{'_quick' if quick else ''}.png")


if __name__ == "__main__":
    main(sys.argv[1:])
