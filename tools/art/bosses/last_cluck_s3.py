"""Gallus, the Last Cluck (model 4 of 4), session 3: rig and pose test (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 2 design lock (last_cluck_s2.py), with the rig tools of models 1-3 (ancestor_s3.py), for all
three of this model's rigs: the jockey, the shell-pants chick and the fight eggs.
- the draw cost: every cube set on the nearest free angle, the rest rounded onto the 22.5-degree grid; tilted masses
  keep their tilt on the bone (a rest rotation), which costs nothing;
- unique cube names, the flicker resolver, and sides longer than 46 units cut (none at this size);
- one flat colour per material, so the rigs can be seen in game before texturing;
- the key poses as BetterModel animations (`/bm test occultech_gallus_last_cluck_rig run`). Keys are offsets from each
  bone's rest rotation. Every pose is set on the floor by a position key on the root (the flutter 1 block up); the
  Rider bounced or sat on the floor by one on `rider`, turned into its parent's frame.
Review models only, never shipped.

Run from tools/art: python bosses/last_cluck_s3.py [--no-server] [--no-render]
"""
import json
import shutil
import sys
from collections import Counter
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s3 as as3  # noqa: E402
from bosses import last_cluck_s2 as s2  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s3_rig"
RIGS = {"cluck": "occultech_gallus_last_cluck_rig", "chick": "occultech_gallus_chick_rig",
        "egg": "occultech_gallus_egg_rig"}
HITBOX = {"cluck": s2.hitbox_bounds(), "chick": ((-4.0, 0.0, -5.0), (4.0, 16.0, 5.0)),
          "egg": ((-4.0, 0.0, -4.0), (4.0, 12.0, 4.0))}
POSES = {"cluck": s2.POSES, "chick": s2.CHICK_POSES, "egg": {}}
SERVERS = as3.SERVERS
legalize, split_whole = as3.legalize, as3.split_whole


def build(kind):
    m = s2.build(kind)
    m.name = RIGS[kind]
    for c in m.cubes:                      # unique names (the flicker resolver finds cubes by name)
        side = c.group.name.rsplit("_", 1)[-1]
        if side in ("left", "right") and not c.name.endswith(side):
            c.name = f"{c.name}_{side}"
    dup = [n for n, k in Counter(c.name for c in m.cubes).items() if k > 1]
    assert not dup, dup
    return m


def pose_table(m, poses):
    """Per pose: absolute bone rotations (offsets from the rest are made later), position keys (the root set on the
    floor, the flutter lifted, the Rider bounced or set on the floor beside the hen)."""
    table = {}
    B = s2.bones_of(m)
    for key, spec in poses.items():
        s2.apply(m, spec)
        rot = {g.name: tuple(g.rotation) for g in m.groups
               if any(abs(a - b) > 1e-6 for a, b in zip(g.rotation, g.rest))}
        bx = as2.boxes(m, ground=False, palette=s2.PALETTE)
        rider = s2.rider_names(m) if spec.get("rider_at") else set()
        low = min(p[1] for b in bx if b["name"] not in rider for p in b["corners"])
        offs = {n: np.array(o, float) for n, o in spec.get("off", {}).items()}
        top = m.groups[0].name
        root = offs.pop(top, np.zeros(3)) + np.array([0, -low + spec.get("lift", 0), 0])
        if rider:
            pts = np.array([p for b in bx if b["name"] in rider for p in b["corners"]])
            at = spec["rider_at"]
            shift = np.array([at[0] - (pts[:, 0].min() + pts[:, 0].max()) / 2, -(pts[:, 1].min() - low),
                              at[1] - (pts[:, 2].min() + pts[:, 2].max()) / 2])
            offs["rider"] = offs.get("rider", np.zeros(3)) + shift
        pos = {top: tuple(float(v) for v in root)}
        for n, o in offs.items():               # a position key moves a bone in its parent's frame
            R = B[n].parent.world_matrix()[:3, :3]
            pos[n] = tuple(float(v) for v in np.linalg.solve(R, o))
        table[key] = (rot, pos)
    s2.reset(m)
    return table


VIEWS = [
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 1.5, "dist": 4.0, "player": False,
     "lens": 40},
    {"name": "flat", "mode": "flat", "camera": "persp", "yaw": -30, "height": 1.4, "dist": 4.0, "player": False,
     "lens": 40},
]


def resolve(m, nudges):
    """The flicker resolver, per variant for the eggs: the variants share one spot but are never shown together."""
    if m.groups[0].name != "egg":
        return _resolve(m, nudges)
    for top in m.groups[0].children:
        if hasattr(top, "children"):
            subset = [c for c in m.cubes if any(g is top for g in as2.subtree_up(c.group))]
            _resolve(SimpleNamespace(cubes=subset), nudges)


def rig(kind, v3):
    m = build(kind)
    before, _ = v3.display_count(m)
    snapped, gridded, worst = legalize(m)
    nudges = {}
    resolve(m, nudges)
    split = split_whole(m)
    resolve(m, nudges)
    poses = pose_table(m, POSES[kind])
    bb, img = a3.flat_bbmodel(m, m.name, HITBOX[kind], list(poses.items()))
    path = OUT / f"{m.name}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    img.resize((256, 256), Image.NEAREST).save(OUT / f"material_atlas_{kind}.png")
    rep, rows = a3.report(m, HITBOX[kind], {"animations": list(poses), "nudges": len(nudges), "split": split,
                                            "displays_session2": before, "snapped_to_free_angle": snapped,
                                            "rounded_to_grid": gridded, "worst_angle_change_deg": worst,
                                            "position_keys": {k: sorted(p) for k, (_, p) in poses.items() if p}})
    return path, rep, rows


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    a2.PALETTE = dict(as2.PALETTE)
    v2.PALETTE.update(as2.PALETTE)
    a3.GLOWING = ()
    a3.INTENDED = {"ob_hitbox": {"ob"}}
    from bosses import volley_crone_s3 as v3
    report, paths = {}, []
    for kind in RIGS:
        path, rep, rows = rig(kind, v3)
        paths.append(path)
        report[kind] = rep
        (OUT / f"pivots_{kind}.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                               encoding="utf-8")
    (OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if "--no-render" not in argv:
        def one(job):
            kind, key = job
            mm = build(kind)
            legalize(mm)
            s2.apply(mm, POSES[kind][key])
            views = VIEWS if kind == "cluck" else [dict(v, dist=2.4, height=0.9) for v in VIEWS]
            v2.run_blender(s2.placed(mm, key, POSES[kind]), OUT / "poses" / kind / key, views)
        jobs = [(k, p) for k in ("cluck", "chick") for p in POSES[k]]
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(one, jobs))
        sheet_img({k: report[k]["displays"] for k in RIGS})
    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                for p in paths:
                    shutil.copyfile(p, folder / p.name)
    for kind, rep in report.items():
        print(kind, json.dumps({k: rep.get(k) for k in ("cubes", "displays", "displays_session2",
                                                        "snapped_to_free_angle", "rounded_to_grid",
                                                        "worst_angle_change_deg", "flicker_pairs", "pivots_to_check",
                                                        "unintended_tags", "split", "nudges")}))
        print("  per bone:", json.dumps(rep["displays_per_bone"]))


def sheet_img(displays):
    tw, th, pad, top = 300, 250, 10, 56
    rows = [("cluck", k, s2.TITLES[k]) for k in s2.POSES] + [("chick", k, s2.CHICK_TITLES[k]) for k in s2.CHICK_POSES]
    cols = 5
    n = len(rows)
    img = Image.new("RGB", (pad + cols * (tw + pad), top + ((n + cols - 1) // cols) * 2 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), f"Gallus, the Last Cluck, session 3: the finished rigs (jockey {displays['cluck']}, chick "
                       f"{displays['chick']}, egg {displays['egg']} displays), every pose", font=sheet._font(22),
            fill=sheet.INK)
    for i, (kind, key, title) in enumerate(rows):
        c, block = i % cols, i // cols
        for r, v in enumerate(("clay", "flat")):
            x, y = pad + c * (tw + pad), top + (block * 2 + r) * (th + 26 + pad)
            img.paste(sheet._tile(OUT / "poses" / kind / key / f"{v}.png", tw, th), (x, y))
            if r == 1:
                dr.text((x, y + th + 4), ("chick: " if kind == "chick" else "") + title, font=sheet._font(14),
                        fill=sheet.DIM)
    img.save(OUT / "poses.png")


if __name__ == "__main__":
    main(sys.argv[1:])
