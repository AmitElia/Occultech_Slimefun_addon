"""Gallus, the Ancestor (model 1 of 4), session 4: UV and material zones (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 3 rig (ancestor_s3.py):
- every visible face mapped at one texel per model unit on one packed atlas; faces buried inside other cubes get no UV;
- the two vanilla anchors pixel for pixel: the chicken's head, bill and wattle from 26.2's chicken_temperate.png at 6
  pixels per vanilla texel (its eyes are painted on the head, so the eye cubes are gone), and the Rider's head from
  zombie_baby.png at 3 (the Rider is now vanilla's baby zombie, 4 x 5 x 2 body and 6-cube head, at exactly 3x);
- one flat colour per material zone everywhere else, with a grey copy for the value check.
The boxes' sides were swapped in session 3 (a quarter turn is free); a vanilla face is only laid on a cube whose axes
were not swapped, and the script stops if one was.

Run from tools/art: python bosses/ancestor_s4.py [--server]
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
from bosskit.bbmodel import Model, _uuid  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as s2, ancestor_s3 as s3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import box_rect, crop2, grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s4_uv"
NAME = s3.NAME
EGG = s3.EGG
SIZE = 512
VANILLA = Path("C:/Users/eliaa/curseforge/minecraft/Install/versions/26.2/26.2.jar")
TEX = {}

# the zones: flat until session 5 paints them
ZONES = {
    "feather": (236, 234, 226),      # the white plumage, vanilla's chicken white
    "feather_tip": (200, 196, 186),  # the tips of the hanging and fanned feathers
    "belly": (206, 184, 140),        # a warm cream underside
    "skin": (176, 118, 72),          # bare dinosaur skin: the tail, the shins, the tiny arms (scales in session 5)
    "leg": (232, 170, 54),           # vanilla's chicken-leg orange: the feet
    "claw": (64, 54, 50),
    "beak": (232, 170, 54), "wattle": (204, 40, 40),   # flat fallback; the faces come from vanilla
    "comb": (204, 38, 44),           # the crest tuft poking out of the hat
    "sickle": (40, 56, 52),          # the rooster tail, green-black (an iridescent sheen in session 5)
    "sickle2": (70, 98, 90),
    "shell": (226, 196, 158),        # the hat and the egg: a pale duck-egg-blue shell, brown-freckled (after s7)
    "shell_dk": (196, 160, 120),
    # the caveman Rider
    "zskin": (78, 130, 62), "pelt": (196, 142, 80), "pelt_dark": (74, 48, 30), "bone": (230, 222, 200),
    "vine": (76, 120, 46), "wood": (110, 74, 42), "sign": (224, 200, 150),
    # the fossil egg
    "amber": (222, 134, 34), "amber_dk": (168, 86, 22),
}
NEIGHBOURS = [("feather", "feather_tip"), ("feather", "belly"), ("feather", "skin"), ("skin", "leg"),
              ("leg", "claw"), ("skin", "claw"), ("feather", "sickle"), ("sickle", "sickle2"), ("feather", "sickle2"),
              ("feather", "pelt"), ("pelt", "zskin"), ("zskin", "pelt_dark"), ("pelt_dark", "bone"),
              ("zskin", "bone"), ("feather", "shell"), ("shell", "comb"), ("feather", "comb"), ("sign", "wood"),
              ("zskin", "wood"), ("feather", "vine"), ("amber", "amber_dk"), ("belly", "skin"),
              ("feather_tip", "skin"), ("skin", "sickle")]

# vanilla boxes: (texture offset), (w, h, d) in vanilla texels
CHICKEN = {"head": ((0, 0), (4, 6, 3)), "beak": ((14, 0), (4, 2, 2)), "wattle": ((14, 4), (2, 2, 2))}
BABY = {"head": ((3, 3), (6, 6, 6)), "torso": ((16, 16), (4, 5, 2))}


def half(rect, face, top):
    """The upper or lower half of a beak face (the bill is split into two jaws); up and down faces stay whole."""
    u, v, w, h = rect
    if face in ("up", "down"):
        return rect
    return (u, v, w, h // 2) if top else (u, v + h // 2, w, h - h // 2)


def vanilla_patch(c, face):
    bone = c.group.name
    if bone == "hi_head" and c.name in ("head", "bill_up"):
        if c.name == "head":
            rect = box_rect(CHICKEN["head"], face)
        else:
            if face == "down":
                return None
            rect = half(box_rect(CHICKEN["beak"], face), face, True)
        img, k = TEX["chicken"], 6
    elif bone == "jaw":
        if c.name == "bill_lo":
            if face == "up":
                return None
            rect = half(box_rect(CHICKEN["beak"], face), face, False)
        else:
            rect = box_rect(CHICKEN["wattle"], face)
        img, k = TEX["chicken"], 6
    elif bone == "rider_head" and c.name == "head":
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


def build_atlas(m, keys):
    b4.SIZE = SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (SIZE, height), (0, 0, 0, 0))
    vanilla = 0
    for key, (x, y, w, h) in positions.items():
        name, face, _, _, mat, i = key
        arr = vanilla_patch(m.cubes[i], face)
        if arr is None or arr.shape[:2] != (h, w):
            if arr is not None:
                raise SystemExit(f"{name} {face}: vanilla {arr.shape[:2]} vs face {(h, w)}")
            arr = np.zeros((h, w, 4), np.uint8)
            arr[..., :3] = ZONES[mat]
            arr[..., 3] = 255
        else:
            vanilla += 1
        patch = Image.fromarray(arr.astype(np.uint8), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))   # a bleed ring against seams
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height, vanilla


def rig():
    m = s3.build()
    s3.legalize(m)
    nudges = {}
    _resolve(m, nudges)
    split = s3.split_whole(m)
    _resolve(m, nudges)
    return m, len(nudges), split


def add_scale(bb, name, poses):
    for anim, (key, (_, _, scale)) in zip(bb["animations"], poses.items()):
        for bone, (x, y, z) in scale.items():
            uid = _uuid(f"{name}/group/{bone}")
            frames = [{"channel": "scale", "data_points": [{"x": x, "y": y, "z": z}], "time": t, "color": -1,
                       "uuid": _uuid(f"{name}/kfs/{key}/{bone}/{t}"), "interpolation": "linear"} for t in (0, 0.5)]
            anim["animators"].setdefault(uid, {"name": bone, "type": "bone", "keyframes": []})["keyframes"] += frames


def to_blender(p):
    return [float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16]


def render(m, bb, atlas_path, out, vs):
    """a4.render without the hidden bones (the Rider's sign is shown only for a tell)."""
    keep = [i for i, c in enumerate(m.cubes) if not s2.hidden(c.group)]
    sub = Model(m.name)
    sub.cubes = [m.cubes[i] for i in keep]
    bb2 = dict(bb, elements=[bb["elements"][i] for i in keep])
    a4.render(sub, bb2, atlas_path, out, vs)


def views(m):
    head = next(c for c in m.cubes if c.group.name == "hi_head" and c.name == "head")
    hc = to_blender(head.corners().mean(0))
    rh = next(c for c in m.cubes if c.group.name == "rider_head" and c.name == "head")
    rc = to_blender(rh.corners().mean(0))
    return [
        {"name": "hero", "location": (13, 15, 10), "target": (0, -0.6, 5.0), "scale": 16.5, "player": True},
        {"name": "front", "location": (0, 20, 5), "target": (0, 0, 5.0), "scale": 12.5, "player": False},
        {"name": "side", "location": (22, 0, 5), "target": (0, -1.6, 5.0), "scale": 17.5, "player": False},
        {"name": "player_eye", "location": (-7, 14, 2.4), "target": (0, 0.4, 4.4), "scale": 15.5, "player": False},
        {"name": "back", "location": (-9, -15, 12), "target": (0, -1.0, 5.4), "scale": 16.0, "player": False},
        {"name": "face", "location": (hc[0] + 2.2, hc[1] + 6, hc[2] + 0.8), "target": tuple(hc), "scale": 5.2,
         "player": False},
        {"name": "rider", "location": (rc[0] + 4, rc[1] + 5, rc[2] + 1.4), "target": (rc[0], rc[1], rc[2] - 0.6),
         "scale": 5.0, "player": False},
    ]


def egg_pass():
    e = Model(EGG)
    s2.build_egg(e)
    s2.snap(e)
    s3.legalize(e)
    _resolve(e, {})
    keys = island_keys(e)
    atlas, positions, used, height, _ = build_atlas(e, keys)
    path = OUT / f"{EGG}.png"
    atlas.save(path)
    bb, _ = a4.textured_bbmodel(e, keys, positions, path, SIZE, height, ((-36, 0, -36), (36, 88, 36)), [])
    p = OUT / f"{EGG}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    vs = [{"name": "egg", "location": (6, 8, 4.5), "target": (0, 0, 2.7), "scale": 7.5, "player": True}]
    a4.render(e, bb, path, OUT / "colour", vs)
    return p, {"cubes": len(e.cubes), "displays": v3.display_count(e)[0], "atlas": [SIZE, height]}


def main(argv):
    with zipfile.ZipFile(VANILLA) as jar:
        TEX["chicken"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/chicken/chicken_temperate.png"))
                                  .convert("RGBA"))
        TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                               .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(ZONES)
    a2.PALETTE = dict(s2.PALETTE)
    a4.GLOWING = ()
    m, nudges, split = rig()
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, missing
    off = v4.check_density(m)
    if off:
        raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
    poses = s3.pose_table(m)
    keys = island_keys(m)
    atlas, positions, used, height, vanilla = build_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)
    m.name = NAME
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, SIZE, height, s2.hitbox_bounds(),
                                     [(k, (r, p)) for k, (r, p, _) in poses.items()])
    add_scale(bb, NAME, poses)
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    vs = views(m)
    render(m, bb, path, OUT / "colour", vs)
    render(m, bb, gpath, OUT / "grey", vs)
    a4.review_sheet(OUT, "Gallus, the Ancestor: UV and material zones (session 4)", vs, name="sheet.png")
    egg_path, egg = egg_pass()
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
                shutil.copyfile(egg_path, folder / egg_path.name)
    texels = sum(w * h for (_, _, w, h) in positions.values())
    alpha = np.array(atlas)[..., 3]
    lum = {z: v4.luminance(v) for z, v in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [SIZE, height], "rows_used": used,
              "islands": len(positions), "vanilla_islands": vanilla, "faces_buried_and_left_out": culled,
              "fill": round(texels / (SIZE * used), 2), "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
              "nudges": nudges, "split": len(split), "neighbours_checked": len(NEIGHBOURS),
              "neighbours_too_close_in_value": close, "egg": egg,
              "zones": {z: [list(v), round(lum[z])] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
