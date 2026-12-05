"""Gallus, the Missing Link (model 2 of 4), session 3: rig and pose test (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 2 design lock (missing_link_s2.py), with model 1's rig tools (ancestor_s3.py):
- the draw cost: every cube set on the nearest free angle when one is close (a box looks the same under any quarter
  turn, so its sides are swapped to match), the rest rounded onto a shared 22.5-degree grid;
- unique cube names (the flicker resolver finds cubes by name), staggered prism pairs, the flicker resolver, and
  sides longer than 46 units cut into whole-texel pieces;
- one flat colour per material, so the rig can be seen in game before texturing;
- the ten key poses as BetterModel animations (`/bm test occultech_gallus_missing_link_rig swoop`): the floor poses
  (crash, takeoff) set down by a position key on the root, the thrown Rider by one on `rider`.
Review model only, never shipped.

Run from tools/art: python bosses/missing_link_s3.py [--no-server] [--no-render]
"""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s3 as as3  # noqa: E402
from bosses import missing_link_s2 as s2  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s3_rig"
NAME = "occultech_gallus_missing_link_rig"
SERVERS = as3.SERVERS
legalize, split_whole, flat_bbmodel = as3.legalize, as3.split_whole, as3.flat_bbmodel


def build(name=NAME):
    m = s2.build()
    m.name = name
    for c in m.cubes:                      # unique names (the flicker resolver finds cubes by name)
        side = c.group.name.rsplit("_", 1)[-1]
        if side in ("left", "right") and not c.name.endswith(side):
            c.name = f"{c.name}_{c.group.name}" if c.group.name.startswith("rider") else f"{c.name}_{side}"
        if c.group.name == "rider_head" and c.name == "head":
            c.name = "rider_face"          # the Rider's head box (vanilla's baby zombie head, session 4)
    dup = [n for n, k in Counter(c.name for c in m.cubes).items() if k > 1]
    assert not dup, dup
    as3.stagger_prisms(m)
    return m


def pose_table(m):
    """Per pose: absolute bone rotations, position keys (the floor poses set down, the thrown Rider) and scale keys."""
    table = {}
    for key, spec in s2.POSES.items():
        as2.apply(m, spec)
        rot = {g.name: tuple(g.rotation) for g in m.groups if any(abs(v) > 1e-6 for v in g.rotation)}
        pos = {name: tuple(float(v) for v in o) for name, o in spec.get("off", {}).items()}
        if key in s2.GROUND:
            low = min(min(p[1] for p in b["corners"]) for b in as2.boxes(m, ground=False))
            if abs(low) > 1e-3:
                pos["missing_link"] = (0.0, float(-low), 0.0)
        table[key] = (rot, pos, dict(spec.get("scale", {})))
    as2.reset(m)
    return table


VIEWS = [
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 9.0, "dist": 17, "target_z": 3.2},
    {"name": "flat", "mode": "flat", "camera": "persp", "yaw": -30, "height": 8.0, "dist": 17, "target_z": 3.2,
     "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    a2.PALETTE = dict(as2.PALETTE)
    v2.PALETTE.update(as2.PALETTE)
    a3.GLOWING = ()
    a3.INTENDED = {"hi_head": {"hi"}, "ob_hitbox": {"ob"}}
    from bosses import volley_crone_s3 as v3
    m = build()
    before, _ = v3.display_count(m)
    snapped, gridded, worst = legalize(m)
    nudges = {}
    _resolve(m, nudges)
    split = split_whole(m)
    _resolve(m, nudges)
    hitbox = s2.hitbox_bounds()
    poses = pose_table(m)
    bb, img = flat_bbmodel(m, hitbox, poses)
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    img.resize((256, 256), Image.NEAREST).save(OUT / "material_atlas.png")
    rep, rows = a3.report(m, hitbox, {"animations": list(poses), "nudges": len(nudges), "split": split,
                                      "displays_session2": before, "snapped_to_free_angle": snapped,
                                      "rounded_to_grid": gridded, "worst_angle_change_deg": worst,
                                      "position_keys": {k: sorted(p) for k, (_, p, _) in poses.items() if p}})
    rep["longest_cube"] = list(max((float(max(np.array(c.to) - np.array(c.frm))), c.name) for c in m.cubes))
    (OUT / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (OUT / "pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8")
    if "--no-render" not in argv:
        from concurrent.futures import ThreadPoolExecutor

        def one(key):
            mm = build()
            legalize(mm)
            as2.apply(mm, s2.POSES[key])
            v2.run_blender(s2.placed(mm, key), OUT / "poses" / key, VIEWS)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(one, s2.POSES))
        sheet_img(rep["displays"])
    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    print(json.dumps({k: rep.get(k) for k in ("cubes", "displays", "displays_session2", "snapped_to_free_angle",
                                               "rounded_to_grid", "worst_angle_change_deg", "flicker_pairs",
                                               "pivots_to_check", "unintended_tags", "longest_cube", "split")},
                     indent=1))
    print(json.dumps(rep["displays_per_bone"]))


def sheet_img(displays):
    tw, th, pad, top = 330, 270, 10, 56
    keys = list(s2.POSES)
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 4 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), f"Gallus, the Missing Link, session 3: the finished rig ({displays} displays), every pose",
            font=sheet._font(24), fill=sheet.INK)
    for i, key in enumerate(keys):
        c, block = i % 5, i // 5
        for r, v in enumerate(("clay", "flat")):
            x, y = pad + c * (tw + pad), top + (block * 2 + r) * (th + 26 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            if r == 1:
                dr.text((x, y + th + 4), s2.TITLES[key], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")


if __name__ == "__main__":
    main(sys.argv[1:])
