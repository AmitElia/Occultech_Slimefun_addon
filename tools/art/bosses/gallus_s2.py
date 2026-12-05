"""Gallus, session 2: design lock and blockout (plan: docs/art/bosses/gallus/overhaul/plan.md).

Session 1's approved take 2 (gallus_s1_take2.py) rebuilt as rigs: every cube axis-aligned inside its bone (an angle
costs a bone, not a tilted cube), whole-texel sizes, pivots in the joints. Six models:
- `occultech_gallus_hen`: phase 1, vanilla's chicken at 5x (one vanilla pixel = 5 texels), detail at most one texel
  proud, light tack, the three-tooth comb (`comb_1..3`: the crow countdown) and the binding with its seal.
- `occultech_gallus_rooster`: phase 2, the gold-maned red rooster with green sickles.
- `occultech_gallus_hollow`: phase 3, the black rooster rotted to the bone. Same bone names as the rooster, so clips
  carry over.
- `occultech_gallus_rider`: the baby-zombie knight, head 8 units so vanilla's zombie face sits at one texel per
  pixel (1.5 blocks tall), steel helmet with the red plume, the lance; a banner hidden until the Egg Storm.
- `occultech_gallus_egg` (one plain egg, tinted per kind) and `occultech_gallus_hollow_egg` (black, violet cracks,
  one hidden face bone per earlier gate boss).

Face patterns (eyes, the socket) are texture: drawn in the previews, left out of the .bbmodel files.
Run from the repository root: python tools/art/bosses/gallus_s2.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model, add_hitbox  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses import gallus_concepts as G  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s2_design"
PALETTE = dict(G.DOPPEL, **G.PALETTE)
PALETTE.update({"feather3": (196, 194, 188), "bone_black": (52, 46, 58), "void_core": (150, 76, 230),
                "hitbox": (220, 60, 60)})
SIDE = {-1: "left", 1: "right"}


def xs(a, b):
    return (min(a, b), max(a, b))


class Rig:
    """A Model plus each bone's rest rotation, decal cubes (texture only) and hitbox."""

    def __init__(self, name, hitbox=None):
        self.m = Model(name)
        self.rest, self.decals, self.hitbox = {}, set(), hitbox

    def bone(self, parent, name, pivot, rot=(0, 0, 0), visible=True):
        g = (parent or self.m.root).group(name, pivot, rot)
        g.visible = visible
        self.rest[name] = tuple(float(r) for r in rot)
        return g

    def box(self, g, name, frm, to, mat, decal=False):
        c = g.cube(name, frm, to, mat)
        if decal:
            self.decals.add(id(c))
        return c

    def bones(self):
        return {g.name: g for g in self.m.groups}

    def pose(self, spec):
        """spec: bone -> rotation added to its rest rotation; "_show": bones to show; "_lit": comb teeth lit."""
        b = self.bones()
        for n, g in b.items():
            g.rotation = list(self.rest[n])
            g.visible = getattr(g, "start_visible", g.visible)
        for n, r in spec.items():
            if not n.startswith("_"):
                b[n].rotation = [self.rest[n][i] + r[i] for i in range(3)]
        for n in spec.get("_show", ()):
            b[n].visible = True
        self.lit = spec.get("_lit", 0)

    def boxes(self, M=np.eye(4)):
        out = []
        hidden = {g.name for g in self.m.groups if not g.visible}
        for c in self.m.cubes:
            g, skip = c.group, False
            while g is not None and g.name != "root":
                skip |= g.name in hidden
                g = g.parent
            if skip:
                continue
            mat = c.mat
            if c.group.name.startswith("comb_") and int(c.group.name[-1]) <= getattr(self, "lit", 0):
                mat = "comb_lit" if self.m.name != "occultech_gallus_hollow" else "voidglow"
            corners = c.corners()
            pts = (M @ np.column_stack([corners, np.ones(len(corners))]).T).T[:, :3]
            col = PALETTE[mat]
            out.append({"name": c.name, "mat": mat, "color": [v / 255 for v in col[:3]], "corners": pts.tolist()})
        return out

    def check(self):
        for c in self.m.cubes:
            if id(c) in self.decals:
                continue
            size = np.array(c.to) - np.array(c.frm)
            assert np.allclose(size, np.round(size)) and (size >= 1).all(), (self.m.name, c.name, size)

    def export(self, path):
        for g in self.m.groups:
            g.start_visible = g.visible
        self.pose({})
        keep = [c for c in self.m.cubes if id(c) not in self.decals]
        cubes, self.m.cubes = self.m.cubes, keep
        saved = {}
        for g in [self.m.root] + self.m.groups:
            saved[id(g)] = g.children
            g.children = [ch for ch in g.children if not (hasattr(ch, "frm") and id(ch) in self.decals)]
        bb = self.m.to_bbmodel()
        self.m.cubes = cubes
        for g in [self.m.root] + self.m.groups:
            g.children = saved[id(g)]
        if self.hitbox:
            add_hitbox(bb, *self.hitbox)
        path.write_text(json.dumps(bb, indent=1), encoding="utf-8")
        return len(keep), len(self.m.groups)


# ==== phase 1: the hen =================================================================================================

SEAT = (0, 58, 1)


def hen():
    r = Rig("occultech_gallus_hen", hitbox=((-16, 0, -24), (16, 58, 24)))
    B = r.box
    base = r.bone(None, "base", (0, 25, 0))
    B(base, "body", (-15, 25, -20), (15, 55, 20), "feather")
    for sd in (-1, 1):
        B(base, f"flank_{SIDE[sd]}_lo", (xs(sd * 15, sd * 16)[0], 26, -17), (xs(sd * 15, sd * 16)[1], 33, 18), "feather2")
        B(base, f"flank_{SIDE[sd]}_hi", (xs(sd * 15, sd * 16)[0], 33, -15), (xs(sd * 15, sd * 16)[1], 39, 17), "feather3")
    B(base, "belly", (-13, 24, -16), (13, 25, 16), "feather3")
    B(base, "chest_lo", (-14, 26, -22), (14, 34, -20), "feather3")
    B(base, "chest_hi", (-12, 34, -21), (12, 43, -20), "feather")
    B(base, "back_1", (-14, 55, 11), (14, 56, 18), "feather")
    B(base, "back_2", (-12, 55, 18), (12, 57, 22), "feather3")
    B(base, "rump_lo", (-13, 29, 20), (13, 40, 22), "feather3")
    B(base, "rump_hi", (-11, 40, 20), (11, 52, 23), "feather")
    tail = r.bone(base, "tail", (0, 50, 22))
    B(tail, "tail_1", (-8, 48, 23), (8, 61, 27), "feather")
    B(tail, "tail_2", (-5, 57, 25), (5, 66, 29), "feather3")
    B(tail, "tail_3", (-3, 63, 27), (3, 69, 31), "feather2")
    # tack: a saddle cloth, the saddle, a girth, stirrups hanging outside the wings
    B(base, "cloth", (-16, 55, -9), (16, 56, 11), "cloth")
    B(base, "saddle", (-12, 56, -6), (12, 58, 9), "leather")
    B(base, "cantle", (-9, 58, 6), (9, 62, 9), "leather_dk")
    B(base, "pommel", (-4, 58, -7), (4, 60, -4), "leather_dk")
    B(base, "girth", (-16, 23, 0), (16, 24, 3), "leather_dk")
    for sd in (-1, 1):
        x = lambda a, b: xs(sd * a, sd * b)  # noqa: E731
        B(base, f"strap_top_{SIDE[sd]}", (x(16, 22)[0], 56, 0), (x(16, 22)[1], 57, 2), "leather_dk")
        B(base, f"strap_{SIDE[sd]}", (x(21, 22)[0], 40, 0), (x(21, 22)[1], 56, 2), "leather_dk")
        B(base, f"stirrup_{SIDE[sd]}", (x(20, 24)[0], 38, -2), (x(20, 24)[1], 40, 4), "iron")
    # head: vanilla's head, bill and wattle; the ruff under it; the comb; the binding and its seal
    head = r.bone(base, "h_head", (0, 45, -17.5))
    B(head, "head", (-10, 45, -30), (10, 75, -15), "feather")
    B(head, "ruff", (-11, 43, -31), (11, 51, -13), "feather3")
    for sd in (-1, 1):
        B(head, f"eye_{SIDE[sd]}", (xs(sd * 5, sd * 10)[0], 65, -30.2), (xs(sd * 5, sd * 10)[1], 70, -30), "eye", decal=True)
        B(head, f"eye_side_{SIDE[sd]}", (xs(sd * 10, sd * 10.2)[0], 65, -30), (xs(sd * 10, sd * 10.2)[1], 70, -25), "eye",
          decal=True)
    beak = r.bone(head, "beak", (0, 60, -30))
    B(beak, "bill_up", (-10, 60, -40), (10, 65, -30), "beak")
    jaw = r.bone(head, "jaw", (0, 60, -30))
    B(jaw, "bill_lo", (-10, 55, -40), (10, 60, -30), "beak")
    B(jaw, "wattle", (-5, 45, -35), (5, 55, -30), "wattle")
    for k, (z0, h) in enumerate(((-29, 7), (-24, 10), (-19, 7)), 1):
        B(r.bone(head, f"comb_{k}", (0, 75, z0 + 2)), f"tooth_{k}", (-2, 75, z0), (2, 75 + h, z0 + 4), "comb")
    bind = r.bone(head, "glow_binding", (0, 52, -22))
    B(bind, "ring_front", (-11, 51, -31), (11, 53, -30), "bind")
    B(bind, "ring_back", (-11, 51, -15), (11, 53, -14), "bind")
    for sd in (-1, 1):
        B(bind, f"ring_{SIDE[sd]}", (xs(sd * 10, sd * 11)[0], 51, -30), (xs(sd * 10, sd * 11)[1], 53, -15), "bind")
    B(bind, "seal", (-3, 44, -33), (3, 51, -32), "sigil")
    # legs: vanilla's stick, a hock band, a feathered thigh; three toes and a heel
    for sd in (-1, 1):
        cx = sd * 7.5
        leg = r.bone(None, f"leg_{SIDE[sd]}", (cx, 25, -2.5))
        B(leg, "shank", (cx - 2.5, 2, -5), (cx + 2.5, 25, 0), "leg")
        B(leg, "hock", (cx - 3, 12, -5.5), (cx + 3, 14, 0.5), "beak")
        B(leg, "thigh", (cx - 4.5, 21, -7), (cx + 4.5, 26, 2), "feather3")
        foot = r.bone(leg, f"foot_{SIDE[sd]}", (cx, 1, -2.5))
        for t, dx in enumerate((-4.5, 0, 4.5)):
            B(foot, f"toe_{t}", (cx + dx - 1.5, 0, -15), (cx + dx + 1.5, 2, -3), "leg")
        B(foot, "heel", (cx - 1.5, 0, -3), (cx + 1.5, 2, 4), "leg")
    # wings: vanilla's 1 x 4 x 6, coverts and primaries layered on
    for sd in (-1, 1):
        w = r.bone(base, f"wing_{SIDE[sd]}", (sd * 15, 55, 0))
        x = lambda a, b: xs(sd * a, sd * b)  # noqa: E731
        B(w, "wing", (x(15, 20)[0], 35, -15), (x(15, 20)[1], 55, 15), "feather")
        B(w, "covert_hi", (x(20, 21)[0], 47, -14), (x(20, 21)[1], 55, 11), "feather3")
        B(w, "covert_lo", (x(20, 21)[0], 41, -11), (x(20, 21)[1], 47, 13), "feather")
        B(w, "primaries", (x(16, 20)[0], 31, -7), (x(16, 20)[1], 35, 17), "feather2")
        B(w, "primaries_tip", (x(16, 20)[0], 35, 15), (x(16, 20)[1], 47, 19), "feather2")
    return r


# ==== phase 2: the rooster, and phase 3 on the same bones ==============================================================

def rooster_legs(r, mats, tuck=False):
    B = r.box
    for sd in (-1, 1):
        cx = sd * 9
        thigh = r.bone(None, f"thigh_{SIDE[sd]}", (cx, 40, 8), (-30, 0, 0) if tuck else (0, 0, 0))   # tucked: trailing back
        tx = (4, 11) if tuck else (3, 15)          # tucked, the thigh keeps inside the flank (clear of the open ribs)
        B(thigh, "thigh", (xs(sd * tx[0], sd * tx[1])[0], 28, 1), (xs(sd * tx[0], sd * tx[1])[1], 44, 15), mats["thigh"])
        shank = r.bone(thigh, f"shank_{SIDE[sd]}", (cx, 30, 8), (-60, 0, 0) if tuck else (0, 0, 0))
        w = 1 if tuck else 2
        B(shank, "shank", (cx - w, 3, 8 - w), (cx + w, 30, 8 + w), mats["leg"])
        if not tuck:
            B(shank, "spur", (cx - 1, 11, 10), (cx + 1, 13, 16), "bone")
        foot = r.bone(shank, f"foot_{SIDE[sd]}", (cx, 2, 8), (100, 0, 0) if tuck else (0, 0, 0))   # tucked: toes curled in
        tw = 3
        for t, dx in enumerate((-4, 0, 4)):
            B(foot, f"toe_{t}", (cx + dx - tw / 2, 0, -4), (cx + dx + tw / 2, 2, 8), mats["toe"])
        B(foot, "toe_back", (cx - tw / 2, 0, 8), (cx + tw / 2, 2, 14), mats["toe"])


def sickles(r, tail, mat, tip, broken=()):
    B = r.box
    for k in range(5):
        dx = (k - 2) * 3
        L = [22 - abs(k - 2) * 2, 20 - abs(k - 2) * 2, 16 - abs(k - 2)]
        segs = {1: 1, 3: 2}.get(k, 3) if k in broken else 3
        y, parent = 62, tail
        for s in range(segs):
            rot = ((8, (k - 2) * 8, 0), (38, 0, 0), (48, 0, 0))[s]
            b = r.bone(parent, f"sickle_{k}_{s + 1}", (dx, y, 26), rot)
            last = s == 2
            if last:
                B(b, "blade", (dx - 1, y, 24), (dx + 1, y + L[s] - 4, 28), mat)
                B(b, "tip", (dx - 1, y + L[s] - 4, 24), (dx + 1, y + L[s], 28), tip)
            else:
                B(b, "blade", (dx - 1, y, 24), (dx + 1, y + L[s], 28), mat)
            y, parent = y + L[s], b


def rooster():
    r = Rig("occultech_gallus_rooster", hitbox=((-16, 0, -28), (16, 70, 28)))
    B = r.box
    base = r.bone(None, "base", (0, 40, 4), (20, 0, 0))
    B(base, "body", (-14, 32, -14), (14, 58, 24), "redbrown")
    B(base, "body_top", (-11, 58, -10), (11, 61, 20), "redbrown")
    B(base, "body_bottom", (-10, 29, -10), (10, 32, 20), "redbrown")
    for sd in (-1, 1):
        B(base, f"body_{SIDE[sd]}", (xs(sd * 14, sd * 15)[0], 36, -10), (xs(sd * 14, sd * 15)[1], 54, 20), "redbrown")
    B(base, "breast", (-13, 30, -24), (13, 56, -14), "sickle")
    B(base, "breast_lo", (-11, 27, -22), (11, 30, -12), "sickle")
    B(base, "saddle", (-12, 61, 4), (12, 63, 24), "hackle_gold")
    B(base, "saddle_drape", (-13, 50, 24), (13, 62, 28), "hackle_gold")
    for k, x0 in enumerate((-9.5, -1.5, 6.5)):
        B(base, f"saddle_tip_{k}", (x0, 44, 24), (x0 + 3, 50, 27), "hackle_gold")
    for sd in (-1, 1):
        w = r.bone(base, f"wing_{SIDE[sd]}", (sd * 14, 56, -10))
        x = lambda a, b: xs(sd * a, sd * b)  # noqa: E731
        B(w, "wing", (x(15, 18)[0], 38, -12), (x(15, 18)[1], 56, 20), "redbrown")
        B(w, "shoulder", (x(18, 19)[0], 49, -12), (x(18, 19)[1], 56, 12), "hackle_gold")
        B(w, "primaries", (x(16, 19)[0], 32, 12), (x(16, 19)[1], 42, 26), "sickle")
    tail = r.bone(base, "tail", (0, 58, 24))
    B(tail, "covert_1", (-6, 58, 22), (6, 68, 28), "hackle_gold")
    B(tail, "covert_2", (-4, 64, 26), (4, 72, 32), "hackle_gold")
    sickles(r, tail, "sickle", "gilt")
    neck = r.bone(base, "neck", (0, 58, -14), (-38, 0, 0))
    mane(r, neck, "hackle_gold", full=True)
    head = r.bone(neck, "h_head", (0, 76, -18))
    B(head, "head", (-5, 76, -28), (5, 87, -15), "hackle_gold")
    for sd in (-1, 1):
        B(head, f"face_{SIDE[sd]}", (xs(sd * 5, sd * 6)[0], 77, -28), (xs(sd * 5, sd * 6)[1], 83, -21), "wattle")
        B(head, f"eye_{SIDE[sd]}", (xs(sd * 6, sd * 6.2)[0], 80, -26), (xs(sd * 6, sd * 6.2)[1], 82, -24), "eye", decal=True)
    bill(r, head, "beak", wattles=(-1, 1))
    comb(r, head, "comb")
    rooster_legs(r, {"thigh": "redbrown", "leg": "leg", "toe": "leg"})
    return r


def mane(r, neck, mat, full=True):
    """The hackle mane: three stepped tiers round the neck, wider at the bottom, with hanging tips. Not full: only the
    left side and the front-left (phase 3's mane has rotted away on the right)."""
    B = r.box
    right = 11 if full else 2
    B(neck, "mane_1", (-11, 50, -28), (right, 60, -6), mat)
    B(neck, "mane_2", (-10, 59, -27), (min(right, 10), 68, -8), mat)
    if full:
        B(neck, "mane_3", (-9, 67, -26), (9, 76, -10), mat)
    for k, x0 in enumerate((-9.5, -5.5, -1.5, 2.5, 6.5)):
        if x0 + 3 <= right:
            B(neck, f"tip_front_{k}", (x0, 45, -28), (x0 + 3, 50, -26), mat)
    for sd in ((-1, 1) if full else (-1,)):
        for k, z in enumerate((-24, -17, -10)):
            B(neck, f"tip_{SIDE[sd]}_{k}", (xs(sd * 8, sd * 11)[0], 45 - k, z - 1.5), (xs(sd * 8, sd * 11)[1], 50, z + 1.5), mat)


def bill(r, head, mat, wattles=(-1, 1), wattle_mat="wattle"):
    B = r.box
    beak = r.bone(head, "beak", (0, 80, -28))
    B(beak, "beak", (-2.5, 80, -34), (2.5, 83, -28), mat)
    B(beak, "beak_tip", (-1.5, 79, -37), (1.5, 81, -34), mat)
    jaw = r.bone(head, "jaw", (0, 80, -28))
    B(jaw, "jaw", (-2, 78, -33), (2, 80, -28), mat)
    for sd in wattles:
        B(jaw, f"wattle_{SIDE[sd]}", (xs(sd * 1, sd * 3)[0], 71, -32), (xs(sd * 1, sd * 3)[1], 78, -28), wattle_mat)


def comb(r, head, mat):
    B = r.box
    B(head, "comb", (-1.5, 87, -29), (1.5, 89, -14), mat)
    for k, (z0, h) in enumerate(((-28, 8), (-23, 10), (-18, 7)), 1):
        B(r.bone(head, f"comb_{k}", (0, 89, z0 + 2)), f"tooth_{k}", (-1.5, 89, z0), (1.5, 89 + h, z0 + 4), mat)


def hollow():
    """Phase 3: the black rooster, rotted open in places. Rework (2026-11-28, the user: "one of its wings is missing half
    of it, and the bones on the front don't make sense"):
    - both wings span the same (arm to the wrist, then the hand), the right one feathered and ragged, the left one
      stripped to its arm and hand bones with a few feathers left on them;
    - the front is all breast feathers; the bones show only through one torn hole in the right flank: five ribs that
      arc from the spine down to the breastbone, over the violet fire;
    - a full ragged mane with a gap on the right where the neck's vertebrae show."""
    r = Rig("occultech_gallus_hollow", hitbox=((-18, 24, -28), (18, 72, 28)))
    B = r.box
    base = r.bone(None, "base", (0, 40, 4), (10, 0, 0))
    B(base, "breast", (-13, 30, -24), (13, 56, -12), "black_f")
    B(base, "breast_lo", (-11, 27, -22), (11, 30, -10), "black_f")
    B(base, "back", (-12, 56, -12), (12, 62, 24), "black_f")
    B(base, "rump", (-12, 34, 14), (12, 56, 26), "black_f")
    B(base, "flank_left", (-14, 32, -12), (-1, 56, 14), "black_f")
    B(base, "belly", (-10, 28, -10), (1, 32, 14), "black_f2")
    # the hole in the right flank: a breastbone at the bottom, five ribs arcing up to the spine, torn feathers round it
    B(base, "sternum", (1, 31, -10), (12, 33, 12), "bone_dark")
    for i in range(5):
        z = -9 + 5 * i
        # each rib slants back as it runs down (a step back every few texels), as a bird's ribs do
        B(base, f"rib_{i}_top", (2, 53, z), (10, 55, z + 2), "bone")
        B(base, f"rib_{i}_shoulder", (10, 49, z), (13, 55, z + 2), "bone")
        B(base, f"rib_{i}_side", (12, 43, z + 1), (14, 49, z + 3), "bone")
        B(base, f"rib_{i}_side_lo", (12, 38, z + 2), (14, 43, z + 4), "bone")
        B(base, f"rib_{i}_low", (9, 33, z + 3), (13, 38, z + 5), "bone")
    B(base, "tear_top_front", (12, 54, -12), (14, 57, -6), "black_f2")
    B(base, "tear_top_back", (12, 54, 4), (14, 57, 9), "black_f2")
    B(base, "tear_back", (12, 36, 12), (14, 50, 14), "black_f2")
    B(base, "tear_front", (12, 33, -12), (14, 44, -10), "black_f2")
    core = r.bone(base, "glow_core", (5, 44, 1))
    B(core, "fire", (0, 35, -10), (11, 52, 12), "void_core")
    # the right wing: black and ragged (a secondary and a primary gone, one primary snapped)
    w = r.bone(base, "wing_right", (14, 57, -10), (0, 0, 12))
    B(w, "coverts", (15, 54, -10), (44, 57, 5), "black_f")
    B(w, "leading", (14, 53, -13), (45, 58, -10), "black_f2")
    for k, x0 in enumerate((16, 21, 26, 31, 36, 40)):
        if k == 2:
            continue
        L = 9 if k == 4 else 15
        B(w, f"secondary_{k}", (x0, 55, 4), (x0 + 4, 56, 4 + L), "black_f2" if k % 2 else "black_f")
    tip = r.bone(w, "wing_right_tip", (44, 56, -8))
    B(tip, "hand", (44, 54, -10), (64, 57, -2), "black_f")
    B(tip, "leading_tip", (45, 53, -13), (68, 57, -10), "black_f2")
    for k, x0 in enumerate((44, 49, 54, 59, 64)):
        if k == 3:
            continue
        L = 8 if k == 1 else 18 + k * 2
        B(tip, f"primary_{k}", (x0, 55, -2), (x0 + 4, 56, -2 + L), "black_f" if k % 2 == 0 else "black_f2")
    # the left wing: stripped to its bones, the same span, a few feathers still on it
    w = r.bone(base, "wing_left", (-14, 57, -10), (0, 0, -12))
    B(w, "humerus", (-44, 55, -11), (-14, 58, -8), "bone")
    B(w, "coverts", (-30, 54, -10), (-15, 57, 3), "black_f")
    B(w, "secondary_0", (-22, 55, 3), (-18, 56, 17), "black_f2")
    B(w, "secondary_1", (-38, 55, -8), (-34, 56, 8), "black_f")
    tip = r.bone(w, "wing_left_tip", (-44, 56, -9))
    B(tip, "radius", (-64, 54, -11), (-44, 56, -9), "bone_dark")
    B(tip, "ulna", (-64, 56, -9), (-44, 58, -7), "bone")
    B(tip, "digit", (-72, 55, -10), (-64, 57, -8), "bone")
    B(tip, "primary_0", (-58, 55, -8), (-54, 56, 10), "black_f")
    B(tip, "primary_1", (-68, 55, -8), (-64, 56, 6), "black_f2")
    tail = r.bone(base, "tail", (0, 58, 24))
    B(tail, "pygostyle", (-2, 52, 22), (2, 56, 28), "bone")
    B(tail, "covert_1", (-6, 58, 22), (2, 66, 28), "black_f2")
    sickles(r, tail, "black_f", "black_f2", broken=(1, 3))
    # the neck: a full ragged mane with a gap on the right where the vertebrae show
    neck = r.bone(base, "neck", (0, 58, -14), (-28, 0, 0))
    B(neck, "neck_core", (-6, 58, -23), (6, 74, -11), "black_f")
    B(neck, "mane_1", (-11, 50, -28), (11, 60, -6), "black_f2")
    B(neck, "mane_2", (-10, 59, -27), (2, 68, -8), "black_f2")
    B(neck, "mane_3", (-9, 67, -26), (9, 76, -10), "black_f2")
    for k, y0 in enumerate((60, 64)):
        B(neck, f"vertebra_{k}", (4, y0, -19), (8, y0 + 3, -15), "bone")
    for k, x0 in enumerate((-9.5, -5.5, -1.5, 2.5, 6.5)):
        B(neck, f"tip_front_{k}", (x0, 45 - (k % 2) * 2, -28), (x0 + 3, 50, -26), "black_f2")
    for k, z in enumerate((-24, -17, -10)):
        B(neck, f"tip_left_{k}", (-11, 45 - k, z - 1.5), (-8, 50, z + 1.5), "black_f2")
    B(neck, "tip_right_0", (8, 44, -25.5), (11, 50, -22.5), "black_f2")
    head = r.bone(neck, "h_head", (0, 76, -18))
    B(head, "head_left", (-5, 76, -28), (0, 87, -15), "black_f")
    B(head, "skull", (0, 77, -28), (5, 86, -16), "bone")
    B(head, "socket", (5, 80, -26), (5.2, 83, -23), "socket", decal=True)
    eyes = r.bone(head, "glow_eyes", (0, 81, -24))
    B(eyes, "eye_right", (5, 81, -25), (6, 82, -24), "voidglow")
    B(eyes, "eye_left", (-6, 81, -26), (-5, 82, -25), "voidglow")
    bill(r, head, "bone_black", wattles=(-1,), wattle_mat="comb_dark")
    comb(r, head, "comb_dark")
    rooster_legs(r, {"thigh": "black_f", "leg": "bone", "toe": "bone_dark"}, tuck=True)
    return r


# ==== the Rider ========================================================================================================

def rider():
    r = Rig("occultech_gallus_rider", hitbox=((-5, 0, -5), (5, 27, 5)))
    B = r.box
    body = r.bone(None, "body", (0, 8, 0))
    B(body, "torso", (-3, 8, -1.5), (3, 16, 1.5), "zshirt")
    B(body, "plate", (-4, 11, -2.5), (4, 16, 2.5), "iron")
    head = r.bone(body, "h_head", (0, 16, 0))
    B(head, "head", (-4, 16, -4), (4, 24, 4), "zskin")
    for sd in (-1, 1):
        B(head, f"eye_{SIDE[sd]}", (xs(sd * 1, sd * 3)[0], 19, -4.2), (xs(sd * 1, sd * 3)[1], 20, -4), "zface", decal=True)
    B(head, "mouth", (-2, 17, -4.2), (2, 18, -4), "zface", decal=True)
    B(head, "helm_top", (-5, 24, -5), (5, 26, 5), "iron")
    B(head, "helm_back", (-5, 15, 4), (5, 24, 5), "iron")
    for sd in (-1, 1):
        B(head, f"helm_{SIDE[sd]}", (xs(sd * 4, sd * 5)[0], 15, -5), (xs(sd * 4, sd * 5)[1], 24, 4), "iron")
    B(head, "brim", (-5, 21, -6), (5, 24, -5), "iron")
    B(head, "nasal", (-0.5, 18, -6), (0.5, 21, -5), "iron")
    plume = r.bone(head, "plume", (0, 26, 0))
    B(plume, "plume", (-1, 26, -2), (1, 31, 4), "plume")
    B(plume, "plume_tail", (-1, 28, 4), (1, 30, 9), "plume")
    for sd in (-1, 1):
        arm = r.bone(body, f"arm_{SIDE[sd]}", (sd * 4.5, 15, 0), (80, 0, 0))
        B(arm, "arm", (xs(sd * 3, sd * 6)[0], 7, -1.5), (xs(sd * 3, sd * 6)[1], 15, 1.5), "zskin")
        B(arm, "pauldron", (xs(sd * 2, sd * 7)[0], 13, -2), (xs(sd * 2, sd * 7)[1], 17, 2), "iron")
        leg = r.bone(None, f"leg_{SIDE[sd]}", (sd * 1.5, 8, 0))
        B(leg, "leg", (xs(0, sd * 3)[0], 2, -1.5), (xs(0, sd * 3)[1], 8, 1.5), "zpants")
        B(leg, "boot", (xs(0, sd * 3)[0], 0, -1.5), (xs(0, sd * 3)[1], 2, 1.5), "zshoe")
    bones = r.bones()
    # the lance runs out of the right fist along the arm (couched when the arm is forward); two bones, each under the
    # 48-unit limit of one item model
    la = r.bone(bones["arm_right"], "lance", (4.5, 8, 0), (0, 0, 26))    # angled out, clear of the hen's head
    B(la, "grip", (3.5, -16, -1), (5.5, 14, 1), "wood")
    B(la, "vamplate", (1.5, 1, -3), (7.5, 3, 3), "iron")
    B(la, "vamplate_2", (2.5, -1, -2), (6.5, 1, 2), "iron")
    lb_ = r.bone(la, "lance_tip", (4.5, -16, 0))
    B(lb_, "shaft", (3.5, -46, -1), (5.5, -16, 1), "wood")
    B(lb_, "point", (4, -52, -0.5), (5, -46, 0.5), "iron")
    B(lb_, "pennon", (4, -40, 1), (5, -34, 9), "plume")
    # the banner (the Egg Storm's tell) in the left fist, hidden until then
    ban = r.bone(bones["arm_left"], "banner", (-4.5, 8, 0), visible=False)
    B(ban, "pole", (-5.5, -33, -1), (-3.5, 10, 1), "wood")
    B(ban, "crossbar", (-11, -33, -1), (2, -31, 1), "wood")
    B(ban, "cloth", (-11, -31, -0.5), (2, -13, 0.5), "banner")
    B(ban, "mark", (-7, -27, -0.7), (-2, -18, -0.5), "sigil", decal=True)
    return r


# ==== eggs =============================================================================================================

EGG = [(0, 1, 6), (1, 3, 9), (3, 7, 10), (7, 9, 9), (9, 11, 7), (11, 12, 4)]
HOLLOW_EGG = [(0, 2, 12), (2, 6, 17), (6, 12, 18), (12, 16, 16), (16, 19, 13), (19, 21, 9), (21, 22, 5)]


def eggs():
    e = Rig("occultech_gallus_egg", hitbox=((-5, 0, -5), (5, 12, 5)))
    g = e.bone(None, "egg", (0, 0, 0))
    for k, (y0, y1, w) in enumerate(EGG):
        e.box(g, f"layer_{k}", (-w / 2, y0, -w / 2), (w / 2, y1, w / 2), "egg_white")
    h = Rig("occultech_gallus_hollow_egg", hitbox=((-9, 0, -9), (9, 22, 9)))
    g = h.bone(None, "egg", (0, 0, 0))
    for k, (y0, y1, w) in enumerate(HOLLOW_EGG):
        h.box(g, f"layer_{k}", (-w / 2, y0, -w / 2), (w / 2, y1, w / 2), "egg_void")
    # the cracks are painted on the shell (session 5)
    # one face per earlier gate boss, never two at once; each a texel deeper than the last so no two share a plane
    for k, (name, mat) in enumerate((("ash", "comb_lit"), ("archevoker", "gold"), ("drowned", "hollow_eye"))):
        f = h.bone(g, f"glow_face_{name}", (0, 12, -9), visible=False)
        h.box(f, "face", (-4 + k, 8 + k, -10 - k), (4 - k, 15 - k, -8 + k), mat)
    return e, h


# ==== posing and rendering =============================================================================================

RIDER_SEATED = {"leg_left": (70, 0, -35), "leg_right": (70, 0, 35)}
HEN_POSES = [
    ("idle", "idle", {}, dict(RIDER_SEATED)),
    ("charge", "the Joust: charge, lance couched", {"base": (-8, 0, 0), "h_head": (-12, 0, 0), "leg_left": (32, 0, 0),
     "leg_right": (-32, 0, 0), "wing_left": (0, 0, -18), "wing_right": (0, 0, 18)},
     dict(RIDER_SEATED, body=(-16, 0, 0), arm_right=(-8, 0, 0))),
    ("crow", "the third crow: rearing, comb lit", {"base": (24, 0, 0), "h_head": (8, 0, 0), "beak": (25, 0, 0),
     "jaw": (-15, 0, 0), "wing_left": (0, 0, -60), "wing_right": (0, 0, 60), "_lit": 3,
     "_cam": dict(yaw=80)},
     dict(RIDER_SEATED, body=(-14, 0, 0))),
    ("guard", "wing guard over the Rider", {"wing_right": (0, 0, 190), "h_head": (0, -25, 0), "base": (0, -10, 0),
     "_cam": dict(yaw=-50)},
     dict(RIDER_SEATED, body=(-30, 0, 0), arm_left=(30, 0, 0))),
    ("leap", "wing leap", {"base": (-12, 0, 0), "wing_left": (0, 0, -100), "wing_right": (0, 0, 100),
     "leg_left": (-45, 0, 0), "leg_right": (-45, 0, 0), "h_head": (-10, 0, 0), "tail": (-20, 0, 0), "_dy": 16,
     "_cam": dict(target=[0, 60, 0], dist=9.5)},
     dict(RIDER_SEATED, arm_left=(60, 0, -30))),
    ("lay", "egg barrage: tail up, laying", {"base": (-14, 0, 0), "tail": (30, 0, 0), "h_head": (20, 0, 0),
     "wing_left": (0, 0, -25), "wing_right": (0, 0, 25)}, dict(RIDER_SEATED, arm_left=(80, 0, 0), _show=("banner",))),
    ("buck", "Unhorsed: the buck", {"base": (34, 0, 0), "leg_left": (25, 0, 0), "leg_right": (-5, 0, 0),
     "h_head": (-25, 0, 0), "wing_left": (0, 0, -80), "wing_right": (0, 0, 80), "_cam": dict(yaw=110)},
     dict(RIDER_SEATED, body=(40, 0, 0), arm_left=(80, 0, -40), arm_right=(80, 0, 40))),
]
RIDER_POSES = [
    ("stand", "bind: zombie arms out, lance couched", {}),
    ("run", "on foot: running back to remount", {"body": (-16, 0, 0), "leg_left": (45, 0, 0), "leg_right": (-45, 0, 0),
     "arm_left": (-20, 0, 0), "arm_right": (10, 0, 0)}),
    ("thrust", "on foot: the lance thrust", {"body": (-12, -25, 0), "arm_right": (5, -20, 0), "leg_left": (35, 0, 0),
     "leg_right": (-20, 0, 0)}),
    ("banner", "the Egg Storm's tell: banner up", dict(RIDER_SEATED, arm_left=(95, 0, -5), _show=("banner",))),
    ("point", "the False Dawn's tell: pointing up", dict(RIDER_SEATED, arm_right=(95, 0, 5), h_head=(28, 0, 0))),
    ("knocked", "knocked away", {"body": (35, 0, 0), "arm_left": (60, 0, -40), "arm_right": (60, 0, 40),
     "leg_left": (-30, 0, 0), "leg_right": (40, 0, 0), "h_head": (20, 0, 0)}),
]
ROOSTER_POSES = [
    ("idle", "idle", {}),
    ("kick", "spur kick", {"thigh_right": (55, 0, 0), "shank_right": (-30, 0, 0), "base": (8, 0, 0),
     "wing_left": (0, 0, -40), "wing_right": (0, 0, 40)}),
    ("buffet", "wing buffet", {"wing_left": (0, 30, -95), "wing_right": (0, -30, 95), "base": (6, 0, 0),
     "neck": (-10, 0, 0)}),
    ("crow", "the third crow (the Egg Storm)", {"neck": (-6, 0, 0), "h_head": (35, 0, 0), "beak": (25, 0, 0),
     "jaw": (-15, 0, 0), "base": (8, 0, 0), "_lit": 3}),
    ("peck", "neck lunge", {"neck": (-55, 0, 0), "h_head": (-15, 0, 0), "base": (-10, 0, 0),
     "thigh_left": (-20, 0, 0)}),
    ("lay", "laying, tail up", {"base": (-10, 0, 0), "tail": (25, 0, 0), "h_head": (15, 0, 0)}),
]
HOLLOW_POSES = [
    ("glide", "bind: gliding", {}),
    ("dive", "the dive at an egg breaker", {"base": (-40, 0, 0), "wing_right": (0, 45, 0), "wing_left": (0, -45, 0),
     "neck": (-15, 0, 0), "h_head": (-15, 0, 0)}),
    ("crow", "the third crow (the False Dawn)", {"neck": (-6, 0, 0), "h_head": (40, 0, 0), "beak": (25, 0, 0),
     "jaw": (-15, 0, 0), "base": (10, 0, 0), "wing_right": (0, 0, 25), "wing_left": (0, 0, -25), "_lit": 3}),
    ("lay", "laying a Hollow Egg", {"base": (14, 0, 0), "tail": (20, 0, 0), "thigh_left": (45, 0, 0),
     "thigh_right": (45, 0, 0), "wing_right": (0, 0, -15), "wing_left": (0, 0, 15)}),
    ("flap", "a wingbeat", {"wing_right": (0, 0, 35), "wing_left": (0, 0, -35), "wing_right_tip": (0, 0, -25),
     "wing_left_tip": (0, 0, 25)}),
]


def T(v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def seat_matrix(h):
    """Where the Rider's hips sit on the hen: the saddle point carried by the base bone."""
    Wb = h.bones()["base"].world_matrix()
    return Wb @ T(np.array(SEAT) - np.array([0, 8, 0]))


def view(target, yaw=35, dist=7.5, height=0.8, lens=30):
    return {"name": "hero", "mode": "flat", "camera": "persp", "target": [float(v) for v in target], "player": False,
            "yaw": yaw, "dist": dist, "height": height, "lens": lens}


def render(boxes, out, views, player=False):
    out.mkdir(parents=True, exist_ok=True)
    job = out / "render_job.json"
    job.write_text(json.dumps({"boxes": boxes, "out": out.as_posix(), "views": views, "res": [900, 700],
                               "player": player, "player_at": [2.6, -1.0], "sky": (0.16, 0.15, 0.19)}), encoding="utf-8")
    import subprocess
    res = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                          str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if res.returncode or "RENDER_DONE" not in res.stdout:
        raise SystemExit(res.stdout[-3000:] + res.stderr[-3000:])
    job.unlink()


def lift(boxes, dy):
    for b in boxes:
        b["corners"] = [[c[0], c[1] + dy, c[2]] for c in b["corners"]]
    return boxes


def hitbox_box(r):
    (x0, y0, z0), (x1, y1, z1) = r.hitbox
    corners = [[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return {"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.25, "corners": corners}


ORTHO = [{"name": n, "mode": "flat", "camera": c, "player": True} for n, c in
         (("front", "ortho_front"), ("side", "ortho_side"), ("back", "ortho_back"))]


def tile_sheet(title, tiles, path, cols=3, tw=440, th=342):
    pad, top = 10, 56
    rows = (len(tiles) + cols - 1) // cols
    img = Image.new("RGB", (pad + cols * (tw + pad), top + rows * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), title, font=sheet._font(26), fill=sheet.INK)
    for k, (png, cap) in enumerate(tiles):
        x, y = pad + (k % cols) * (tw + pad), top + (k // cols) * (th + 30 + pad)
        img.paste(sheet._tile(png, tw, th), (x, y))
        dr.text((x, y + th + 5), cap, font=sheet._font(16), fill=sheet.DIM)
    img.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rigs = {"hen": hen(), "rooster": rooster(), "hollow": hollow(), "rider": rider()}
    egg, hegg = eggs()
    rigs["egg"], rigs["hollow_egg"] = egg, hegg
    stats, parts = {}, []
    (OUT / "design").mkdir(exist_ok=True)
    for key, r in rigs.items():
        r.check()
        cubes, bones = r.export(OUT / "design" / f"{r.m.name}.bbmodel")
        lo, hi = r.m.bounds()
        stats[r.m.name] = {"cubes": cubes, "bones": bones, "size_blocks": [round(float(v) / 16, 2) for v in hi - lo],
                           "hitbox": r.hitbox}
        parts.append(f"\n## `{r.m.name}`\n\n| Bone | Parent | Pivot | Rest rotation | Cubes |\n|---|---|---|---|---|")
        for g in r.m.groups:
            n = sum(1 for ch in g.children if hasattr(ch, "frm") and id(ch) not in r.decals)
            parts.append(f"| `{g.name}`{'' if g.start_visible else ' (hidden)'} | {g.parent.name} | "
                         f"{tuple(round(v, 1) for v in g.origin)} | {r.rest[g.name]} | {n} |")
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text("# Gallus, session 2: bone by bone\n" + "\n".join(parts) + "\n", encoding="utf-8")

    jobs = []
    # design sheets: the bind pose from the front, side and back, hitbox shaded red, a player for scale
    for key in ("hen", "rooster", "hollow", "rider"):
        r = rigs[key]
        r.pose({})
        bx = r.boxes() + [hitbox_box(r)]
        if key == "hen":
            rp = rigs["rider"]
            rp.pose(RIDER_SEATED)
            bx += rp.boxes(seat_matrix(r))
        if key == "hollow":
            bx = lift(bx, 0)
        jobs.append((bx, OUT / "bind" / key, ORTHO, True))
    eb = rigs["egg"].boxes()
    hb = lift(rigs["hollow_egg"].boxes(), 0)
    hb = [dict(b, corners=[[c[0] + 20, c[1], c[2]] for c in b["corners"]]) for b in hb]
    jobs.append((eb + hb, OUT / "bind" / "eggs", [dict(ORTHO[0], player=True)], True))

    def posed(key, name, spec, rider_spec=None, cam=None):
        r = rigs[key]
        r.pose(spec)
        bx = r.boxes()
        if rider_spec is not None and not rider_spec.get("_off"):
            rp = rigs["rider"]
            rp.pose(rider_spec)
            bx += rp.boxes(seat_matrix(r))
        elif rider_spec is not None:
            rp = rigs["rider"]
            rp.pose(rider_spec)
            bx += rp.boxes(seat_matrix(r) @ T((0, 14, 18)))
        if spec.get("_dy"):
            bx = lift(bx, spec["_dy"])
        return (bx, OUT / "poses" / key / name, [dict(cam, **spec.get("_cam", {}))], False)

    for name, cap, spec, rs in HEN_POSES:
        jobs.append(posed("hen", name, spec, rs, view((0, 44, 0), yaw=40, dist=8.2, height=0.9)))
    for name, cap, spec in RIDER_POSES:
        jobs.append(posed("rider", name, spec, None, view((0, 14, 0), yaw=40, dist=3.4, height=0.4)))
    for name, cap, spec in ROOSTER_POSES:
        jobs.append(posed("rooster", name, spec, None, view((0, 48, 0), yaw=48, dist=8.6, height=0.9)))
    for name, cap, spec in HOLLOW_POSES:
        jobs.append(posed("hollow", name, spec, None, view((0, 50, 0), yaw=42, dist=10.5, height=1.2)))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: render(*j), jobs))

    tile_sheet("Gallus, session 2: the hen (phase 1) and the Rider, bind pose, hitbox in red",
               [(OUT / "bind/hen/front.png", "front"), (OUT / "bind/hen/side.png", "side"),
                (OUT / "bind/hen/back.png", "back"), (OUT / "bind/rider/front.png", "the Rider: front"),
                (OUT / "bind/rider/side.png", "the Rider: side"), (OUT / "bind/eggs/front.png", "the eggs: plain, hollow")],
               OUT / "design_hen_rider.png")
    tile_sheet("Gallus, session 2: the rooster (phase 2) and the hollow (phase 3), bind pose, hitbox in red",
               [(OUT / f"bind/{k}/{v}.png", f"{k}: {v}") for k in ("rooster", "hollow") for v in ("front", "side", "back")],
               OUT / "design_rooster_hollow.png")
    tile_sheet("Gallus, session 2: phase 1 key poses (with the Rider)",
               [(OUT / f"poses/hen/{n}/hero.png", c) for n, c, _, _ in HEN_POSES], OUT / "poses_hen.png")
    tile_sheet("Gallus, session 2: the Rider's key poses", [(OUT / f"poses/rider/{n}/hero.png", c) for n, c, _ in RIDER_POSES],
               OUT / "poses_rider.png")
    tile_sheet("Gallus, session 2: phase 2 key poses",
               [(OUT / f"poses/rooster/{n}/hero.png", c) for n, c, _ in ROOSTER_POSES], OUT / "poses_rooster.png")
    tile_sheet("Gallus, session 2: phase 3 key poses",
               [(OUT / f"poses/hollow/{n}/hero.png", c) for n, c, _ in HOLLOW_POSES], OUT / "poses_hollow.png")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
