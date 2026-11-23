"""GT convertible, session 3: rig and pose test (plan: docs/art/mounts/gt/plan.md).

On top of the session 2 design lock (gt_s2.py, with the redone M8 ends), the same passes as the racer's session 3
(racer_s3.py), plus one the lofted body needs:
- the draw cost cut. BetterModel draws a bone as one item display, plus one more for every distinct cube turn it can't
  keep inside the bone's item model (anything but a single turn of 0, 22.5 or 45 degrees). The racer's pass rewrites
  each turn in its simplest equal form and snaps near-legal ones. The GT's skin is hundreds of panels each at its own
  angle (482 displays after that pass), so `share_angles` also groups panels whose turns are within TOL degrees, gives
  each group one turn, and refits every panel in its group's turn round its own corners (in-plane size from the
  corners, the outer face at their mean);
- the flicker resolver (faces sharing a plane are nudged apart by a fraction of a texel);
- one flat colour per material (lights full-bright), so the rig can be seen in game before texturing;
- the session 2 key poses as BetterModel clips (`/bm test gt_mount_rig <pose>`), plus `roll`, the four wheels turning
  a full circle a second; every clip `override` (untouched bones freeze otherwise, as the racer found);
- the click box (ob_hitbox) and the four seats (p_seat .. p_seat4) as BetterModel bones.
Review model only; the shipped one comes in session 8.

Run from the repository root: python tools/art/mounts/gt_s3.py [--tol DEG] [--no-server] [--compare]
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid, rotation_matrix  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s3 as a3, volley_crone_s2 as v2, volley_crone_s3 as v3  # noqa: E402
from bosses.coven_s2 import _resolve  # noqa: E402
from bosses.heartwood_s2 import euler  # noqa: E402
import gt_s2 as s2  # noqa: E402
import gt_take3 as t2  # noqa: E402
import racer_s2 as rs2  # noqa: E402
import racer_s3 as r3  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s3_rig"
NAME = "gt_mount_rig"
SERVERS = [ROOT / "run-mythic-b/plugins/BetterModel/models"]
SHARED = ("skin", "f_face", "r_face", "f_band", "r_band", "well_top")   # the body skin; details keep their turns
TOL = 6.0                                     # degrees: panels whose turns are this close share one
U = t2.U
HITBOX = ((-t2.HW * U, 0, t2.ZNOSE * U), (t2.HW * U, 1.0 * U * t2.K, t2.ZTAIL * U))


def _angle(Ra, Rb):
    return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(Ra.T @ Rb) - 1) / 2))))


def _legal(rot):
    r = [round(v, 3) for v in rot]
    return sum(v != 0 for v in r) < 2 and all(v in r3.LEGAL for v in r)


def share_angles(m, tol=TOL):
    """Groups the turns of each bone's cubes (largest cubes first; legal turns are free and kept) and refits every
    cube in its group's turn. Returns (groups per bone, the largest turn change in degrees)."""
    worst, per_bone = 0.0, {}
    for g in m.groups:
        cubes = [c for c in g.children if not hasattr(c, "children")]
        def area(c):
            s = sorted(np.abs(np.array(c.to) - np.array(c.frm)))
            return s[1] * s[2]
        cubes.sort(key=lambda c: -area(c))
        groups = []                                        # rotation matrices, each with its euler
        for c in cubes:
            if _legal(c.rotation) or not c.name.startswith(SHARED):
                continue
            R = rotation_matrix(c.rotation)
            best = None
            for Rk, rk in groups:
                for Q in r3.QS:
                    e = _angle(Rk, R @ Q)
                    if e <= tol and (best is None or e < best[0]):
                        best = (e, Rk, rk)
            if best is None:
                groups.append((R, list(c.rotation)))
                continue
            e, Rk, rk = best
            worst = max(worst, e)
            # refit: the cube's corners in the group's frame; in-plane extents from them, the thin side kept
            lo, hi = np.array(c.frm), np.array(c.to)
            size = hi - lo
            corners = c.corners()                          # in the model frame (bones are unturned in the bind pose)
            ctr = corners.mean(0)
            local = (corners - ctr) @ Rk                   # coordinates along the group frame's axes
            thin_world = R[:, int(np.argmin(size))]
            thin = int(np.argmax(np.abs(Rk.T @ thin_world)))
            ext_lo, ext_hi = local.min(0), local.max(0)
            new = ext_hi - ext_lo
            mid = (ext_hi + ext_lo) / 2
            t = float(size.min())
            new[thin] = t
            # the outer face goes to the innermost of the old outer face's corners: a shared turn may sink a panel a
            # little, never lift it through the details lying on the skin
            n = Rk[:, thin]
            out = {"f": np.array([0, 0, -1.0]), "r": np.array([0, 0, 1.0])}.get(c.name[0]) \
                if c.name.startswith(("f_", "r_")) else ctr - np.array([0, 0.45 * U, ctr[2]])
            sgn = 1.0 if n @ out >= 0 else -1.0
            proj = local[:, thin] * sgn
            outer = np.sort(proj)[-4:]                     # the old outer face's corners
            mid[thin] = sgn * (outer.min() - t / 2)
            centre = ctr + Rk @ mid                        # cubes store model coordinates, turned about origin
            c.rotation = [float(v) for v in rk]
            c.origin = centre.tolist()
            c.frm, c.to = (centre - new / 2).tolist(), (centre + new / 2).tolist()
        per_bone[g.name] = len(groups)
    return per_bone, worst


def roll_clip(m, seconds=1.0):
    animators = {}
    for key in s2.WHEELS:
        name = f"wheel_{key}"
        frames = []
        for i in range(5):
            point = {"x": 90.0 * i, "y": 0, "z": 0}
            frames.append({"channel": "rotation", "data_points": [point], "uuid": _uuid(f"{NAME}/roll/{name}/{i}"),
                           "time": round(seconds * i / 4, 3), "color": -1, "interpolation": "linear"})
        animators[_uuid(f"{m.name}/group/{name}")] = {"name": name, "type": "bone", "keyframes": frames}
    return {"uuid": _uuid(f"{NAME}/anim/roll"), "name": "roll", "loop": "loop", "override": True, "length": seconds,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": animators}


def pose_animations():
    return [(key.replace(" ", "_"), ({n: tuple(float(v) for v in r) for n, r in spec.items()}, {}))
            for key, spec in s2.POSES.items()]


SEAT_RAISE = 3.0              # units: BetterModel seats the rider's eye lower than the pose predicts (the racer: ~7)


def raise_seats(m, dy=SEAT_RAISE):
    """The seat bones (and their pads) up by dy, so the driver's eye clears the cowl. The rider pose checks use the
    unraised seat: the riders' bodies stay where session 2 fitted them; only BetterModel's seat point moves."""
    for g in m.groups:
        if g.name.startswith("p_seat"):
            g.origin[1] += dy
            for c in g.children:
                if not hasattr(c, "children"):
                    c.frm[1] += dy
                    c.to[1] += dy
                    c.origin[1] += dy


def _atlas_with_alpha(model):
    """The flat-colour atlas, keeping each material's alpha (the glass must stay see-through in game)."""
    import io
    mats = sorted({c.mat for c in model.cubes})
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    uv = {}
    for i, mat in enumerate(mats):
        x, y = (i % 8) * 4, (i // 8) * 4
        col = tuple(v3.s2.PALETTE[mat])
        img.paste(Image.new("RGBA", (4, 4), col[:3] + ((col[3],) if len(col) > 3 else (255,))), (x, y))
        uv[mat] = [x + 1, y + 1, x + 3, y + 3]
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return img, uv, buf.getvalue()


def finished(riders=False, tol=TOL):
    m = s2.build_rig(riders=riders)
    r3.layer_wheels(m)
    r3.simplify(m)
    finished.simplified = v3.display_count(m)[0]
    per, worst = share_angles(m, tol)
    return m, per, worst


HERO = {"mode": "flat", "camera": "persp", "yaw": 35, "height": 2.4, "dist": 8.0, "target_z": 0.6}
FRONT = {"mode": "flat", "camera": "persp", "yaw": 28, "height": 1.0, "dist": 4.4, "lens": 35, "player": False}
REAR = {"mode": "flat", "camera": "persp", "yaw": 152, "height": 1.2, "dist": 4.4, "lens": 35, "player": False}
CLAY = {"mode": "clay", "camera": "persp", "yaw": -32, "height": 1.2, "dist": 4.2, "lens": 35, "player": False}


def views():
    f = [float(v) for v in t2.P(0, 0.42, t2.ZNOSE + 0.2)]
    r = [float(v) for v in t2.P(0, 0.5, t2.ZTAIL - 0.2)]
    return [dict(HERO, name="hero"), dict(FRONT, name="front", target=f), dict(REAR, name="rear", target=r),
            dict(CLAY, name="clay", target=f), dict(HERO, name="side", yaw=90, height=1.2, player=False)]


def compare(argv):
    """The look at several tolerances, next to the session 2 rig (no pass)."""
    v2.PALETTE.update(s2.PALETTE)
    cells = []
    ref = s2.build_rig()
    d = OUT / "compare" / "s2"
    v2.run_blender(ref.render_json(v2.PALETTE), d, views())
    cells += [(d / f"{v['name']}.png", f"session 2 ({v3.display_count(ref)[0]} displays): {v['name']}")
              for v in views()[:4]]
    for tol in (4.0, 6.0, 8.0):
        m, _, worst = finished(tol=tol)
        n = v3.display_count(m)[0]
        d = OUT / "compare" / f"tol{tol:g}"
        v2.run_blender(m.render_json(v2.PALETTE), d, views())
        cells += [(d / f"{v['name']}.png", f"shared within {tol:g} deg ({n} displays): {v['name']}")
                  for v in views()[:4]]
        print(tol, n, round(worst, 2))
    rs2.tile_sheet("GT convertible, session 3: panels sharing turns, by tolerance", cells, OUT / "compare.png", 4)


def main(argv):
    tol = float(argv[argv.index("--tol") + 1]) if "--tol" in argv else TOL
    OUT.mkdir(parents=True, exist_ok=True)
    if "--compare" in argv:
        compare(argv)
        return
    for old in OUT.glob("*"):
        if old.is_file() and old.name not in ("README.md", "compare.png"):
            old.unlink()
    shutil.rmtree(OUT / "renders", ignore_errors=True)
    palette = dict(s2.PALETTE, seat=(58, 58, 64))
    a2.PALETTE = palette
    v2.PALETTE.update(palette)
    v3.s2.PALETTE = palette
    a3.GLOWING = ("head", "tail", "laser")
    a3.INTENDED = {"ob_hitbox": {"ob"}, "p_seat": {"p"}, "p_seat2": {"p"}, "p_seat3": {"p"}, "p_seat4": {"p"},
                   "glow_head": {"glow"}, "glow_tail": {"glow"}}

    ref = s2.build_rig()
    before = v3.display_count(ref)[0]
    flick_before = len(flicker_pairs(ref.cubes))
    m, groups, worst = finished(tol=tol)
    m.name = NAME
    raise_seats(m, float(argv[argv.index("--seat") + 1]) if "--seat" in argv else SEAT_RAISE)
    v3.material_atlas = _atlas_with_alpha
    mid = finished.simplified
    nudges = {}
    _resolve(m, nudges)
    after, per_bone = v3.display_count(m)

    bb, img = a3.flat_bbmodel(m, NAME, HITBOX, pose_animations())
    bb["animations"].append(roll_clip(m))
    for a in bb["animations"]:
        a["override"] = True
    path = OUT / f"{NAME}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    img.resize((256, 256), Image.NEAREST).save(OUT / "material_atlas.png")
    if "--export-only" in argv:                    # the review model alone, for in-game seat tries
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
        return
    rep, rows = a3.report(m, HITBOX, {"animations": [a["name"] for a in bb["animations"]], "displays_before": before,
                                      "tolerance_degrees": tol, "largest_turn_change_degrees": round(worst, 2),
                                      "flicker_pairs_before": flick_before, "nudges": len(nudges)})
    (OUT / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    (OUT / "pivots.md").write_text("| Bone | Pivot | Gap | |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8")

    mr, _, _ = finished(riders=True, tol=tol)
    lines = s2.check(mr)
    (OUT / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    vs = views()
    v2.run_blender(ref.render_json(v2.PALETTE), OUT / "renders/s2", vs)
    v2.run_blender(m.render_json(v2.PALETTE), OUT / "renders/s3", vs)
    cells = [(OUT / f"renders/s2/{v['name']}.png", f"session 2: {v['name']}") for v in vs[:3]]
    cells += [(OUT / f"renders/s3/{v['name']}.png", f"session 3 ({after} displays): {v['name']}") for v in vs[:3]]
    for i, key in enumerate(s2.POSES):
        s2.apply(mr, key)
        d = OUT / "renders" / f"pose{i}"
        v2.run_blender(mr.render_json(v2.PALETTE), d, [dict(HERO, name="hero", player=False)])
        cells.append((d / "hero.png", f"{key} (four riders)"))
    s2.apply(mr, "parked")
    rs2.tile_sheet(f"GT convertible, session 3: the finished rig ({before} -> {after} displays) and its clips", cells,
                   OUT / "poses.png", 3)

    if "--no-server" not in argv:
        for folder in SERVERS:
            if folder.is_dir():
                shutil.copyfile(path, folder / path.name)
    summary = {k: rep.get(k) for k in ("cubes", "displays_before", "displays", "tolerance_degrees",
                                       "largest_turn_change_degrees", "flicker_pairs_before", "flicker_pairs",
                                       "nudges", "pivots_to_check", "unintended_tags", "hitbox_blocks", "animations")}
    summary["displays_after_simplify_only"] = mid
    summary["displays_per_bone"] = per_bone
    print(json.dumps(summary, indent=1))
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:])
