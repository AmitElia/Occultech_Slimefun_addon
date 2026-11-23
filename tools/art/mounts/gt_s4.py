"""GT convertible, session 4: UV and material zones (plan: docs/art/mounts/gt/plan.md).

Every visible face of the session 3 rig is mapped at 3 texels a model unit (48 a block, the racer's final density)
onto one 1024-wide atlas, as the flat colour of its material zone. The paint (session 5) goes over these zones, so
they are split by what it will need:
- `paint`: the livery's ground (the whole lofted body, the blades in the intakes);
- `carbon`: splitter, spoiler lip, diffuser; `trim`: the dark bits (intake frames, shut line, fins, pillars, header,
  floor, wells, door scoop, mirrors' undersides); `grille`: the openings' mesh (kidneys, intakes, gill, pipe bores);
- `chrome`: kidney frames, gill bar, pipes; `rim`, `tyre`;
- `lens` (the dark headlight lens), `head` (the day lights, full-bright), `laser` (the blue accent, full-bright),
  `tail_dark` (the smoked taillight and the reflectors), `tail` (the light bars, full-bright);
- `leather`, `seat` (the seat pads), `cabin` (floor and dash), `steering`, `cover` (the tonneau and the plate);
- `glass`: see-through (its alpha kept).

Before mapping, every cube is snapped to whole texels again: session 3's shared turns refit panels to any size.

Checks: every face whole texels; no two touching zones closer than 12 in value (CIE L*); no half-clear texel except
the glass.

Run from the repository root: python tools/art/mounts/gt_s4.py [--no-server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import gt_s2 as s2  # noqa: E402
import gt_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s4_uv"
NAME = "gt_mount_rig"
K = 3                                          # texels a model unit: 48 a block
ATLAS_W = 1024
ZONES = {
    "paint": (150, 154, 162), "carbon": (44, 44, 50), "trim": (74, 74, 82), "grille": (10, 10, 13),
    "chrome": (212, 216, 224), "rim": (156, 158, 166), "tyre": (30, 30, 33),
    "lens": (38, 42, 50), "head": (236, 242, 255), "laser": (70, 130, 255), "tail_dark": (110, 18, 22),
    "tail": (226, 44, 38), "leather": (176, 120, 72), "seat": (92, 84, 76), "cabin": (40, 38, 40),
    "steering": (26, 26, 30), "cover": (60, 60, 66), "glass": (150, 180, 200, 110),
}
GLOWING = ("head", "tail", "laser")
SEE_THROUGH = ("glass",)
# zones that meet on the model and must stay apart in value
NEIGHBOURS = [("paint", "trim"), ("paint", "grille"), ("paint", "chrome"), ("paint", "carbon"), ("paint", "lens"),
              ("paint", "tail_dark"), ("paint", "cover"), ("grille", "chrome"), ("grille", "trim"),
              ("grille", "carbon"), ("carbon", "trim"), ("carbon", "chrome"), ("tyre", "rim"), ("lens", "head"),
              ("tail_dark", "tail"), ("leather", "cabin"), ("leather", "seat"), ("cabin", "paint"),
              ("trim", "chrome")]


def build_rig():
    m, _, _ = s3.finished()
    s2.snap(m)                                 # whole texels again (the shared turns refit sizes freely)
    s3.raise_seats(m)
    _resolve(m, {})
    centre_wheels(m)
    return m


def centre_wheels(m):
    """Every wheel's parts back on its axle in their layers, after the flicker pass: the eight tyre bars inside (each
    0.06 units along from the last, so no two share a plane), the rim half a unit proud of them, the hub a unit. The
    flicker pass had pushed some tyre bars up to 0.8 units sideways, past the rim, covering its diagonal spokes."""
    for g in m.groups:
        if not g.name.startswith("wheel_"):
            continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        tyres = sorted((c for c in cubes if "_tyre" in c.name), key=lambda c: c.name)
        w = tyres[0].to[0] - tyres[0].frm[0]
        centre = g.origin[0]
        for c in cubes:
            if "_tyre" in c.name:
                mid, half = centre + 0.06 * (int(c.name[-1]) - 3.5), w / 2
            elif "_rim" in c.name:                      # the four bars of each octagon 0.07 apart (the flicker check counts 0.05 as one plane)
                mid, half = centre + 0.07 * (int(c.name[-1]) - 1.5), w / 2 + 0.5
            else:
                mid, half = centre + 0.07 * (int(c.name[-1]) - 1.5), w / 2 + 1.0
            c.frm[0], c.to[0] = mid - half, mid + half
            c.origin[0] = mid


def check_density(model):
    off = []
    for c in model.cubes:
        for i in range(3):
            size = (c.to[i] - c.frm[i]) * K
            if abs(size - round(size)) > 1e-4:
                off.append(f"{c.name} axis {i}: {size / K}")
    return off


def island_keys(model):
    """(cube, face) -> (name, face, width, height in texels, zone, index); buried faces left out."""
    keys = {}
    for i, c in enumerate(model.cubes):
        d = [c.to[j] - c.frm[j] for j in range(3)]
        for f in v4.FACES if hasattr(v4, "FACES") else a4.FACES:
            w, h = (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))
            w, h = int(round(w * K)), int(round(h * K))
            if not w or not h or b4.hidden(c, f):
                continue
            keys[(i, f)] = (c.name, f, w, h, c.mat, i)
    return keys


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


def to_blender(p):
    return (float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16)


# Blender coordinates (blocks, z up); the car faces +y. Orthographic: scale is the view's width in blocks.
VIEWS = [
    {"name": "hero", "location": (7.5, 9.5, 4.2), "target": (0, 0.2, 0.6), "scale": 9.6, "player": True},
    {"name": "side", "location": (16, 0, 0.9), "target": (0, 0, 0.9), "scale": 7.6, "player": False},
    {"name": "front", "location": (0, 16, 0.9), "target": (0, 0, 0.9), "scale": 3.6, "player": False},
    {"name": "top", "location": (0, 0.4, 16), "target": (0, 0, 0), "scale": 10.6, "player": False},
    {"name": "rear", "location": (-6.5, -8.5, 3.6), "target": (0, -0.4, 0.7), "scale": 8.6, "player": False},
    {"name": "nose", "location": (2.6, 8.0, 2.0), "target": (0, 3.0, 0.55), "scale": 3.4, "player": False},
    {"name": "tail", "location": (-2.6, -8.0, 2.2), "target": (0, -3.1, 0.6), "scale": 3.4, "player": False},
    {"name": "cabin", "location": (2.2, -2.8, 3.6), "target": (0, 0.2, 0.9), "scale": 3.8, "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    palette = dict(s2.PALETTE, **{z: c[:3] for z, c in ZONES.items()})
    a2.PALETTE = palette
    a4.ZONES, a4.GLOWING = {z: c[:3] for z, c in ZONES.items()}, GLOWING

    m = build_rig()
    m.name = NAME
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, missing
    off = check_density(m)
    if off:
        raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
    keys = island_keys(m)
    atlas, positions, used, height = build_atlas(keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, ATLAS_W, height, s3.HITBOX, s3.pose_animations())
    bb["animations"].append(s3.roll_clip(m))
    for a in bb["animations"]:
        a["override"] = True
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--no-server" not in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)

    a4.render(m, bb, path, OUT / "colour", VIEWS)
    a4.render(m, bb, gpath, OUT / "grey", VIEWS)
    a4.review_sheet(OUT, "GT convertible: UV and material zones (session 4)", VIEWS, name="sheet.png")

    lum = {z: v4.luminance(c[:3]) for z, c in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    texels = sum(w * h for (_, _, w, h) in positions.values())
    alpha = np.array(atlas)[..., 3]
    glass = sum((w + 2) * (h + 2) for k, (_, _, w, h) in positions.items() if k[4] in SEE_THROUGH)   # with borders
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "texels_per_block": 16 * K,
              "atlas": [ATLAS_W, height], "rows_used": used, "islands": len(positions),
              "faces_buried_and_left_out": culled, "fill": round(texels / (ATLAS_W * used), 2),
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()), "of_which_glass": glass,
              "neighbours_too_close_in_value": close,
              "zones": {z: [list(v), round(lum[z])] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
