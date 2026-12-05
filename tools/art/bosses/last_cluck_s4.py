"""Gallus, the Last Cluck (model 4 of 4), session 4: UV and material zones (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 3 rigs (last_cluck_s3.py), with the UV tools of models 1-3 (ancestor_s4.py, broiler_s4.py), for
all three rigs:
- every visible face mapped at one texel per model unit on one packed atlas per rig; buried faces get no UV;
- the vanilla anchors pixel for pixel at 1x: the hen's head, bill and wattle from 26.2's chicken_temperate.png, the
  Rider's head, body, arms and legs from zombie_baby.png (the eye marks go: vanilla paints the eyes);
- the details smaller than a texel leave the geometry for the texture: the chick's eyes (painted on its 5 x 5 face
  here), the crown's jewel (painted on the band here), the chick's teeth, the egg's speckle and crack and the golden
  egg's shine (session 5);
- one flat colour per material zone everywhere else, with a grey copy for the value check.
The colour idea: **a white hen and a little zombie king.** Vanilla's chicken white and orange, the Rider in vanilla's
teal and indigo so he reads as a chicken jockey, a warm gold crown; a butter-yellow chick in a cream shell with sage
spines; cream fight eggs, the loot egg a deep gold.

Run from tools/art: python bosses/last_cluck_s4.py [--server]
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
from bosses import brood_s4 as b4  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import missing_link_s4 as ml4  # noqa: E402
from bosses import broiler_s4 as br4  # noqa: E402
from bosses import last_cluck_s2 as s2, last_cluck_s3 as s3  # noqa: E402
from bosses.dread_s4 import box_rect, crop2, grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s4_uv"
SIZE = 256
TEX = as4.TEX
TO_TEXTURE = {"eye", "zface", "tooth", "white", "speck", "crack", "shine", "jewel"}   # below a texel: painted instead

ZONES = {
    # the hen: vanilla's chicken
    "feather": (238, 236, 228), "shade": (176, 168, 156), "belly": (236, 226, 204),
    "beak": (232, 170, 54), "wattle": (204, 40, 40), "comb": (204, 38, 44),
    "leg": (232, 170, 54), "claw": (60, 50, 46),
    # the Rider: vanilla's baby zombie (flat fallbacks; the faces come from vanilla) and the crown
    "zskin": (82, 130, 62), "zshirt": (0, 168, 168), "zpants": (70, 62, 160),
    "gold": (236, 184, 44), "gold_dk": (184, 126, 28),
    # the chick
    "fluff": (248, 204, 60), "fluff_dk": (222, 164, 40), "scale": (120, 150, 92),
    # the eggs (the chick's trousers and hat are the same shell)
    "egg": (240, 234, 218), "goldegg": (222, 164, 36), "yolk": (246, 186, 34),
}
NEIGHBOURS = [("feather", "shade"), ("feather", "leg"), ("feather", "comb"), ("leg", "claw"), ("feather", "zshirt"),
              ("feather", "zpants"), ("zshirt", "zskin"), ("zshirt", "zpants"), ("zskin", "gold"), ("gold", "gold_dk"),
              ("fluff", "egg"), ("fluff", "fluff_dk"), ("fluff_dk", "scale"), ("fluff", "beak"), ("egg", "leg"),
              ("egg", "yolk"), ("goldegg", "feather")]
EYE, JEWEL = (26, 22, 24), (190, 28, 56)
CHICKEN, BABY = as4.CHICKEN, dict(as4.BABY)
BABY.update({"torso": ((16, 16), (4, 5, 2)), "arm_right": ((28, 16), (2, 5, 2)), "arm_left": ((36, 16), (2, 5, 2)),
             "rleg_right": ((0, 16), (2, 4, 2)), "rleg_left": ((8, 16), (2, 4, 2))})


def patch(c, face):
    """A face's own pixels: vanilla's at 1x on the hen's head and the Rider, the chick's eyes, the crown's jewel."""
    bone, n = c.group.name, c.name
    if bone == "ck_head" and n in ("head", "bill_up"):
        if n == "head":
            rect = box_rect(CHICKEN["head"], face)
        else:
            if face == "down":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, True)
        return _vanilla(c, TEX["chicken"], rect)
    if bone == "jaw" and n in ("bill_lo", "wattle"):
        if n == "bill_lo":
            if face == "up":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, False)
        else:
            rect = box_rect(CHICKEN["wattle"], face)
        return _vanilla(c, TEX["chicken"], rect)
    if bone == "rider_head" and n == "rider_face":
        return _vanilla(c, TEX["baby"], box_rect(BABY["head"], face))
    for part in ("torso", "arm_right", "arm_left", "rleg_right", "rleg_left"):
        if n == part:
            return _vanilla(c, TEX["baby"], box_rect(BABY[part], face))
    if bone == "head" and n == "head" and face == "north":         # the chick's face: two tall eyes, a glint each
        out = _flat("fluff", 5, 5)
        for x in (1, 3):
            out[1:3, x, :3] = EYE
        return out
    if n == "crown_band" and face == "north":                      # the jewel at the front of the band
        out = _flat("gold", 8, 2)
        out[0:2, 3:5, :3] = JEWEL
        return out
    return None


def _vanilla(c, img, rect):
    if not np.allclose(np.abs(getattr(c, "perm", np.eye(3))), np.eye(3)):
        raise SystemExit(f"{c.group.name}/{c.name}: its axes were swapped in session 3; the vanilla face would land wrong")
    out = crop2(img, rect, 1).copy()
    out[..., 3] = 255
    return out


def _flat(mat, w, h):
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = ZONES[mat]
    out[..., 3] = 255
    return out


def rig(kind):
    m = s3.build(kind)
    for c in [c for c in m.cubes if c.mat in TO_TEXTURE]:
        c.group.children.remove(c)
        m.cubes.remove(c)
    s3.legalize(m)
    nudges = {}
    s3.resolve(m, nudges)
    s3.split_whole(m)
    s3.resolve(m, nudges)
    return m, len(nudges)


def views(kind, m):
    def at(group, name):
        c = next(c for c in m.cubes if c.group.name == group and c.name == name)
        return as4.to_blender(c.corners().mean(0))
    if kind == "cluck":
        hc, rc = at("ck_head", "head"), at("rider_head", "rider_face")
        z = 0.9
        return [
            {"name": "hero", "location": (2.2, 2.6, z + 0.9), "target": (0, 0, z), "scale": 2.6, "player": False},
            {"name": "front", "location": (0, 3.2, z), "target": (0, 0, z), "scale": 2.3, "player": False},
            {"name": "side", "location": (3.2, 0, z), "target": (0, 0, z), "scale": 2.3, "player": False},
            {"name": "back", "location": (-1.6, -2.6, z + 1.0), "target": (0, 0, z), "scale": 2.6, "player": False},
            {"name": "face", "location": (hc[0] + 0.5, hc[1] + 1.0, hc[2] + 0.15), "target": tuple(hc), "scale": 0.8,
             "player": False},
            {"name": "rider", "location": (rc[0] + 0.7, rc[1] + 0.9, rc[2] + 0.3), "target": (rc[0], rc[1], rc[2] - 0.2),
             "scale": 1.0, "player": False},
        ]
    z = 0.55
    return [
        {"name": "hero", "location": (1.4, 1.7, z + 0.7), "target": (0, 0, z), "scale": 1.7, "player": False},
        {"name": "front", "location": (0, 2.2, z), "target": (0, 0, z), "scale": 1.5, "player": False},
        {"name": "side", "location": (2.2, 0, z), "target": (0, 0.15, z), "scale": 1.7, "player": False},
        {"name": "back", "location": (-1.2, -1.6, z + 0.6), "target": (0, 0, z), "scale": 1.7, "player": False},
    ]


def one(kind):
    m, nudges = rig(kind)
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, (kind, missing)
    off = v4.check_density(m)
    if off:
        raise SystemExit(f"{kind}: faces off the texel grid: " + ", ".join(off[:10]))
    poses = s3.pose_table(m, s3.POSES[kind])
    b4.hidden = br4.buried_in_union(m)
    keys = island_keys(m)
    as4.ZONES, as4.vanilla_patch, as4.SIZE = ZONES, patch, SIZE
    atlas, positions, used, height, vanilla = as4.build_atlas(m, keys)
    name = s3.RIGS[kind].replace("_rig", "_uv")
    path = OUT / f"{name}.png"
    atlas.save(path)
    gpath = OUT / f"{name}_grey.png"
    grey(atlas).save(gpath)
    m.name = name
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, SIZE, height, s3.HITBOX[kind], list(poses.items()))
    p = OUT / f"{name}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    texels = sum(w * h for (_, _, w, h) in positions.values())
    return m, bb, path, gpath, p, {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [SIZE, height],
                                   "islands": len(positions), "vanilla_or_painted_faces": vanilla,
                                   "faces_buried_and_left_out": culled, "fill": round(texels / (SIZE * used), 2),
                                   "nudges": nudges}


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
    report, made = {}, []
    for kind in ("cluck", "chick", "egg"):
        m, bb, path, gpath, p, rep = one(kind)
        report[kind] = rep
        made.append(p)
        if kind == "egg":
            vs = [dict(v, name=f"{v['name']}") for v in views("chick", m)[:1]]
            for top in ("splat", "hatch", "golden"):
                def shown(c, top=top):
                    return any(g.name in (top, "yolk") if top == "splat" else g.name == top
                               for g in as2.subtree_up(c.group))
                for folder, img in (("colour", path), ("grey", gpath)):
                    ml4.render(m, bb, img, OUT / kind / folder, [dict(vs[0], name=top)], shown=shown, lift=0)
        else:
            vs = views(kind, m)
            ml4.render(m, bb, path, OUT / kind / "colour", vs, lift=0)
            ml4.render(m, bb, gpath, OUT / kind / "grey", vs, lift=0)
            a4.review_sheet(OUT / kind, {"cluck": "The Last Cluck: UV and material zones (session 4)",
                                         "chick": "Shell-pants: UV and material zones (session 4)"}[kind], vs,
                            name="sheet.png")
    egg_vs = [{"name": n} for n in ("splat", "hatch", "golden")]
    a4.review_sheet(OUT / "egg", "The fight eggs: UV and material zones (session 4)", egg_vs, name="sheet.png")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for p in made:
                    shutil.copyfile(p, folder / p.name)
    lum = {z: v4.luminance(v) for z, v in ZONES.items()}
    report["neighbours_too_close_in_value"] = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS
                                               if abs(lum[a] - lum[b]) < 12]
    report["zones"] = {z: [list(v), round(lum[z])] for z, v in ZONES.items()}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
