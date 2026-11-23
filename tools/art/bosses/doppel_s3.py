"""Doppelganger, session 3: rig and pose test (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Session 2's three rigs as review models in flat colours, each key moment a hold clip for `/bm test`:
- `occultech_doppelganger_rig`: descent, touchdown, idle, tell, strike, bow, fire, reflection, shatter, death.
- `occultech_doppelganger_echo_rig`: run, run2, strike.
- `occultech_doppelganger_reflection_rig`: idle.

**Showing and hiding parts.** A hold pose can't toggle a part, so every bone starts shown here. A pose hides a bone by
moving it far below the floor: the shards outside the reflection, the strings, the blank shells. The shipped model
hides them with part visibility instead.

**Long cubes.** Each string (88 units) is split in two, because an item model stops at 48.

**The skin.** The player-limb bones draw the copied skin only when BetterModel's `module.player-animation` is on, and
only on a model created with a profile. The command `/occultech skinrig [rig] [clip]` puts the rig in front of you
wearing your own skin.

Run from the repository root: python tools/art/bosses/doppel_s3.py [--no-server]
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
from bosses import doppel_s2 as s2  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s3_rig"
SERVERS = [ROOT / "run/plugins/BetterModel/models", ROOT / "run-mythic-b/plugins/BetterModel/models"]
GLOWING = ("strand", "ink_eye")
HIDE = np.array([0.0, -400.0, 0.0])
PLAYER_TAGS = {"phip_hip": {"phip"}, "pw_waist": {"pw"}, "pc_chest": {"pc"}, "h_ph_head": {"h", "ph"},
               "pra_right_arm": {"pra"}, "prfa_right_forearm": {"prfa"}, "pla_left_arm": {"pla"},
               "plfa_left_forearm": {"plfa"}, "prl_right_leg": {"prl"}, "prfl_right_foreleg": {"prfl"},
               "pll_left_leg": {"pll"}, "plfl_left_foreleg": {"plfl"}, "pri_right_item": {"pri"},
               "pli_left_item": {"pli"}, "tag_name": {"tag"}}


def strip_preview(m):
    for c in [c for c in m.cubes if c.name.startswith("preview_")]:
        m.cubes.remove(c)
        c.group.children.remove(c)


def pose_table(m, B, poses):
    """Per pose: every bone's rotation, and position keys (offsets, and hidden bones sent below the floor)."""
    table = {}
    for key, spec in poses.items():
        s2.pose(m, B, spec)
        rot = {g.name: tuple(g.rotation) for g in m.groups
               if any(abs(a - b) > 1e-6 for a, b in zip(g.rotation, getattr(g, "bind_rotation", (0, 0, 0))))
               or any(abs(v) > 1e-6 for v in g.rotation)}
        pos = {}
        for g in m.groups:
            off = np.array(getattr(g, "offset", np.zeros(3)), float)
            if not getattr(g, "shown", True):
                off = off + HIDE
            if np.linalg.norm(off) > 1e-6:
                pos[g.name] = tuple(float(v) for v in off)
        table[key] = (rot, pos)
    s2.reset(m)
    return table


def export(m, B, name, poses, hitbox):
    for g in m.groups:
        g.visible = True                        # the review rig shows everything; poses hide by moving
    strip_preview(m)
    split = split_long(m)
    table = pose_table(m, B, poses)
    a3.INTENDED = {g.name: PLAYER_TAGS.get(g.name) or ({"glow"} if g.name.startswith("glow_") else
                                                     ({"hi"} if g.name == "hi_head" else None)) for g in m.groups}
    a3.INTENDED = {k: v for k, v in a3.INTENDED.items() if v}
    a3.INTENDED["ob_hitbox"] = {"ob"}
    bb, img = a3.flat_bbmodel(m, name, hitbox or ((0, 0, 0), (1, 1, 1)), table.items())
    if hitbox is None:
        bb["groups"] = [g for g in bb["groups"] if g["name"] != "ob_hitbox"]
        bb["outliner"] = [o for o in bb["outliner"] if not (isinstance(o, dict) and o["name"] == "ob_hitbox")]
        bb["elements"] = [el for el in bb["elements"] if el["name"] != "hitbox"]
    path = OUT / f"{name}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    rep, _ = a3.report(m, hitbox or ((0, 0, 0), (0, 0, 0)), {"animations": list(poses), "split": split})
    longest = max((float(max(np.array(c.to) - np.array(c.frm))), c.name) for c in m.cubes)
    rep["longest_cube"] = list(longest)
    assert longest[0] <= 48, longest
    return path, rep


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(s2.PALETTE)
    a3.GLOWING = GLOWING
    reports, paths = {}, []
    m, B = s2.build_boss()
    p, reports["boss"] = export(m, B, "occultech_doppelganger_rig", s2.POSES, ((-5, 0, -5), (5, 30, 5)))
    paths.append(p)
    e, EB = s2.build_echo()
    p, reports["echo"] = export(e, EB, "occultech_doppelganger_echo_rig", s2.ECHO_POSES, None)
    paths.append(p)
    r, RB = s2.build_reflection()
    p, reports["reflection"] = export(r, RB, "occultech_doppelganger_reflection_rig", {"idle": {}}, None)
    paths.append(p)
    (OUT / "report.json").write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                for p in paths:
                    shutil.copyfile(p, folder / p.name)
    print(json.dumps({k: {f: v.get(f) for f in ("cubes", "displays", "flicker_pairs", "unintended_tags",
                                                 "longest_cube", "split")} for k, v in reports.items()}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])


def review_sheet():
    """Every hold clip of the three rigs as BetterModel draws them (flat colours), on one sheet."""
    from concurrent.futures import ThreadPoolExecutor
    v2.PALETTE.update(s2.PALETTE)
    jobs = []
    m, B = s2.build_boss()
    for key, spec in s2.POSES.items():
        s2.pose(m, B, spec)
        target = {"descent": (0, 66, 0), "death": (0, 38, 0)}.get(key, (0, 18, 0))
        dist = {"descent": 4.6, "death": 4.2, "shatter": 4.4, "touchdown": 4.2}.get(key, 3.4)
        jobs.append((s2.boxes(m), OUT / "poses" / key, [s2.views(target, dist, 0.2)[0]], s2.TITLES[key]))
    e, EB = s2.build_echo()
    for key, spec in s2.ECHO_POSES.items():
        s2.pose(e, EB, spec)
        jobs.append((s2.boxes(e), OUT / "poses" / f"echo_{key}", [s2.views((0, 16, 0), 3.4, 0.2)[0]], f"echo: {key}"))
    r, RB = s2.build_reflection()
    s2.pose(r, RB, {})
    jobs.append((s2.boxes(r), OUT / "poses" / "reflection_idle", [s2.views((0, 16, 0), 3.4, 0.2)[0]], "reflection: idle"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: v2.run_blender(j[0], j[1], j[2]), jobs))
    tw, th, pad, top = 300, 233, 10, 56
    cols = 5
    rows = (len(jobs) + cols - 1) // cols
    img = Image.new("RGB", (pad + cols * (tw + pad), top + rows * (th + 28 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 3: the three rigs' hold clips (44 + 16 + 24 displays)", font=sheet._font(24),
            fill=sheet.INK)
    for i, (_, out, _, label) in enumerate(jobs):
        x, y = pad + (i % cols) * (tw + pad), top + (i // cols) * (th + 28 + pad)
        img.paste(sheet._tile(out / "hero.png", tw, th), (x, y))
        dr.text((x, y + th + 4), label[:42], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")


if __name__ == "__main__" and "--sheet" in sys.argv:
    review_sheet()
