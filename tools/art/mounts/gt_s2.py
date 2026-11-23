"""GT convertible, session 2: design lock (plan: docs/art/mounts/gt/plan.md).

Session 1's take 3 (gt_take3.py: take A's body lofted from rounded sections, tapered in plan) as one rig, `gt_mount`.

Bones (all unrotated in the bind pose):
- `chassis`, pivoted at axle height in the middle of the wheelbase: everything sprung. It pitches under braking and
  launch and rolls in corners, while the wheels stay on the road.
  - `steering_wheel` (the driver's, front left), `glow_head` (headlights), `glow_tail` (taillights);
  - `p_seat` (the driver, front left: left-hand drive), `p_seat2` (front right), `p_seat3` / `p_seat4` (rear left,
    rear right): BetterModel's seat bones, each with a seat pad.
- `steer_fl` / `steer_fr` (the knuckles) > `wheel_fl` / `wheel_fr` (the spin); `wheel_rl` / `wheel_rr`.
- `ob_hitbox` (added on export): the click box.

Sizes snap to thirds of a unit, not whole units: the paint is at 3 texels a unit (48 a block), so every face is
still whole texels, and the curved hood's panels keep meeting (whole units opened gaps in them).

Run from the repository root: python tools/art/mounts/gt_s2.py
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import Model, add_hitbox, pivot_matrix  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.heartwood_s2 import euler  # noqa: E402
import gt_concepts as gc  # noqa: E402
import gt_take3 as t2  # noqa: E402  (take 3: the lofted body)
import racer_s2 as rs2  # noqa: E402
import racer_take2 as rt2  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s2_design"
NAME = "gt_mount"
P, U = t2.P, t2.U
GRID = 3.0                                     # snap step: thirds of a unit (texels at 48 a block)
LOCK = 25.0
PALETTE = dict(gc.PALETTE, seat=(70, 60, 56), steering=(30, 30, 34))
WHEELS = {"fl": (-1, "f"), "fr": (1, "f"), "rl": (-1, "r"), "rr": (1, "r")}
SEAT_NAMES = ["seat", "seat2", "seat3", "seat4"]   # front left (driver), front right, rear left, rear right


def flat_cubes(pose):
    m = Model("gt_src")
    _, seats = t2.build(m, pose, steer=0.0)
    out = []
    for c in m.cubes:
        M = c.group.world_matrix() @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (M @ np.array([*(lo + hi) / 2, 1.0]))[:3]
        out.append((c.name, c.mat, centre, hi - lo, [float(v) for v in euler(M[:3, :3])]))
    # take 2's seat list is row by row, left then right: driver (front left), front right, rear left, rear right
    return out, seats


def bone_for(name):
    if name.startswith("wheel_"):
        side = "l" if "-1" in name else "r"
        return f"wheel_{name[6]}{side}"
    if name.startswith("headlight"):
        return "glow_head"
    if name.startswith(("tail_light", "tail_wrap")):
        return "glow_tail"
    if name.startswith("steering_wheel"):
        return "steering_wheel"
    if name.startswith("r") and "_" in name and name.split("_")[0][1:].isdigit():
        return "riders"
    return "chassis"


def snap(m):
    for c in m.cubes:
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (lo + hi) / 2
        size = np.maximum(np.round((hi - lo) * GRID) / GRID, 1.0 / GRID)
        c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()


def build_rig(riders=False, pose="park"):
    m = Model(NAME)
    axle = t2.R
    root = m.group("chassis", tuple(P(0, axle, 0)))
    bones = {"chassis": root}
    src, seats = flat_cubes(gc.RIDE if riders else gc.PARK)
    drv = seats[0]
    sw = drv + P(0, 0.42, -0.42)
    bones["steering_wheel"] = root.group("steering_wheel", tuple(sw))
    bones["steering_wheel"].box("steering_wheel", tuple(sw), (0.34 * U, 0.34 * U, 0.6), "steering", rotation=(-25, 0, 0))
    bones["steering_wheel"].box("steering_column", tuple(sw + P(0, -0.05, -0.12)), (0.06 * U, 0.06 * U, 0.25 * U),
                                "steering", rotation=(-25, 0, 0))
    bones["glow_head"] = root.group("glow_head", tuple(P(0, 0.62, t2.ZNOSE)))
    bones["glow_tail"] = root.group("glow_tail", tuple(P(0, t2.DECK - 0.2, t2.ZTAIL)))
    for nm, hips in zip(SEAT_NAMES, seats):
        top = float(hips[1]) - 1.0                        # BetterModel: the rider's hips sit on the seat pad
        b = root.group(f"p_{nm}", (float(hips[0]), top, float(hips[2])))
        b.box(f"{nm}_pad", (float(hips[0]), top - 0.5, float(hips[2])), (6, 1, 6), "seat")
    for key, (sd, ax) in WHEELS.items():
        c = P(sd * t2.S["track"], t2.R, t2.ZF if ax == "f" else t2.ZR)
        parent = m.root
        if ax == "f":
            parent = m.group(f"steer_{key}", tuple(c))
            bones[f"steer_{key}"] = parent
        bones[f"wheel_{key}"] = parent.group(f"wheel_{key}", tuple(c))
    if riders:
        bones["riders"] = root.group("riders", tuple(P(0, 0.5, 0)))
    for name, mat, centre, size, rot in src:
        b = bone_for(name)
        if b == "riders" and not riders:
            continue
        bones[b].box(name, tuple(centre), tuple(size), mat, rotation=tuple(rot))
    snap(m)
    return m


POSES = {
    "parked": {},
    "full lock left": {"steer_fl": (0, LOCK, 0), "steer_fr": (0, LOCK, 0), "steering_wheel": (0, 0, 90),
                       "chassis": (0, 0, -1.5)},
    "full lock right": {"steer_fl": (0, -LOCK, 0), "steer_fr": (0, -LOCK, 0), "steering_wheel": (0, 0, -90),
                        "chassis": (0, 0, 1.5)},
    "braking": {"chassis": (-1.0, 0, 0)},
    "launch": {"chassis": (1.2, 0, 0)},
}


def apply(m, pose):
    b = {g.name: g for g in m.groups}
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    for name, rot in POSES[pose].items():
        b[name].rotation = [float(v) for v in rot]


def check(m):
    """Riders: points outside the open cabin must be hidden in the body (heads and shoulders above the doors are
    free); no head inside the car. Front tyres at full lock: touching nothing but their own wheel."""
    lines = []
    car = [c for c in m.cubes if c.group.name != "riders" and c.mat not in ("seat",)]
    inner = min(t2.inner_hw(z) for z in np.linspace(t2.CAB0, t2.CAB1, 20)) + 0.005
    total = bad_out = bad_head = 0
    for c in [c for c in m.cubes if c.group.name == "riders"]:
        pts = rt2._surface(c)
        total += len(pts)
        hidden = np.zeros(len(pts), bool)
        for k in car:
            hidden |= rt2._inside(k, pts)
        cabin = (np.abs(pts[:, 0]) < inner * U) & (pts[:, 2] > t2.CAB0 * U) & (pts[:, 2] < t2.CAB1 * U)
        if "_r_head" in c.name:
            bad_head += int(hidden.sum())
        else:
            bad_out += int((~hidden & ~cabin).sum())
    lines.append(f"riders: {bad_out} of {total} points poke out of the body outside the cabin; "
                 f"{bad_head} head points inside the car")
    for pose in ("full lock left", "full lock right"):
        apply(m, pose)
        hits = set()
        tyres = [c for c in m.cubes if c.group.name in ("wheel_fl", "wheel_fr") and "_tyre" in c.name]
        others = [c for c in m.cubes if not c.group.name.startswith(("wheel_", "riders")) and c.mat != "seat"]
        for ty in tyres:
            pts = rt2._surface(ty, 0.6)
            for k in others:
                if rt2._inside(k, pts).any():
                    hits.add(k.name)
        lines.append(f"front tyres at {pose}: touch {', '.join(sorted(hits)) or 'nothing'}")
    apply(m, "parked")
    for pose in POSES:
        apply(m, pose)
        low = min(float(c.corners()[:, 1].min()) for c in m.cubes if c.group.name == "chassis")
        lines.append(f"{pose}: the body's lowest point {low:+.2f} units")
    apply(m, "parked")
    return lines


def main():
    v2.PALETTE.update(PALETTE)
    v2.PALETTE["hitbox"] = (220, 60, 60)
    mr = build_rig(riders=True)
    lines = check(mr)
    print("\n".join(lines))
    if "--check" in sys.argv:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):                         # generated files only: the README stays
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = build_rig()
    (OUT / "design").mkdir(exist_ok=True)
    lo, hi = m.bounds()
    hitbox = ((-t2.HW * U, 0, t2.ZNOSE * U), (t2.HW * U, 1.0 * U * t2.K, t2.ZTAIL * U))
    bb = m.to_bbmodel()
    add_hitbox(bb, *hitbox)
    (OUT / "design" / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    stats = m.stats()
    stats["hitbox_blocks"] = [round((b - a) / 16, 2) for a, b in zip(*hitbox)]
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    (OUT / "parts.md").write_text("# gt_mount: bones\n\n" + rs2.parts(m) + "\n", encoding="utf-8")
    (OUT / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(stats)
    d = OUT / "renders"
    hero = {"mode": "flat", "camera": "persp", "yaw": 35, "height": 2.4, "dist": 8.0, "target_z": 0.6}
    v2.run_blender(m.render_json(v2.PALETTE), d / "bind", [
        dict(hero, name="hero"), dict(hero, name="rear", yaw=150, player=False),
        {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False},
        {"name": "top", "mode": "flat", "camera": "ortho_top", "player": False}])
    colours = {"chassis": (200, 200, 206), "steering_wheel": (90, 200, 120), "glow_head": (250, 240, 120),
               "glow_tail": (230, 40, 40), "steer_fl": (80, 140, 230), "steer_fr": (80, 140, 230)}
    boxes = []
    for c in m.cubes:
        g = c.group.name
        col = colours.get(g, (60, 110, 200) if g.startswith("wheel") else (240, 120, 200) if g.startswith("p_")
                          else (200, 200, 206))
        boxes.append({"name": c.name, "mat": c.mat, "color": [v / 255 for v in col], "corners": c.corners().tolist()})
    v2.run_blender(boxes, d / "bones", [dict(hero, name="hero", player=False)])
    hb = v2.box_json("hitbox", np.array(hitbox[0], float), np.array(hitbox[1], float), "hitbox")
    v2.run_blender(m.render_json(v2.PALETTE) + [hb], d / "hitbox", [dict(hero, name="hero", player=False)])
    rs2.tile_sheet("GT convertible, session 2: design lock (bind pose, bones, click box)", [
        (d / "bind/hero.png", "bind pose: three-quarter"), (d / "bind/rear.png", "rear"), (d / "bind/side.png", "side"),
        (d / "bind/top.png", "top"), (d / "bones/hero.png", "bones: wheels blue, seats pink, lights yellow/red"),
        (d / "hitbox/hero.png", "click box (ob_hitbox)")], OUT / "design.png", 3)
    cells = []
    for i, pose in enumerate(POSES):
        apply(mr, pose)
        pd = d / f"pose{i}"
        side = pose in ("braking", "launch")
        vs = [dict(hero, name="hero", player=False),
              {"name": "side" if side else "top", "mode": "silhouette", "camera": "ortho_side" if side else "ortho_top",
               "player": False}]
        v2.run_blender(mr.render_json(v2.PALETTE), pd, vs)
        cells += [(pd / "hero.png", f"{pose} (four riders)"), (pd / f"{vs[1]['name']}.png", f"{pose}: silhouette")]
    apply(mr, "parked")
    rs2.tile_sheet("GT convertible, session 2: key poses", cells, OUT / "poses.png", 4)


if __name__ == "__main__":
    main()
