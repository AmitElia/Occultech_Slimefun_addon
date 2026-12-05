"""Gallus restart, session 5: texture painting (docs/art/bosses/gallus/overhaul/restart/).

Paints session 4's layout (gallus_r4.py: the same islands, one atlas per model). The rules from the brief: ramps shift
in hue (a cool dark through the zone's colour to a warm light), form only (the game shades by face direction), ambient
occlusion baked from the real geometry, detail in clusters that follow the form, no noise, no banding, every texel
fully clear or fully opaque.

- **Feather planes are cut to shape** in their alpha. Each knows where its feather starts, which way it runs, and how
  long and wide it is (gallus_r2.feather, sickle_arc):
  - the body piece narrows into the tip piece, and the tip comes to a point;
  - a lit shaft runs down the middle with darker vane edges;
  - the base is darker and the end lighter;
  - one or two splits in the vane, at random.
  On the hollow the edges are ragged, and the snapped sickles end in a broken edge.
- **Body feathers are clusters in world space,** laid along the way the feathers lie:
  - back and down the body;
  - down the neck and the thighs;
  - back along the wing.
  Each cluster is a feather tip with a dark crescent under it and a lit fleck above. About half the cells hold one, so
  there are no rows. Clusters run on across faces.
- **The rooster** has a red-brown back, a green-black breast and belly, a gold mane with darker bases, bottle-green
  sickles going teal along the shaft with gilt points, and yellow legs with staggered scales.
- **The hollow** has blue-black feathers with a violet sheen, ragged and torn, and old bone. The ribs' inner faces
  are lit violet by the fire.
- **The hen** keeps vanilla's pixels. Its added parts are painted in vanilla's manner (session 5 of the first
  attempt), and its feather planes are cut in 5-texel steps along their length, so they match vanilla's grid.
- **The Rider and the eggs** use the first attempt's painters (gallus_s5.py). The Rider is unchanged; the plain egg's
  new shell takes the same speckles and the Hollow Egg the same three boss faces. The Hollow Egg's crack is new: one
  continuous jagged line up the front across all its sections, with a short branch, not one crack per section.

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/gallus_r5.py <client folder> [--server]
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
from bosses import volley_crone_s2 as v2, volley_crone_s5 as v5, dread_s5 as d5, dread_s4 as d4  # noqa: E402
from bosses import gallus_s2 as s2, gallus_s4 as s4, gallus_s5 as s5  # noqa: E402
from bosses import gallus_r2 as r2, gallus_r3 as r3, gallus_r4 as r4  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/restart/s5_paint"
mk = s5.mk
Z = r4.ZONES
s5.RAMP.update({
    "black_f": mk((6, 6, 16), Z["black_f"], (112, 100, 168), 11),
    "black_f2": mk((14, 12, 26), Z["black_f2"], (150, 136, 192), 11),
    "comb_dark": mk((40, 6, 30), Z["comb_dark"], (252, 140, 182), 9),
    "cavity": mk((2, 0, 4), Z["cavity"], (64, 30, 96), 9),
    "earlobe": mk((120, 112, 124), Z["earlobe"], (255, 255, 248), 9),
    "bone_violet": mk((70, 40, 112), (196, 160, 236), (250, 236, 255), 11),
    "breast": mk((4, 10, 16), (28, 44, 40), (90, 140, 112), 11),
    "redbrown": mk((44, 12, 26), Z["redbrown"], (236, 138, 74), 11),
    "hackle_gold": mk((110, 40, 26), Z["hackle_gold"], (255, 234, 146), 11),
    "sickle": mk((4, 12, 24), Z["sickle"], (84, 186, 160), 11),
})
s5.MID = {k: (len(v) - 1) // 2 for k, v in s5.RAMP.items()}
RAMP, MID, CLEAR = s5.RAMP, s5.MID, s5.CLEAR
BIRD_FEATHERS = ("redbrown", "hackle_gold", "black_f", "black_f2", "breast")


def h32(*parts):
    return zlib.crc32("/".join(map(str, parts)).encode())


# ==== feather planes ===================================================================================================

def paint_feather(f, key, hollow):
    """A cut-out feather on a plane's face: its shape from the feather's own base, direction and size."""
    fe = f.cube.fe
    base, d, L, W = fe["base"], np.asarray(fe["d"], float), fe["L"], fe["W"]
    role = fe["role"]
    v = f.p - base
    along = v @ d
    across = np.linalg.norm(v - along[..., None] * d, axis=-1)
    if key == "hen":                                     # vanilla's grid: the shape steps every 5 texels
        along = (np.floor(along / 5) + 0.5) * 5
    t = along / L
    if role == "body":
        hw = np.where(t < 0.46, W / 2, W / 2 - (W / 4) * np.clip((t - 0.46) / 0.18, 0, 1))
    elif role == "tip":
        Wf = W * 2
        hw = (Wf / 4) * np.clip(1 - (t - 0.64) / 0.36, 0, 1) ** 0.75 + 0.35
    elif role == "point":
        hw = (W / 2) * np.clip(1 - t, 0, 1) ** 0.75 + 0.35
    else:
        hw = np.full_like(t, W / 2)
    seed = h32(f.cube.name)
    if hollow:                                           # ragged: runs of the edge bitten away
        bite = np.array([[(h32(seed, int(a // 2), int(np.sign(c))) % 7) for a, c in zip(ra, rc)]
                         for ra, rc in zip(along, (v @ np.cross(d, f.n)))])
        hw = hw - np.where(bite == 0, 1.6, np.where(bite == 1, 0.9, 0.0))
        if role == "broken":
            hw = np.where(t > 0.55 + 0.3 * ((np.floor(across) + seed) % 3) / 3, -1, hw)
    shape = across <= hw - 0.15
    f.zone[~shape] = CLEAR
    # shading: a lit shaft, darker vane edges, darker at the base, lighter toward the end
    if key == "hen":
        s5.paint_vanilla_feather(f)
        return
    f.lv[across < 0.6] += 0 if hollow else 1
    f.lv[(across > hw - 1.3) & shape] -= 1
    whole_t = t if role in ("body", "tip", "point") else None
    if whole_t is not None:
        f.lv[whole_t < 0.18] -= 1
        f.lv[whole_t > 0.8] += 1
    # one or two splits in the vane: a short dark line from the edge, slanting toward the tip
    for k in range(1 + seed % 2):
        at = (0.25 + 0.5 * ((seed >> (4 + k * 5)) % 16) / 16) * L
        side = 1 if (seed >> (9 + k)) & 1 else -1
        sd = (v @ np.cross(d, f.n)) * side
        split = (sd > 0.6) & (np.abs((along - at) - (sd - hw) * 0.8) < 0.55)
        f.lv[split & shape] -= 1 if not hollow else 2
        if hollow:
            f.zone[split & (sd > hw - 2.2)] = CLEAR
    if f.n[1] < -0.3:
        f.lv -= 1


# ==== body feathers: clusters in world space ===========================================================================

def flow_of(cube):
    """The way the feathers lie on this part, in the world: back and down the body, down the neck and thighs, back
    along the wing."""
    R = cube.group.world_matrix()[:3, :3]
    g = cube.group.name
    if g.startswith(("neck", "thigh", "hackle")):
        return -R[:, 1]
    if g.startswith("wing"):
        return R[:, 2] if not g.endswith(("_fore", "_tip")) and "wing" in cube.name else R[:, 2]
    v = R @ np.array([0, -0.35, 1.0])
    return v / np.linalg.norm(v)


def paint_clusters(f, P=5, Wc=4, chance=55, streak=False):
    flow = flow_of(f.cube)
    cross = np.cross(flow, f.n)
    if np.linalg.norm(cross) < 0.3:                      # a face looking along the flow: an end cap
        d5.mottle(f, 160, 860, 2)
        return
    cross /= np.linalg.norm(cross)
    s = f.p @ flow
    c = f.p @ cross
    row = np.floor(s / P)
    colf = (c + row * Wc / 2) / Wc
    col = np.floor(colf)
    u = colf - col
    vv = s / P - row
    seed = h32(f.cube.group.name, f.cube.mat)
    for y in range(f.h):
        for x in range(f.w):
            if h32(seed, int(row[y, x]), int(col[y, x])) % 100 >= chance:
                continue
            uu, w_ = u[y, x], vv[y, x]
            if streak:                                   # long hackles: a lit shaft and a pale point at the bottom
                if abs(uu - 0.5) < 0.2:
                    f.lv[y, x] += 1
                if w_ > 0.8 and abs(uu - 0.5) < 0.35 * (1 - (w_ - 0.8) / 0.2) + 0.1:
                    f.lv[y, x] += 1
                elif w_ < 0.12:
                    f.lv[y, x] -= 1
                continue
            if w_ > 0.68 and abs(uu - 0.5) < 0.5 * (1 - (w_ - 0.68) / 0.32) + 0.06:
                f.lv[y, x] -= 1                          # the crescent of shadow under a feather's tip
            elif w_ < 0.22 and abs(uu - 0.5) < 0.16:
                f.lv[y, x] += 1                          # a lit fleck high on the feather


def paint_scales(f):
    """A bird's shank: staggered scales, each with a darker lower edge and a lit top."""
    R = f.cube.group.world_matrix()[:3, :3]
    up = R[:, 1]
    s = f.p @ up
    cross = np.cross(up, f.n)
    c = f.p @ (cross / (np.linalg.norm(cross) + 1e-9))
    row = np.floor(s / 2.5)
    u = ((c + row * 1.5) / 3) % 1
    vv = s / 2.5 - row
    f.lv[(vv < 0.3) & (np.abs(u - 0.5) < 0.4)] -= 1
    f.lv[(vv > 0.75) & (np.abs(u - 0.5) < 0.2)] += 1


# ==== the dispatch =====================================================================================================

def face_parts(cube, face, w, h, hollow):
    """The painted face on the head's sides (session 4's bird_face): a part name per texel, or None."""
    _, _, n = cube.name.partition(".")
    if face not in ("east", "west") or cube.group.name != "h_head":
        return None
    if n == "skull":
        parts = [("cavity", (-4.5, -2.5), (0, 2))]
        half, top = 5.5, 4.0
    elif n in ("head", "head_left") and not (n == "head_left" and face != "west"):
        C = r2.BLACK if hollow else r2.COLOURS
        parts = [(C["wattle"], (-6, 0), (-3, 2)), ("earlobe", (-0.5, 2.5), (-5, -2)), ("eye", (-4.5, -2.5), (0, 2))]
        half, top = 6, 5.0
    else:
        return None
    out = np.full((h, w), None, object)
    z0 = half if face == "east" else -half
    for u in range(w):
        z = z0 - (u + 0.5) if face == "east" else z0 + (u + 0.5)
        for v in range(h):
            y = top - (v + 0.5)
            for part, (za, zb), (ya, yb) in parts:
                if za <= z <= zb and ya <= y <= yb:
                    out[v, u] = part
    return out


def core_centre(model):
    pts = [c.corners().mean(0) for c in model.cubes if c.group.name == "glow_core"]
    return np.mean(pts, axis=0) if pts else None


def paint_bird(model, i, face, w, h, solids, key, core):
    cube = model.cubes[i]
    m = cube.mat
    hollow = key == "hollow"
    if m in s4.GLOWING or (key == "hen" and not hasattr(cube, "fe")):
        return s5.paint(model, i, face, w, h, solids, key)
    f = s5.Face(cube, face, w, h)
    if hasattr(cube, "fe"):
        paint_feather(f, key, hollow)
    elif m in BIRD_FEATHERS:
        if key == "rooster" and m == "redbrown" and cube.group.name == "base":
            R = cube.group.world_matrix()
            q = (np.linalg.inv(R) @ np.c_[f.p.reshape(-1, 3), np.ones(w * h)].T).T[:, :3].reshape(h, w, 3)
            belly = q[..., 1] < 36 - 0.18 * (q[..., 2] - 4)   # the breast and belly, low and to the front
            f.zone[belly] = "breast"
        paint_clusters(f, P=7 if m == "hackle_gold" else 5, Wc=3 if m == "hackle_gold" else 4,
                       streak=m == "hackle_gold", chance=70 if m == "hackle_gold" else 55)
        if hollow:
            d5.band(f, 0.42, 1.6)                        # a cold violet sheen
        d5.form(f)
    elif m == "leg":
        paint_scales(f)
        d5.form(f)
    elif m in ("bone", "bone_dark"):
        if f.h >= 3 and f.w >= 3:
            d5.paint_bone(f)
        else:
            d5.mottle(f, 70, 950, 3)
            d5.form(f)
        if core is not None and ".rib_" in cube.name:
            to_core = core - f.p
            facing = (to_core @ f.n) > 0
            f.zone[facing] = "bone_violet"
    elif m in ("beak", "bone_black"):
        d5.paint_horn(f)
    elif m in ("comb", "comb_dark", "wattle"):
        d5.mottle(f, 170, 850, 2)
        d5.form(f)
    elif m == "cavity":
        d5.mottle(f, 200, 800, 3)
    else:
        d5.form(f)
    parts = face_parts(cube, face, w, h, hollow)
    if parts is not None:
        for (y, x), p in np.ndenumerate(parts):
            if p is not None:
                f.zone[y, x] = p
                f.lv[y, x] = MID[p] + (2 if p == "eye" and (x, y) == (0, 0) else 0)
        eye = np.argwhere(parts == "eye")
        if len(eye):
            y0, x0 = eye.min(0)
            f.lv[y0, x0 if face == "west" else eye[:, 1].max()] = MID["eye"] + 4     # a catchlight
    if m not in s4.GLOWING:
        ao = b5.occlusion(model, i, face, w, h, solids)
        f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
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


def crack_x(y):
    """Where the Hollow Egg's one crack crosses height y (model units): a jagged line up the front."""
    return 1.5 + np.round(1.6 * np.sin(y * 0.75) + 0.8 * np.sin(y * 2.3))


def paint_void_egg(model, i, face, w, h, solids):
    """Near-black shell, one continuous violet crack up the front with a short branch, lit at the top."""
    f = s5.Face(model.cubes[i], face, w, h)
    d5.form(f)
    if f.n[2] < -0.5:
        x, y = f.p[..., 0], f.p[..., 1]
        main = (np.abs(x - crack_x(y)) < 0.6) & (y > 2) & (y < 21)
        branch = (np.abs(x - (crack_x(9) - (y - 9) * 0.9)) < 0.6) & (y > 9) & (y < 14)
        f.zone[main | branch], f.lv[main | branch] = "voidglow", 3
    out = np.zeros((h, w, 4), np.uint8)
    for (yy, xx), z in np.ndenumerate(f.zone):
        r = RAMP[z]
        out[yy, xx, :3] = r[int(np.clip(f.lv[yy, xx], 0, len(r) - 1))]
        out[yy, xx, 3] = 255
    return out


def painted_atlas(key, model, keys, size):
    b4.SIZE = size
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    solids = b5.solids_of(model)
    core = core_centre(model)
    atlas = Image.new("RGBA", (size, height), (0, 0, 0, 0))
    for k, (x, y, w, h) in positions.items():
        _, face, _, _, mat, i = k
        cube = model.cubes[i]
        arr = None
        if key in ("hen", "rider"):
            arr = r4.vanilla_patch(key, cube, face, w, h)
        if arr is None or arr.shape[:2] != (h, w):
            if key in ("hen", "rooster", "hollow"):
                arr = paint_bird(model, i, face, w, h, solids, key, core)
            elif cube.mat == "egg_void" and not cube.group.name.startswith("glow_face_"):
                arr = paint_void_egg(model, i, face, w, h, solids)
            else:
                arr = s5.paint(model, i, face, w, h, solids, key)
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
    s4.ZONES = Z
    s2.PALETTE.update(Z)
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a4.ZONES, a4.GLOWING = Z, s4.GLOWING
    s5.DECALS["rider"] = [(c.frm, c.to, c.mat) for c in (lambda r: [c for c in r.m.cubes if id(c) in r.decals])(
        s2.rider())]
    rigs, tables = r4.finished_rigs()
    made = {}
    for key, r in rigs.items():
        model = r.m
        name = model.name + "_rig"
        keys = d4.island_keys(model)
        atlas, positions, height = painted_atlas(key, model, keys, r4.SIZES[key])
        path = OUT / f"{name}.png"
        atlas.save(path)
        model.name = name
        bb, _ = a4.textured_bbmodel(model, keys, positions, path, r4.SIZES[key], height, r.hitbox,
                                    list(tables[key].items()))
        for grp in bb["groups"]:
            src = next((x for x in model.groups if x.name == grp["name"]), None)
            if src is not None and not src.start_visible:
                grp["visibility"] = False
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--server" in argv and r3.TEST_MODELS.is_dir():
            shutil.copyfile(p, r3.TEST_MODELS / p.name)
        made[key] = (model, bb, atlas)
        print("painted", name, atlas.size)

    hen, rider = rigs["hen"], rigs["rider"]
    for r in rigs.values():
        r.pose({})
    far = {"name": "far", "location": (12, 16, 5), "target": (0, 0, 2.8), "scale": 30.0, "player": True}
    rider.pose(s2.RIDER_SEATED)
    views = [v for v in r4.bird_views(5.3, hen.m, "h_head.head") if v["name"] != "front"]
    views.insert(1, far)
    s4.textured_render([(made["hen"][0], made["hen"][1], made["hen"][2], np.eye(4)),
                        (made["rider"][0], made["rider"][1], made["rider"][2], s2.seat_matrix(hen))],
                       OUT / "hen", views)
    rider.pose({})
    views = [v for v in r4.bird_views(6.3, rigs["rooster"].m, "h_head.head") if v["name"] != "front"]
    views.insert(1, dict(far, target=(0, 0, 3.2)))
    views.append(s4.head_view("tail", s4.centre_of(rigs["rooster"].m, "sickle_left_0.a_2"), (-3.0, 4.0, 0.6), 4.2))
    s4.textured_render([(made["rooster"][0], made["rooster"][1], made["rooster"][2], np.eye(4))], OUT / "rooster",
                       views)
    hv = [v for v in r4.bird_views(5.2, rigs["hollow"].m, "h_head.skull", lift=1.1, wide=1.5) if v["name"] != "front"]
    hv.insert(1, dict(far, target=(0, 0, 4.0)))
    hv.append({"name": "below", "location": (-5, 9, 0.5), "target": (0, 0, 4.0), "scale": 13, "player": False})
    hv.append(s4.head_view("ribs", s4.centre_of(rigs["hollow"].m, "base.rib_2_1"), (5.0, 0.6, 0.8), 3.4))
    s4.textured_render([(made["hollow"][0], made["hollow"][1], made["hollow"][2], np.eye(4))], OUT / "hollow", hv)
    for k, face in enumerate(("ash", "archevoker", "drowned")):
        rigs["hollow_egg"].pose({"_show": (f"glow_face_{face}",)})
        s4.textured_render([(made["egg"][0], made["egg"][1], made["egg"][2], np.eye(4)),
                            (made["hollow_egg"][0], made["hollow_egg"][1], made["hollow_egg"][2], s5.T(20))],
                           OUT / "eggs" / face,
                           [{"name": "front", "location": (0.6, 6, 0.7), "target": (0.6, 0, 0.6), "scale": 2.6,
                             "player": False}])
    rigs["hollow_egg"].pose({})
    for key, title in (("hen", "the hen (phase 1) with the Rider"), ("rooster", "the rooster (phase 2)"),
                       ("hollow", "the hollow (phase 3)")):
        paths = [p for p in sorted((OUT / key).glob("*.png")) if p.stem != "texture"]
        labels = [p.stem.replace("_", " ") + (" (about 10 blocks)" if p.stem == "far" else "") for p in paths]
        a5.grid(paths, labels, OUT / f"sheet_{key}.png", f"Gallus restart: {title}, painted (session 5)", cols=4,
                tw=470, th=352)
    paths = [OUT / "eggs" / f / "front.png" for f in ("ash", "archevoker", "drowned")]
    a5.grid(paths, ["the plain egg and the Elder of Ash's", "the Archevoker's", "the Drowned Elder's"],
            OUT / "sheet_eggs.png", "Gallus restart: the eggs, painted (session 5)", cols=3, tw=470, th=352)


if __name__ == "__main__":
    main(sys.argv[1:])
