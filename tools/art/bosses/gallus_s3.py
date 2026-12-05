"""Gallus, session 3: rig and pose test (plan: docs/art/bosses/gallus/overhaul/plan.md).

On top of the session 2 design lock (gallus_s2.py), unchanged in look:
- the decals (face patterns) left out, as they will be texture;
- the flicker resolver (faces sharing a plane nudged apart by a fraction of a texel), the quarter-turn fold, long cubes
  split at 46 units (an item model stops at 48);
- one flat colour per material, the glows full-bright;
- session 2's key poses as BetterModel animations; the hen's poses also exist on the Rider (seated), under the same
  names, so a pair can be compared side by side:
    /bm test occultech_gallus_hen_rig crow        /bm test occultech_gallus_rider_rig crow
Review models only, never shipped.

Run from the repository root: python tools/art/bosses/gallus_s3.py [--no-server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2  # noqa: E402
from bosses import dread_s3 as d3  # noqa: E402
from bosses import gallus_s2 as s2  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/overhaul/s3_rig"
TEST_MODELS = ROOT / "run-mythic-b/plugins/BetterModel/models"
GLOWING = ("bind", "sigil", "voidglow", "void_core", "comb_lit")


def strip_decals(r):
    for c in [c for c in r.m.cubes if id(c) in r.decals]:
        c.group.children.remove(c)
        r.m.cubes.remove(c)


def pose_table(r, poses):
    """name -> (absolute rotations of the bones that move, position keys)."""
    out = {}
    for name, spec in poses:
        r.pose(spec)
        rot = {g.name: tuple(g.rotation) for g in r.m.groups if any(abs(a - b) > 1e-6 for a, b in
                                                                    zip(g.rotation, r.rest[g.name]))}
        pos = {}
        if spec.get("_dy"):
            pos = {g.name: (0.0, float(spec["_dy"]), 0.0) for g in r.m.groups if g.parent is r.m.root}
        out[name] = (rot, pos)
    r.pose({})
    return out


def intended(m):
    tags = {"ob_hitbox": {"ob"}, "h_head": {"h"}}
    tags.update({g.name: {"glow"} for g in m.groups if g.name.startswith("glow_")})
    return tags


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(a2.PALETTE)
    a3.GLOWING = GLOWING
    d3.LIMIT = 46
    egg, hegg = s2.eggs()
    rigs = {"hen": s2.hen(), "rider": s2.rider(), "rooster": s2.rooster(), "hollow": s2.hollow(),
            "egg": egg, "hollow_egg": hegg}
    for r in rigs.values():
        for g in r.m.groups:
            g.start_visible = g.visible
    poses = {
        "hen": [(n, spec) for n, _, spec, _ in s2.HEN_POSES],
        "rider": [(n, spec) for n, _, spec in s2.RIDER_POSES] + [(n, rs) for n, _, _, rs in s2.HEN_POSES],
        "rooster": [(n, spec) for n, _, spec in s2.ROOSTER_POSES],
        "hollow": [(n, spec) for n, _, spec in s2.HOLLOW_POSES],
        "egg": [("idle", {})],
        "hollow_egg": [("idle", {}), ("face_ash", {"_show": ("glow_face_ash",)})],
    }
    summary, paths = {}, []
    for key, r in rigs.items():
        strip_decals(r)
        table = pose_table(r, poses[key])
        nudges = {}
        _resolve(r.m, nudges)
        a3.fold_quarter_turns(r.m)
        split = d3.split_long(r.m)
        name = r.m.name + "_rig"
        a3.INTENDED = intended(r.m)
        bb, _ = a3.flat_bbmodel(r.m, name, r.hitbox, [(k, v) for k, v in table.items()])
        for g in bb["groups"]:                      # bones that start hidden (the banner, the egg faces)
            src = next((x for x in r.m.groups if x.name == g["name"]), None)
            if src is not None and not src.start_visible:
                g["visibility"] = False
        path = OUT / f"{name}.bbmodel"
        path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        rep, rows = a3.report(r.m, r.hitbox, {"animations": list(table), "nudges": len(nudges), "split": split})
        longest = max((float(max(np.array(c.to) - np.array(c.frm))), c.name) for c in r.m.cubes)
        assert longest[0] <= 48, longest
        rep["longest_cube"] = list(longest)
        (OUT / f"{name}_report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        (OUT / f"{name}_pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                               encoding="utf-8")
        summary[name] = {k: rep.get(k) for k in ("cubes", "bones_with_cubes", "displays", "flicker_pairs",
                                                  "pivots_to_check", "unintended_tags", "longest_cube", "hitbox_blocks",
                                                  "nudges", "split", "animations")}
        summary[name]["top_display_bones"] = dict(list(rep["displays_per_bone"].items())[:5])
        paths.append(path)
    if "--no-server" not in argv and TEST_MODELS.is_dir():
        for p in paths:
            shutil.copyfile(p, TEST_MODELS / p.name)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
