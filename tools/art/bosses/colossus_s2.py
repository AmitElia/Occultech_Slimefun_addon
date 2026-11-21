"""Corrupted Colossus, session 2: design lock (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

Session 1's locked take 2 (colossus_take2.py, the Wired Brute) rebuilt as one rig, `occultech_corrupted_colossus`.

Bones (pivots inside the joints):
- `body`, pivoted at the hips, carries the torso and the whole open back. It tilts for the rear-up and the chest beat,
  and turns for the smash.
  - `hi_head`, pivoted at the back of the neck, with `glow_eyes`.
  - `arm_<side>` (the shoulder) > `forearm_<side>` (the elbow) > `fist_<side>` (the wrist).
  - `piston_<l|r><0-3>`: the V8's eight pistons (2026-11-21), each sliding along its cylinder bank's axis.
- `thigh_<side>` (the hip joint) > `shin_<side>` (the knee) > `foot_<side>` (the ankle), off the root, so the legs stay
  planted while the body rears.

The bind pose is the knuckle-walk stance, the pose the model shows between clips. Every key pose is rotations of these
bones from it, set down so its lowest point touches the floor.

Cube sizes are whole texels; the faces' patterns (the eyes' irises, the observer faces) become texture in session 4.

Run from the repository root: python tools/art/bosses/colossus_s2.py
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
from bosskit.bbmodel import Model, add_hitbox  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses import colossus_take2 as t2  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.heartwood_s2 import euler, turn_to  # noqa: E402
from bosses.dread_s2 import bake, bones_of, move, subtree_up  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s2_design"
NAME = "occultech_corrupted_colossus"
PALETTE = dict(t2.PALETTE, hitbox=(220, 60, 60))
SIDES = {-1: "left", 1: "right"}


# ==== the rig ==========================================================================================================

def snap(m):
    """Whole-texel sizes; a decal keeps its zero thickness (session 4)."""
    for c in m.cubes:
        lo, hi = np.array(c.frm), np.array(c.to)
        centre = (lo + hi) / 2
        size = np.round(hi - lo)
        size = np.where(size < 1, 0 if c.mat.endswith("_decal") else 1, size)
        c.frm, c.to = (centre - size / 2).tolist(), (centre + size / 2).tolist()


def side_after(name, base):
    rest = name[len(base):]
    return (-1, rest[2:]) if rest.startswith("-1") else (1, rest[1:])


HEAD = ("cranium", "nose", "brow", "crest", "vein", "temple", "mane")
ARM = ("shoulder", "upper", "pauldron_bulb", "pauldron_rim", "arm_dust_up")
FORE = ("elbow", "fore_lo", "fore", "wrist", "arm_dust_fore", "bracer_torch", "bracer")
THIGH = ("thigh", "leg_dust")
SHIN = ("knee", "shin")
FOOT = ("foot", "toe_cap")


def classify(name):
    """The bone a session-1 part belongs to."""
    if name.startswith("eye"):
        return "glow_eyes"
    if name.startswith(HEAD):
        return "hi_head"
    if name.startswith("fist"):
        return f"fist_{SIDES[side_after(name, 'fist')[0]]}"
    if name.startswith("shoulder_rot"):
        return "arm_left"
    if name.startswith("thigh_rot"):
        return "thigh_left"
    if name.startswith("conduit"):                     # over the rim on the body, then down the arm
        sd, rest = side_after(name, "conduit")
        idx = int(rest[6:]) + 1 if rest.startswith("_clamp") else int(rest)
        return "body" if idx <= 1 else f"arm_{SIDES[sd]}"
    if name.startswith("leg_pipe"):
        sd, rest = side_after(name, "leg_pipe")
        idx = int(rest[6:]) + 1 if rest.startswith("_clamp") else int(rest)
        return "body" if idx <= 1 else f"thigh_{SIDES[sd]}"
    if name.startswith("pst_"):                       # pst_l0_rod -> piston_l0
        return "piston_" + name[4:6]
    for bases, bone in ((ARM, "arm"), (FORE, "forearm"), (THIGH, "thigh"), (SHIN, "shin"), (FOOT, "foot")):
        for base in bases:
            if name.startswith(base) and name[len(base):len(base) + 1] in ("-", "1"):
                return f"{bone}_{SIDES[side_after(name, base)[0]]}"
    return "body"


def build_rig():
    t2.RNG.bit_generator.state = np.random.default_rng(7).bit_generator.state
    m = Model(NAME)
    t2.build(m, t2.REST)
    info = m.info
    root = next(g for g in m.groups if g.name == "colossus")
    B = {"body": root.group("body", tuple(info["H"]))}
    B["hi_head"] = B["body"].group("hi_head", tuple(info["neck"]))
    B["glow_eyes"] = B["hi_head"].group("glow_eyes", tuple(info["neck"]))
    # the V8's pistons: one bone each, at the top of its cylinder
    for pname, (top, d) in info["pistons"].items():
        B[pname] = B["body"].group(pname, tuple(top))
    for sd, side in SIDES.items():
        S, E, W = info["arms"][sd]
        B[f"arm_{side}"] = B["body"].group(f"arm_{side}", tuple(S))
        B[f"forearm_{side}"] = B[f"arm_{side}"].group(f"forearm_{side}", tuple(E))
        B[f"fist_{side}"] = B[f"forearm_{side}"].group(f"fist_{side}", tuple(W))
        hp, kn, an = info["legs"][sd]
        B[f"thigh_{side}"] = root.group(f"thigh_{side}", tuple(hp))
        B[f"shin_{side}"] = B[f"thigh_{side}"].group(f"shin_{side}", tuple(kn))
        B[f"foot_{side}"] = B[f"shin_{side}"].group(f"foot_{side}", tuple(an))
    bones = set(B.values())
    for item in list(root.children):
        if item in bones:
            continue
        target = B[classify(item.name)]
        if hasattr(item, "children"):
            bake(m, item, target)
        else:
            move(item, target)
    snap(m)
    return m, info


# ==== poses ============================================================================================================

def rx(deg):
    r = math.radians(deg)
    return np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])


def ry(deg):
    r = math.radians(deg)
    return np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0], [-math.sin(r), 0, math.cos(r)]])


def rz(deg):
    r = math.radians(deg)
    return np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])


def reset(m):
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
        g.offset = np.zeros(3)


def chain(B, parent_R, names, joints, spec):
    """Turns a three-bone limb. spec: {"swing": deg} swings the bind limb about x (forward is positive), or explicit
    world directions {"up": d, "low": d}; "end" is the last bone's own turn (degrees, x y z)."""
    a, b, c = joints
    u0, f0 = b - a, c - b
    if "up" not in spec:                         # a swing in the parent's frame
        Rs = rx(spec.get("swing", 0)) @ rz(spec.get("splay", 0))
        Ru = turn_to(parent_R @ u0, parent_R @ Rs @ u0) @ parent_R
        Rf = turn_to(Ru @ f0, parent_R @ Rs @ rx(spec.get("bend", 0)) @ f0) @ Ru
    else:
        Ru = turn_to(parent_R @ u0, np.array(spec["up"], float)) @ parent_R
        Rf = turn_to(Ru @ f0, np.array(spec["low"], float)) @ Ru
    e = spec.get("end", (0, 0, 0))
    Re = Rf @ rz(e[2]) @ ry(e[1]) @ rx(e[0])
    B[names[0]].rotation = [float(v) for v in euler(parent_R.T @ Ru)]
    B[names[1]].rotation = [float(v) for v in euler(Ru.T @ Rf)]
    B[names[2]].rotation = [float(v) for v in euler(Rf.T @ Re)]


def pose(m, info, spec):
    B = bones_of(m)
    reset(m)
    s0 = info["spine"]
    Rb = turn_to(s0, np.array(spec["spine"], float)) if "spine" in spec else np.eye(3)
    Rb = ry(spec.get("yaw", 0)) @ rz(spec.get("roll", 0)) @ Rb
    B["body"].rotation = [float(v) for v in euler(Rb)]
    h = spec.get("head", (0, 0, 0))
    B["hi_head"].rotation = [float(v) for v in euler(rz(h[2]) @ ry(h[1]) @ rx(h[0]))]
    for pname, travel in piston_travel(info, spec).items():
        B[pname].offset = Rb @ travel
    for sd, side in SIDES.items():
        chain(B, Rb, (f"arm_{side}", f"forearm_{side}", f"fist_{side}"), info["arms"][sd], spec.get("arms", {}).get(sd, {}))
        chain(B, np.eye(3), (f"thigh_{side}", f"shin_{side}", f"foot_{side}"), info["legs"][sd],
              spec.get("legs", {}).get(sd, {}))


def piston_travel(info, spec):
    """Each piston's slide along its bank's axis (bind frame): `piston` is the stroke, alternating in firing order."""
    out = {}
    stroke = spec.get("piston", 0)
    if stroke:
        for i, (pname, (top, d)) in enumerate(sorted(info["pistons"].items())):
            out[pname] = d * stroke * (1 if (i + (i // 4)) % 2 == 0 else -0.6)
    return out


def boxes(m, ground=True):
    """World boxes of the posed rig (the piston's slide added), set down on the floor when `ground`."""
    res = []
    for c in m.cubes:
        corners = c.corners()                       # posed: Cube.corners() follows its bone's world matrix
        off = np.zeros(3)
        for g in subtree_up(c.group):
            o = getattr(g, "offset", None)
            if o is not None:
                off = off + o
        corners = corners + off
        res.append({"name": c.name, "mat": c.mat, "color": [v / 255 for v in PALETTE[c.mat][:3]],
                    "corners": corners.tolist()})
    if ground:
        lo = min(min(p[1] for p in b["corners"]) for b in res)
        for b in res:
            b["corners"] = [[p[0], p[1] - lo, p[2]] for p in b["corners"]]
    return res


# The fight's moments. Arms and legs: "swing" (degrees forward), "splay" (degrees out), "bend" (the lower bone's own
# swing), or explicit world directions; "end": the fist's or foot's own turn.
POSES = {
    "idle": {},
    "walk": {"roll": -3, "arms": {-1: {"swing": 26, "bend": -10}, 1: {"swing": -14}},
             "legs": {-1: {"swing": -18}, 1: {"swing": 22, "bend": -20}}, "head": (0, 6, 0)},
    "rear": {"spine": (0, 1, 0.24), "head": (14, 0, 0),
             "arms": {-1: {"up": (-0.3, 0.95, 0.12), "low": (0.8, 0.6, 0.0), "end": (180, 0, 0)},
                      1: {"up": (0.3, 0.95, 0.12), "low": (-0.8, 0.6, 0.0), "end": (180, 0, 0)}},
             "legs": {-1: {"swing": 14, "bend": -6}, 1: {"swing": 14, "bend": -6}}},
    "slam": {"spine": (0, 0.28, -0.96), "head": (-16, 0, 0),
             "arms": {-1: {"up": (0.1, -0.55, -0.83), "low": (0.12, -0.96, -0.2)},
                      1: {"up": (-0.1, -0.55, -0.83), "low": (-0.12, -0.96, -0.2)}},
             "legs": {-1: {"swing": 20, "bend": -24}, 1: {"swing": 20, "bend": -24}}},
    "smash": {"yaw": 28, "roll": 6, "head": (0, -16, 0),
              "arms": {1: {"up": (-0.15, 0.2, -0.97), "low": (-0.9, 0.05, -0.43), "end": (0, 0, 70)},
                       -1: {"swing": -6}},
              "legs": {-1: {"swing": 10}, 1: {"swing": -12}}},
    "overload": {"spine": (0, 0.95, -0.3), "head": (30, 0, 0), "piston": 5,
                 "arms": {-1: {"up": (-0.62, -0.5, -0.6), "low": (0.78, 0.45, -0.44), "end": (0, 0, -40)},
                          1: {"up": (0.62, -0.5, -0.6), "low": (-0.78, 0.45, -0.44), "end": (0, 0, 40)}},
                 "legs": {-1: {"swing": 12, "bend": -4}, 1: {"swing": 12, "bend": -4}}},
    "death": {"spine": (0.42, -0.08, -0.9), "roll": 18, "head": (-10, 12, 24),
              "arms": {-1: {"up": (-0.85, -0.45, -0.25), "low": (-0.5, -0.85, 0.15)},
                       1: {"up": (0.7, -0.6, 0.38), "low": (0.4, -0.9, 0.15)}},
              "legs": {-1: {"swing": 40, "bend": -50}, 1: {"swing": 8, "splay": 30}}},
}
TITLES = {"idle": "idle (knuckle stance)", "walk": "knuckle-walk, mid-stride",
          "rear": "the slam's tell: rearing, fists locked overhead", "slam": "the slam: both fists into the ground",
          "smash": "the smash (melee): a backhand haymaker", "overload": "overload: beating its chest, the engine racing",
          "death": "death: slumped onto its side"}
POSE_VIEWS = [
    {"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": False},
    {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    {"name": "clay", "mode": "clay", "camera": "persp", "yaw": 34, "height": 4.0, "dist": 11.5, "target_z": 2.6},
]


def hitbox_bounds(m):
    """The hitbox: 4 blocks wide (the body and the arms' inner half, so a swing at a fist still lands), from the fists'
    knuckles to the hips, up to the top of the hump (not the torches)."""
    hump = max(c.corners()[:, 1].max() for c in m.cubes if c.group.name == "body" and not any(
        k in c.name for k in ("torch", "tendril", "tip", "lever", "shell", "pst_", "cyl", "stack", "header", "exhaust",
        "fly", "mane", "conduit", "rot")))
    return (-32.0, 0.0, -44.0), (32.0, float(math.ceil(hump)), 30.0)


def parts(m):
    rows = [f"### `{m.name}`", "", "| Bone | Parent | Cubes | Materials |", "|---|---|---|---|"]
    for g in m.groups:
        if g.name == "colossus":
            continue
        cubes = [c for c in g.children if not hasattr(c, "children")]
        mats = sorted({c.mat for c in cubes})
        parent = g.parent.name if g.parent is not None and g.parent.name not in ("root", "colossus") else "-"
        rows.append(f"| `{g.name}` | {parent} | {len(cubes)} | {', '.join(mats) or '-'} |")
    return "\n".join(rows)


def main():
    v2.PALETTE.update(PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):                         # generated files only: the README stays
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m, info = build_rig()
    # key poses
    lows = {}
    for key, spec in POSES.items():
        pose(m, info, spec)
        raw = boxes(m, ground=False)
        lows[key] = round(min(min(p[1] for p in b["corners"]) for b in raw) / 16, 2)
        v2.run_blender(boxes(m), OUT / "poses" / key, POSE_VIEWS)
    # the bind pose, flat, and the hitbox
    pose(m, info, {})
    bx = boxes(m, ground=False)
    v2.run_blender(bx, OUT / "bind", [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 30, "height": 3.6, "dist": 9.5, "target_z": 2.6},
        {"name": "front", "mode": "flat", "camera": "persp", "yaw": -8, "height": 2.2, "dist": 9.0, "target_z": 2.6,
         "player": False},
        {"name": "back", "mode": "flat", "camera": "persp", "yaw": 160, "height": 6.2, "dist": 7.5, "target_z": 3.0,
         "player": False},
        {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}])
    frm, to = hitbox_bounds(m)
    hb = [dict(b, color=[v * 0.55 + 0.4 for v in b["color"]]) for b in bx]
    corners = [[x, y, z] for x in (frm[0], to[0]) for y in (frm[1], to[1]) for z in (frm[2], to[2])]
    v2.run_blender(hb + [{"name": "hitbox", "mat": "hitbox", "color": [0.86, 0.24, 0.24], "alpha": 0.35,
                          "corners": corners}],
                   OUT / "hitbox", [{"name": "front", "mode": "flat", "camera": "ortho_front", "player": False},
                                    {"name": "side", "mode": "flat", "camera": "ortho_side", "player": False}])
    # export
    design = OUT / "design"
    design.mkdir(exist_ok=True)
    bb = m.to_bbmodel()
    add_hitbox(bb, frm, to)
    (design / f"{NAME}.bbmodel").write_text(json.dumps(bb, indent=1), encoding="utf-8")
    stats = dict(m.stats(), model=NAME, hitbox_blocks=[round((t - s) / 16, 2) for s, t in zip(frm, to)],
                 lowest_point_per_pose_blocks=lows)
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    (OUT / "parts.md").write_text(parts(m) + "\n", encoding="utf-8")
    print(json.dumps(stats))
    sheets()


def sheets():
    tw, th, pad, top = 360, 280, 10, 56
    keys = list(POSES)
    img = Image.new("RGB", (pad + len(keys) * (tw + pad), top + 3 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Corrupted Colossus, session 2: key poses", font=sheet._font(24), fill=sheet.INK)
    for c, key in enumerate(keys):
        for r, v in enumerate(("side", "front", "clay")):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            img.paste(sheet._tile(OUT / "poses" / key / f"{v}.png", tw, th), (x, y))
            dr.text((x, y + th + 5), TITLES[key][:46], font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "poses.png")
    tiles = [(OUT / "bind" / "hero.png", "bind pose"), (OUT / "bind" / "front.png", "front"),
             (OUT / "bind" / "back.png", "the back"), (OUT / "bind" / "side.png", "side"),
             (OUT / "hitbox" / "side.png", "hitbox, side"), (OUT / "hitbox" / "front.png", "hitbox, front")]
    tw, th = 420, 326
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Corrupted Colossus, session 2: bind pose and hitbox", font=sheet._font(24), fill=sheet.INK)
    for i, (p, label) in enumerate(tiles):
        x, y = pad + (i % 3) * (tw + pad), top + (i // 3) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 5), label, font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "design.png")


if __name__ == "__main__":
    main()
