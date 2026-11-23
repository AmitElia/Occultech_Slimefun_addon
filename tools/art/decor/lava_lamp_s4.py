"""Lava lamp, session 4: UV and material zones (plan: docs/art/decor/lava_lamp/plan.md).

The session 3 rig (the table lamp, approved at 1.14 blocks), every visible face mapped at 3 texels a model unit
(48 a block, the mounts' density) onto one atlas, as the flat colour of its material zone. The paint (session 5) goes
over these zones, so they are split by what it will need:
- `shell`: the slanted copper of the base and the cap (the colourway's metal, session 6);
- `ring`: the foot and the collar, the darker rings at the ends of the base;
- `lid`: the small top of the cap;
- `glass`: the liquid-filled panes, see-through (alpha 110, chosen in session 3);
- `glass_edge`: the narrow corner strips, see-through too: paint gives them the thick-glass edge highlight;
- `wax`: the blobs, opaque and full-bright (their bones are glow_).

The geometry is not snapped to the texel grid: the corner strips' exact edges (session 2) would open. Instead each
face's island is its size rounded to whole texels (at least 1), and the report gives the worst stretch. Session 5
paints in model space (a colour per point of the lamp, sampled at each texel's centre), so a highlight runs across a
panel and its strips without a seam whatever their islands' sizes.

Checks: no two touching zones closer than 12 in value (CIE L*), except the two glass zones (one material); no
half-clear texel outside the glass.

Writes docs/art/decor/lava_lamp/s4_uv/. With `install`, copies the review model into run-mythic-b's BetterModel.
Run from the repository root: python tools/art/decor/lava_lamp_s4.py [install]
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
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit.bbmodel import FACES  # noqa: E402
from bosses import archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s4_uv"
SERVER_MODELS = ROOT / "run-mythic-b/plugins/BetterModel/models"
NAME = "lava_lamp_rig"
K = 3                                   # texels a model unit: 48 a block
ATLAS_W = 256
ZONES = {
    "shell": (214, 150, 104), "ring": (124, 70, 42), "lid": (96, 54, 32),
    "glass": (250, 222, 120, 110), "glass_edge": (252, 236, 170, 110),
    "wax": (240, 64, 30),
}
GLOWING = ("wax",)
SEE_THROUGH = ("glass", "glass_edge")
NEIGHBOURS = [("shell", "ring"), ("shell", "lid"), ("shell", "glass"), ("shell", "glass_edge"), ("ring", "glass"),
              ("ring", "glass_edge"), ("glass", "wax"), ("glass_edge", "wax"), ("ring", "wax"), ("shell", "wax")]


def zone(c):
    if c.mat == "wax_red":
        return "wax"
    if c.mat == "liq_yellow":
        return "glass_edge" if ("_s1_" in c.name or "_s-1_" in c.name) else "glass"
    if c.name == "lid":
        return "lid"
    if c.name in ("foot", "collar"):
        return "ring"
    return "shell"


def rig():
    m = s3.build()
    m.name = NAME
    for c in m.cubes:
        c.mat = zone(c)
    return m


def face_dims(c, f):
    d = [c.to[j] - c.frm[j] for j in range(3)]
    return (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))


def island_keys(m):
    """(cube, face) -> (name, face, w, h, zone), sizes in whole texels; buried faces left out. Also the worst stretch."""
    keys, worst = {}, (0.0, "")
    for i, c in enumerate(m.cubes):
        for f in FACES:
            w, h = face_dims(c, f)
            if w < 1e-6 or h < 1e-6 or b4.hidden(c, f):
                continue
            tw, th = max(1, round(w * K)), max(1, round(h * K))
            for real, got in ((w * K, tw), (h * K, th)):
                s = abs(got / real - 1)
                if real >= 2 and s > worst[0]:          # one-texel slivers stretch by nature; count real faces
                    worst = (s, f"{c.name} {f}")
            keys[(i, f)] = (c.name, f, tw, th, c.mat)
    return keys, worst


def build_atlas(keys):
    b4.SIZE = ATLAS_W
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (ATLAS_W, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        col = ZONES[key[4]]
        patch = Image.new("RGBA", (w, h), col[:3] + ((col[3],) if len(col) > 3 else (255,)))
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))      # a border against bleeding
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height


# Blender coordinates (blocks, z up); the lamp stands at the origin. Orthographic: scale is the view's width in blocks.
VIEWS = [
    {"name": "hero", "location": (2.6, 3.4, 2.2), "target": (-0.35, 0, 0.8), "scale": 2.5, "player": True},
    {"name": "front", "location": (0, 8, 0.57), "target": (0, 0, 0.57), "scale": 1.35, "player": False},
    {"name": "corner", "location": (5.5, 5.5, 2.4), "target": (0, 0, 0.57), "scale": 1.35, "player": False},
    {"name": "above", "location": (2.6, 2.6, 6.5), "target": (0, 0, 0.6), "scale": 1.35, "player": False},
    {"name": "low", "location": (4.5, 4.5, 0.25), "target": (0, 0, 0.6), "scale": 1.35, "player": False},
    {"name": "glass", "location": (3.5, 5.0, 1.4), "target": (0, 0, 0.62), "scale": 0.8, "player": False},
]


def render(m, bb, atlas_path, out):
    out.mkdir(parents=True, exist_ok=True)
    boxes = [{"corners": c.corners().tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING,
              "uv": bb["elements"][i]["faces"]} for i, c in enumerate(m.cubes)]
    job_file = out / "render_job.json"
    job_file.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes,
                                    "views": VIEWS, "player_at": (-0.95, 0.0), "translucent": True}),
                        encoding="utf-8")
    result = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                             str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job_file)],
                            capture_output=True, text=True)
    if result.returncode or "TEXTURED_RENDER_DONE" not in result.stdout:
        raise SystemExit(result.stdout[-3000:] + result.stderr[-3000:])
    job_file.unlink()


def through_glass(behind, zone="glass"):
    """The colour seen through a pane of the glass zone with `behind` behind it (the game's alpha blend)."""
    col = np.array(ZONES[zone][:3], float)
    a = ZONES[zone][3] / 255
    return tuple(a * col + (1 - a) * np.array(behind, float))


def see_through_check():
    """The wax as seen through the glass against what the glass shows elsewhere: the room behind it (a lit wall of
    value 30, 50 or 70) through the front and back panes. The flat check above can't see this: half-clear glass mixes
    its own value into everything behind it."""
    rows = {}
    for wall in (30, 50, 70):
        # a grey wall of L* `wall`, as sRGB
        lin = ((wall + 16) / 116) ** 3
        v = 255 * (1.055 * lin ** (1 / 2.4) - 0.055 if lin > 0.0031308 else 12.92 * lin)
        room = through_glass(through_glass((v, v, v)))
        wax = through_glass(ZONES["wax"][:3])
        rows[f"wall L{wall}"] = {"wax_through_glass": round(v4.luminance(wax)),
                                 "room_through_glass": round(v4.luminance(room)),
                                 "apart": round(abs(v4.luminance(wax) - v4.luminance(room)))}
    return rows


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = rig()
    keys, worst = island_keys(m)
    atlas, positions, used, height = build_atlas(keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)

    a4.GLOWING = GLOWING
    lo, hi = m.bounds()
    hitbox = ((float(lo[0]), 0.0, float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, ATLAS_W, height, hitbox)
    bb["name"] = bb["model_identifier"] = NAME
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    if "install" in argv and SERVER_MODELS.is_dir():
        shutil.copyfile(p, SERVER_MODELS / p.name)

    render(m, bb, path, OUT / "colour")
    render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Lava lamp: UV and material zones (session 4)", VIEWS, name="sheet.png")

    lum = {z: v4.luminance(c[:3]) for z, c in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    alpha = np.array(atlas)[..., 3]
    glass = sum((w + 2) * (h + 2) for k, (_, _, w, h) in positions.items() if k[4] in SEE_THROUGH)  # with borders
    texels = sum(w * h for (_, _, w, h) in positions.values())
    report = {"cubes": len(m.cubes), "bones": len(m.groups), "displays": len(m.groups), "texels_per_block": 16 * K,
              "atlas": [ATLAS_W, height], "rows_used": used, "islands": len(positions),
              "faces_buried_and_left_out": culled, "fill": round(texels / (ATLAS_W * used), 2),
              "worst_stretch": f"{worst[0] * 100:.0f}% ({worst[1]})",
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()), "of_which_glass_at_most": glass,
              "neighbours_too_close_in_value": close, "wax_against_the_room_through_glass": see_through_check(),
              "zones": {z: [list(v), round(lum[z]), sum(1 for c in m.cubes if c.mat == z)] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
