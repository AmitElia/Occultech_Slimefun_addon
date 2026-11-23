"""F1 racer mount, session 3: rig and pose test (plan: docs/art/mounts/racer/plan.md).

On top of the session 2 design lock (racer_s2.py), unchanged in look:
- the draw cost cut. BetterModel draws a bone as one item display, plus one more for every cube angle it can't keep
  inside the bone's item model (anything but a single turn of 0, 22.5 or 45 degrees). So every cube's turn is
  rewritten in its simplest equal form (a box looks the same after any quarter turn about its own axes, with its
  sides swapped), and turns within SNAP degrees of a legal one are set to it;
- the flicker resolver (faces sharing a plane are nudged apart by a fraction of a texel);
- one flat colour per material (the rain light full-bright), so the rig can be seen in game before texturing;
- the session 2 key poses as BetterModel animations (`/bm test racer_mount_rig <pose>`), plus `roll`, the four wheels
  turning a full circle a second, to check the sixteen-sided tyres don't wobble as they spin;
- the click box (ob_hitbox) and the seat (p_seat) as BetterModel bones.
Review model only; the shipped one comes in session 8.

Run from the repository root: python tools/art/mounts/racer_s3.py [--no-server]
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
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid, pivot_matrix, rotation_matrix  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2, volley_crone_s3 as v3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.heartwood_s2 import euler  # noqa: E402
import racer_s2 as s2  # noqa: E402
import racer_take2 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s3_rig"
NAME = "racer_mount_rig"
SERVERS = [ROOT / "run-mythic-b/plugins/BetterModel/models"]
LEGAL = (0.0, 22.5, -22.5, 45.0, -45.0)
SNAP = 4.0                                    # degrees: a turn this close to a legal one is set to it


# ==== the draw-cost pass ================================================================================================

def _cube_group():
    """The 24 turns that map a box onto itself (signed permutation matrices, det +1)."""
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            Q = np.zeros((3, 3))
            for i, (p, s) in enumerate(zip(perm, signs)):
                Q[p, i] = s
            if np.linalg.det(Q) > 0:
                out.append(Q)
    return out


QS = _cube_group()


def _snap_angle(a):
    best = min(LEGAL, key=lambda v: abs(a - v))
    return best if abs(a - best) <= SNAP else a


def _cost(rot):
    r = [round(v, 3) for v in rot]
    axes = sum(v != 0 for v in r)
    legal = axes < 2 and all(v in LEGAL for v in r)
    return (0 if legal else 1, axes, sum(abs(v) for v in r))


def simplify(m):
    """Each cube's turn in its cheapest equal form, near-legal turns snapped. Returns how many changed."""
    changed = 0
    for c in m.cubes:
        lo, hi = np.array(c.frm), np.array(c.to)
        size = hi - lo
        M = pivot_matrix(c.origin, c.rotation)
        centre = (M @ np.array([*(lo + hi) / 2, 1.0]))[:3]          # in the bone's frame
        R = rotation_matrix(c.rotation)
        best = None
        for Q in QS:
            R2 = R @ Q
            rot = [float(v) for v in euler(R2)]
            rot = [_snap_angle(v) if abs(v) < 50 else v for v in rot]
            rot = [0.0 if abs(v) < 1e-6 else v for v in rot]
            # an angle snapped only counts if the whole turn lands within SNAP degrees of the original
            err = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(rotation_matrix(rot).T @ R2) - 1) / 2))))
            if err > SNAP + 0.01:
                continue
            size2 = np.abs(Q.T) @ size
            key = _cost(rot) + (err,)
            if best is None or key < best[0]:
                best = (key, rot, size2)
        _, rot, size2 = best
        if any(abs(a - b) > 1e-6 for a, b in zip(rot, c.rotation)) or np.any(np.abs(size2 - size) > 1e-6):
            changed += 1
        c.rotation = rot
        c.origin = centre.tolist()
        c.frm, c.to = (centre - size2 / 2).tolist(), (centre + size2 / 2).tolist()
    return changed


def layer_wheels(m):
    """The wheel's discs off each other's planes: the rim half a texel proud of the tyre on both faces, the hub a
    texel; the tyre's eight bars each slid 0.05 units further along the axle (whole-texel widths kept, all under
    the rim's faces), so their side faces never share a plane."""
    for c in m.cubes:
        if not c.group.name.startswith("wheel_"):
            continue
        lo, hi = np.array(c.frm), np.array(c.to)
        mid = (lo[0] + hi[0]) / 2
        tyre = next(t for t in m.cubes if t.group is c.group and t.name.endswith("_tyre0"))
        w = tyre.to[0] - tyre.frm[0]
        if "_tyre" in c.name:
            half, mid = w / 2, mid + 0.05 * (int(c.name[-1]) - 3.5)
        elif "_rim" in c.name:
            half = w / 2 + 0.5
        else:
            half = w / 2 + 1.0
        c.frm[0], c.to[0] = mid - half, mid + half


# ==== animations =========================================================================================================

def pose_animations(m):
    """The session 2 poses as held clips: bone rotations from the bind pose (all bones are unrotated in it)."""
    out = []
    for key, spec in s2.POSES.items():
        rot = {name: tuple(float(v) for v in r) for name, r in spec.items()}
        out.append((key.replace(" ", "_"), (rot, {})))
    return out


def roll_clip(m, seconds=1.0):
    """The four wheels turning a full circle (forward: the top towards -z) in quarter steps, looping."""
    animators = {}
    for key in s2.WHEELS:
        name = f"wheel_{key}"
        frames = []
        for i in range(5):
            t = round(seconds * i / 4, 3)
            # Blockbench's animator turns X the opposite way to the group rotation: forward roll is +x here
            point = {"x": 90.0 * i, "y": 0, "z": 0}
            frames.append({"channel": "rotation", "data_points": [point], "uuid": _uuid(f"{NAME}/roll/{name}/{i}"),
                           "time": t, "color": -1, "interpolation": "linear"})
        animators[_uuid(f"{m.name}/group/{name}")] = {"name": name, "type": "bone", "keyframes": frames}
    return {"uuid": _uuid(f"{NAME}/anim/roll"), "name": "roll", "loop": "loop", "override": False, "length": seconds,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": animators}


def intended(m):
    tags = {"ob_hitbox": {"ob"}, "p_seat": {"p"}, "glow_rain": {"glow"}}
    return tags


# ==== review =============================================================================================================

HERO = {"mode": "flat", "camera": "persp", "yaw": 38, "height": 2.6, "dist": 7.6, "target_z": 0.6}


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    palette = dict(s2.PALETTE, seat=(58, 58, 64))                  # the seat cushion, seen in an empty cockpit
    a2.PALETTE = palette
    v2.PALETTE.update(palette)
    v3.s2.PALETTE = palette
    a3.GLOWING = ("light",)
    a3.INTENDED = intended(None)

    m = s2.build_rig()
    m.name = NAME
    before = v3.display_count(m)[0]
    flick_before = len(flicker_pairs(m.cubes))
    layer_wheels(m)
    changed = simplify(m)
    nudges = {}
    _resolve(m, nudges)
    after, per_bone = v3.display_count(m)

    # what the pass moved: the largest shift of any cube corner
    ref = s2.build_rig()
    def corner_gap(a, b):                                    # corner sets, whatever order the sides are in
        ca, cb = a.corners(), b.corners()
        return float(np.linalg.norm(ca[:, None, :] - cb[None, :, :], axis=2).min(1).max())
    gaps = sorted(((corner_gap(a, b), b.name) for a, b in zip(ref.cubes, m.cubes)), reverse=True)
    shift = gaps[0][0]
    print("largest corner shifts:", [(round(g, 2), n) for g, n in gaps[:8]])

    bb, img = a3.flat_bbmodel(m, NAME, s2.HITBOX, pose_animations(m))
    bb["animations"].append(roll_clip(m))
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    img.resize((256, 256), Image.NEAREST).save(OUT / "material_atlas.png")
    rep, rows = a3.report(m, s2.HITBOX, {"animations": [a["name"] for a in bb["animations"]],
                                         "displays_before": before, "cubes_retyped": changed,
                                         "flicker_pairs_before": flick_before, "nudges": len(nudges),
                                         "largest_corner_shift_units": round(shift, 2)})
    (OUT / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (OUT / "pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8")

    # the checks again on the finished rig, with a rider
    mr = s2.build_rig(rider=True)
    layer_wheels(mr)
    simplify(mr)
    lines = s2.check(mr)
    (OUT / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # renders: bind pose next to session 2 (the pass must not change the look), and every pose
    v2.run_blender(ref.render_json(v2.PALETTE), OUT / "renders/s2", [dict(HERO, name="hero")])
    v2.run_blender(m.render_json(v2.PALETTE), OUT / "renders/s3", [dict(HERO, name="hero"),
                                                                    dict(HERO, name="rear", yaw=145, player=False)])
    cells = [(OUT / "renders/s2/hero.png", "session 2 (before the pass)"),
             (OUT / "renders/s3/hero.png", f"session 3 rig ({after} displays)"),
             (OUT / "renders/s3/rear.png", "session 3 rig, rear")]
    for key in s2.POSES:
        s2.apply(mr, key)
        d = OUT / "renders" / key.replace(" ", "_")
        v2.run_blender(mr.render_json(v2.PALETTE), d, [dict(HERO, name="hero", player=False)])
        cells.append((d / "hero.png", key))
    s2.apply(mr, "parked")
    s2.tile_sheet(f"F1 racer, session 3: the finished rig ({before} -> {after} displays) and its clips", cells,
                  OUT / "poses.png", 3)

    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    summary = {k: rep.get(k) for k in ("cubes", "bones_with_cubes", "displays_before", "displays", "cubes_retyped",
                                       "flicker_pairs_before", "flicker_pairs", "nudges", "largest_corner_shift_units",
                                       "pivots_to_check", "unintended_tags", "hitbox_blocks", "animations")}
    summary["displays_per_bone"] = per_bone
    print(json.dumps(summary, indent=1))
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:])
