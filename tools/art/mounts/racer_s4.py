"""F1 racer mount, session 4: UV and material zones (plan: docs/art/mounts/racer/plan.md).

Every visible face of the session 3 rig is mapped at one texel per model unit (16 a block) onto one 512-wide atlas, as
the flat colour of its material zone. Buried faces get no texture and are never drawn. The livery (session 5) is
painted over the zones, so they are split by what the paint will need:
- `body`: the livery's ground (tub, nose, sidepods, airbox, cover);
- `wing`: the aero in bare carbon, where the livery's accents go (endplates, flap edges);
- `carbon`: the floor, cockpit, diffuser, crash structure; `susp`: wishbones and pushrods, darker still;
- `halo`: titanium; `inlet`: the dark of the openings; `plank`: the wooden skid block under the floor;
- `tyre`, `rim` (machined alloy), the hub in carbon; `light`: the rain light (full-bright); `seat`.

Checks: every face whole texels; no two touching zones closer than 12 in value (CIE L*); no half-clear texel.

Run from the repository root: python tools/art/mounts/racer_s4.py [--no-server]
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
from bosses.dread_s4 import grey, island_keys  # noqa: E402
import racer_s2 as s2  # noqa: E402
import racer_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s4_uv"
NAME = "racer_mount_rig"
SIZE = 512
ZONES = {
    "body": (198, 200, 206), "wing": (58, 58, 66), "carbon": (40, 40, 46), "susp": (28, 28, 32),
    "halo": (92, 94, 104), "inlet": (10, 10, 13), "body_dark": (138, 112, 80), "tyre": (30, 30, 33),
    "rim": (156, 158, 166), "light": (236, 42, 40), "seat": (92, 84, 76),
}
GLOWING = ("light",)
# zones that meet on the model and must stay apart in value
NEIGHBOURS = [("body", "carbon"), ("body", "wing"), ("body", "halo"), ("body", "inlet"), ("tyre", "rim"),
              ("rim", "carbon"), ("carbon", "body_dark"), ("halo", "carbon"), ("seat", "carbon"), ("body", "susp")]


def build_rig():
    m = s2.build_rig()
    s3.layer_wheels(m)
    s3.simplify(m)
    _resolve(m, {})
    return m


def build_atlas(keys):
    b4.SIZE = SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (SIZE, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        mat = key[4]
        patch = Image.new("RGBA", (w, h), ZONES[mat] + (255,))
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))      # a border against bleeding
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height


# Blender coordinates (blocks, z up); the car faces +y. Orthographic: scale is the view's width in blocks.
VIEWS = [
    {"name": "hero", "location": (6.5, 8.0, 3.6), "target": (0, 0.2, 0.5), "scale": 8.4, "player": True},
    {"name": "side", "location": (14, 0, 0.8), "target": (0, 0, 0.8), "scale": 7.9, "player": False},
    {"name": "front", "location": (0, 14, 0.8), "target": (0, 0, 0.8), "scale": 3.4, "player": False},
    {"name": "top", "location": (0, 0.6, 14), "target": (0, 0, 0), "scale": 10.4, "player": False},
    {"name": "rear", "location": (-5.5, -7.5, 3.2), "target": (0, -0.4, 0.6), "scale": 7.6, "player": False},
    {"name": "player_eye", "location": (-6.0, 6.0, 1.62), "target": (0, 0.3, 0.5), "scale": 8.0, "player": False},
    {"name": "cockpit", "location": (2.0, -2.2, 2.8), "target": (0, 0.3, 0.8), "scale": 3.4, "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    palette = dict(s2.PALETTE, **ZONES)
    a2.PALETTE = palette
    a4.ZONES, a4.GLOWING = ZONES, GLOWING

    m = build_rig()
    m.name = NAME
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, missing
    off = v4.check_density(m)
    if off:
        raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
    keys = island_keys(m)
    atlas, positions, used, height = build_atlas(keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)
    poses = s3.pose_animations(m)
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, SIZE, height, s2.HITBOX, poses)
    bb["animations"].append(s3.roll_clip(m))
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--no-server" not in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)

    a4.render(m, bb, path, OUT / "colour", VIEWS)
    a4.render(m, bb, gpath, OUT / "grey", VIEWS)
    a4.review_sheet(OUT, "F1 racer: UV and material zones (session 4)", VIEWS, name="sheet.png")

    lum = {z: v4.luminance(c) for z, c in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    texels = sum(w * h for (_, _, w, h) in positions.values())
    alpha = np.array(atlas)[..., 3]
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [SIZE, height], "rows_used": used,
              "islands": len(positions), "faces_buried_and_left_out": culled,
              "fill": round(texels / (SIZE * used), 2),
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
              "neighbours_too_close_in_value": close,
              "zones": {z: [list(v), round(lum[z])] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
