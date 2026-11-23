"""F1 racer mount, session 2: design lock (plan: docs/art/mounts/racer/plan.md).

Session 1's approved take 2 (racer_take2.py: B, Active Aero, at 1.4x) rebuilt as one rig, `racer_mount`.

Bones (all unrotated in the bind pose, so a cube's bind transform is its world transform):
- `chassis`, pivoted on the ground-plane centre at axle height: everything sprung (tub, nose, floor, pods, halo,
  airbox, cover, both wings, the inner suspension). It pitches for braking and launch and rolls in corners, while
  the wheels stay on the road.
  - `steering_wheel`, pivoted on its column: turns with the front wheels.
  - `fw_flap1`, `fw_flap2`, `rw_flap`: the moving wing elements, pivoted on their leading edges; straight-line mode
    turns them flat.
  - `glow_rain`: the rain light (it blinks; session 6 tints it).
  - `p_seat`: the driver's seat pad (BetterModel's seat tag); the rider sits on top of it.
- `steer_fl`, `steer_fr` (the knuckles, yaw at the wheel centre) > `wheel_fl`, `wheel_fr` (the spin, about x).
- `wheel_rl`, `wheel_rr`: spin only.
- `ob_hitbox` (added on export): the click box.

Cube sizes are whole texels (16 a block). Wing slots, carbon weave, tyre letters and the number become texture.

Run from the repository root: python tools/art/mounts/racer_s2.py
"""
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
from bosskit.bbmodel import Model, add_hitbox, pivot_matrix  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.heartwood_s2 import euler  # noqa: E402
import racer_concepts as rc  # noqa: E402
import racer_take2 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s2_design"
NAME = "racer_mount"
P, U = t2.P, t2.U
PALETTE = dict(rc.PALETTE, seat=(240, 120, 200))
FW_ELEMS = {1: (0.15, 0.15, 0.17, 20), 2: (0.23, 0.25, 0.13, 38)}      # y, dz, chord, angle (racer_take2)
RW_FLAP = (t2.RW_TOP - 0.08, t2.RW_Z + 0.18, 0.2, 38)
SEAT_TOP = t2.HIPS[1] - 1.0                  # BetterModel: the eye sits ~14 above the seat, 15.1 above the hips
WHEELS = {"fl": (-1, "f"), "fr": (1, "f"), "rl": (-1, "r"), "rr": (1, "r")}
HITBOX = ((-20, 0, -60), (20, 25, 56))
RIDE_LIFT = 1.0                              # units: the snapped plank sat 0.3 in the road


def leading_edge(y, z, chord, ang):
    a = math.radians(ang)
    return np.array([0.0, (y - chord / 2 * math.sin(a)) * U, (z - chord / 2 * math.cos(a)) * U])


# ==== the rig ============================================================================================================

def flat_cubes(pose="park"):
    """Take 2's cubes in world space: (name, mat, centre, size, rotation)."""
    m = Model("racer_src")
    t2.build(m, pose, steer=0.0)
    out = []
    for c in m.cubes:
        M = c.group.world_matrix() @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (M @ np.array([*(lo + hi) / 2, 1.0]))[:3]
        out.append((c.name, c.mat, centre, hi - lo, [float(v) for v in euler(M[:3, :3])]))
    return out


def bone_for(name):
    if name.startswith("wheel_"):
        side = "l" if "-1" in name else "r"
        return f"wheel_{name[6]}{side}"
    if name in ("fw0-1", "fw01") or name.startswith(("fw_neutral", "fw_end", "fw_foot")):
        return "chassis"
    if name.startswith("fw1"):
        return "fw_flap1"
    if name.startswith("fw2"):
        return "fw_flap2"
    if name == "rw_flap":
        return "rw_flap"
    if name == "steering_wheel":
        return "steering_wheel"
    if name == "rain_light":
        return "glow_rain"
    if name.startswith("r_"):
        return "rider"
    return "chassis"


def build_rig(rider=False):
    m = Model(NAME)
    axle = t2.DIA_F / 2
    root = m.group("chassis", tuple(P(0, axle, 0)))
    bones = {"chassis": root}
    for i, (y, dz, ch, ang) in FW_ELEMS.items():
        bones[f"fw_flap{i}"] = root.group(f"fw_flap{i}", tuple(leading_edge(y, t2.FW_Z + dz, ch, ang)))
    bones["rw_flap"] = root.group("rw_flap", tuple(leading_edge(*RW_FLAP)))
    bones["steering_wheel"] = root.group("steering_wheel", tuple(P(0, 0.52, t2.COCK_Z0 + 0.06)))
    bones["glow_rain"] = root.group("glow_rain", tuple(P(0, 0.34, t2.COVER_END + 0.51)))
    seat = root.group("p_seat", (0.0, SEAT_TOP, float(t2.HIPS[2])))
    seat.box("seat_pad", (0.0, SEAT_TOP - 0.5, float(t2.HIPS[2])), (6, 1, 6), "seat")
    for key, (sd, axle_) in WHEELS.items():
        track = t2.TRACK_F if axle_ == "f" else t2.TRACK_R
        r = (t2.DIA_F if axle_ == "f" else t2.DIA_R) / 2
        c = P(sd * track, r, t2.ZF if axle_ == "f" else t2.ZR)
        parent = m.root
        if axle_ == "f":
            parent = m.group(f"steer_{key}", tuple(c))
            bones[f"steer_{key}"] = parent
        bones[f"wheel_{key}"] = parent.group(f"wheel_{key}", tuple(c))
    if rider:
        bones["rider"] = root.group("rider", tuple(t2.HIPS))
    src = flat_cubes("drive" if rider else "park")
    for name, mat, centre, size, rot in src:
        b = bone_for(name)
        if b == "rider" and not rider:
            continue
        bones[b].box(name, tuple(centre), tuple(size), mat, rotation=tuple(rot))
    if rider:                                    # flat_cubes("drive") built open flaps: rebuild those closed
        for c in [c for c in m.cubes if c.group.name in ("fw_flap1", "fw_flap2", "rw_flap")]:
            m.cubes.remove(c)
            c.group.children.remove(c)
        for name, mat, centre, size, rot in flat_cubes("park"):
            b = bone_for(name)
            if b in ("fw_flap1", "fw_flap2", "rw_flap"):
                bones[b].box(name, tuple(centre), tuple(size), mat, rotation=tuple(rot))
    snap(m)
    lift(m, RIDE_LIFT)
    seat_wheels(m)
    return m


def seat_wheels(m):
    """Each wheel's lowest point onto the road (the whole-texel tyre is a little taller than the real one)."""
    for key in WHEELS:
        w = next(g for g in m.groups if g.name == f"wheel_{key}")
        cubes = [c for c in m.cubes if c.group is w]
        dy = -min(c.corners()[:, 1].min() for c in cubes)
        for g in (w, w.parent) if w.parent.name.startswith("steer_") else (w,):
            g.origin[1] += dy
        for c in cubes:
            c.frm[1] += dy
            c.to[1] += dy
            c.origin[1] += dy


def lift(m, dy):
    """Raises the sprung body (everything under `chassis`): a texel of ride height so no pose scrapes the road."""
    sprung = [g for g in m.groups if g.name == "chassis" or (g.parent and g.parent.name == "chassis")]
    for g in sprung:
        if g.name != "chassis":
            g.origin[1] += dy
    for c in m.cubes:
        if c.group in sprung:
            c.frm[1] += dy
            c.to[1] += dy
            c.origin[1] += dy


def snap(m):
    """Whole-texel sizes, at least one texel."""
    for c in m.cubes:
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (lo + hi) / 2
        size = np.maximum(np.round(hi - lo), 1)
        c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()


# ==== poses ==============================================================================================================

POSES = {
    "parked": {},
    "full lock left": {"steer_fl": (0, 25, 0), "steer_fr": (0, 25, 0), "steering_wheel": (0, 0, 60),
                       "chassis": (0, 0, -1.2)},
    "full lock right": {"steer_fl": (0, -25, 0), "steer_fr": (0, -25, 0), "steering_wheel": (0, 0, -60),
                        "chassis": (0, 0, 1.2)},
    "straight-line mode": {"fw_flap1": (15, 0, 0), "fw_flap2": (28.5, 0, 0), "rw_flap": (32, 0, 0)},
    "braking": {"chassis": (-0.8, 0, 0)},
    "launch": {"chassis": (1.0, 0, 0)},
}


def apply(m, pose):
    b = {g.name: g for g in m.groups}
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    for name, rot in POSES[pose].items():
        b[name].rotation = [float(v) for v in rot]


def lowest(m, bone_names):
    ys = [c.corners()[:, 1].min() for c in m.cubes if c.group.name in bone_names or
          (c.group.parent and c.group.parent.name in bone_names)]
    return float(min(ys))


def check(m):
    """The take 2 checks on the snapped rig: rider points outside the opening hidden in the body, head free; front
    tyres touching nothing at either lock."""
    lines = []
    car = [c for c in m.cubes if not c.name.startswith("r_") and c.mat != "seat"]
    pts_all, bad_out, bad_head = 0, 0, 0
    for c in [c for c in m.cubes if c.name.startswith("r_")]:
        pts = t2._surface(c)
        pts_all += len(pts)
        hidden = np.zeros(len(pts), bool)
        for k in car:
            hidden |= t2._inside(k, pts)
        op = ((np.abs(pts[:, 0]) < t2.COCK_IN * U) & (pts[:, 2] > t2.COCK_Z0 * U) & (pts[:, 2] < t2.COCK_Z1 * U))
        if c.name == "r_head":
            bad_head += int(hidden.sum())
        else:
            bad_out += int((~hidden & ~op).sum())
    lines.append(f"rider: {bad_out} of {pts_all} points poke out of the body; {bad_head} head points inside the car")
    for pose in ("full lock left", "full lock right"):
        apply(m, pose)
        hits = set()
        tyres = [c for c in m.cubes if c.group.name in ("wheel_fl", "wheel_fr") and "_tyre" in c.name]
        others = [c for c in m.cubes if c.group.name not in ("wheel_fl", "wheel_fr") and c.mat not in ("susp", "seat")
                  and not c.name.startswith("r_")]
        for t_ in tyres:
            pts = t2._surface(t_, 0.6)
            for k in others:
                if t2._inside(k, pts).any():
                    hits.add(k.name)
        lines.append(f"front tyres at {pose}: touch {', '.join(sorted(hits)) or 'nothing'}")
    apply(m, "parked")
    return lines


# ==== sheets =============================================================================================================

BONE_COLOURS = {"chassis": (200, 200, 206), "fw_flap1": (230, 150, 40), "fw_flap2": (240, 200, 60),
                "rw_flap": (230, 120, 40), "steering_wheel": (90, 200, 120), "glow_rain": (230, 40, 40),
                "p_seat": (240, 120, 200), "steer_fl": (80, 140, 230), "steer_fr": (80, 140, 230),
                "wheel_fl": (60, 110, 200), "wheel_fr": (60, 110, 200), "wheel_rl": (40, 80, 160),
                "wheel_rr": (40, 80, 160), "rider": (150, 150, 150)}


def bone_json(m):
    out = []
    for c in m.cubes:
        col = BONE_COLOURS.get(c.group.name, (200, 200, 200))
        if c.mat in ("susp", "carbon", "tyre", "inlet", "halo") and c.group.name == "chassis":
            col = (120, 120, 128)
        out.append({"name": c.name, "mat": c.mat, "color": [v / 255 for v in col], "corners": c.corners().tolist()})
    return out


def hitbox_json():
    lo, hi = np.array(HITBOX[0], float), np.array(HITBOX[1], float)
    return [v2.box_json("hitbox", lo, hi, "hitbox")]


def tile_sheet(title, cells, path, ncol, tw=420, th=320):
    pad, top = 10, 56
    rows = (len(cells) + ncol - 1) // ncol
    img = Image.new("RGB", (pad + ncol * (tw + pad), top + rows * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), title, font=sheet._font(26), fill=sheet.INK)
    for i, (png, label) in enumerate(cells):
        x, y = pad + (i % ncol) * (tw + pad), top + (i // ncol) * (th + 30 + pad)
        img.paste(sheet._tile(png, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(16), fill=sheet.DIM)
    img.save(path)


def parts(m):
    rows = ["| Bone | Parent | Pivot (units) | Cubes | Materials |", "|---|---|---|---|---|"]
    for g in m.groups:
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent and g.parent.name != "root" else "-"
        rows.append(f"| `{g.name}` | {parent} | {', '.join(f'{v:.1f}' for v in g.origin)} | {len(cubes)} | "
                    f"{', '.join(mats)} |")
    return "\n".join(rows)


def main():
    v2.PALETTE.update(PALETTE)
    v2.PALETTE["hitbox"] = (220, 60, 60)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # the rig, exported with flat colours and its click box
    m = build_rig()
    (OUT / "design").mkdir()
    bb = m.to_bbmodel()
    add_hitbox(bb, *HITBOX)
    with open(OUT / "design" / f"{NAME}.bbmodel", "w", encoding="utf-8") as f:
        json.dump(bb, f, indent=1)
    stats = m.stats()
    stats["hitbox_blocks"] = [round((b - a) / 16, 2) for a, b in zip(*HITBOX)]
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    (OUT / "parts.md").write_text("# racer_mount: bones\n\n" + parts(m) + "\n", encoding="utf-8")
    print(stats)

    # checks on the rig with a rider
    mr = build_rig(rider=True)
    lines = check(mr)
    for pose in POSES:
        apply(mr, pose)
        low = lowest(mr, ("chassis",))
        lines.append(f"{pose}: the sprung body's lowest point {low:+.2f} units")
    apply(mr, "parked")
    (OUT / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

    # design sheet: the bind pose, the bone map, the hitbox
    d = OUT / "renders"
    hero = {"mode": "flat", "camera": "persp", "yaw": 38, "height": 2.6, "dist": 7.6, "target_z": 0.6}
    v2.run_blender(m.render_json(v2.PALETTE), d / "bind", [
        dict(hero, name="hero"), dict(hero, name="rear", yaw=145, player=False),
        {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False},
        {"name": "top", "mode": "flat", "camera": "ortho_top", "player": False},
    ])
    v2.run_blender(bone_json(m), d / "bones", [dict(hero, name="hero", player=False),
                                               dict(hero, name="rear", yaw=145, player=False)])
    v2.run_blender(m.render_json(v2.PALETTE) + hitbox_json(), d / "hitbox", [dict(hero, name="hero", player=False)])
    tile_sheet("F1 racer, session 2: design lock (bind pose, bones, click box)", [
        (d / "bind/hero.png", "bind pose: three-quarter"), (d / "bind/rear.png", "bind pose: rear"),
        (d / "bind/side.png", "side"), (d / "bind/top.png", "top"),
        (d / "bones/hero.png", "bones: flaps orange, wheels blue"),
        (d / "bones/rear.png", "bones from behind"), (d / "hitbox/hero.png", "click box (ob_hitbox)"),
    ], OUT / "design.png", 4)

    # the key poses, with the rider
    cells = []
    for i, pose in enumerate(POSES):
        apply(mr, pose)
        pd = d / f"pose{i}"
        yaw = {"straight-line mode": 150}.get(pose, 38)
        views = [dict(hero, name="hero", yaw=yaw, player=False)]
        views.append({"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": False} if pose in (
            "braking", "launch") else {"name": "top", "mode": "silhouette", "camera": "ortho_top", "player": False})
        v2.run_blender(mr.render_json(v2.PALETTE), pd, views)
        cells += [(pd / "hero.png", pose), (pd / f"{views[1]['name']}.png", f"{pose}: {views[1]['name']} silhouette")]
    for pose in ("parked", "straight-line mode"):            # the wings close up, closed and open
        apply(mr, pose)
        pd = d / ("wing_" + pose.split()[0])
        rear = [float(v) for v in P(0, t2.RW_TOP - 0.15, t2.RW_Z)]
        front = [float(v) for v in P(0.5, 0.18, t2.FW_Z + 0.1)]
        v2.run_blender(mr.render_json(v2.PALETTE), pd, [
            {"name": "rear", "mode": "flat", "camera": "persp", "yaw": 160, "dist": 2.6, "height": 1.1,
             "target": rear, "player": False, "lens": 40},
            {"name": "front", "mode": "flat", "camera": "persp", "yaw": -60, "dist": 2.0, "height": 0.6,
             "target": front, "player": False, "lens": 40}])
        cells += [(pd / "rear.png", f"{pose}: rear wing"), (pd / "front.png", f"{pose}: front wing")]
    apply(mr, "parked")
    tile_sheet("F1 racer, session 2: key poses (with the rider)", cells, OUT / "poses.png", 4)


if __name__ == "__main__":
    main()
