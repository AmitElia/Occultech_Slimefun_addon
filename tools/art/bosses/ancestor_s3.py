"""Gallus, the Ancestor (model 1 of 4), session 3: rig and pose test (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 2 design lock (ancestor_s2.py, whose feet and fingers were rebuilt as plain boxes for this):
- the draw cost cut. BetterModel draws a bone as one item display, plus one for every cube angle it can't keep inside
  the bone's item model (anything but one turn of 22.5 or 45 degrees). Every cube is set on the nearest free angle
  when that is close (a box looks the same turned by any quarter turn, so its sides are swapped to match), and the
  rest are rounded onto a shared 22.5-degree grid, so cubes at nearly the same angle share one display;
- the flicker resolver and long cubes split at 46 units;
- one flat colour per material, so the rig can be seen in game before texturing;
- the session 2 key poses as BetterModel animations (`/bm test occultech_gallus_ancestor_rig roar`): a position key
  sets each pose on the floor, the hat flies off on a position key, the stomp's squash and the roar's stretch are scale
  keys on `body`.
Review model only, never shipped.

Run from tools/art: python bosses/ancestor_s3.py [--no-server] [--no-render]
"""
import itertools
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import Model, _uuid, pivot_matrix, rotation_matrix  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2  # noqa: E402
from bosses import ancestor_s2 as s2  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402
from bosses.heartwood_s2 import euler  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s3_rig"
NAME = "occultech_gallus_ancestor_rig"
EGG = "occultech_gallus_fossil_egg_rig"
SERVERS = [ROOT / "run/plugins/BetterModel/models", ROOT / "run-mythic-b/plugins/BetterModel/models",
           ROOT / "run-folia/plugins/BetterModel/models"]
TOL = 12.0          # degrees: a cube within this of a free angle is set on it
FREE = [(axis, a) for axis in range(3) for a in (-45.0, -22.5, 0.0, 22.5, 45.0)]


def _angle(Ra, Rb):
    c = (np.trace(Ra.T @ Rb) - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _perms():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            P = np.zeros((3, 3))
            for j, (i, s) in enumerate(zip(perm, signs)):
                P[i, j] = s
            if np.linalg.det(P) > 0:
                out.append(P)
    return out


PERMS = _perms()


def _set(c, centre, size, rot):
    c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()
    c.origin = centre.tolist()
    c.rotation = [float(v) for v in rot]


def legalize(m):
    """Every cube onto a free angle when one is within TOL, else onto the 22.5-degree grid. Returns (snapped, gridded,
    worst error in degrees)."""
    snapped = gridded = 0
    worst = 0.0
    for c in m.cubes:
        R = rotation_matrix(c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        size = hi - lo
        centre = (pivot_matrix(c.origin, c.rotation) @ np.array([*(lo + hi) / 2, 1.0]))[:3]
        best = None
        for P in PERMS:
            RP = R @ P
            for axis, a in FREE:
                r = [0.0, 0.0, 0.0]
                r[axis] = a
                err = _angle(RP, rotation_matrix(r))
                if best is None or err < best[0]:
                    best = (err, P, r)
        err, P, r = best
        if err <= TOL:
            snapped += 1
        else:                                    # the box turned by the quarter turn that makes its angles smallest,
            choices = []                         # rounded onto the 22.5 grid
            for P2 in PERMS:
                e = euler(R @ P2)
                q = [round(v / 22.5) * 22.5 for v in e]
                choices.append((_angle(R @ P2, rotation_matrix(q)), sum(abs(v) for v in q), P2, q))
            err, _, P, r = min(choices, key=lambda t: (round(t[0], 1), t[1]))
            gridded += 1
        worst = max(worst, err)
        new_size = np.abs(P.T) @ size            # the box's sides, swapped with its axes
        _set(c, centre, new_size, r)
        c.perm = P                               # new axis j = old axis i where P[i, j] = +-1 (session 4's UVs)
    return snapped, gridded, round(worst, 1)


LIMIT = 46


def split_whole(m):
    """An item model stops at 48 units: every side longer than LIMIT is cut into near-equal pieces of whole texels
    (same pivot and turn, so the shape is unchanged)."""
    split = []
    changed = True
    while changed:
        changed = False
        for c in list(m.cubes):
            lo, hi = np.array(c.frm), np.array(c.to)
            size = hi - lo
            i = int(np.argmax(size))
            if size[i] <= LIMIT:
                continue
            n = int(np.ceil(size[i] / LIMIT))
            total = int(round(size[i]))
            cuts = [lo[i] + total * k // n for k in range(n + 1)]
            idx = c.group.children.index(c)
            c.group.children.remove(c)
            m.cubes.remove(c)
            for k in range(n):
                a, b = lo.copy(), hi.copy()
                a[i], b[i] = cuts[k], cuts[k + 1]
                piece = c.group.cube(f"{c.name}_p{k}", a, b, c.mat, c.rotation, c.origin)
                piece.perm = getattr(c, "perm", np.eye(3))
                c.group.children.remove(piece)
                c.group.children.insert(idx + k, piece)
            split.append([c.name, float(size[i]), n])
            changed = True
    return split


def build(name=NAME):
    m = Model(name)
    s2.build_rex(m)
    s2.snap(m)
    for c in m.cubes:                      # unique names (the flicker resolver finds cubes by name)
        side = c.group.name.rsplit("_", 1)[-1]
        if side in ("left", "right") and not c.name.endswith(side):
            c.name = f"{c.name}_{side}"
    stagger_prisms(m)
    return m


def stagger_prisms(m):
    """A chamfered prism's two crossed boxes end on the same planes: the narrower one (_b) is a texel shorter."""
    names = {c.name for c in m.cubes}
    for c in m.cubes:
        base, _, side = c.name.rpartition("_b")
        if base and side in ("", "_left", "_right") and f"{base}_a{side}" in names:
            lo, hi = np.array(c.frm), np.array(c.to)
            if hi[0] - lo[0] > 3:
                lo[0] += 0.5
                hi[0] -= 0.5
                c.frm, c.to = lo.tolist(), hi.tolist()


def pose_table(m):
    """Per pose: absolute bone rotations, position keys (the floor, the hat's flight) and scale keys."""
    table = {}
    for key, spec in s2.POSES.items():
        s2.apply(m, spec)
        rot = {g.name: tuple(g.rotation) for g in m.groups if any(abs(v) > 1e-6 for v in g.rotation)}
        low = min(min(p[1] for p in b["corners"]) for b in s2.boxes(m, ground=False))
        pos = {name: tuple(float(v) for v in o) for name, o in spec.get("off", {}).items()}
        if abs(low) > 1e-3:
            pos["ancestor"] = (0.0, float(-low), 0.0)
        table[key] = (rot, pos, dict(spec.get("scale", {})))
    s2.reset(m)
    return table


def flat_bbmodel(m, hitbox, poses):
    bb, img = a3.flat_bbmodel(m, m.name, hitbox, [(k, (r, p)) for k, (r, p, _) in poses.items()])
    for anim, (key, (_, _, scale)) in zip(bb["animations"], poses.items()):
        for name, (x, y, z) in scale.items():
            uid = _uuid(f"{m.name}/group/{name}")
            frames = [{"channel": "scale", "data_points": [{"x": x, "y": y, "z": z}], "time": t, "color": -1,
                       "uuid": _uuid(f"{m.name}/kfs/{key}/{name}/{t}"), "interpolation": "linear"} for t in (0, 0.5)]
            anim["animators"].setdefault(uid, {"name": name, "type": "bone", "keyframes": []})["keyframes"] += frames
    return bb, img


VIEWS = [
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 38, "height": 5.2, "dist": 25, "target_z": 5.0},
    {"name": "flat", "mode": "flat", "camera": "persp", "yaw": -30, "height": 4.6, "dist": 23, "target_z": 5.0,
     "player": False},
]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a2.PALETTE = dict(s2.PALETTE)
    v2.PALETTE.update(s2.PALETTE)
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
                                      "position_keys": {k: sorted(p) for k, (_, p, _) in poses.items() if p},
                                      "scale_keys": {k: sorted(s) for k, (_, _, s) in poses.items() if s}})
    rep["longest_cube"] = list(max((float(max(np.array(c.to) - np.array(c.frm))), c.name) for c in m.cubes))
    # the fossil egg: no animation, just the two halves
    e = Model(EGG)
    s2.build_egg(e)
    s2.snap(e)
    legalize(e)
    _resolve(e, {})
    ebb, _ = a3.flat_bbmodel(e, EGG, ((-36, 0, -36), (36, 88, 36)), [])
    epath = OUT / f"{EGG}.bbmodel"
    epath.write_text(json.dumps(ebb, indent=1) + "\n", encoding="utf-8")
    rep["egg"] = {"cubes": len(e.cubes), "displays": v3.display_count(e)[0]}
    (OUT / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (OUT / "pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8")
    if "--no-render" not in argv:
        from concurrent.futures import ThreadPoolExecutor

        def one(key):
            mm = build()
            legalize(mm)
            s2.apply(mm, s2.POSES[key])
            v2.run_blender(s2.boxes(mm), OUT / "poses" / key, VIEWS)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(one, s2.POSES))
        sheet_img(rep["displays"])
    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
                shutil.copyfile(epath, folder / epath.name)
    print(json.dumps({k: rep.get(k) for k in ("cubes", "displays", "displays_session2", "snapped_to_free_angle",
                                               "rounded_to_grid", "worst_angle_change_deg", "flicker_pairs",
                                               "pivots_to_check", "unintended_tags", "longest_cube", "split",
                                               "egg")}, indent=1))
    print(json.dumps(rep["displays_per_bone"]))


def sheet_img(displays):
    tw, th, pad, top = 330, 270, 10, 56
    keys = list(s2.POSES)
    img = Image.new("RGB", (pad + 5 * (tw + pad), top + 4 * (th + 26 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), f"Gallus, the Ancestor, session 3: the finished rig ({displays} displays), every pose",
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
