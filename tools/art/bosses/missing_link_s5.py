"""Gallus, the Missing Link (model 2 of 4), session 5: texture painting (plan: docs/art/bosses/gallus/ancestor/plan.md).

On session 4's layout (the same islands, the same atlas size), every flat zone painted, with model 1's method
(ancestor_s5.py): ramps from a cool dark through the zone's colour to a warm light, form only (the game shades faces
by direction), ambient occlusion baked from the real geometry, detail in clusters sized for combat distance.
- feather: model 1's plumage (clean cartoon white, a scattering of big feathers laid out in world space); the coverts
  (planes) with a lit quill;
- wing: the flight feathers and the tail's frond, archaeopteryx-style: a pale quill down each feather, dark bars across
  it, the tip a step darker; undersides a step lighter than the tops, so the wing reads from below;
- skin, leg, claw, belly: model 1's scales, scutes, claws and cream;
- the aviator Rider: leather with a stitched seam a texel in from its edges and worn, lighter edges; goggles of glass
  with a glint; a ribbed knitted scarf;
- the load: woven wicker, twisted rope, eggs with a few freckles;
- kept from session 4: the vanilla chicken face at 5x and the baby zombie at 3x.

Run from tools/art: python bosses/missing_link_s5.py [--server]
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
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4, ancestor_s5 as as5  # noqa: E402
from bosses import missing_link_s2 as s2, missing_link_s3 as s3, missing_link_s4 as s4  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s5 import Face, band, bevel, form, grime, mottle, paint_wood  # noqa: E402
from bosses.ancestor_gameview import render_game  # noqa: E402
import bosses.dread_s5 as d5  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s5_paint"
NAME = s4.NAME
noise = as5.noise
mk = as5.mk
Z = s4.ZONES
RAMP = {
    "feather": as5.RAMP["feather"], "belly": mk((132, 118, 110), Z["belly"], (255, 250, 232), 9), "skin": as5.RAMP["skin"], "leg": as5.RAMP["leg"],
    "claw": mk((14, 10, 14), Z["claw"], (140, 126, 114), 9), "beak": as5.RAMP["beak"], "wattle": as5.RAMP["wattle"],
    "comb": as5.RAMP["comb"], "zskin": as5.RAMP["zskin"], "wood": as5.RAMP["wood"], "sign": as5.RAMP["sign"],
    "wing": mk((26, 22, 30), Z["wing"], (198, 182, 160), 9),
    "quill": mk((120, 112, 112), (214, 204, 186), (250, 244, 226), 9),
    "tooth": mk((150, 140, 136), Z["tooth"], (255, 255, 250), 9),
    "leather": mk((34, 18, 14), Z["leather"], (186, 132, 84), 9),
    "leather_dk": mk((16, 10, 10), Z["leather_dk"], (126, 88, 58), 9),
    "goggle": mk((110, 54, 18), Z["goggle"], (255, 246, 200), 9),
    "scarf": mk((70, 10, 18), Z["scarf"], (255, 136, 110), 9),
    "egg": mk((150, 136, 130), Z["egg"], (255, 254, 248), 9),
    "freckle": mk((90, 60, 46), (168, 130, 102), (212, 182, 152), 9),
    "wicker": mk((84, 50, 24), Z["wicker"], (246, 214, 150), 9),
    "rope": mk((44, 30, 20), Z["rope"], (204, 174, 130), 9),
}
d5.MID = {k: (len(v) - 1) // 2 for k, v in RAMP.items()}


# ==== painters ==========================================================================================================

def paint_wing(f):
    """A flight feather (archaeopteryx-style): a pale quill down its length, dark bars across it every five texels,
    the tip third a step darker; the underside a step lighter than the top (it's seen from below)."""
    if f.w < 3 or f.h < 3:                         # the plane's 1-texel edges
        form(f)
        return
    long_v = f.h >= f.w
    z = f.p[..., 2]
    t = (z - z.min()) / max(1e-6, z.max() - z.min())
    for y in range(f.h):
        for x in range(f.w):
            across, span = (x, f.w) if long_v else (y, f.h)
            along = z[y, x]
            if across == span // 2 and t[y, x] < 0.85:
                f.lv[y, x] += 1                    # the quill: one step lighter, fading out toward the tip
                continue
            if int(np.floor(along)) % 6 == 0 and 0.15 < t[y, x] < 0.7 and across % 2 == 0:
                f.lv[y, x] -= 1                    # faint broken bars
            if t[y, x] > 0.72:
                f.lv[y, x] -= 1
    if f.n[1] < -0.7:
        f.lv += 2                                  # the underside: lighter, so the wing reads against the sky


def paint_leather(f):
    """Flying leather: a mottled hide, worn lighter edges, a stitched seam a texel in from them."""
    mottle(f, 90, 950, 3, 7)                       # a calm hide: a few soft patches, no speckle
    if f.w >= 6 and f.h >= 6:
        for y in range(f.h):
            for x in range(f.w):
                edge = min(x, y, f.w - 1 - x, f.h - 1 - y)
                if edge == 0:
                    f.lv[y, x] += 1                # worn edges
                elif edge == 2 and ((x + y) // 2) % 2 == 0:
                    f.lv[y, x] += 1                # a dashed stitched seam
    form(f)


def paint_goggle(f):
    """Goggle glass: dark rim, a bright glint across it."""
    bevel(f, 0, -1)
    band(f, 0.35, 1.2)
    form(f)


def paint_scarf(f):
    """A ribbed knitted scarf: stripes along it, a fringe at the end."""
    long_v = f.h >= f.w
    for y in range(f.h):
        for x in range(f.w):
            across = x if long_v else y
            f.lv[y, x] += 1 if across % 2 == 0 else -1
    form(f)


def paint_egg(f):
    """An egg: smooth, a soft glint, a few freckles."""
    band(f, 0.3, 1.5)
    for y in range(f.h):
        for x in range(f.w):
            if noise(f.seed + 5, x, y, 1) > 965:
                f.zone[y, x] = "freckle"
    form(f)


def paint_wicker(f):
    """Woven wicker: 2-texel strands over and under, rows offset."""
    for y in range(f.h):
        for x in range(f.w):
            over = ((x // 2) + (y // 2)) % 2 == 0
            f.lv[y, x] += 1 if over else -1
            if (y % 2 == 1 and over) or (x % 2 == 1 and not over):
                f.lv[y, x] -= 1
    form(f)


def paint_tooth(f):
    bevel(f, 1, 0)
    form(f)


PAINTERS = {"skin": as5.paint_scales, "leg": as5.paint_scutes, "claw": as5.paint_claw, "wing": paint_wing,
            "leather": paint_leather, "leather_dk": paint_leather, "goggle": paint_goggle, "scarf": paint_scarf,
            "egg": paint_egg, "wicker": paint_wicker, "rope": as5.paint_vine, "tooth": paint_tooth,
            "zskin": as5.paint_skin_zombie, "sign": as5.paint_sign, "wood": paint_wood,
            "belly": lambda f: (mottle(f, 90, 950, 3, 2), form(f))}


def paint(model, i, face, w, h, solids):
    cube = model.cubes[i]
    m = cube.mat
    f = Face(cube, face, w, h)
    if m == "feather":
        (as5.paint_vane if as5.is_plane(cube) else as5.paint_plumage)(f)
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
    every = b5.solids_of(model)
    hidden = [as2.hidden(c.group) for c in model.cubes]
    solids = [s for s in every if not hidden[s[0]]]          # hidden props (the sign, the egg in hand) shade nothing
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


def lifted(m, lift):
    T = np.eye(4)
    T[1, 3] = lift
    return {g.name: T @ g.world_matrix() for g in m.groups}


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
    as2.PALETTE.update(Z)
    a2.PALETTE = dict(as2.PALETTE)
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
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    # game shading (unlit, each face darkened by its direction), lifted 3 blocks: what a player sees in daylight
    vs = s4.views(m)
    far = {"name": "far", "location": (14, 16, 9.5), "target": (0, 0.6, 4.75), "scale": 30.0, "player": True}
    vs.insert(1, far)
    vs = [v for v in vs if v["name"] != "front"]
    render_game(m, bb, path, OUT / "game", vs, mats=lifted(m, s4.LIFT))
    paths = [OUT / "game" / f"{v['name']}.png" for v in vs]
    labels = [v["name"].replace("_", " ") + (" (about 10 blocks)" if v["name"] == "far" else "") for v in vs]
    labels = [lb.replace("below", "a player's view from below").replace("top", "from above") for lb in labels]
    a5.grid(paths, labels, OUT / "sheet.png", "Gallus, the Missing Link, painted (session 5, game shading)",
            cols=4, tw=470, th=352)
    print("painted", NAME, atlas.size, "displays", v3.display_count(m)[0])


if __name__ == "__main__":
    main(sys.argv[1:])
