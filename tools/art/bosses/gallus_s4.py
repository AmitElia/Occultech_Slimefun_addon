"""Gallus, session 4: UV and material blocking (plan: docs/art/bosses/gallus/overhaul/plan.md).

Every visible face of the six session 3 rigs is mapped at one texel per model unit, one atlas per model. Most faces are
a flat colour of their material zone. Vanilla pixels from the 26.2 client go where the design keeps vanilla's parts:
- the hen is vanilla's chicken at 5x, so chicken_temperate.png goes on at 5 pixels per skin texel (still one texel per
  unit): the head, the bill (split into its upper and lower halves), the wattle, the body box (turned on its side, as
  AdultChickenModel turns it) and the wing's outer face;
- the Rider's head is 8 units, so zombie.png's head box goes on at one pixel per texel.
The layouts were read from the 26.2 client (AdultChickenModel: head 0,0 4x6x3; beak 14,0 4x2x2; red_thing 14,4 2x2x2;
body 0,9 6x8x6 rotated 90 degrees about x; wings 24,13 1x4x6).

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/gallus_s4.py <client folder> [--server]
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import FACES  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, archevoker_s4 as a4, brood_s4 as b4  # noqa: E402
from bosses import volley_crone_s2 as v2, volley_crone_s4 as v4  # noqa: E402
from bosses import dread_s3 as d3, dread_s4 as d4  # noqa: E402
from bosses import gallus_s2 as s2, gallus_s3 as s3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s4_uv"
TEX = {}
# tier 3. The hen: vanilla's white and its yellow and red; violet tack and binding. The rooster: red-brown, gold
# hackles, bottle-green breast and sickles. The hollow: blue-black feathers, old bone, the violet fire. The Rider:
# vanilla's zombie in steel.
ZONES = {
    "feather": (236, 236, 232), "feather2": (196, 194, 186), "feather3": (216, 214, 208), "beak": (232, 170, 46),
    "wattle": (198, 34, 38), "leg": (226, 160, 46), "comb": (190, 30, 36), "comb_lit": (255, 236, 150),
    "leather": (106, 68, 44), "leather_dk": (62, 40, 28), "cloth": (54, 30, 80), "sigil": (190, 120, 255),
    "bind": (176, 104, 255), "iron": (158, 160, 168), "wood": (120, 86, 52),
    "zskin": (82, 130, 62), "zshirt": (40, 160, 166), "zpants": (62, 58, 146), "zshoe": (66, 66, 70),
    "plume": (196, 38, 42), "banner": (222, 218, 204), "eye": (22, 20, 24),
    "redbrown": (160, 62, 34), "hackle_gold": (224, 152, 54), "sickle": (20, 58, 44), "gilt": (214, 168, 70),
    "black_f": (30, 28, 40), "black_f2": (62, 58, 76), "bone": (222, 214, 190), "bone_dark": (166, 156, 132),
    "bone_black": (58, 52, 62), "comb_dark": (166, 46, 90), "voidglow": (186, 108, 255), "void_core": (150, 76, 230),
    "egg_white": (238, 234, 222), "egg_void": (26, 22, 34), "gold": (206, 160, 64), "hollow_eye": (140, 255, 248),
}
GLOWING = ("bind", "sigil", "voidglow", "void_core", "comb_lit")
NEIGHBOURS = [("feather", "feather2"), ("feather", "cloth"), ("feather", "beak"), ("beak", "wattle"),
              ("leather", "cloth"), ("feather", "leg"), ("redbrown", "hackle_gold"), ("redbrown", "sickle"),
              ("hackle_gold", "wattle"), ("sickle", "gilt"), ("black_f", "black_f2"), ("black_f", "bone"),
              ("bone", "bone_dark"), ("black_f2", "comb_dark"), ("zskin", "iron"), ("zshirt", "zpants"),
              ("iron", "plume"), ("wood", "iron")]
SIZES = {"hen": 256, "rider": 128, "rooster": 256, "hollow": 256, "egg": 64, "hollow_egg": 64}

# vanilla boxes: texture offset and box size (w = x, h = y, d = z), in skin texels
CHICKEN = {"head": ((0, 0), (4, 6, 3)), "beak": ((14, 0), (4, 2, 2)), "red": ((14, 4), (2, 2, 2)),
           "body": ((0, 9), (6, 8, 6)), "wing": ((24, 13), (1, 4, 6))}
ZOMBIE_HEAD = ((0, 0), (8, 8, 8))
# the body box lies on its side (rotated 90 degrees about x): its top shows on the chicken's chest, its bottom on the
# tail, its north on the belly, its south on the back, its sides turned a quarter
BODY_FACE = {"north": "up", "south": "down", "up": "south", "down": "north", "east": "east", "west": "west"}


def chicken(box, face, k=5):
    return d4.crop2(TEX["chicken"], d4.box_rect(CHICKEN[box], face), k)


def vanilla_patch(key, c, face, w, h):
    n = c.name
    if key == "hen":
        if n == "head":
            return chicken("head", face)
        if n in ("bill_up", "bill_lo"):
            img = chicken("beak", face)
            if face in ("north", "south", "east", "west"):
                half = img.shape[0] // 2
                img = img[:half] if n == "bill_up" else img[half:]
            return d4.fit(img, w, h)
        if n == "wattle":
            return d4.fit(chicken("red", face), w, h)
        if n == "body":
            return d4.fit(chicken("body", BODY_FACE[face]), w, h)
        if n == "wing" and face in ("east", "west"):
            return d4.fit(chicken("wing", face), w, h)
        return None
    if key == "rider" and n == "head":
        return d4.crop2(TEX["zombie"], d4.box_rect(ZOMBIE_HEAD, face), 1)
    return None


def build_atlas(key, model, keys, size):
    b4.SIZE = size
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (size, height), (0, 0, 0, 0))
    vanilla = 0
    for k, (x, y, w, h) in positions.items():
        name, face, _, _, mat, i = k
        arr = vanilla_patch(key, model.cubes[i], face, w, h)
        if arr is None or arr.shape[:2] != (h, w):
            arr = np.zeros((h, w, 4), np.uint8)
            arr[..., :3] = ZONES[mat]
        else:
            vanilla += 1
            arr = arr.copy()
            solid = arr[..., 3] > 0
            arr[~solid, :3] = ZONES[mat]                     # vanilla's clear texels (legs, around the eye) filled
        arr = arr.astype(np.uint8)
        arr[..., 3] = 255
        patch = Image.fromarray(arr, "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height, vanilla


def finished_rigs():
    """The session 3 rigs, finished the same way (decals out, resolver, fold, split), with their pose tables."""
    egg, hegg = s2.eggs()
    rigs = {"hen": s2.hen(), "rider": s2.rider(), "rooster": s2.rooster(), "hollow": s2.hollow(), "egg": egg,
            "hollow_egg": hegg}
    poses = {
        "hen": [(n, spec) for n, _, spec, _ in s2.HEN_POSES],
        "rider": [(n, spec) for n, _, spec in s2.RIDER_POSES] + [(n, rs) for n, _, _, rs in s2.HEN_POSES],
        "rooster": [(n, spec) for n, _, spec in s2.ROOSTER_POSES],
        "hollow": [(n, spec) for n, _, spec in s2.HOLLOW_POSES],
        "egg": [("idle", {})],
        "hollow_egg": [("idle", {}), ("face_ash", {"_show": ("glow_face_ash",)})],
    }
    tables = {}
    for key, r in rigs.items():
        for g in r.m.groups:
            g.start_visible = g.visible
        s3.strip_decals(r)
        tables[key] = s3.pose_table(r, poses[key])
        _resolve(r.m, {})
        a3.fold_quarter_turns(r.m)
        d3.split_long(r.m)
    return rigs, tables


# ==== renders ==========================================================================================================

def to_blender(p):
    return [p[0] / 16, -p[2] / 16, p[1] / 16]


def textured_render(parts, out, views, tex_name="texture.png"):
    """parts: (model, bb, atlas image, 4x4 placement). The atlases go side by side into one texture."""
    width = sum(a.width for _, _, a, _ in parts)
    combo = Image.new("RGBA", (width, max(a.height for _, _, a, _ in parts)), (0, 0, 0, 0))
    out.mkdir(parents=True, exist_ok=True)
    boxes, dx = [], 0
    for model, bb, atlas, M in parts:
        combo.paste(atlas, (dx, 0))
        for i, c in enumerate(model.cubes):
            faces = {}
            for f, d in bb["elements"][i]["faces"].items():
                u = list(d["uv"])
                if d.get("texture") is not None:
                    u = [u[0] + dx, u[1], u[2] + dx, u[3]]
                faces[f] = dict(d, uv=u)
            corners = c.corners()
            pts = (M @ np.column_stack([corners, np.ones(len(corners))]).T).T[:, :3]
            if any(not g.visible for g in chain(c.group)):
                continue
            boxes.append({"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING, "uv": faces})
        dx += atlas.width
    tex = out / tex_name
    combo.save(tex)
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "views": views,
                               "player_at": (3.4, 2.4)}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()


def chain(g):
    while g is not None and g.name != "root":
        yield g
        g = g.parent


def head_view(name, centre, offset, scale):
    c = to_blender(centre)
    return {"name": name, "location": (c[0] + offset[0], c[1] + offset[1], c[2] + offset[2]), "target": tuple(c),
            "scale": scale, "player": False}


def centre_of(model, cube_name):
    c = next(c for c in model.cubes if c.name == cube_name)
    return c.corners().mean(0)


def bird_views(h, model, head_cube, lift=0.0):
    top = h + lift
    return [
        {"name": "hero", "location": (9, 12, top + 2.5), "target": (0, 0, lift + h * 0.55), "scale": h * 1.9,
         "player": True},
        {"name": "front", "location": (0, 16, lift + h * 0.55), "target": (0, 0, lift + h * 0.55), "scale": h * 1.5,
         "player": False},
        {"name": "side", "location": (16, 0, lift + h * 0.55), "target": (0, 0, lift + h * 0.55), "scale": h * 1.7,
         "player": False},
        {"name": "back", "location": (-8, -13, top + 2), "target": (0, 0, lift + h * 0.55), "scale": h * 1.8,
         "player": False},
        {"name": "player_eye", "location": (-4.5, 8, 1.62), "target": (0, 0.5, lift + h * 0.6), "scale": h * 1.8,
         "player": False},
        head_view("head", centre_of(model, head_cube) + np.array([0, lift * 16, 0]), (2.0, 4.0, 0.6), 2.6),
    ]


def main(argv):
    assets = Path(argv[0]) / "assets/minecraft/textures/entity"
    TEX["chicken"] = np.array(Image.open(assets / "chicken/chicken_temperate.png").convert("RGBA"))
    TEX["zombie"] = np.array(Image.open(assets / "zombie/zombie.png").convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    s2.PALETTE.update(ZONES)
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a4.ZONES, a4.GLOWING = ZONES, GLOWING
    rigs, tables = finished_rigs()
    report, made = {}, {}
    for key, r in rigs.items():
        model = r.m
        missing = sorted({c.mat for c in model.cubes} - set(ZONES))
        assert not missing, missing
        off = v4.check_density(model)
        if off:
            raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
        name = model.name + "_rig"
        keys = d4.island_keys(model)
        atlas, positions, used, height, vanilla = build_atlas(key, model, keys, SIZES[key])
        path = OUT / f"{name}.png"
        atlas.save(path)
        g = d4.grey(atlas)
        g.save(OUT / f"{name}_grey.png")
        model.name = name
        bb, culled = a4.textured_bbmodel(model, keys, positions, path, SIZES[key], height, r.hitbox,
                                         list(tables[key].items()))
        for grp in bb["groups"]:
            src = next((x for x in model.groups if x.name == grp["name"]), None)
            if src is not None and not src.start_visible:
                grp["visibility"] = False
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--server" in argv and s3.TEST_MODELS.is_dir():
            shutil.copyfile(p, s3.TEST_MODELS / p.name)
        texels = sum(w * h for (_, _, w, h) in positions.values())
        alpha = np.array(atlas)[..., 3]
        report[name] = {"atlas": [SIZES[key], height], "islands": len(positions), "vanilla_islands": vanilla,
                        "faces_buried_and_left_out": culled, "fill": round(texels / (SIZES[key] * used), 2),
                        "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum())}
        made[key] = (model, bb, atlas, g)

    # renders: the hen with the Rider seated, the Rider alone, the rooster, the hollow (flying 1.5 blocks up), the eggs
    hen, rider = rigs["hen"], rigs["rider"]
    for r in rigs.values():
        r.pose({})
    rider.pose(s2.RIDER_SEATED)
    seat = s2.seat_matrix(hen)
    for mode, idx in (("colour", 2), ("grey", 3)):
        textured_render([(made["hen"][0], made["hen"][1], made["hen"][idx], np.eye(4)),
                         (made["rider"][0], made["rider"][1], made["rider"][idx], seat)],
                        OUT / "hen" / mode, bird_views(4.6, hen.m, "head"))
    rider.pose({})
    rv = [{"name": "hero", "location": (3.5, 4.5, 2.2), "target": (0, 0, 0.9), "scale": 3.2, "player": True},
          {"name": "front", "location": (0, 8, 0.9), "target": (0, 0, 0.9), "scale": 2.4, "player": False},
          {"name": "side", "location": (8, 0, 0.9), "target": (0, -1.2, 0.9), "scale": 4.6, "player": False},
          head_view("head", centre_of(rider.m, "head"), (0.8, 2.4, 0.3), 1.2)]
    for mode, idx in (("colour", 2), ("grey", 3)):
        textured_render([(made["rider"][0], made["rider"][1], made["rider"][idx], np.eye(4))], OUT / "rider" / mode, rv)
        textured_render([(made["rooster"][0], made["rooster"][1], made["rooster"][idx], np.eye(4))],
                        OUT / "rooster" / mode, bird_views(5.6, rigs["rooster"].m, "head"))
        up = np.eye(4)
        up[1, 3] = 24
        textured_render([(made["hollow"][0], made["hollow"][1], made["hollow"][idx], up)], OUT / "hollow" / mode,
                        [{"name": "hero", "location": (11, 14, 8), "target": (0, 0, 4.0), "scale": 11, "player": True},
                         {"name": "front", "location": (0, 18, 4.2), "target": (0, 0, 4.2), "scale": 9.5, "player": False},
                         {"name": "side", "location": (18, 0, 4.2), "target": (0, 0, 4.2), "scale": 8.5, "player": False},
                         {"name": "back", "location": (-10, -14, 8), "target": (0, 0, 4.0), "scale": 10.5, "player": False},
                         {"name": "below", "location": (-5, 9, 0.5), "target": (0, 0, 4.0), "scale": 10.5, "player": False},
                         head_view("head", centre_of(rigs["hollow"].m, "skull") + np.array([0, 24, 0]), (2.0, 4.0, 0.6),
                                   2.6)])
        right = np.eye(4)
        right[0, 3] = 20
        rigs["hollow_egg"].pose({"_show": ("glow_face_ash",)})
        textured_render([(made["egg"][0], made["egg"][1], made["egg"][idx], np.eye(4)),
                         (made["hollow_egg"][0], made["hollow_egg"][1], made["hollow_egg"][idx], right)],
                        OUT / "eggs" / mode,
                        [{"name": "front", "location": (0.6, 6, 0.7), "target": (0.6, 0, 0.6), "scale": 2.6,
                          "player": False},
                         {"name": "hero", "location": (3, 4, 1.6), "target": (0.6, 0, 0.6), "scale": 3.0,
                          "player": False}])
        rigs["hollow_egg"].pose({})
    for key, title in (("hen", "the hen (phase 1) with the Rider"), ("rider", "the Rider"),
                       ("rooster", "the rooster (phase 2)"), ("hollow", "the hollow (phase 3)"), ("eggs", "the eggs")):
        views = [p.stem for p in sorted((OUT / key / "colour").glob("*.png")) if p.stem != "texture"]
        a4.review_sheet(OUT / key, f"Gallus: {title}, UV and material zones (session 4)",
                        [{"name": v} for v in views], name="sheet.png")
    close = [f"{a}/{b}: {abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])):.0f}" for a, b in NEIGHBOURS
             if abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])) < 12]
    report["neighbours_too_close_in_value"] = close
    report["zones"] = {z: [list(v), round(v4.luminance(v))] for z, v in ZONES.items()}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
