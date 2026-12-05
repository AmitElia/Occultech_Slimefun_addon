"""Gallus restart, session 4: UV and material zones (docs/art/bosses/gallus/overhaul/restart/).

Every visible face of the six session 3 rigs (gallus_r3.py) is mapped at one texel per model unit, one atlas per model.
Most faces are a flat colour of their material zone (session 5 paints them). Vanilla pixels from the 26.2 client go
where the design keeps vanilla's parts:
- the hen is vanilla's chicken at 5x, so chicken_temperate.png goes on at 5 pixels per skin texel: the head, the bill
  (its upper half on `beak`, its lower half on `jaw`), the wattle, the body (turned on its side, as AdultChickenModel
  turns it; centred on both crossed boxes of the softened body) and the wing's sides;
- the Rider's head is 8 units, so zombie.png's head box goes on at one pixel per texel.
Feather planes get an island per side, so session 5 can cut their points and paint the two faces apart.

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/gallus_r4.py <client folder> [--server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, archevoker_s4 as a4  # noqa: E402
from bosses import volley_crone_s2 as v2, volley_crone_s4 as v4  # noqa: E402
from bosses import dread_s3 as d3, dread_s4 as d4  # noqa: E402
from bosses import gallus_s2 as s2, gallus_s3 as s3, gallus_s4 as s4  # noqa: E402
from bosses import gallus_r2 as r2, gallus_r3 as r3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/restart/s4_uv"
ZONES = dict(s4.ZONES)
ZONES.update({"black_f": (36, 34, 48), "black_f2": (70, 66, 86), "comb_dark": (190, 60, 110), "cavity": (8, 4, 12), "earlobe": (236, 230, 220), "feather3": (216, 214, 208)})
SIZES = {"hen": 256, "rider": 128, "rooster": 512, "hollow": 512, "egg": 64, "hollow_egg": 64}
NEIGHBOURS = s4.NEIGHBOURS + [("bone", "cavity"), ("cavity", "void_core"), ("black_f", "cavity")]


def centre(img, w, h):
    """A vanilla face cut to w x h around its middle (tiled first if it is smaller)."""
    if (w > h) != (img.shape[1] > img.shape[0]) and w != h and img.shape[0] != img.shape[1]:
        img = np.rot90(img)
    reps = (int(np.ceil(h / img.shape[0])), int(np.ceil(w / img.shape[1])), 1)
    img = np.tile(img, reps)
    y0, x0 = (img.shape[0] - h) // 2, (img.shape[1] - w) // 2
    return img[y0:y0 + h, x0:x0 + w]


def vanilla_patch(key, c, face, w, h):
    bone, _, n = c.name.partition(".")
    if key == "hen":
        if bone == "h_head" and n == "head":
            return s4.chicken("head", face)
        if bone in ("beak", "jaw") and n.startswith("bill"):
            img = s4.chicken("beak", face)
            if face in ("north", "south", "east", "west"):
                half = img.shape[0] // 2
                img = img[:half] if bone == "beak" else img[half:]
            return centre(img, w, h)
        if bone == "jaw" and n == "wattle":
            return centre(s4.chicken("red", face), w, h)
        if bone == "base" and n in ("body_a", "body_b"):
            return centre(s4.chicken("body", s4.BODY_FACE[face]), w, h)
        if bone.startswith("wing_") and n == "wing" and face in ("east", "west"):
            return centre(s4.chicken("wing", face), w, h)
        return None
    if key in ("rooster", "hollow") and bone == "h_head" and face in ("east", "west"):
        return bird_face(key, n, face, w, h)
    if key == "rider" and bone == "h_head" and n == "head":
        return d4.crop2(s4.TEX["zombie"], d4.box_rect(s4.ZOMBIE_HEAD, face), 1)
    return None


# the head's side patterns (head-local units: the head is 10 x 10 x 12 about its pivot, facing -z): the bare red face
# round the eye, the white earlobe below and behind it, the eye
FACE_PARTS = [("face", (-6, 0), (-3, 2)), ("lobe", (-0.5, 2.5), (-5, -2)), ("eye", (-4.5, -2.5), (0, 2))]


def bird_face(key, n, face, w, h):
    """The rooster's (and the hollow's feathered left side's) face, painted on the head box's sides at one texel a
    unit. East faces run front-right, west faces front-left."""
    C = r2.BLACK if key == "hollow" else r2.COLOURS
    if n == "skull":
        base, parts = "bone", [("socket", (-4.5, -2.5), (0, 2))]
    elif n in ("head", "head_left"):
        base, parts = C["hackle"], FACE_PARTS
    else:
        return None
    if key == "hollow" and n == "head_left" and face != "west":
        return None
    cols = {"face": ZONES[C["wattle"]], "lobe": ZONES["earlobe"], "eye": ZONES["eye"], "socket": ZONES["cavity"]}
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = ZONES[base]
    arr[..., 3] = 255
    half = 5.5 if n == "skull" else 6
    z0 = half if face == "east" else -half
    for u in range(w):
        z = z0 - (u + 0.5) if face == "east" else z0 + (u + 0.5)
        for v in range(h):
            y = 5 - (v + 0.5) if n != "skull" else 4.5 - (v + 0.5) - 0.5
            for part, (za, zb), (ya, yb) in parts:
                if za <= z <= zb and ya <= y <= yb:
                    arr[v, u, :3] = cols[part]
    return arr


def finished_rigs():
    """The session 3 rigs, finished the same way (unique names, decals out, split, fold, resolver), with poses."""
    egg, hegg = r2.eggs()
    rigs = {"hen": r2.hen(), "rider": s2.rider(), "rooster": r2.rooster(), "hollow": r2.rooster(True), "egg": egg,
            "hollow_egg": hegg}
    poses = {
        "hen": [(n, spec) for n, _, spec, _ in r2.HEN_POSES],
        "rider": [(n, spec) for n, _, spec in s2.RIDER_POSES] + [(n, rs) for n, _, _, rs in r2.HEN_POSES],
        "rooster": [(n, spec) for n, _, spec in r2.ROOSTER_POSES],
        "hollow": [(n, spec) for n, _, spec in r2.HOLLOW_POSES],
        "egg": [("idle", {})],
        "hollow_egg": [("idle", {}), ("face_ash", {"_show": ("glow_face_ash",)})],
    }
    tables = {}
    for key, r in rigs.items():
        for g in r.m.groups:
            g.start_visible = g.visible
        for c in r.m.cubes:
            c.name = f"{c.group.name}.{c.name}"
        s3.strip_decals(r)
        tables[key] = r3.pose_table(r, poses[key])
        d3.split_long(r.m)
        a3.fold_quarter_turns(r.m)
        _resolve(r.m, {})
    return rigs, tables


def bird_views(h, model, head_cube, lift=0.0, wide=1.0):
    mid = lift + h * 0.55
    return [
        {"name": "hero", "location": (9, 12, lift + h + 2.5), "target": (0, 0, mid), "scale": h * 1.9 * wide,
         "player": True},
        {"name": "front", "location": (0, 16, mid), "target": (0, 0, mid), "scale": h * 1.5 * wide, "player": False},
        {"name": "side", "location": (16, 0, mid), "target": (0, 0, mid), "scale": h * 1.8, "player": False},
        {"name": "back", "location": (-8, -13, lift + h + 2), "target": (0, 0, mid), "scale": h * 1.9 * wide,
         "player": False},
        {"name": "player_eye", "location": (-4.5, 8, 1.62), "target": (0, 0.5, lift + h * 0.6),
         "scale": h * 1.9 * wide, "player": False},
        s4.head_view("head", s4.centre_of(model, head_cube), (2.0, 4.0, 0.6), 2.6),
    ]


def main(argv):
    assets = Path(argv[0]) / "assets/minecraft/textures/entity"
    s4.TEX["chicken"] = np.array(Image.open(assets / "chicken/chicken_temperate.png").convert("RGBA"))
    s4.TEX["zombie"] = np.array(Image.open(assets / "zombie/zombie.png").convert("RGBA"))
    s4.OUT = OUT
    s4.ZONES = ZONES
    s4.vanilla_patch = vanilla_patch
    OUT.mkdir(parents=True, exist_ok=True)
    s2.PALETTE.update(ZONES)
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a4.ZONES, a4.GLOWING = ZONES, s4.GLOWING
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
        atlas, positions, used, height, vanilla = s4.build_atlas(key, model, keys, SIZES[key])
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
        if "--server" in argv and r3.TEST_MODELS.is_dir():
            shutil.copyfile(p, r3.TEST_MODELS / p.name)
        texels = sum(w * h for (_, _, w, h) in positions.values())
        planes = sum(1 for c in model.cubes if (np.array(c.to) - np.array(c.frm)).min() < 1e-6)
        report[name] = {"atlas": [SIZES[key], height], "islands": len(positions), "vanilla_islands": vanilla,
                        "planes": planes, "faces_buried_and_left_out": culled,
                        "fill": round(texels / (SIZES[key] * used), 2)}
        made[key] = (model, bb, atlas, g)

    hen, rider = rigs["hen"], rigs["rider"]
    for r in rigs.values():
        r.pose({})
    rider.pose(s2.RIDER_SEATED)
    seat = s2.seat_matrix(hen)
    I4 = np.eye(4)
    for mode, idx in (("colour", 2), ("grey", 3)):
        s4.textured_render([(made["hen"][0], made["hen"][1], made["hen"][idx], I4),
                            (made["rider"][0], made["rider"][1], made["rider"][idx], seat)],
                           OUT / "hen" / mode, bird_views(5.3, hen.m, "h_head.head"))
        s4.textured_render([(made["rooster"][0], made["rooster"][1], made["rooster"][idx], I4)],
                           OUT / "rooster" / mode, bird_views(6.3, rigs["rooster"].m, "h_head.head"))
        s4.textured_render([(made["hollow"][0], made["hollow"][1], made["hollow"][idx], I4)],
                           OUT / "hollow" / mode,
                           bird_views(5.2, rigs["hollow"].m, "h_head.skull", lift=1.1, wide=1.5)
                           + [{"name": "below", "location": (-5, 9, 0.5), "target": (0, 0, 4.0), "scale": 13,
                               "player": False}])
        right = np.eye(4)
        right[0, 3] = 20
        rigs["hollow_egg"].pose({"_show": ("glow_face_ash",)})
        s4.textured_render([(made["egg"][0], made["egg"][1], made["egg"][idx], I4),
                            (made["hollow_egg"][0], made["hollow_egg"][1], made["hollow_egg"][idx], right)],
                           OUT / "eggs" / mode,
                           [{"name": "front", "location": (0.6, 6, 0.7), "target": (0.6, 0, 0.6), "scale": 2.6,
                             "player": False},
                            {"name": "hero", "location": (3, 4, 1.6), "target": (0.6, 0, 0.6), "scale": 3.0,
                             "player": False}])
        rigs["hollow_egg"].pose({})
    for key, title in (("hen", "the hen (phase 1) with the Rider"), ("rooster", "the rooster (phase 2)"),
                       ("hollow", "the hollow (phase 3)"), ("eggs", "the eggs")):
        views = [p.stem for p in sorted((OUT / key / "colour").glob("*.png")) if p.stem != "texture"]
        a4.review_sheet(OUT / key, f"Gallus restart: {title}, UV and material zones (session 4)",
                        [{"name": v} for v in views], name="sheet.png")
    close = [f"{a}/{b}: {abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])):.0f}" for a, b in NEIGHBOURS
             if abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])) < 12]
    report["neighbours_too_close_in_value"] = close
    report["zones"] = {z: [list(v), round(v4.luminance(v))] for z, v in ZONES.items()}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
