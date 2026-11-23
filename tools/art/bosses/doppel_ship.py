"""Doppelganger, session 8: ship (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Turns session 7's rigs into the shipped models, in `src/main/models/`:
- `occultech_doppelganger`: the boss. Its player-limb bones draw the copied player's skin and armor, from the profile
  the fight gives the model.
  - The strings (`glow_strand_*`) and the porcelain shells (`blank_*`) start hidden; the fight shows and hides them
    by part visibility at the times in session 7's `visibility.json`.
  - The clips carry no review hide-keys.
  - No `tag_name` bone: the carrier's own name tag shows the copied name.
- `occultech_doppelganger_echo`: the dark echo (rise, run, strike, sink).
- `occultech_doppelganger_echo_ghost`: an afterimage (fade_run, fade_run2, fade_strike).

A reflection needs no model: a Mannequin wearing the owner's profile already is one.

Checks: no half-clear texels, no zero scales, every glow bone's name clear of a real bone's once BetterModel drops its
`glow_` tag, and the hidden parts named as the code expects.

Run from the repository root, after doppel_s7.py: python tools/art/bosses/doppel_ship.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import doppel_s2 as s2, doppel_s3 as s3, doppel_s4 as s4, doppel_s6 as s6, doppel_s7 as s7  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402
from bosses.dread_s7 import animations  # noqa: E402

MODELS = ROOT / "src/main/models"
OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s8_ship"
HIDDEN = [f"glow_strand_{k}" for k in s2.STRANDS] + [f"blank_{limb}" for limb in s7.LIMBS]


def drop_group(bb, name):
    """Removes a bone (and its cubes) from a finished .bbmodel dict."""
    uid = next((g["uuid"] for g in bb["groups"] if g["name"] == name), None)
    if uid is None:
        return
    gone = set()

    def prune(nodes):
        out = []
        for n in nodes:
            if isinstance(n, dict):
                if n["uuid"] == uid:
                    gone.update(c for c in n.get("children", []) if isinstance(c, str))
                    continue
                n["children"] = prune(n.get("children", []))
            out.append(n)
        return out
    bb["outliner"] = prune(bb["outliner"])
    bb["groups"] = [g for g in bb["groups"] if g["uuid"] != uid]
    bb["elements"] = [e for e in bb["elements"] if e["uuid"] not in gone]


def ship(name, source, builder, kind, clips, hitbox, uvs, hidden=()):
    m, B = builder()
    s3.strip_preview(m)
    for g in m.groups:
        g.visible = g.name not in hidden
    split_long(m)
    for c in m.cubes:
        if c.mat == "drip":
            c.frm = [float(np.floor(v)) for v in c.frm]
            c.to = [float(np.ceil(v)) for v in c.to]
    _, faces_uv, _ = s4.build(m, kind, uvs, None)
    atlas = s6.OUT / f"{source}.png"
    alpha = np.array(Image.open(atlas))[..., 3]
    assert not ((alpha > 0) & (alpha < 255)).any(), "half-clear texels in " + source
    bb = s4.to_bbmodel(m, name, atlas, faces_uv, hitbox, {})
    anims = []
    for clip, spec in clips.items():
        tr = s7.sample(m, B, spec[0], spec[1], spec[2], spec[3] if len(spec) > 3 else None,
                       spec[4] if len(spec) > 4 else None, hide_in_tracks=False)
        anims += animations(name, {clip: (spec[0], spec[1], {"m": tr})}, "m")
    bb["animations"] = anims
    drop_group(bb, "tag_name")
    # checks
    names = {g["name"] for g in bb["groups"]}
    clash = [n for n in names if n.startswith("glow_") and n[5:] in names]
    assert not clash, f"glow bones whose name BetterModel would make clash: {clash}"
    for a in anims:
        for an in a["animators"].values():
            for k in an["keyframes"]:
                if k["channel"] == "scale":
                    assert all(abs(v) >= 0.3 for v in k["data_points"][0].values()), "near-zero scale key"
    missing = [h for h in hidden if h not in names]
    assert not missing, missing
    path = MODELS / f"{name}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    return path, len(bb["groups"]), [a["name"] for a in anims]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    uvs = s4.template_uvs()
    report = {}
    for name, source, builder, kind, clips, hitbox, hidden in [
            ("occultech_doppelganger", "occultech_doppelganger_rig", s2.build_boss, "blank", s7.BOSS_CLIPS,
             ((-5, 0, -5), (5, 30, 5)), HIDDEN),
            ("occultech_doppelganger_echo", "occultech_doppelganger_echo_rig", s2.build_echo, "ink", s7.ECHO_CLIPS,
             None, ()),
            ("occultech_doppelganger_echo_ghost", "occultech_doppelganger_echo_ghost_rig", s2.build_echo, "ink",
             {k: (s7.GHOST_LEN, "hold", s7.ghost_pose(v)) for k, v in s7.GHOST_FROM.items()}, None, ())]:
        path, bones, clips_out = ship(name, source, builder, kind, clips, hitbox, uvs, hidden)
        report[name] = {"bones": bones, "clips": clips_out, "starts_hidden": list(hidden)}
        print(path.name, bones, "bones", clips_out)
    (OUT / "ship_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
