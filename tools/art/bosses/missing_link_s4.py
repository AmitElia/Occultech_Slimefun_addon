"""Gallus, the Missing Link (model 2 of 4), session 4: UV and material zones (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 3 rig (missing_link_s3.py), with model 1's UV tools (ancestor_s4.py):
- every visible face mapped at one texel per model unit on one packed atlas; faces buried inside other cubes get no UV;
- the vanilla anchors pixel for pixel: the chicken's head, bill and wattle from 26.2's chicken_temperate.png at 5 pixels
  per vanilla texel, and the Rider's head and body from zombie_baby.png at 3;
- one flat colour per material zone everywhere else, with a grey copy for the value check.
The colour idea: **a white chicken that has grown dark flight feathers.** The plumage stays vanilla's chicken white,
the wings' flight feathers and the tail's frond are a dark warm slate (so the wings read against the sky from below,
where the players see it), the bony tail and shins keep model 1's ochre dinosaur skin, the feet vanilla's orange.

Run from tools/art: python bosses/missing_link_s4.py [--server]
"""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import missing_link_s2 as s2, missing_link_s3 as s3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import box_rect, crop2, grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s4_uv"
NAME = s3.NAME
SIZE = 512
TEX = as4.TEX
LIFT = s2.LIFT

ZONES = {
    "feather": (236, 234, 226),      # the white plumage, vanilla's chicken white
    "wing": (96, 86, 82),            # the flight feathers and the tail's frond: a dark warm slate
    "belly": (230, 220, 194),        # a pale cream underside
    "skin": (176, 118, 72),          # the bony tail, the shins and the fingers: model 1's ochre dinosaur skin
    "leg": (232, 170, 54),           # vanilla's chicken-leg orange: the feet
    "claw": (52, 44, 42),
    "beak": (232, 170, 54), "wattle": (204, 40, 40),   # flat fallback; the faces come from vanilla
    "comb": (204, 38, 44),
    "tooth": (250, 248, 240),
    # the aviator Rider
    "zskin": (78, 130, 62), "leather": (100, 62, 34), "leather_dk": (52, 34, 22), "goggle": (240, 186, 70),
    "scarf": (206, 50, 44), "wood": (110, 74, 42), "sign": (224, 200, 150),
    # the bomb load
    "egg": (246, 240, 222), "wicker": (192, 146, 82), "rope": (130, 100, 66),
}
# feather/belly is left out on purpose: the cream underside blends into the white (revision r1)
NEIGHBOURS = [("feather", "wing"), ("feather", "skin"), ("wing", "skin"), ("skin", "leg"),
              ("leg", "claw"), ("skin", "claw"), ("beak", "tooth"), ("feather", "comb"), ("feather", "leather"),
              ("leather", "zskin"), ("leather", "leather_dk"), ("leather", "scarf"), ("leather", "goggle"),
              ("zskin", "goggle"), ("scarf", "feather"), ("egg", "wicker"), ("wicker", "leather"),
              ("wicker", "rope"), ("rope", "egg"), ("sign", "wood"), ("zskin", "wood"), ("leather_dk", "zskin"),
              ("wing", "leather_dk")]
CHICKEN, BABY = as4.CHICKEN, as4.BABY


def vanilla_patch(c, face):
    bone = c.group.name
    if bone == "hi_head" and c.name in ("head", "bill_up"):
        if c.name == "head":
            rect = box_rect(CHICKEN["head"], face)
        else:
            if face == "down":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, True)
        img, k = TEX["chicken"], 5
    elif bone == "jaw":
        if c.name == "bill_lo":
            if face == "up":
                return None
            rect = as4.half(box_rect(CHICKEN["beak"], face), face, False)
        else:
            rect = box_rect(CHICKEN["wattle"], face)
        img, k = TEX["chicken"], 5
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


def rig():
    m = s3.build()
    s3.legalize(m)
    nudges = {}
    _resolve(m, nudges)
    split = s3.split_whole(m)
    _resolve(m, nudges)
    return m, len(nudges), split


def render(m, bb, atlas_path, out, vs, shown=None, lift=LIFT):
    """Textured renders of the bones that are shown, lifted `lift` units off the floor (it flies)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    boxes = []
    for i, c in enumerate(m.cubes):
        if (shown is None and as2.hidden(c.group)) or (shown is not None and not shown(c)):
            continue
        corners = c.corners() + np.array([0, lift, 0])
        boxes.append({"corners": corners.tolist(), "from": c.frm, "to": c.to, "glow": False,
                      "uv": bb["elements"][i]["faces"]})
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes, "views": vs,
                               "player_at": (5.0, 3.0)}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()


def views(m, lift=LIFT):
    def at(group, name):
        c = next(c for c in m.cubes if c.group.name == group and c.name == name)
        p = c.corners().mean(0) + np.array([0, lift, 0])
        return as4.to_blender(p)
    hc, rc = at("hi_head", "head"), at("rider_head", "rider_face")
    z = (lift + 28) / 16
    return [
        {"name": "hero", "location": (12, 14, z + 7), "target": (0, 0.6, z), "scale": 16.0, "player": True},
        {"name": "front", "location": (0, 18, z + 0.8), "target": (0, 0, z), "scale": 15.5, "player": False},
        {"name": "side", "location": (20, 0, z + 0.5), "target": (0, -1.6, z), "scale": 15.5, "player": False},
        {"name": "below", "location": (-5, 7, 1.62), "target": (0, 0.6, z), "scale": 15.5, "player": False},
        {"name": "top", "location": (0, 0.05, z + 18), "target": (0, -1.6, z), "scale": 16.0, "player": False},
        {"name": "face", "location": (hc[0] + 2.0, hc[1] + 5, hc[2] + 0.8), "target": tuple(hc), "scale": 4.4,
         "player": False},
        {"name": "rider", "location": (rc[0] + 3.5, rc[1] + 4.5, rc[2] + 1.6), "target": (rc[0], rc[1], rc[2] - 0.5),
         "scale": 4.4, "player": False},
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
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    vs = views(m)
    render(m, bb, path, OUT / "colour", vs)
    render(m, bb, gpath, OUT / "grey", vs)
    a4.review_sheet(OUT, "Gallus, the Missing Link: UV and material zones (session 4)", vs, name="sheet.png")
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
