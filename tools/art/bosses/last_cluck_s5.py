"""Gallus, the Last Cluck (model 4 of 4), session 5: texture painting (plan: docs/art/bosses/gallus/ancestor/plan.md).

On session 4's layout (one texel per model unit) for all three rigs. At 1x a face is only a few texels, so this is
painted in continuous tone (the Broiler's lesson: flat steps read as plain), every texel its own value between the
material's cool shadow and warm light, with the form (each bone lit from above, occlusion from the real geometry) and the material's
own pattern laid out in the bone's frame, so it runs on across faces and the bevel strips of a mass.
- the hen: vanilla's chicken head and the Rider's baby zombie stay pixel for pixel; the plumage is rows of staggered
  feather tips (a lit tip, a shadowed gap), a cream down chest, flight feathers on the wings and the tail with darker
  tips, scutes down the front of the shanks, horn claws dark at the root;
- the crown: a lit top edge, a shadowed inside, the points lit at the tip, the jewel with a highlight;
- the chick: clumpy butter fluff, two black eyes with a glint, two teeth on the lower bill (seen when it bites),
  darker feathered wings, tail and tuft, green spines, netted dino scales on its legs;
- the shell (the chick's trousers and hat, the eggs): cream with a sparse speckle, shadowed inside the rim, the
  broken teeth lit on top and darker inside;
- the hatch egg: speckled, a zig-zag crack round the front through the beak's hole; the golden egg: a gold ramp and a
  shine; the splat: sticky egg white, the yolk with a gloss, shell shards.

Run from tools/art: python bosses/last_cluck_s5.py [--server]
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa
from bosses import volley_crone_s3 as v3, volley_crone_s4 as v4  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import ancestor_gameview as gv  # noqa: E402
from bosses import broiler_s4 as br4, broiler_s5 as br5  # noqa: E402
from bosses import last_cluck_s2 as s2, last_cluck_s3 as s3, last_cluck_s4 as s4  # noqa: E402
from bosses.dread_s4 import grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s5_paint"
Face, h2, vnoise, cells = br5.Face, br5.h2, br5.vnoise, br5.cells
HIDDEN = as2.hidden
MOTTLE = {"feather": 0.12, "belly": 0.12, "fluff": 0.16, "fluff_dk": 0.12, "egg": 0.1, "goldegg": 0.12, "leg": 0.1,
          "gold": 0.08, "yolk": 0.12}

# zone -> (shadow, base, light, where the base sits on 0..1)
RAMPS = {
    "feather": ((138, 138, 152), (232, 232, 228), (255, 255, 255), 0.5),
    "belly": ((170, 150, 128), (238, 228, 206), (255, 250, 236), 0.5),
    "shade": ((92, 88, 96), (170, 162, 152), (226, 220, 210), 0.5),
    "beak": ((150, 92, 24), (232, 170, 54), (255, 222, 130), 0.5),
    "leg": ((150, 92, 24), (232, 170, 54), (255, 222, 130), 0.5),
    "claw": ((24, 18, 16), (66, 54, 48), (170, 152, 130), 0.5),
    "comb": ((110, 10, 20), (204, 38, 44), (255, 104, 96), 0.5),
    "wattle": ((110, 10, 20), (204, 40, 40), (255, 104, 96), 0.5),
    "zskin": ((30, 60, 26), (82, 130, 62), (150, 196, 120), 0.5),
    "zshirt": ((0, 80, 84), (0, 168, 168), (90, 220, 214), 0.5),
    "zpants": ((30, 26, 90), (70, 62, 160), (130, 124, 210), 0.5),
    "gold": ((120, 70, 10), (236, 184, 44), (255, 244, 160), 0.5),
    "gold_dk": ((90, 52, 8), (184, 126, 28), (240, 196, 90), 0.5),
    "gold_in": ((40, 24, 6), (92, 58, 14), (150, 100, 30), 0.5),
    "jewel": ((90, 6, 24), (190, 28, 56), (255, 120, 140), 0.5),
    "fluff": ((196, 132, 24), (248, 204, 60), (255, 244, 170), 0.5),
    "fluff_dk": ((164, 100, 20), (222, 164, 40), (250, 214, 110), 0.5),
    "scale": ((54, 80, 40), (120, 150, 92), (186, 210, 150), 0.5),
    "eye": ((8, 8, 10), (20, 18, 22), (60, 60, 70), 0.5),
    "glint": ((40, 44, 60), (78, 86, 112), (130, 140, 170), 0.5),
    "tooth": ((190, 184, 168), (246, 242, 228), (255, 255, 250), 0.5),
    "egg": ((166, 154, 132), (240, 234, 218), (255, 252, 244), 0.5),
    "speck": ((124, 92, 62), (176, 140, 100), (214, 184, 146), 0.5),
    "crack": ((60, 46, 36), (112, 92, 74), (160, 140, 118), 0.5),
    "goldegg": ((116, 64, 8), (222, 164, 36), (255, 232, 130), 0.5),
    "shine": ((250, 236, 180), (255, 250, 220), (255, 255, 255), 0.5),
    "yolk": ((196, 112, 10), (246, 186, 34), (255, 232, 120), 0.5),
    "albumen": ((206, 196, 150), (246, 238, 196), (255, 252, 230), 0.5),
}


def rng(f, seed):
    """One stable random number per texel, from its integer position in the bone's frame."""
    q = np.floor(f.q + 1e-4)
    return br5._hash(q[..., 0], q[..., 1], q[..., 2], seed)


def edge_ring(f):
    yy, xx = np.mgrid[0:f.h, 0:f.w]
    return np.minimum(np.minimum(xx, yy), np.minimum(f.w - 1 - xx, f.h - 1 - yy))


# ==== the hen ===========================================================================================================

def paint_plumage(f):
    """Staggered rows of small feathers, 4 wide and 2 tall: the tip's middle catches the light, the gaps between the
    tips are shadowed, every feather a touch lighter or darker than its neighbours."""
    a, c = f.axes(0.0)
    ai, ci = np.floor(a + 1e-4), np.floor(c + 1e-4)
    row = np.floor(ai / 2)
    x = (ci + (row % 2) * 2) % 4
    col = np.floor((ci + (row % 2) * 2) / 4)
    tip = (ai % 2) == 1
    f.v += 0.625 + (h2(col, row, 3) - 0.5) * 0.1
    f.v += 0.08 * (tip & ((x == 1) | (x == 2)))
    f.v -= 0.15 * (tip & ((x == 0) | (x == 3)))
    f.v -= 0.05 * (~tip & (x == 0))                               # the parting between two feathers
    f.v += (rng(f, 4) - 0.5) * 0.08                               # every barb a touch different


def paint_down(f):
    """The cream chest: soft down, a sparse pattern of light and darker texels, lighter on top."""
    f.v += 0.52 + (rng(f, 11) - 0.5) * 0.16
    f.v -= 0.1 * (rng(f, 12) > 0.85)


def flight(f, dark_tips=0.2, gap=2):
    """Flight feathers side by side along the cube's long axis: a dark parting every `gap` texels, darker tips."""
    t, across, span, _ = f.long_t()
    k = np.floor(across + 1e-4)
    f.v += 0.5 + (h2(np.floor(k / gap), 0, 5) - 0.5) * 0.1
    f.v -= 0.12 * ((k % gap) == gap - 1) * (span > gap)
    f.v -= dark_tips * (t > 0.72)
    f.v += 0.06 * (t < 0.3)                                  # the coverts at the root, lighter


def paint_wing(f):
    if abs(f.cn[0]) > 0.5:                                    # the wing's flat sides: feathers along it
        flight(f, 0.18)
    else:
        f.v += 0.5


def paint_leg(f):
    """Scutes down the front and top of the shank and toes (a dark seam every 2 texels), the sides and back netted."""
    t, across, span, ax = f.long_t()
    L = (np.array(f.cube.to) - np.array(f.cube.frm))[ax]
    f.v += 0.5
    if f.nl[2] < -0.6 or f.nl[1] > 0.6:
        f.v -= 0.14 * ((np.floor(t * L + 1e-4) % 2) == 1)
        f.v += 0.08
    else:
        f.v -= 0.1 * (rng(f, 21) > 0.5)


def paint_claw(f):
    fwd = -f.q[..., 2]
    f.v += 0.42 + 0.2 * (fwd > fwd.min() + 0.5) + 0.12 * (f.nl[2] < -0.6)


def paint_comb(f):
    f.v += 0.5 + 0.12 * (f.hn - 0.5) + (rng(f, 31) - 0.5) * 0.12


# ==== the crown =========================================================================================================

def paint_crown(f):
    """The band: its top edge lit, its lower edge darker, the inside (the top face, round the head) in shadow; the
    points lit at the tip; the jewel at the front with a highlight."""
    c = f.cube
    f.v += 0.5 + (rng(f, 41) - 0.5) * 0.1
    if c.name == "crown_band":
        if f.n[1] > 0.7:                                       # the rim lit; inside it, his head
            ring = edge_ring(f)
            f.v[ring == 0] += 0.22
            f.inside = ring > 0
        elif f.n[1] < -0.7:
            f.v -= 0.2
        else:
            top = f.q[..., 1] > f.q[..., 1].max() - 0.6
            f.v += 0.22 * top - 0.12 * ~top
            f.v -= 0.08 * ((np.floor(f.q[..., 0] + f.q[..., 2] + 1e-4) % 3) == 0) * ~top   # chased work on the band
            if f.face == "north":
                xx = np.mgrid[0:f.h, 0:f.w][1]
                jewel = (xx >= 3) & (xx <= 4)
                f.zone[jewel] = "jewel"
                f.v[jewel] = 0.45
                f.v[0, 3] = 0.95                                # the highlight, top left
    else:
        top = f.q[..., 1] > f.q[..., 1].max() - 0.6
        f.v += 0.25 * top * (f.n[1] > -0.7) + 0.15 * (f.n[1] > 0.7)


# ==== the chick =========================================================================================================

def paint_fluff(f):
    """Clumpy butter fluff: each texel a little lighter or darker, clumps of lit tips, lighter on top."""
    f.v += 0.625 + (rng(f, 52) - 0.5) * 0.1 + 0.1 * (rng(f, 54) > 0.9) - 0.08 * (rng(f, 53) > 0.9)


def paint_chick_head(f):
    paint_fluff(f)
    if f.face != "north":
        return
    for x in (1, 3):                                           # two black eyes, a glint at the top of each
        f.zone[1:3, x] = "eye"
        f.v[1:3, x] = 0.5
        f.zone[1, x] = "glint"
        f.v[1, x] = 0.5


def paint_fluff_dk(f):
    """The wings, tail and tuft: soft feathers along their length, darker tips."""
    if f.cube.name.startswith("tuft"):
        f.v += 0.45 + 0.25 * (f.hn > 0.5)
        return
    flight(f, 0.14, gap=2)


def paint_scale(f):
    f.v += 0.45 + 0.25 * (f.nl[1] > 0.6) + (rng(f, 61) - 0.5) * 0.1


def paint_chick_leg(f):
    """Dino scales: a netted checker, scutes across the toes."""
    t, across, span, ax = f.long_t()
    L = (np.array(f.cube.to) - np.array(f.cube.frm))[ax]
    q = np.floor(f.q + 1e-4)
    f.v += 0.5 - 0.12 * (((q[..., 0] + q[..., 1] + q[..., 2]) % 2) == 1)
    if f.nl[1] > 0.6 and L > 2:
        f.v -= 0.06 * ((np.floor(t * L + 1e-4) % 2) == 1)


def paint_beak(f):
    fwd = -f.q[..., 2]
    f.v += 0.5 + 0.12 * (fwd > fwd.min() + 0.5) * (abs(f.nl[2]) < 0.7) + 0.1 * (f.nl[1] > 0.6)
    if f.cube.name == "beak_lo" and f.n[1] > 0.7:              # two tiny teeth at the front of the lower bill
        front = fwd > fwd.max() - 1.0
        f.zone[front] = "tooth"
        f.v[front] = 0.55


# ==== the shell =========================================================================================================

EGG = {}            # per rig: the shell's centre and height, the crack's height (filled in by main)


def shell_centre(f):
    lo, hi = EGG[f.cube.group.name]
    return (lo + hi) / 2, lo, hi


def paint_shell(f, speckle=0.05):
    """Cream shell with a sparse speckle, lighter toward the top of the egg."""
    f.v += 0.5 + (rng(f, 71) - 0.5) * 0.08
    sp = rng(f, 72) < speckle
    f.zone[sp] = "speck"
    f.v[sp] = 0.5 + (rng(f, 73)[sp] - 0.5) * 0.3


def paint_pants(f):
    """The chick's trousers and hat: the hatch egg's speckled shell, shadowed inside the rim, the teeth lit on top."""
    paint_shell(f)
    mid, lo, hi = shell_centre(f)
    tooth = "tooth" in f.cube.name
    if f.cube.group.name == "hips":
        if f.n[1] > 0.7:
            f.v += 0.2 if tooth else -0.32                      # the broken edge lit; inside the rim in shadow
        elif tooth:
            r = f.p[..., [0, 2]] - mid[[0, 2]]
            inward = (r @ f.n[[0, 2]]) < 0
            f.v -= 0.2 * inward
    else:                                                       # the hat: dark inside, its teeth point down
        if f.n[1] < -0.7:
            f.v += 0.2 if tooth else -0.32


def paint_hatch(f):
    """The hatch egg: denser speckle, and a zig-zag crack round the front at the beak, opening into its hole."""
    paint_shell(f, 0.09)
    beak = EGG["hatch_beak"]
    if f.n[2] > 0.7 or f.n[1] > 0.7 or f.n[1] < -0.7:
        return
    x = np.floor(f.p[..., 0] + 1e-4) + np.floor(f.p[..., 2] + 1e-4) + 100
    zig = np.array([0, 1, 0, -1])[(x % 4).astype(int)]
    yc = np.floor(beak[1]) + zig
    lo, hi = EGG["hatch"]
    crack = (np.floor(f.p[..., 1] + 1e-4) == yc) & (f.p[..., 2] < (lo[2] + hi[2]) / 2 + 1)
    f.zone[crack] = "crack"
    f.v[crack] = 0.5
    hole = (np.abs(f.p[..., 0] - beak[0]) < 1.6) & (np.abs(f.p[..., 1] - beak[1]) < 0.6) & (f.n[2] < -0.7)
    f.zone[hole] = "crack"
    f.v[hole] = 0.3


def paint_golden(f):
    """A gold ramp, lit on top, a shine up and to the front left."""
    mid, lo, hi = shell_centre(f)
    d = f.p - mid
    d = d / np.maximum(1e-6, np.linalg.norm(d, axis=-1, keepdims=True))
    L = np.array([-0.45, 0.6, -0.65])
    L /= np.linalg.norm(L)
    k = d @ L
    f.v += 0.5 + 0.14 * k + (rng(f, 81) - 0.5) * 0.06
    sh = k > 0.96
    f.zone[sh] = "shine"
    f.v[sh] = 0.5


def paint_puddle(f):
    """The splat: the outer puddle sticky egg white with shell shards, the yolk on it with a gloss."""
    ring = edge_ring(f)
    if f.cube.name == "puddle":
        f.zone[:] = "albumen"
        f.v += 0.5 + (rng(f, 91) - 0.5) * 0.08 - 0.12 * (ring == 0)
        shard = (rng(f, 92) > 0.965) & (ring > 1)
        f.zone[shard] = "egg"
        f.v[shard] = 0.6
        return
    f.v += 0.5 - 0.14 * (ring == 0) + (rng(f, 93) - 0.5) * 0.06
    if f.cube.name == "yolk_heart" and f.n[1] > 0.7:
        f.v += 0.12
        f.v[1, 1:3] = 1.0                                       # the gloss
        f.v[2, 1] = 0.9


# ==== one face ==========================================================================================================

def variant(g):
    """The nearest hidden bone above (or at) a bone: parts of one hidden prop shade each other, nothing else."""
    for x in as2.subtree_up(g):
        if not getattr(x, "shown", x.visible):
            return x.name
    return None


def painter(kind, c):
    m, b = c.mat, c.group.name
    if m == "feather":
        return paint_wing if b.startswith("wing") else (lambda f: flight(f, 0.16)) if b == "tail" else paint_plumage
    if m == "shade":
        return lambda f: flight(f, 0.2)
    if m in ("gold", "gold_dk"):
        return paint_crown
    if m == "fluff":
        return paint_chick_head if b == "head" else paint_fluff
    if m == "leg":
        return paint_chick_leg if kind == "chick" else paint_leg
    if m == "egg":
        if kind == "chick":
            return paint_pants
        return paint_hatch if b == "hatch" else lambda f: paint_shell(f, 0.03)
    if m == "goldegg":
        return paint_golden
    if m == "yolk":
        return paint_puddle
    return {"belly": paint_down, "claw": paint_claw, "comb": paint_comb, "wattle": paint_comb, "beak": paint_beak,
            "fluff_dk": paint_fluff_dk, "scale": paint_scale}.get(m)


def paint(kind, model, i, face, w, h, solids, bounds):
    c = model.cubes[i]
    van = s4.patch(c, face)
    if van is not None and not (c.group.name == "head" or c.name == "crown_band"):
        return van                                              # vanilla's own pixels, as they are
    f = Face(model, i, face, w, h, bounds)
    p = painter(kind, c)
    if p is None:
        f.v += 0.5
    else:
        p(f)
    if abs(f.n[1]) < 0.7:
        f.v += 0.12 * (f.hn - 0.5)
    f.v += 0.05 * (f.n[1] > 0.7) - 0.08 * (f.n[1] < -0.7)
    ao = b5.occlusion(model, i, face, w, h, solids)
    f.v -= {"egg": 0.06, "goldegg": 0.1, "fluff": 0.15}.get(c.mat, 0.3) * br5.blur(ao, 0.5)   # smooth shells
    f.v += (br5.fbm(f.q, 6, 7) - 0.5) * MOTTLE.get(c.mat, 0.1)   # soft mottling across the whole coat
    v = np.clip(f.v, 0, 1)                                       # continuous tone
    out = np.zeros((h, w, 4), np.uint8)
    for z in set(f.zone.ravel()):
        lo, mid, hi = (np.array(k, float) for k in RAMPS[z][:3])
        at = RAMPS[z][3]
        m = f.zone == z
        x = v[m][:, None]
        col = np.where(x < at, lo + (mid - lo) * (x / at), mid + (hi - mid) * ((x - at) / (1 - at)))
        out[m, :3] = np.clip(np.round(col), 0, 255)
    out[..., 3] = 255
    inside = getattr(f, "inside", None)
    if inside is not None:                                      # his head's own top, darker where the band shades it
        top = s4._vanilla(c, s4.TEX["baby"], s4.box_rect(s4.BABY["head"], "up"))
        ring = edge_ring(f)
        out[1:-1, 1:-1, :3] = top[..., :3]
        out[(ring == 1), :3] = (out[(ring == 1), :3] * 0.62).astype(np.uint8)
    return out


def painted_atlas(kind, model, keys):
    b4.SIZE = s4.SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    every = b5.solids_of(model)
    var = [variant(c.group) for c in model.cubes]
    bounds = br5.bone_bounds(model)
    atlas = Image.new("RGBA", (s4.SIZE, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        _, face, _, _, _, i = key
        solids = [s for s in every if var[s[0]] == var[i]]
        patch = Image.fromarray(paint(kind, model, i, face, w, h, solids, bounds), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def egg_frames(model):
    """The shell's bounds per bone (for the shine and the rim) and where the hatch egg's beak sits."""
    EGG.clear()
    for g in model.groups:
        pts = [c.corners() for c in model.cubes if c.group is g and c.mat in ("egg", "goldegg")]
        if pts:
            p = np.concatenate(pts)
            EGG[g.name] = (p.min(0), p.max(0))
    beak = [c for c in model.cubes if c.name == "hatch_beak"]
    if beak:
        EGG["hatch_beak"] = beak[0].corners().mean(0)


def views(kind, m):
    vs = s4.views(kind, m)
    if kind == "cluck":
        vs.insert(1, {"name": "far", "location": (6.5, 7.5, 2.6), "target": (0, 0, 0.9), "scale": 7.0, "player": True})
        vs.append({"name": "crown", "location": (0.9, 1.4, 2.6), "target": (0, 0.05, 1.45), "scale": 0.9,
                   "player": False})
        vs.append({"name": "legs", "location": (1.6, 2.0, 0.5), "target": (0, 0, 0.3), "scale": 1.1, "player": False})
    if kind == "chick":
        vs.append({"name": "face", "location": (0.5, 1.4, 0.95), "target": (0, -0.1, 0.8), "scale": 0.7,
                   "player": False})
    return vs


def one(kind):
    m, _ = s4.rig(kind)
    poses = s3.pose_table(m, s3.POSES[kind])
    b4.hidden = br4.buried_in_union(m)
    keys = island_keys(m)
    egg_frames(m)
    atlas, positions, height = painted_atlas(kind, m, keys)
    name = s3.RIGS[kind].replace("_rig", "")
    path = OUT / f"{name}.png"
    atlas.save(path)
    grey(atlas).save(OUT / f"{name}_grey.png")
    m.name = name
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s3.HITBOX[kind], list(poses.items()))
    p = OUT / f"{name}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    colours = len({tuple(px) for px in np.array(atlas).reshape(-1, 4) if px[3]})
    return m, bb, path, p, {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [s4.SIZE, height],
                            "colours": colours}


def render(m, bb, path, out, vs, shown=None):
    """Game shading (vanilla's face shade, full bright); `shown` picks which bones to draw."""
    if shown is None:
        return gv.render_game(m, bb, path, out, vs)
    gv.s2.hidden = lambda g: not shown(g)
    try:
        gv.render_game(m, bb, path, out, vs)
    finally:
        gv.s2.hidden = HIDDEN


def main(argv):
    with zipfile.ZipFile(as4.VANILLA) as jar:
        s4.TEX["chicken"] = np.array(Image.open(jar.open(
            "assets/minecraft/textures/entity/chicken/chicken_temperate.png")).convert("RGBA"))
        s4.TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                                  .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    as2.PALETTE.update(s4.ZONES)
    a2.PALETTE = dict(as2.PALETTE)
    a4.GLOWING = ()
    report, made = {}, []
    for kind in ("cluck", "chick", "egg"):
        m, bb, path, p, rep = one(kind)
        report[kind] = rep
        made.append(p)
        if kind == "egg":
            v0 = dict(s4.views("chick", m)[0])
            for top in ("splat", "hatch", "golden"):
                def shown(g, top=top):
                    names = {x.name for x in as2.subtree_up(g)}
                    return top in names if top != "splat" else bool(names & {"splat", "yolk"})
                render(m, bb, path, OUT / "egg", [dict(v0, name=top)], shown)
            render(m, bb, path, OUT / "egg", [dict(v0, name="yolk", location=(1.6, 2.4, 1.6), target=(0, 0, 0),
                                                   scale=2.2)], lambda g: "yolk" in {x.name for x in as2.subtree_up(g)})
            names = ["splat", "hatch", "golden", "yolk"]
            a5.grid([OUT / "egg" / f"{n}.png" for n in names], names, OUT / "egg" / "sheet.png",
                    "The fight eggs, painted (session 5, game shading)", cols=4, tw=470, th=352)
            continue
        vs = views(kind, m)
        render(m, bb, path, OUT / kind, vs)
        if kind == "cluck":                                     # the golden egg it lays, painted with the eggs' brush
            render(m, bb, path, OUT / kind, [{"name": "golden_egg", "location": (1.4, 1.8, 0.9), "target": (0, 0, 0.4),
                                              "scale": 1.5, "player": False}],
                   lambda g: "golden_egg" in {x.name for x in as2.subtree_up(g)} or not HIDDEN(g))
            vs = vs + [{"name": "golden_egg"}]
        title = {"cluck": "The Last Cluck, painted (session 5, game shading)",
                 "chick": "Shell-pants, painted (session 5, game shading)"}[kind]
        labels = [v["name"] + (" (about 8 blocks)" if v["name"] == "far" else "") for v in vs]
        a5.grid([OUT / kind / f"{v['name']}.png" for v in vs], labels, OUT / kind / "sheet.png", title, cols=4,
                tw=470, th=352)
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for p in made:
                    shutil.copyfile(p, folder / p.name)
    (OUT / "paint_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
