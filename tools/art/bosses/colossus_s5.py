"""Corrupted Colossus, session 5: texture painting (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

Paints session 4's layout: the same islands, one atlas. Ramps run from a cool violet dark through the zone's colour to
a warm light. Painting adds form only (the game shades by face direction), with ambient occlusion baked from the real
geometry. Detail sits in 2x2-3x3 clusters, never speckle; metal stays smooth with one highlight band. Every texel is
fully clear or fully opaque.

- **Netherite** (vanilla's block in the colouring): a lit bevel and a groove inside it, one soft highlight band, grime
  pooling low, scuffed edges in broken runs, a few scratches with a shadow under them, the faint horizontal seams of
  vanilla's netherite block, rivets along the big plates' edges.
- **Copper:** polished, with a bevel and a highlight band, going green where verdigris collects (low on a part, in
  clusters). The pipes are ringed every few texels; the dark copper carries more verdigris.
- **The machine:**
  - smooth stone slabs with a repeater's or comparator's channel on top;
  - ribbed observers;
  - grained piston wood and a slime face;
  - a faint grid on the cavity board under its circuit traces.
- **The sculk:** purple-black, with clusters of lighter violet specks, darker in the cores.
- **The glows** are full-bright and shaded from a hot centre outward:
  - the lamp has vanilla's lit frame;
  - the redstone block has its dots;
  - the copper bulb has a ring.
- **Kept from session 4:**
  - the face: vanilla's golem head on the netherite ramp, its nose on the copper ramp;
  - the decals (dust, circuit, cracks, veins, tears), with their glints brightened.

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/colossus_s5.py <client folder> [--server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa: E402
from bosses import coven_s5 as c5, volley_crone_s5 as v5  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3, colossus_s4 as s4  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s5 import Face, band, bevel, form, grime, mottle, paint_wood  # noqa: E402
import bosses.dread_s5 as d5  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s5_paint"
NAME = s4.NAME
noise = v5.noise
mk = c5.make_ramp
Z = s4.ZONES
RAMP = {
    # vanilla golem iron: rusty browns in the dark, warm tan shading, pale iron, cool grey highlights
    "iron": [(78, 60, 50), (120, 98, 84), (160, 136, 118), (182, 160, 142), (198, 176, 158), (210, 188, 170),
             (219, 203, 190), (228, 220, 212), (238, 236, 232)],
    "iron_dark": [(40, 28, 24), (66, 48, 38), (92, 72, 60), (120, 96, 80), (149, 121, 101), (176, 150, 128),
                  (200, 180, 164)],
    "iron_deep": mk((18, 16, 22), Z["iron_deep"], (176, 172, 172), 9),
    "rust": [(70, 36, 22), (110, 58, 32), (146, 82, 46), (176, 110, 66), (200, 140, 92)],
    "stone": mk((40, 40, 50), Z["stone"], (200, 200, 196), 9),
    "wood": mk((40, 24, 22), Z["wood"], (200, 164, 112), 9),
    "stick": mk((36, 22, 18), Z["stick"], (176, 136, 90), 7),
    "slime": mk((30, 70, 30), Z["slime"], (210, 246, 170), 7),
    "board": mk((2, 2, 4), Z["board"], (44, 38, 52), 5),
    # the glows: five steps from the rim to a hot centre
    "redstone": [(110, 8, 6), (170, 16, 10), (226, 34, 26), (255, 96, 72), (255, 190, 170)],
    "eye": [(150, 14, 10), (220, 30, 20), (255, 72, 56), (255, 150, 120), (255, 230, 210)],
    "redblock": [(90, 8, 6), (140, 16, 12), (176, 26, 22), (226, 60, 44), (255, 120, 90)],
    "lamp": [(170, 100, 40), (220, 150, 70), (255, 210, 120), (255, 236, 180), (255, 252, 232)],
}
MID = {k: (len(v) - 1) // 2 for k, v in RAMP.items()}
MID.update(iron=5, iron_dark=4)                     # the zone colour's step on the two iron ramps
GLOWING = s3.GLOWING


def scuff_and_scratch(f):
    for y in range(f.h):
        for x in range(f.w):
            if min(x, y, f.w - 1 - x, f.h - 1 - y) == 0 and noise(f.seed + 5, x, y, 3) > 700:
                f.lv[y, x] += 1
    if f.w * f.h >= 70:
        for _ in range(int(f.rng.integers(0, 3))):
            x, y = int(f.rng.integers(0, f.w)), int(f.rng.integers(0, f.h))
            dx, dy = (1, 1) if f.rng.random() < 0.5 else (1, -1)
            for _ in range(int(f.rng.integers(3, 7))):
                if 0 <= x < f.w and 0 <= y < f.h:
                    f.lv[y, x] += 1
                    if y + 1 < f.h:
                        f.lv[y + 1, x] -= 1
                x += dx
                y += dy if f.rng.random() < 0.7 else 0


def paint_iron(f):
    """Vanilla golem iron, calm: a one-step bevel, one highlight band, grime low, broken scuffs on the edges, a few
    scratches, a plate seam every 8 texels on the big faces, rivets, sparse tan mottling, a rare rust streak."""
    grime(f)
    bevel(f, 1, -1)
    band(f, 0.38, 2.6)
    scuff_and_scratch(f)
    ys = f.p[..., 1]
    if f.w >= 10 and f.h >= 10 and abs(f.n[1]) < 0.6:
        for y in range(1, f.h - 1):
            for x in range(1, f.w - 1):
                if int(ys[y, x]) % 8 == 0:
                    f.lv[y, x] -= 1
    if f.cube.mat == "iron" and f.w >= 12 and f.h >= 10:
        for x in range(3, f.w - 2, 6):
            for y in (2, f.h - 3):
                f.lv[y, x] += 1
                if y + 1 < f.h and x + 1 < f.w:
                    f.lv[y + 1, x + 1] -= 1
    for y in range(f.h):
        for x in range(f.w):
            if noise(f.seed + 21, x, y, 3) > 925:
                f.lv[y, x] -= 1
    if f.cube.mat == "iron" and f.w * f.h >= 120 and abs(f.n[1]) < 0.6 and f.rng.random() < 0.35:
        x, y = int(f.rng.integers(1, f.w - 1)), int(f.rng.integers(0, max(1, f.h // 3)))
        for k in range(int(f.rng.integers(3, 6))):
            if y + k < f.h:
                f.zone[y + k, x] = "rust"
                f.lv[y + k, x] = 2 - (k > 2)
    if f.n[1] < -0.6:
        f.lv -= 1


def paint_netherite(f):
    grime(f)
    bevel(f)
    band(f, 0.38, 2.6)
    scuff_and_scratch(f)
    # vanilla netherite's faint horizontal seams, on the bigger faces
    if f.w >= 8 and f.h >= 8:
        ys = f.p[..., 1]
        for y in range(1, f.h - 1):
            for x in range(1, f.w - 1):
                if int(ys[y, x]) % 6 == 0 and abs(f.n[1]) < 0.6:
                    f.lv[y, x] -= 1
    if f.cube.mat == "iron" and f.w >= 12 and f.h >= 10:
        for x in range(3, f.w - 2, 6):
            for y in (2, f.h - 3):
                f.lv[y, x] += 2
                if y + 1 < f.h and x + 1 < f.w:
                    f.lv[y + 1, x + 1] -= 1
    if f.n[1] < -0.6:
        f.lv -= 1


def paint_copper(f):
    bevel(f, 2, -1)
    band(f, 0.42, 2.2)
    form(f)
    name = f.cube.name
    if name.startswith(("conduit", "leg_pipe", "rib")):
        for y in range(f.h):
            for x in range(f.w):
                if (y if f.long_v else x) % 6 == 0:
                    f.lv[y, x] -= 1                       # the pipe's rings
    # verdigris: clusters, more of them low on the part and on the dark copper
    ys = f.p[..., 1]
    lo, hi = ys.min(), ys.max()
    if name.startswith(("brow", "crest")) or f.w * f.h < 12:
        return                                            # the face's copper stays bright; small parts stay clean
    thr = 820 if f.cube.mat == "copper_dark" else 905
    if not name.startswith(("conduit", "leg_pipe", "rib", "core_post", "clamp")) and "_clamp" not in name:
        thr += 40                                         # the pipes and their clamps carry most of it
    for y in range(f.h):
        for x in range(f.w):
            low = 0 if hi - lo < 2 else (hi - ys[y, x]) / (hi - lo)
            if noise(f.seed + 11, x, y, 2) > thr - 120 * low:
                f.zone[y, x] = "verdigris"
                f.lv[y, x] = MID["verdigris"] + (1 if noise(f.seed + 12, x, y, 1) > 650 else 0) - (1 if f.n[1] < -0.6 else 0)


def paint_stone(f):
    bevel(f, 1, 0)
    mottle(f, 240, 800, 2)
    form(f)
    name = f.cube.name
    if name.startswith(("repeater", "comparator")) and f.n[1] > 0.3:
        if f.w >= f.h:
            f.lv[f.h // 2, 1:-1] -= 2                    # the channel the signal runs in
        else:
            f.lv[1:-1, f.w // 2] -= 2


def paint_observer(f):
    bevel(f, 1, 0)
    for y in range(f.h):
        for x in range(f.w):
            if (y if not f.long_v else x) % 3 == 0:
                f.lv[y, x] -= 1                           # the ribs
    form(f)


def paint_board(f):
    mottle(f, 200, 850, 2)
    for y in range(f.h):
        for x in range(f.w):
            if x % 4 == 0 or y % 4 == 0:
                f.lv[y, x] += 1                           # a faint grid under the traces


def paint_sculk(f):
    mottle(f, 150, 860, 2)
    for y in range(f.h):
        for x in range(f.w):
            r = noise(f.seed + 7, x, y, 2)
            if r > 905:
                f.lv[y, x] += 3                           # the lighter violet specks, in 2x2 clusters
            elif r < 90:
                f.lv[y, x] -= 1
    form(f)


def paint_slime(f):
    for y in range(f.h):
        for x in range(f.w):
            d = max(abs(y - (f.h - 1) / 2) / max(1, f.h / 2), abs(x - (f.w - 1) / 2) / max(1, f.w / 2))
            f.lv[y, x] = 4 if d < 0.4 else (3 if d < 0.8 else 2)
    if f.w >= 3 and f.h >= 3:
        f.lv[1, 1] = 6


def paint_glow(f):
    m = f.cube.mat
    for y in range(f.h):
        for x in range(f.w):
            dy = abs(y - (f.h - 1) / 2) / max(1, f.h / 2)
            dx = abs(x - (f.w - 1) / 2) / max(1, f.w / 2)
            d = max(dx, dy)
            f.lv[y, x] = 4 if d < 0.34 else (3 if d < 0.67 else 2)
            if m == "lamp" and f.w >= 5 and (x in (0, f.w - 1) or y in (0, f.h - 1)):
                f.lv[y, x] = 1                            # the lit lamp's frame
            if m == "redblock" and (x + 2 * y) % 4 == 0:
                f.lv[y, x] = 4                            # the redstone block's dots
            if m == "bulb" and f.w >= 5 and abs(d - 0.75) < 0.2:
                f.lv[y, x] = 1                            # the bulb's ring


BLOCKS = {}                                               # vanilla block textures, set in main


def vanilla_block(mat, w, h):
    """The lamps and redstone blocks wear vanilla's own textures (redstone_lamp_on, redstone_block) at the boss's
    texel size: every other pixel of the 16x16 (a block is 16 units, these parts are about half a block), tiled to the
    face (2026-11-21: the shoulder lamps read flat with a painted gradient)."""
    src = BLOCKS[mat][::2, ::2]
    reps = (int(np.ceil(h / src.shape[0])), int(np.ceil(w / src.shape[1])), 1)
    out = np.tile(src, reps)[:h, :w].copy()
    out[..., 3] = 255
    return out


def paint(model, i, face, w, h, solids):
    cube = model.cubes[i]
    m = cube.mat
    if m in BLOCKS:
        return vanilla_block(m, w, h)
    d5.MID = MID                                          # Face starts every texel on this boss's ramp middles
    f = Face(cube, face, w, h)
    if m in GLOWING:
        paint_glow(f)
    elif m in ("iron", "iron_dark", "iron_deep"):
        paint_iron(f)
    elif m == "stone":
        paint_stone(f)
    elif m in ("wood", "stick"):
        paint_wood(f)
    elif m == "board":
        paint_board(f)
    elif m == "slime":
        paint_slime(f)
    else:
        form(f)
    if m not in GLOWING:
        ao = b5.occlusion(model, i, face, w, h, solids)
        f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            r = RAMP[f.zone[y, x]]
            out[y, x, :3] = r[int(np.clip(f.lv[y, x], 0, len(r) - 1))]
            out[y, x, 3] = 255
    return out


def decal(cube, w, h):
    """Session 4's pattern, its brightest texels lifted a step more (the glints)."""
    arr = s4.paint_decal(cube.mat, cube.name, w, h)
    if cube.mat in ("dust_decal", "tear_decal"):
        node = np.all(arr[..., :3] == s4.DECAL_COLOURS[cube.mat]["node"], axis=2) & (arr[..., 3] == 255)
        arr[node, :3] = (255, 176, 150)
    return arr


def painted_atlas(model, keys):
    b4.SIZE = s4.SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    solids = b5.solids_of(model)
    atlas = Image.new("RGBA", (s4.SIZE, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        _, face, _, _, _, i = key
        cube = model.cubes[i]
        if cube.mat in s4.DECAL_COLOURS:
            atlas.paste(Image.fromarray(decal(cube, w, h), "RGBA"), (x, y))
            continue
        arr = s4.vanilla_patch(cube, face, w, h)
        if arr is None or arr.shape[:2] != (h, w):
            arr = paint(model, i, face, w, h, solids)
        patch = Image.fromarray(arr.astype(np.uint8), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def main(argv):
    for mat, name in (("lamp", "redstone_lamp_on"), ("redblock", "redstone_block")):
        BLOCKS[mat] = np.array(Image.open(Path(argv[0]) / f"assets/minecraft/textures/block/{name}.png").convert("RGBA"))
    s4.GOLEM["skin"] = np.array(Image.open(Path(argv[0]) / "assets/minecraft/textures/entity/iron_golem/iron_golem.png")
                                .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(Z)
    a2.PALETTE = dict(s2.PALETTE)
    a4.ZONES, a4.GLOWING = Z, GLOWING
    m, info = s2.build_rig()
    s3.add_glow_bones(m)
    s3.finish(m)
    hitbox = s2.hitbox_bounds(m)
    poses = s3.pose_table(m, info)
    keys = island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    m.name = NAME
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, hitbox, list(poses.items()))
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    views = s4.views(m)
    views.insert(1, {"name": "far", "location": (11, 15, 5), "target": (0, 0, 2.6), "scale": 30.0, "player": True})
    views = [v for v in views if v["name"] != "front"]
    a4.render(m, bb, path, OUT / "colour", views)
    paths = [OUT / "colour" / f"{v['name']}.png" for v in views]
    labels = [v["name"].replace("_", " ") + (" (about 10 blocks)" if v["name"] == "far" else "") for v in views]
    a5.grid(paths, labels, OUT / "sheet.png", "Corrupted Colossus, painted (session 5)", cols=4, tw=470, th=352)
    print("painted", NAME, atlas.size)


if __name__ == "__main__":
    main(sys.argv[1:])
