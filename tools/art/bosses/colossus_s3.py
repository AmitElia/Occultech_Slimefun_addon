"""Corrupted Colossus, session 3: rig and pose test (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

On top of the session 2 design lock (colossus_s2.py):
- the draw cost cut from 169 displays to under 100. BetterModel draws a bone as one item display, plus one for every
  cube angle it can't keep inside the bone's item model, so the parts were set on shared angles:
  - the rest spine at exactly 45 degrees (hips 3 units lower, so the height stays);
  - the shell plates bent out by 22.5 or 45 degrees along the hole's straight sides and its hip end;
  - the torches upright, the tendrils straight out of their patch, the cracks zigzagging at +-22.5 degrees;
  - the fists' back, knuckles and thumb at 22.5 degrees, the face level;
- glow bones, so session 6 can tint the light per part:
  - `glow_circuit`: the back's machine, the chest lamp, the core;
  - `glow_rot`: the body's sculk spots and cracks, which flare in the overload;
  - `glow_eyes`: the eyes, the cheek veins, the head's crack and spots;
  - `glow_arm_<side>`, `glow_fore_<side>`, `glow_thigh_<side>`: the dust, bulbs and bracer torches on the limbs;
- the flicker resolver, the quarter-turn fold, long cubes split at 46 units;
- one flat colour per material (the glows full-bright), so the rig can be seen in game before texturing;
- the session 2 key poses as BetterModel animations (`/bm test occultech_corrupted_colossus_rig slam`), with a
  position key that sets each pose on the floor and the V8's pistons racing in the overload.
Review model only, never shipped.

Run from the repository root: python tools/art/bosses/colossus_s3.py [--no-server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2  # noqa: E402
from bosses import colossus_s2 as s2, colossus_take2 as t2  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s2 import bones_of, move  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s3_rig"
NAME = "occultech_corrupted_colossus_rig"
SERVERS = [ROOT / "run/plugins/BetterModel/models", ROOT / "run-mythic-b/plugins/BetterModel/models"]
GLOWING = ("eye", "redstone", "redblock", "lamp", "bulb", "corrupt", "dust_decal", "crack_decal", "circuit_decal",
           "tear_decal")


def glow_bone(bone, mat):
    if mat == "lamp":                                  # the redstone lamps keep vanilla's warm colour: bones of their own
        if bone == "body":
            return "glow_lamp_chest"
        if bone.startswith("arm_"):
            return f"glow_lamp_{bone[4:]}"
    if bone == "body":
        return "glow_cracks" if mat in ("corrupt", "crack_decal") else "glow_engine"
    if bone in ("hi_head", "glow_eyes"):
        return "glow_eyes"
    for part, short in (("arm_", "arm"), ("forearm_", "fore"), ("thigh_", "thigh"), ("shin_", "shin")):
        if bone.startswith(part):
            # glow_wire_*: BetterModel drops the glow_ tag from a bone's name, so glow_arm_left would collide with
            # the arm bone arm_left (session 8)
            return f"glow_wire_{short}_{bone[len(part):]}"
    return None


def add_glow_bones(m):
    B = bones_of(m)
    for c in list(m.cubes):
        if c.mat not in GLOWING:
            continue
        name = glow_bone(c.group.name, c.mat)
        if name is None:
            continue
        if name not in B:
            parent = c.group
            B[name] = parent.group(name, tuple(parent.origin))
        if c.group is not B[name]:
            move(c, B[name])
    return [n for n in B if n.startswith("glow_")]


def finish(m):
    nudges = {}
    _resolve(m, nudges)
    a3.fold_quarter_turns(m)
    return nudges, split_long(m)


def pose_table(m, info):
    """Per pose: the bones' absolute rotations, and position keys (the root set down on the floor, the piston)."""
    table = {}
    for key, spec in s2.POSES.items():
        s2.pose(m, info, spec)
        rot = {g.name: tuple(g.rotation) for g in m.groups if any(abs(v) > 1e-6 for v in g.rotation)}
        raw = s2.boxes(m, ground=False)
        low = min(min(p[1] for p in b["corners"]) for b in raw)
        pos = {}
        if abs(low) > 1e-3:
            pos["colossus"] = (0.0, float(-low), 0.0)
        for pname, travel in s2.piston_travel(info, spec).items():
            pos[pname] = tuple(float(v) for v in travel)
        table[key] = (rot, pos)
    s2.pose(m, info, {})
    return table


def intended(m):
    tags = {"ob_hitbox": {"ob"}, "hi_head": {"hi"}}
    tags.update({g.name: {"glow"} for g in m.groups if g.name.startswith("glow_")})
    return tags


VIEWS = [
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 34, "height": 4.0, "dist": 11.5, "target_z": 2.6},
    {"name": "flat", "mode": "flat", "camera": "persp", "yaw": -24, "height": 3.2, "dist": 10.5, "target_z": 2.6,
     "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):                         # generated files only: the README stays
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a3.GLOWING = GLOWING
    m, info = s2.build_rig()
    glows = add_glow_bones(m)
    nudges, split = finish(m)
    hitbox = s2.hitbox_bounds(m)
    poses = pose_table(m, info)
    a3.INTENDED = intended(m)
    bb, img = a3.flat_bbmodel(m, NAME, hitbox, poses.items())
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    img.resize((256, 256), Image.NEAREST).save(OUT / "material_atlas.png")
    rep, rows = a3.report(m, hitbox, {"animations": list(poses), "nudges": len(nudges), "split": split,
                                       "glow_bones": glows,
                                       "position_keys": {k: sorted(p) for k, (_, p) in poses.items() if p}})
    longest = max((float(max(np.array(c.to) - np.array(c.frm))), c.name) for c in m.cubes)
    rep["longest_cube"] = list(longest)
    assert longest[0] <= 48, longest
    (OUT / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (OUT / "pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8")
    # the poses again, from the finished rig (flat colours as in game, and clay)
    for key, spec in s2.POSES.items():
        s2.pose(m, info, spec)
        v2.run_blender(s2.boxes(m), OUT / "poses" / key, VIEWS)
    s2.pose(m, info, {})
    tw, th, pad, top = 360, 280, 10, 56
    keys = list(s2.POSES)
    sh = Image.new("RGB", (pad + len(keys) * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(sh)
    dr.text((pad, 12), f"Corrupted Colossus, session 3: the finished rig ({rep['displays']} displays), every pose",
            font=sheet._font(24), fill=sheet.INK)
    for c, key in enumerate(keys):
        for r, v in enumerate(("clay", "flat")):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            sh.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), s2.TITLES[key][:46], font=sheet._font(14), fill=sheet.DIM)
    sh.save(OUT / "poses.png")
    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    summary = {k: rep.get(k) for k in ("cubes", "bones_with_cubes", "displays", "flicker_pairs", "pivots_to_check",
                                       "unintended_tags", "longest_cube", "hitbox_blocks", "nudges", "split",
                                       "glow_bones")}
    summary["displays_per_bone"] = rep["displays_per_bone"]
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
