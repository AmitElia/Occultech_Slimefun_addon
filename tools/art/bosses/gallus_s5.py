"""Gallus, session 5: texture painting (plan: docs/art/bosses/gallus/overhaul/plan.md).

Paints session 4's layout (the same islands, one atlas per model). Ramps run from a cool violet/blue dark through the
zone's colour to a warm light; form only (the game shades by face direction), ambient occlusion baked from the real
geometry; detail in clusters, never speckle; every texel fully clear or fully opaque. Vanilla's chicken and zombie
pixels (session 4) are untouched.

- The hen: its added detail painted the way vanilla paints a chicken, in 5x5 "vanilla pixels" lined up with the
  world grid so they sit with the real ones: mostly white, a few soft grey pixels, each detail row lit along its top.
  The violet cloth in folds, the saddle leather stitched, steel stirrups, the binding and seal glowing.
- The rooster: red-brown feathers in scalloped rows, the gold mane as long hackle streaks with paler tips, the green
  breast and sickles with a sheen band and darker edges, gilt tips, a scaly yellow leg, the comb and wattles mottled.
- The hollow: blue-black feathers in scalloped rows with a cold violet sheen, ragged ends on the hanging feathers and
  the hole's torn edges, old bone with hairline cracks, the violet fire and eyes glowing.
- The Rider: vanilla's zombie colours on his limbs and shirt, steel with a highlight band and dents, the plume in
  strands, the lance's grain and a banded grip, the banner's cloth.
- The eggs: the plain egg white with clustered speckles (tinted per kind in game); the Hollow Egg near-black with
  violet cracks, and its three faces: the Elder of Ash's two ember eyes and wide mouth, the Archevoker's eye in an
  open gilded palm, the Drowned Elder's one great cyan eye.

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/gallus_s5.py <client folder> [--server]
"""
import json
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa: E402
from bosses import coven_s5 as c5, volley_crone_s2 as v2, volley_crone_s5 as v5  # noqa: E402
from bosses import dread_s5 as d5  # noqa: E402
from bosses import gallus_s2 as s2, gallus_s3 as s3, gallus_s4 as s4  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s5_paint"
noise = v5.noise
mk = c5.make_ramp
Z = s4.ZONES
RAMP = {
    # the hen
    "feather": mk((150, 146, 168), Z["feather"], (255, 253, 244), 9),
    "feather3": mk((132, 128, 150), Z["feather3"], (246, 242, 230), 9),
    "feather2": mk((108, 104, 128), Z["feather2"], (232, 228, 214), 9),
    "beak": mk((110, 60, 30), Z["beak"], (255, 222, 120), 9),
    "leg": mk((104, 58, 30), Z["leg"], (255, 214, 110), 9),
    "wattle": mk((70, 10, 26), Z["wattle"], (255, 110, 90), 9),
    "comb": mk((64, 8, 24), Z["comb"], (250, 100, 84), 9),
    "comb_lit": mk((170, 120, 60), Z["comb_lit"], (255, 252, 220), 9),
    "cloth": mk((14, 8, 24), Z["cloth"], (124, 96, 148), 9),
    "leather": mk((32, 18, 20), Z["leather"], (184, 140, 96), 9),
    "leather_dk": mk((16, 10, 14), Z["leather_dk"], (130, 96, 70), 9),
    "iron": mk((36, 36, 52), Z["iron"], (234, 236, 240), 11),
    "wood": mk((38, 24, 24), Z["wood"], (196, 158, 108), 9),
    "bind": mk((70, 30, 130), Z["bind"], (240, 214, 255), 9),
    "sigil": mk((80, 36, 140), Z["sigil"], (250, 228, 255), 9),
    # the Rider
    "zskin": mk((22, 46, 26), Z["zskin"], (150, 196, 110), 9),
    "zshirt": mk((10, 50, 64), Z["zshirt"], (120, 214, 210), 9),
    "zpants": mk((22, 18, 60), Z["zpants"], (126, 120, 210), 9),
    "zshoe": mk((20, 20, 28), Z["zshoe"], (128, 128, 134), 9),
    "plume": mk((60, 8, 24), Z["plume"], (250, 120, 96), 9),
    "banner": mk((96, 88, 104), Z["banner"], (255, 252, 240), 9),
    # the rooster
    "redbrown": mk((44, 14, 24), Z["redbrown"], (232, 134, 76), 11),
    "hackle_gold": mk((92, 42, 28), Z["hackle_gold"], (255, 230, 140), 11),
    "sickle": mk((4, 14, 22), Z["sickle"], (96, 176, 130), 11),
    "gilt": mk((92, 56, 30), Z["gilt"], (255, 238, 170), 9),
    # the hollow
    "black_f": mk((6, 6, 14), Z["black_f"], (104, 96, 150), 11),
    "black_f2": mk((14, 12, 24), Z["black_f2"], (132, 122, 170), 11),
    "bone": mk((92, 82, 86), Z["bone"], (255, 250, 230), 11),
    "bone_dark": mk((58, 50, 56), Z["bone_dark"], (226, 214, 184), 9),
    "bone_black": mk((10, 8, 16), Z["bone_black"], (140, 128, 140), 9),
    "comb_dark": mk((36, 6, 26), Z["comb_dark"], (240, 120, 160), 9),
    "voidglow": mk((90, 40, 170), Z["voidglow"], (246, 226, 255), 9),
    "void_core": mk((70, 26, 140), Z["void_core"], (236, 206, 255), 9),
    # eggs and the faces
    "egg_white": mk((140, 134, 140), Z["egg_white"], (255, 254, 248), 9),
    "egg_void": mk((4, 2, 10), Z["egg_void"], (96, 80, 130), 9),
    "gold": mk((76, 46, 24), Z["gold"], (255, 230, 150), 9),
    "hollow_eye": mk((20, 90, 110), Z["hollow_eye"], (230, 255, 252), 9),
    "ember": mk((90, 20, 10), (240, 110, 30), (255, 236, 150), 9),
    "eye": mk((4, 4, 8), Z["eye"], (150, 140, 120), 9),
    "socket": mk((2, 2, 6), (30, 26, 36), (90, 80, 100), 9),
    "zface": mk((6, 14, 8), (24, 40, 20), (70, 100, 60), 9),
}
MID = {k: (len(v) - 1) // 2 for k, v in RAMP.items()}
GLOWING = s4.GLOWING
CLEAR = "clear"
RAGGED = ("primary", "secondary", "tear", "tip_", "quill", "covert")


class Face(d5.Face):
    def __init__(self, cube, face, w, h):
        super().__init__(cube, face, w, h)
        self.lv = np.full((h, w), MID.get(cube.mat, 4), int)


def cell_noise(f, x, y, size, seed=0):
    """A noise value per world cell (size units), so neighbouring faces share their "pixels"."""
    px, py, pz = (np.floor(f.p[y, x] / size + 1e-6)).astype(int)
    return zlib.crc32(f"{px},{py},{pz},{seed}".encode()) % 1000


def ragged(f, depth=3):
    """A hanging feather's free end cut into ragged notches (the end farthest from where it attaches)."""
    for k in range(f.w if f.long_v else f.h):
        cut = int(f.rng.integers(0, depth + 1)) if k % 2 == 0 else int(f.rng.integers(0, max(1, depth - 1)))
        for j in range(cut):
            if f.long_v:
                f.zone[f.h - 1 - j, k] = CLEAR
            else:
                f.zone[k, f.w - 1 - j] = CLEAR


# ---- materials ---------------------------------------------------------------------------------------------------------

def paint_vanilla_feather(f):
    """The hen's added detail in vanilla's manner: 5x5 pixels on the world grid, mostly white, a few soft greys, a lit
    top row."""
    for y in range(f.h):
        for x in range(f.w):
            r = cell_noise(f, x, y, 5)
            f.lv[y, x] += -1 if r < 140 else (1 if r > 930 else 0)
    if abs(f.n[1]) < 0.6 and f.h >= 5:
        f.lv[:1, :] += 1
    if f.n[1] < -0.6:
        f.lv -= 2


def paint_vanilla_flat(f):
    for y in range(f.h):
        for x in range(f.w):
            r = cell_noise(f, x, y, 5, 3)
            f.lv[y, x] += -1 if r < 120 else 0
    d5.form(f)


def scallops(f, width=4, period=4):
    """Feathers in overlapping rows, each a rounded tip: the tip's edge darker (lowest in the middle of the feather),
    a lit shaft at its top, every row offset by half a feather."""
    for y in range(f.h):
        for x in range(f.w):
            row = y // period
            u = (x + row * (width // 2)) % width
            v = y % period
            edge = period - 1 - (0 if u in (width // 2 - 1, width // 2) else 1)
            if v == edge:
                f.lv[y, x] -= 1
            elif v > edge:
                f.lv[y, x] -= 1 if v == period - 1 else 0
            elif v == 0 and u in (width // 2 - 1, width // 2):
                f.lv[y, x] += 1


def paint_body_feathers(f, sheen=False):
    if abs(f.n[1]) < 0.6:
        scallops(f)
    else:
        d5.mottle(f, 150, 860, 2)
    if sheen:
        d5.band(f, 0.42, 1.6)
    d5.form(f)
    d5.grime(f)
    if f.cube.name.startswith(RAGGED):
        ragged(f)


def paint_hackle(f):
    """Long hackle feathers: streaks down the face, paler pointed tips along the bottom."""
    for y in range(f.h):
        for x in range(f.w):
            col = x // 2
            r = noise(f.seed, col, 0, 1)
            f.lv[y, x] += 1 if r > 640 else (-1 if r < 280 else 0)
            if abs(f.n[1]) < 0.6 and y >= f.h - 2 and (x + (y == f.h - 1)) % 3 != 0:
                f.lv[y, x] += 2
    if abs(f.n[1]) < 0.6 and f.h >= 4:
        f.lv[0, :] -= 1
    d5.form(f)


def paint_sickle(f):
    """A long tail feather: a lit rachis down its middle, a sheen band, darker edges."""
    for y in range(f.h):
        for x in range(f.w):
            across, n = (x, f.w) if f.long_v else (y, f.h)
            if n >= 3 and across in (0, n - 1):
                f.lv[y, x] -= 1
            elif n >= 3 and across == n // 2:
                f.lv[y, x] += 1
    d5.band(f, 0.5, 2.0)
    d5.form(f)


def paint_scaly(f):
    """A bird's leg: scale rings every two texels, lit on top."""
    for y in range(f.h):
        for x in range(f.w):
            along = y if f.long_v else x
            if along % 2 == 1:
                f.lv[y, x] -= 1
    d5.form(f)


def paint_flesh(f):
    d5.mottle(f, 160, 860, 1)
    d5.form(f)


def paint_egg(f):
    d5.form(f)
    for y in range(f.h):
        for x in range(f.w):
            r = noise(f.seed + 9, x, y, 2)
            if r > 920:
                f.lv[y, x] -= 2
            elif r > 860:
                f.lv[y, x] -= 1


def paint_void_egg(f):
    """Near-black shell with a thin violet crack zigzagging down the front and one side."""
    d5.form(f)
    if f.face != "north" or f.h < 2 or f.w < 6:
        return
    x = int(f.w * (0.62 if f.face == "north" else 0.4))
    for y in range(f.h):
        x = int(np.clip(x + (1 if noise(f.seed + 11, 0, y, 1) > 560 else -1), 1, f.w - 2))
        f.zone[y, x], f.lv[y, x] = "voidglow", 3


FACES_ART = {
    # 8x7 (ash), 6x5 (archevoker), 4x3 (drowned) on the face cubes' fronts: a letter per texel
    "ash": ["........", ".EE..EE.", ".EK..KE.", "........", "........", "MMMMMMMM", "........"],
    "archevoker": ["G.G.G.", "G.G.G.", "GGGGGG", "GWKWGG", ".GGGG."],
    "drowned": ["CCCC", "CWKC", "CCCC"],
}
FACE_ZONES = {"E": ("ember", 5), "K": ("eye", 0), "M": ("ember", 3), "G": ("gold", 5), "W": ("hollow_eye", 7),
              "C": ("hollow_eye", 4),
              ".": None}


def paint_boss_face(f):
    kind = f.cube.group.name.replace("glow_face_", "")
    if f.face != "north":
        f.zone[:, :] = "egg_void"
        f.lv[:, :] = 3
        return
    art = FACES_ART[kind]
    for y in range(f.h):
        for x in range(f.w):
            ch = art[y][x] if y < len(art) and x < len(art[y]) else "."
            z = FACE_ZONES.get(ch)
            if z is None:
                f.zone[y, x], f.lv[y, x] = "egg_void", 2
            else:
                f.zone[y, x], f.lv[y, x] = z


def paint(model, i, face, w, h, solids, key):
    cube = model.cubes[i]
    m = cube.mat
    f = Face(cube, face, w, h)
    name = cube.name
    if cube.group.name.startswith("glow_face_"):
        paint_boss_face(f)
    elif m == "void_core":
        ys = f.p[..., 1]
        t = (ys - ys.min()) / max(1e-6, ys.max() - ys.min())
        for y in range(f.h):
            for x in range(f.w):
                tongue = noise(f.seed, x // 2, 0, 1) / 1000
                f.lv[y, x] = 6 if t[y, x] < 0.25 + 0.5 * tongue else (4 if t[y, x] < 0.6 + 0.3 * tongue else 2)
    elif m in GLOWING:
        d5.paint_glow(f)
    elif key == "hen" and m in ("feather", "feather2", "feather3"):
        paint_vanilla_feather(f)
    elif key == "hen" and m in ("beak", "leg", "wattle", "comb"):
        paint_vanilla_flat(f)
    elif m in ("redbrown",) or (m == "sickle" and name.startswith(("breast", "primaries"))):
        paint_body_feathers(f)
    elif m in ("black_f", "black_f2"):
        paint_body_feathers(f, sheen=True)
    elif m == "hackle_gold":
        paint_hackle(f)
        if name.startswith(RAGGED):
            ragged(f, 2)
    elif m in ("sickle", "gilt"):
        paint_sickle(f)
    elif m in ("leg",):
        paint_scaly(f)
    elif m in ("bone", "bone_dark"):
        if f.h >= 3:
            d5.paint_bone(f)
        else:                                   # a thin bone seen edge-on: no room for a crack
            d5.mottle(f, 70, 950, 3)
            d5.form(f)
    elif m == "bone_black":
        d5.paint_horn(f)
    elif m in ("comb", "comb_dark", "wattle", "zskin"):
        paint_flesh(f)
    elif m in ("cloth", "banner"):
        d5.paint_cloth(f)
    elif m in ("leather", "leather_dk"):
        d5.paint_leather(f)
    elif m == "wood":
        d5.paint_wood(f)
    elif m == "iron":
        d5.paint_iron(f, dents=key == "rider")
    elif m == "plume":
        d5.paint_plume(f)
    elif m == "egg_white":
        paint_egg(f)
    elif m == "egg_void":
        paint_void_egg(f)
    elif m in ("zshirt", "zpants", "zshoe", "beak"):
        d5.mottle(f, 180, 840, 1)
        d5.form(f)
    else:
        d5.form(f)
    if m not in GLOWING and not cube.group.name.startswith("glow_face_"):
        ao = b5.occlusion(model, i, face, w, h, solids)
        f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
    local = v5.texel_points(cube, face, w, h)[0]
    for lo, hi, dm in DECALS.get(key, ()):
        inside = np.all((local >= np.array(lo) - 0.35) & (local <= np.array(hi) + 0.35), axis=-1)
        if inside.any():
            f.zone[inside] = dm
            f.lv[inside] = 2
            ys, xs_ = np.nonzero(inside)
            if dm == "eye":
                f.lv[ys.min(), xs_.min()] = 5                # a catchlight
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            z = f.zone[y, x]
            if z == CLEAR:
                continue
            r = RAMP[z]
            out[y, x, :3] = r[int(np.clip(f.lv[y, x], 0, len(r) - 1))]
            out[y, x, 3] = 255
    return out


DECALS = {}


def collect_decals():
    """The session 2 decal boxes (eyes, the bare skull's socket, the Rider's face) per model, in rest coordinates."""
    egg, hegg = s2.eggs()
    for key, r in {"hen": s2.hen(), "rider": s2.rider(), "rooster": s2.rooster(), "hollow": s2.hollow(),
                   "egg": egg, "hollow_egg": hegg}.items():
        DECALS[key] = [(c.frm, c.to, c.mat) for c in r.m.cubes if id(c) in r.decals]


def painted_atlas(key, model, keys, size):
    b4.SIZE = size
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    solids = b5.solids_of(model)
    atlas = Image.new("RGBA", (size, height), (0, 0, 0, 0))
    for k, (x, y, w, h) in positions.items():
        _, face, _, _, mat, i = k
        arr = s4.vanilla_patch(key, model.cubes[i], face, w, h)
        if arr is None or arr.shape[:2] != (h, w):
            arr = paint(model, i, face, w, h, solids, key)
        else:
            arr = arr.copy()
            solid = arr[..., 3] > 0
            arr[~solid, :3] = Z[mat]
            arr[..., 3] = 255
        patch = Image.fromarray(arr.astype(np.uint8), "RGBA")
        if not (np.array(patch)[..., 3] == 0).any():
            atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def main(argv):
    assets = Path(argv[0]) / "assets/minecraft/textures/entity"
    s4.TEX["chicken"] = np.array(Image.open(assets / "chicken/chicken_temperate.png").convert("RGBA"))
    s4.TEX["zombie"] = np.array(Image.open(assets / "zombie/zombie.png").convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    s2.PALETTE.update(Z)
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a4.ZONES, a4.GLOWING = Z, GLOWING
    collect_decals()
    rigs, tables = s4.finished_rigs()
    made = {}
    for key, r in rigs.items():
        model = r.m
        name = model.name + "_rig"
        keys = s4.d4.island_keys(model)
        atlas, positions, height = painted_atlas(key, model, keys, s4.SIZES[key])
        path = OUT / f"{name}.png"
        atlas.save(path)
        model.name = name
        bb, _ = a4.textured_bbmodel(model, keys, positions, path, s4.SIZES[key], height, r.hitbox,
                                    list(tables[key].items()))
        for grp in bb["groups"]:
            src = next((x for x in model.groups if x.name == grp["name"]), None)
            if src is not None and not src.start_visible:
                grp["visibility"] = False
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--server" in argv and s3.TEST_MODELS.is_dir():
            shutil.copyfile(p, s3.TEST_MODELS / p.name)
        made[key] = (model, bb, atlas)
        print("painted", name)

    hen, rider = rigs["hen"], rigs["rider"]
    for r in rigs.values():
        r.pose({})
    far = {"name": "far", "location": (12, 16, 5), "target": (0, 0, 2.8), "scale": 30.0, "player": True}
    rider.pose(s2.RIDER_SEATED)
    views = [v for v in s4.bird_views(4.6, hen.m, "head") if v["name"] != "front"]
    views.insert(1, far)
    s4.textured_render([(made["hen"][0], made["hen"][1], made["hen"][2], np.eye(4)),
                        (made["rider"][0], made["rider"][1], made["rider"][2], s2.seat_matrix(hen))],
                       OUT / "hen", views)
    rider.pose({})
    rv = [{"name": "hero", "location": (3.5, 4.5, 2.2), "target": (0, 0, 0.9), "scale": 3.2, "player": True},
          {"name": "front", "location": (0, 8, 0.9), "target": (0, 0, 0.9), "scale": 2.4, "player": False},
          {"name": "back", "location": (-3, -6, 2), "target": (0, 0, 0.9), "scale": 3.0, "player": False},
          s4.head_view("head", s4.centre_of(rider.m, "head"), (0.8, 2.4, 0.3), 1.2)]
    s4.textured_render([(made["rider"][0], made["rider"][1], made["rider"][2], np.eye(4))], OUT / "rider", rv)
    views = [v for v in s4.bird_views(5.6, rigs["rooster"].m, "head") if v["name"] != "front"]
    views.insert(1, dict(far, target=(0, 0, 3.2)))
    s4.textured_render([(made["rooster"][0], made["rooster"][1], made["rooster"][2], np.eye(4))], OUT / "rooster", views)
    up = np.eye(4)
    up[1, 3] = 24
    hv = [{"name": "hero", "location": (11, 14, 8), "target": (0, 0, 4.0), "scale": 11, "player": True},
          dict(far, target=(0, 0, 4.0)),
          {"name": "side", "location": (18, 0, 4.2), "target": (0, 0, 4.2), "scale": 8.5, "player": False},
          {"name": "back", "location": (-10, -14, 8), "target": (0, 0, 4.0), "scale": 10.5, "player": False},
          {"name": "below", "location": (-5, 9, 0.5), "target": (0, 0, 4.0), "scale": 10.5, "player": False},
          s4.head_view("head", s4.centre_of(rigs["hollow"].m, "skull") + np.array([0, 24, 0]), (2.0, 4.0, 0.6), 2.6),
          s4.head_view("ribs", s4.centre_of(rigs["hollow"].m, "rib_2_side") + np.array([0, 24, 0]), (5.0, 0.6, 0.8),
                       3.4)]
    s4.textured_render([(made["hollow"][0], made["hollow"][1], made["hollow"][2], up)], OUT / "hollow", hv)
    eggs = []
    for k, face in enumerate(("ash", "archevoker", "drowned")):
        rigs["hollow_egg"].pose({"_show": (f"glow_face_{face}",)})
        right = np.eye(4)
        right[0, 3] = 20 + 22 * k
        eggs.append((made["hollow_egg"][0], made["hollow_egg"][1], made["hollow_egg"][2], right.copy()))
        # each render pass reads visibility at call time: render the three faces separately, side by side
        s4.textured_render([(made["egg"][0], made["egg"][1], made["egg"][2], np.eye(4)),
                            (made["hollow_egg"][0], made["hollow_egg"][1], made["hollow_egg"][2], np.eye(4) @ T(20))],
                           OUT / "eggs" / face,
                           [{"name": "front", "location": (0.6, 6, 0.7), "target": (0.6, 0, 0.6), "scale": 2.6,
                             "player": False}])
    rigs["hollow_egg"].pose({})
    sheets = [("hen", "the hen (phase 1) with the Rider"), ("rider", "the Rider"), ("rooster", "the rooster (phase 2)"),
              ("hollow", "the hollow (phase 3)")]
    for key, title in sheets:
        paths = sorted((OUT / key).glob("*.png"))
        paths = [p for p in paths if p.stem != "texture"]
        labels = [p.stem.replace("_", " ") + (" (about 10 blocks)" if p.stem == "far" else "") for p in paths]
        a5.grid(paths, labels, OUT / f"sheet_{key}.png", f"Gallus: {title}, painted (session 5)", cols=4, tw=470,
                th=352)
    paths = [OUT / "eggs" / f / "front.png" for f in ("ash", "archevoker", "drowned")]
    a5.grid(paths, ["the plain egg and the Elder of Ash's", "the Archevoker's", "the Drowned Elder's"],
            OUT / "sheet_eggs.png", "Gallus: the eggs, painted (session 5)", cols=3, tw=470, th=352)


def T(dx):
    m = np.eye(4)
    m[0, 3] = dx
    return m


if __name__ == "__main__":
    main(sys.argv[1:])
