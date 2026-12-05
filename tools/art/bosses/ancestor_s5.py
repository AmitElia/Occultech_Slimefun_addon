"""Gallus, the Ancestor (model 1 of 4), session 5: texture painting (plan: docs/art/bosses/gallus/ancestor/plan.md).

On session 4's layout (the same islands, the same atlas size), every flat zone painted:
- ramps run from a cool dark through each zone's colour to a warm light, in close steps;
- form only (the game shades by face direction): sky faces a step lighter, undersides darker, ambient occlusion baked
  from the real geometry where parts meet;
- detail comes in 2x2 or bigger clusters, sized to read at combat distance;
- per material:
  - feather: the plumage drawn as rows of overlapping scalloped feathers in world space, so the rows run on across
    neighbouring cubes, the tips hanging down and back;
  - feather planes (hackle, fans, trousers, crest): a lit quill down the middle, darker edges;
  - skin: the bare dinosaur parts in pebbly scales, with cartoon dino stripes across them, a paler underside;
  - leg: the feet in scutes, vanilla chicken orange;
  - sickle: the rooster tail green-black with a teal-to-violet sheen along each feather;
  - shell: the amber eggshell hat, cracked, speckled, with a pale inner face under its rim;
  - pelt: the Rider's tunic and the saddle as a leopard skin (a caveman classic), fur strokes on the hair;
  - amber: the fossil egg, glassy amber with darker swirls and a glint band;
- kept from session 4: the vanilla chicken face at 6x and the baby zombie face and body at 3x.

Run from tools/art: python bosses/ancestor_s5.py [--server]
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
from bosskit.bbmodel import Model  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa: E402
from bosses import coven_s5 as c5, volley_crone_s5 as v5, volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as s2, ancestor_s3 as s3, ancestor_s4 as s4  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s5 import Face, band, bevel, form, grime, mottle, paint_wood  # noqa: E402
import bosses.dread_s5 as d5  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s5_paint"
NAME = s4.NAME
EGG = s4.EGG
noise = v5.noise
mk = c5.make_ramp
Z = s4.ZONES
RAMP = {
    "feather": mk((120, 124, 146), Z["feather"], (255, 253, 244), 9),
    "feather_tip": mk((104, 106, 126), Z["feather_tip"], (236, 234, 226), 9),
    "belly": mk((120, 96, 92), Z["belly"], (242, 228, 192), 9),
    "skin": mk((66, 38, 46), Z["skin"], (232, 186, 122), 9),
    "leg": mk((128, 66, 30), Z["leg"], (255, 232, 144), 9),
    "claw": mk((18, 14, 20), Z["claw"], (148, 134, 120), 9),
    "beak": mk((128, 66, 30), Z["beak"], (255, 232, 144), 9),
    "wattle": mk((80, 8, 20), Z["wattle"], (255, 120, 100), 9),
    "comb": mk((86, 8, 24), Z["comb"], (255, 124, 104), 9),
    # green-black with a sheen that turns from teal to violet toward the light
    "sickle": [(8, 10, 18), (16, 24, 30), (24, 36, 40), (32, 46, 48), (40, 56, 52), (48, 80, 76), (60, 108, 104),
               (84, 118, 152), (124, 112, 184)],
    "sickle2": [(12, 18, 26), (28, 40, 44), (44, 64, 64), (56, 82, 78), (70, 98, 90), (82, 124, 116),
                (98, 146, 150), (124, 140, 196), (160, 150, 220)],
    "shell": mk((128, 92, 76), Z["shell"], (255, 240, 214), 9),
    "shell_dk": mk((96, 66, 50), Z["shell_dk"], (236, 206, 166), 9),
    "spot": mk((60, 34, 26), (132, 92, 66), (170, 124, 92), 9),
    "shell_in": mk((150, 120, 90), (246, 236, 212), (255, 252, 242), 9),
    "zskin": mk((30, 58, 26), Z["zskin"], (150, 200, 118), 9),
    "pelt": mk((72, 36, 20), Z["pelt"], (248, 216, 152), 9),
    "pelt_dark": mk((22, 12, 12), Z["pelt_dark"], (150, 108, 78), 9),
    "bone": mk((108, 98, 96), Z["bone"], (255, 252, 240), 9),
    "vine": mk((18, 38, 16), Z["vine"], (162, 202, 112), 9),
    "wood": mk((38, 22, 18), Z["wood"], (190, 150, 100), 9),
    "sign": mk((118, 88, 60), Z["sign"], (252, 240, 206), 9),
    "amber": mk((88, 28, 10), Z["amber"], (255, 224, 124), 9),
    "amber_dk": mk((48, 18, 8), Z["amber_dk"], (232, 162, 72), 9),
}
d5.MID = {k: (len(v) - 1) // 2 for k, v in RAMP.items()}


def _uv_axes(f):
    """World coordinates per texel for a pattern that runs on across cubes: (along, across), where `along` runs down
    the body (the way feathers hang and scales lie) and `across` sideways on the face."""
    p, n = f.p, f.n
    if abs(n[1]) > 0.7:                       # top and bottom faces: rows run from the front back
        return p[..., 2], p[..., 0]
    across = p[..., 2] if abs(n[0]) > abs(n[2]) else p[..., 0]
    return -p[..., 1] + 0.35 * p[..., 2], across


def is_plane(c):
    return min(np.array(c.to) - np.array(c.frm)) <= 1.01


# ==== painters ==========================================================================================================

def paint_plumage(f, W=10, H=7):
    """Clean cartoon plumage: mostly calm white, with a scattering of big feathers drawn in world space (so they run on
    across cubes), each a darker U along its lower edge and a lit patch high on its vane; alternate rows offset by half
    a feather, and only about a third of the feathers drawn, so the white stays clean."""
    along, across = _uv_axes(f)
    for y in range(f.h):
        for x in range(f.w):
            a, c = along[y, x], across[y, x]
            row = int(np.floor(a / H))
            r = a - row * H
            cs = c + (W / 2 if row % 2 else 0)
            col = int(np.floor(cs / W))
            if noise(4242, col, row, 1) < 640:
                continue
            cc = cs - col * W
            mid = abs(cc - W / 2)
            if r > H - 1.5 - (1.2 if mid > W / 2 - 2 else 0) and mid < W / 2 - 0.5:
                f.lv[y, x] -= 1
            elif r < 2 and mid < 2:
                f.lv[y, x] += 1
    grime(f)
    form(f)


def paint_vane(f):
    """A feather plane: a lit quill down its long axis, the edges a step darker, barbs suggested every third texel."""
    if f.w < 3 or f.h < 3:
        form(f)
        return
    long_v = f.h >= f.w
    for y in range(f.h):
        for x in range(f.w):
            across, along, span = (x, y, f.w) if long_v else (y, x, f.h)
            if across == span // 2:
                f.lv[y, x] += 2
            elif across in (0, span - 1):
                f.lv[y, x] -= 1
            elif (along + abs(across - span // 2)) % 3 == 0:
                f.lv[y, x] -= 1
    form(f)


def paint_scales(f):
    """Bare dinosaur skin: pebbly scales (a lit top-left and a dark bottom-right per 3x3 scale, rows offset), broad
    cartoon stripes across, a paler belly side."""
    along, across = _uv_axes(f)
    for y in range(f.h):
        for x in range(f.w):
            a, c = along[y, x], across[y, x]
            row = int(np.floor(a / 3))
            r = a - row * 3
            cc = (c + (1.5 if row % 2 else 0)) % 3
            if r < 1 and cc < 1.2:
                f.lv[y, x] += 1
            elif r >= 2 and cc >= 1.8:
                f.lv[y, x] -= 1
    p = f.p
    stripe = (np.floor((p[..., 2] * 0.8 - p[..., 1] * 0.6) / 9).astype(int) % 2 == 0)
    if abs(f.n[1]) < 0.7 or f.n[1] > 0:
        f.lv -= stripe.astype(int) * 2
    if f.n[1] < -0.6:
        f.zone[:] = "belly"
        f.lv += 1
    grime(f)
    form(f)


def paint_scutes(f):
    """Bird feet: scute bands every third texel along the toe or the shank, a lit edge on each."""
    long_v = f.h >= f.w
    for y in range(f.h):
        for x in range(f.w):
            along = y if long_v else x
            if along % 3 == 2:
                f.lv[y, x] -= 1
            elif along % 3 == 0:
                f.lv[y, x] += 1
    form(f)


def paint_claw(f):
    bevel(f, 1, 0)
    long_v = f.h >= f.w
    for y in range(f.h):
        for x in range(f.w):
            along = (y / max(1, f.h - 1)) if long_v else (x / max(1, f.w - 1))
            f.lv[y, x] += 1 if along < 0.3 else 0
    form(f)


def paint_sickle(f):
    """The rooster tail: dark, a sheen stripe up the middle of each feather that brightens toward its sky side."""
    long_v = f.h >= f.w
    span = f.w if long_v else f.h
    for y in range(f.h):
        for x in range(f.w):
            across = x if long_v else y
            d = abs(across - (span - 1) / 2)
            if d < 1:
                f.lv[y, x] += 3
            elif d < span / 4:
                f.lv[y, x] += 1
            elif across in (0, span - 1):
                f.lv[y, x] -= 1
    if f.n[1] > 0.3:
        f.lv += 1
    form(f)


def _spots(p, cell, seed=77):
    """Dark blotches laid out in world space (so they run on across faces): per lattice cell maybe one spot, at a
    random spot in the cell, a random size. 2 = the spot's core, 1 = its soft rim, 0 = shell."""
    out = np.zeros(p.shape[:2], int)
    base = np.floor(p / cell).astype(int)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                h = (c[..., 0] * 73856093) ^ (c[..., 1] * 19349663) ^ (c[..., 2] * 83492791) ^ seed
                h = (h * 1103515245 + 12345) & 0x7fffffff
                has = (h % 100) < 30
                off = np.stack([((h >> s) % 1000) / 1000.0 for s in (3, 11, 19)], -1)
                r = cell * (0.16 + 0.16 * ((h >> 7) % 100) / 100.0)
                d = np.linalg.norm(p - (c + off) * cell, axis=-1)
                out = np.maximum(out, np.where(has & (d < r * 0.65), 2, np.where(has & (d < r), 1, 0)))
    return out


def paint_shell(f):
    """A dino egg's shell: pale sage, a soft sheen, dark spots in world space (bigger on the big egg), a few hairline
    cracks; undersides and the inner faces of the rim's shards are the pale inside."""
    big = f.cube.group.name.startswith("shell_")           # the fossil egg prop
    shard = "tooth" in f.cube.name
    if f.n[1] < -0.6 or (shard and _faces_in(f)):
        f.zone[:] = "shell_in"
        mottle(f, 200, 900, 2, 3)
        if shard and f.n[1] < -0.6:
            f.lv[:] += 1                                  # the broken edge catches the light
        return
    if f.n[1] > 0.3:                                       # smooth: faces toward the sky lighter, no edge lines
        f.lv += 1 + (f.n[1] > 0.85)
    band(f, 0.3, 1.0)
    sp = _spots(f.p, 16.0 if big else 5.0, seed=91)     # fine freckles, not blotches
    f.zone[sp == 2] = "spot"
    for _ in range(f.w * f.h // (900 if big else 260)):
        x, y = int(f.rng.integers(0, f.w)), int(f.rng.integers(0, max(1, f.h // 2)))
        for _ in range(int(f.rng.integers(5, 11))):
            if 0 <= x < f.w and 0 <= y < f.h:
                f.lv[y, x] -= 2
            x += int(f.rng.integers(-1, 2))
            y += 1


def _faces_in(f):
    """True for a shard face that looks into the hat (toward the head)."""
    g = f.cube.group
    mid = f.p.reshape(-1, 3).mean(0)
    hat_mid = np.mean([np.array(c.corners()).mean(0) for c in g.model.cubes if c.group is g
                       and "tooth" not in c.name], axis=0)
    return float(np.dot(f.n, hat_mid - mid)) > 0.2 * np.linalg.norm(hat_mid - mid)


def paint_leopard(f):
    """The caveman's leopard skin: dark rosettes in clusters on tawny fur, fur strokes, a darker hem."""
    for y in range(f.h):
        for x in range(f.w):
            r = noise(f.seed + 11, x, y, 3)
            if r > 860:
                f.zone[y, x] = "pelt_dark"
            elif r > 800:
                f.lv[y, x] -= 1
            elif (x + 2 * y) % 5 == 0:
                f.lv[y, x] += 1
    grime(f)
    form(f)


def paint_hair(f):
    for y in range(f.h):
        for x in range(f.w):
            f.lv[y, x] += (1 if (x + y // 3) % 3 == 0 else (-1 if (x + y // 3) % 3 == 2 else 0))
    form(f)


def paint_bone(f):
    bevel(f, 1, 0)
    mottle(f, 120, 940, 2, 5)
    form(f)


def paint_vine(f):
    long_v = f.h >= f.w
    for y in range(f.h):
        for x in range(f.w):
            along, across = (y, x) if long_v else (x, y)
            f.lv[y, x] += 1 if (along + across) % 4 == 0 else (-1 if (along + across) % 4 == 2 else 0)
    form(f)


def paint_sign(f):
    """The sign's blank board: planks with a dark seam and nail heads (the pictures are session 6's variants)."""
    for y in range(f.h):
        for x in range(f.w):
            if y % 5 == 4:
                f.lv[y, x] -= 2
            elif noise(f.seed + 3, x, y // 5, 2) > 820:
                f.lv[y, x] -= 1
    bevel(f, 1, 0)


def paint_amber(f):
    """Glassy amber: darker swirls inside it, a band of glint, a lit rim."""
    for y in range(f.h):
        for x in range(f.w):
            r = noise(f.seed + 9, x + y // 3, y, 6)
            f.lv[y, x] += -1 if r < 140 else 0
    band(f, 0.3, 2.2)
    band(f, 0.36, 1.0)
    bevel(f, 1, 0)
    form(f)


def paint_skin_zombie(f):
    mottle(f, 200, 820, 1, 4)
    form(f)


PAINTERS = {"skin": paint_scales, "leg": paint_scutes, "claw": paint_claw, "sickle": paint_sickle,
            "sickle2": paint_sickle, "shell": paint_shell, "shell_dk": paint_shell, "pelt": paint_leopard, "pelt_dark": paint_hair,
            "bone": paint_bone, "vine": paint_vine, "sign": paint_sign, "wood": paint_wood, "amber": paint_amber,
            "amber_dk": paint_amber, "zskin": paint_skin_zombie, "belly": lambda f: (mottle(f, 160, 880, 2, 2),
                                                                                       grime(f), form(f))}


def paint(model, i, face, w, h, solids):
    cube = model.cubes[i]
    m = cube.mat
    f = Face(cube, face, w, h)
    if m in ("feather", "feather_tip"):
        (paint_vane if is_plane(cube) else paint_plumage)(f)
    elif m in PAINTERS:
        PAINTERS[m](f)
    else:
        bevel(f, 1, 0)
        form(f)
    ao = b5.occlusion(model, i, face, w, h, solids)
    f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            r = RAMP[f.zone[y, x]]
            out[y, x, :3] = r[int(np.clip(f.lv[y, x], 0, len(r) - 1))]
            out[y, x, 3] = 255
    return out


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
        arr = s4.vanilla_patch(model.cubes[i], face)
        if arr is None or arr.shape[:2] != (h, w):
            arr = paint(model, i, face, w, h, solids)
        patch = Image.fromarray(arr.astype(np.uint8), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


def egg_pass():
    e = Model(EGG)
    s2.build_egg(e)
    s2.snap(e)
    s3.legalize(e)
    _resolve(e, {})
    keys = island_keys(e)
    atlas, positions, height = painted_atlas(e, keys)
    path = OUT / f"{EGG}.png"
    atlas.save(path)
    bb, _ = a4.textured_bbmodel(e, keys, positions, path, s4.SIZE, height, ((-36, 0, -36), (36, 88, 36)), [])
    p = OUT / f"{EGG}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    vs = [{"name": "egg", "location": (6, 8, 4.5), "target": (0, 0, 2.7), "scale": 7.5, "player": True}]
    a4.render(e, bb, path, OUT / "colour", vs)
    return p


def main(argv):
    with zipfile.ZipFile(s4.VANILLA) as jar:
        s4.TEX["chicken"] = np.array(Image.open(jar.open(
            "assets/minecraft/textures/entity/chicken/chicken_temperate.png")).convert("RGBA"))
        s4.TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                                  .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(Z)
    a2.PALETTE = dict(s2.PALETTE)
    a4.GLOWING = ()
    m, _, _ = s4.rig()
    poses = s3.pose_table(m)
    keys = island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    m.name = NAME
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s2.hitbox_bounds(),
                                [(k, (r, p)) for k, (r, p, _) in poses.items()])
    s4.add_scale(bb, NAME, poses)
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    egg_path = egg_pass()
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
                shutil.copyfile(egg_path, folder / egg_path.name)
    views = s4.views(m)
    views.insert(1, {"name": "far", "location": (12, 16, 5.5), "target": (0, -1, 4.6), "scale": 30.0,
                     "player": True})
    views = [v for v in views if v["name"] != "front"]
    s4.OUT = OUT
    s4.render(m, bb, path, OUT / "colour", views)
    paths = [OUT / "colour" / f"{v['name']}.png" for v in views] + [OUT / "colour" / "egg.png"]
    labels = [v["name"].replace("_", " ") + (" (about 10 blocks)" if v["name"] == "far" else "") for v in views]
    a5.grid(paths, labels + ["the fossil egg"], OUT / "sheet.png", "Gallus, the Ancestor, painted (session 5)",
            cols=4, tw=470, th=352)
    print("painted", NAME, atlas.size, "displays", v3.display_count(m)[0])


if __name__ == "__main__":
    main(sys.argv[1:])
