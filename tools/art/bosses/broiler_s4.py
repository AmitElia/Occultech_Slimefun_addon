"""Gallus, the Broiler (model 3 of 4), session 4: UV and material zones (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 3 rig (broiler_s3.py), with model 1's UV tools (ancestor_s4.py) and model 2's driver
(missing_link_s4.py):
- every visible face mapped at one texel per model unit on one packed atlas; faces buried inside other cubes get no UV;
- the vanilla anchors pixel for pixel: the chicken's head, bill and wattle from 26.2's chicken_temperate.png at 6 pixels
  per vanilla texel (the eye marks go: vanilla paints the eyes), the Rider's head and body from zombie_baby.png at 3;
- one flat colour per material zone everywhere else, with a grey copy for the value check.
The colour idea: **a prize white farm broiler and a rodeo cowboy.** The plumage stays vanilla's chicken white with a
warm cream chest (the pigeon chest catches the light), the bunched primaries at the fists a warm grey so the fists read
against the white body, the legs vanilla's orange; the Rider in a pale denim shirt, a dark leather vest, a red bandana
and a light straw-tan hat.

Run from tools/art: python bosses/broiler_s4.py [--server]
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
from bosskit.bbmodel import _uuid, pivot_matrix  # noqa: E402
from bosses import brood_s4 as b4  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import missing_link_s4 as ml4  # noqa: E402
from bosses import broiler_s2 as s2, broiler_s3 as s3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import box_rect, crop2, grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s4_uv"
NAME = s3.NAME
SIZE = 1024
TEX = as4.TEX
EYES = {"eye-1", "eye1", "eyes-1", "eyes1"}       # session 2's eye marks; vanilla's texture paints the eyes

ZONES = {
    "feather": (238, 236, 228),      # vanilla's chicken white
    "belly": (232, 216, 180),        # the warm cream chest
    "shade": (164, 150, 134),        # the bunched primaries at the fists: a warm grey
    "leg": (232, 170, 54),           # vanilla's chicken-leg orange
    "claw": (52, 44, 42),
    "beak": (232, 170, 54), "wattle": (204, 40, 40),   # flat fallback; the faces come from vanilla
    "comb": (204, 38, 44),
    "egg": (206, 156, 104),          # a brown farm egg: it reads against the white bird
    # the rodeo Rider
    "zskin": (78, 130, 62), "zface": (24, 40, 20),
    "shirt": (126, 164, 206),        # pale denim
    "vest": (64, 38, 22),            # dark leather
    "jeans": (96, 124, 170),         # faded denim
    "boot": (46, 30, 20),
    "bandana": (170, 30, 30),
    "hat": (200, 156, 100),          # light straw tan
    "hatband": (64, 42, 28),
    "leather": (110, 64, 34),        # the reins and the saddle
    "wood": (110, 74, 42), "sign": (224, 200, 150),
}
# feather/belly is left out on purpose: the cream chest blends into the white (as on model 2)
NEIGHBOURS = [("feather", "shade"), ("feather", "leg"), ("feather", "comb"), ("leg", "claw"), ("belly", "shade"),
              ("feather", "leather"), ("leather", "jeans"), ("jeans", "boot"), ("jeans", "feather"),
              ("vest", "shirt"), ("shirt", "zskin"), ("zskin", "bandana"), ("bandana", "shirt"), ("bandana", "vest"),
              ("zskin", "hat"), ("hat", "hatband"), ("zskin", "hatband"), ("shirt", "jeans"), ("vest", "jeans"),
              ("leather", "vest"), ("leather", "zskin"), ("sign", "wood"), ("zskin", "wood"), ("egg", "feather"),
              ("hat", "feather"), ("boot", "feather")]
CHICKEN, BABY = as4.CHICKEN, as4.BABY


def vanilla_patch(c, face):
    bone = c.group.name
    if bone == "br_head" and c.name in ("head", "bill_up"):
        if c.name == "head":
            rect = box_rect(CHICKEN["head"], face)
        else:
            if face == "down":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, True)
        img, k = TEX["chicken"], 6
    elif bone == "jaw":
        if c.name == "bill_lo":
            if face == "up":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, False)
        else:
            rect = box_rect(CHICKEN["wattle"], face)
        img, k = TEX["chicken"], 6
    elif bone == "rider_head" and c.name == "rider_face":
        rect, img, k = box_rect(BABY["head"], face), TEX["baby"], 3
    elif bone == "rider" and c.name == "torso":
        rect, img, k = box_rect(BABY["torso"], face), TEX["baby"], 3
    else:
        return None
    if not np.allclose(np.abs(getattr(c, "perm", np.eye(3))), np.eye(3)):
        raise SystemExit(f"{bone}/{c.name}: its axes were swapped in session 3; the vanilla face would land wrong")
    out = crop2(img, rect, k).copy()
    out[..., 3] = 255
    return out


def _solids(m):
    """Per bone: each cube's rest-space inverse matrix and box, for the inside test."""
    out = {}
    for c in m.cubes:
        M = c.group.world_matrix() @ pivot_matrix(c.origin, c.rotation)
        out.setdefault(c.group.name, []).append((c, np.linalg.inv(M), np.array(c.frm), np.array(c.to)))
    return out


def buried_in_union(m):
    """A stricter buried-face test than brood_s4.hidden (which only looks at unrotated cubes): a face is buried when
    dense sample points across it (a few every 4 texels, edges included) all lie strictly inside other cubes of the
    same bone, turned or not. The 45-degree edge plates' inner faces and the core faces under them go. Same bone only:
    other bones move."""
    solids = _solids(m)
    QUAD = {"north": (2, 0), "south": (2, 1), "west": (0, 0), "east": (0, 1), "down": (1, 0), "up": (1, 1)}

    def hidden(cube, face):
        ax, side = QUAD[face]
        lo, hi = np.array(cube.frm), np.array(cube.to)
        a_, b_ = [i for i in range(3) if i != ax]
        M = cube.group.world_matrix() @ pivot_matrix(cube.origin, cube.rotation)
        na = max(5, int(np.ceil((hi[a_] - lo[a_]) / 4)) + 1)
        nb = max(5, int(np.ceil((hi[b_] - lo[b_]) / 4)) + 1)
        others = [s for s in solids[cube.group.name] if s[0] is not cube]
        for a in np.linspace(0.02, 0.98, na):
            for b in np.linspace(0.02, 0.98, nb):
                p = lo.copy()
                p[ax] = hi[ax] if side else lo[ax]
                p[a_] = lo[a_] + a * (hi[a_] - lo[a_])
                p[b_] = lo[b_] + b * (hi[b_] - lo[b_])
                w = M @ np.array([*p, 1.0])
                if not any(np.all((inv @ w)[:3] > olo + 1e-3) and np.all((inv @ w)[:3] < ohi - 1e-3)
                           for _, inv, olo, ohi in others):
                    return False
        return True
    return hidden


def rig():
    m = s3.build()
    for c in [c for c in m.cubes if c.group.name == "br_head" and c.name in EYES]:
        c.group.children.remove(c)
        m.cubes.remove(c)
    s3.legalize(m)
    nudges = {}
    _resolve(m, nudges)
    split = s3.split_whole(m)
    _resolve(m, nudges)
    return m, len(nudges), split


def views(m):
    def at(group, name):
        c = next(c for c in m.cubes if c.group.name == group and c.name == name)
        return as4.to_blender(c.corners().mean(0))
    hc, rc = at("br_head", "head"), at("rider_head", "rider_face")
    z = 5.0
    return [
        {"name": "hero", "location": (14, 16, z + 4), "target": (0, 0, z + 0.6), "scale": 16.5, "player": True},
        {"name": "front", "location": (0, 20, z + 0.6), "target": (0, 0, z + 0.6), "scale": 16.5, "player": False},
        {"name": "side", "location": (22, 0, z + 0.6), "target": (0, 0, z + 0.6), "scale": 16.5, "player": False},
        {"name": "back", "location": (-10, -16, z + 6), "target": (0, 0, z + 0.6), "scale": 16.5, "player": False},
        {"name": "face", "location": (hc[0] + 2.4, hc[1] + 5, hc[2] + 0.6), "target": tuple(hc), "scale": 4.6,
         "player": False},
        {"name": "rider", "location": (rc[0] + 3.5, rc[1] + 4.5, rc[2] + 1.6), "target": (rc[0], rc[1], rc[2] - 0.6),
         "scale": 4.6, "player": False},
    ]


def main(argv):
    with zipfile.ZipFile(as4.VANILLA) as jar:
        TEX["chicken"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/chicken/chicken_temperate.png"))
                                  .convert("RGBA"))
        TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                               .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    as2.PALETTE.update(ZONES)
    a2.PALETTE = dict(as2.PALETTE)
    a4.GLOWING = ()
    m, nudges, split = rig()
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, missing
    off = v4.check_density(m)
    if off:
        raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
    poses = s3.pose_table(m)
    b4.hidden = buried_in_union(m)           # the stricter test, for this model's bevelled masses
    keys = island_keys(m)
    as4.ZONES, as4.vanilla_patch = ZONES, vanilla_patch      # model 1's packer, with this model's zones and faces
    as4.SIZE = SIZE
    atlas, positions, used, height, vanilla = as4.build_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)
    m.name = NAME
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, SIZE, height, s2.hitbox_bounds(),
                                     [(k, (r, p)) for k, (r, p, _) in poses.items()])
    for anim, (key, (_, _, scale)) in zip(bb["animations"], poses.items()):   # the squash and swell keys
        for name, (x, y, z) in scale.items():
            uid = _uuid(f"{m.name}/group/{name}")
            frames = [{"channel": "scale", "data_points": [{"x": x, "y": y, "z": z}], "time": t, "color": -1,
                       "uuid": _uuid(f"{m.name}/kfs/{key}/{name}/{t}"), "interpolation": "linear"} for t in (0, 0.5)]
            anim["animators"].setdefault(uid, {"name": name, "type": "bone", "keyframes": []})["keyframes"] += frames
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    vs = views(m)
    ml4.render(m, bb, path, OUT / "colour", vs, lift=0)
    ml4.render(m, bb, gpath, OUT / "grey", vs, lift=0)
    a4.review_sheet(OUT, "Gallus, the Broiler: UV and material zones (session 4)", vs, name="sheet.png")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    texels = sum(w * h for (_, _, w, h) in positions.values())
    alpha = np.array(atlas)[..., 3]
    lum = {z: v4.luminance(v) for z, v in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [SIZE, height], "rows_used": used,
              "islands": len(positions), "vanilla_islands": vanilla, "faces_buried_and_left_out": culled,
              "fill": round(texels / (SIZE * used), 2), "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
              "nudges": nudges, "split": len(split), "neighbours_checked": len(NEIGHBOURS),
              "neighbours_too_close_in_value": close,
              "zones": {z: [list(v), round(lum[z])] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
