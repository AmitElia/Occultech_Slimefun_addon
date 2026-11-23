"""GT convertible, session 7: animation (plan: docs/art/mounts/gt/plan.md).

The clips, on session 6's three models (green, black, grey). None has a BetterModel built-in name (idle, walk...):
session 8's Mythic skills play them all with priorities (a built-in name's predicate flickers under a rider and
restarts the clip: the Subawu, Volcano Toad and racer lesson). Every clip `override`.

| Clip | Loop | Bones | Priority (session 8) |
|---|---|---|---|
| park | loop 0.12 s | chassis: the V8 idling, a slow deep shiver | 0 |
| drive | loop 0.3 s | the four wheels turning once (they roll, not slide, at SPEED); the chassis rumbling | 1 |
| steer_left / steer_right | hold, 0.2 s in | the front knuckles 25 degrees, the steering wheel 90 | 2 |
| brake | hold, 0.15 s in | the chassis diving 1 degree | 3 |
| launch | once, 0.7 s | the chassis squatting 1.2 degrees, rebounding, settling | 3 |

The steer clips move only the knuckles and the steering wheel, so the chassis keeps its rumble while turning. The
brake lights are a tint (session 6), set by the skills with the brake clip.

SPEED: the tyre is 0.98 blocks across, so one turn covers 3.08 blocks; one turn every 0.3 s is 10.3 blocks a second.
Session 8's speed ladder retimes the drive clip per rung (BetterModel's state speed), as the racer's does.

Run from the repository root: python tools/art/mounts/gt_s7.py [gifs] [--no-server]
"""
import json
import math
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid  # noqa: E402
from bosses import archevoker_s6 as a6, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
import gt_s3 as s3  # noqa: E402
import gt_s4 as s4  # noqa: E402
import gt_s6 as s6  # noqa: E402
import gt_take3 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s7_animation"
ROLL = 0.3
TYRE_BLOCKS = 2 * t2.R * t2.U / 16
SPEED = math.pi * TYRE_BLOCKS / ROLL
WHEELS = ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr")


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def clip_park(t):
    p = (t % 0.12) / 0.12
    return {"chassis": ((0, 0, 0.15 * math.sin(2 * math.pi * p)), (0, 0.10 * math.sin(2 * math.pi * p) ** 2, 0))}


def clip_drive(t):
    a = -360.0 * (t % ROLL) / ROLL                       # forward: the tyres' tops toward the nose (-z)
    out = {w: ((a, 0, 0), (0, 0, 0)) for w in WHEELS}
    p = (t % ROLL) / ROLL
    out["chassis"] = ((0, 0, 0), (0, 0.14 * math.sin(2 * math.pi * p) + 0.06 * math.sin(6 * math.pi * p), 0))
    return out


def clip_steer(side):
    def f(t):
        k = smooth(t / 0.2)
        return {"steer_fl": ((0, side * 25 * k, 0), (0, 0, 0)), "steer_fr": ((0, side * 25 * k, 0), (0, 0, 0)),
                "steering_wheel": ((0, 0, side * 90 * k), (0, 0, 0))}
    return f


def clip_brake(t):
    return {"chassis": ((-1.0 * smooth(t / 0.15), 0, 0), (0, -0.1 * smooth(t / 0.15), 0))}


def clip_launch(t):
    keys = [(0, 0.0), (0.18, 1.2), (0.45, -0.3), (0.7, 0.0)]
    a = 0.0
    for (t0, a0), (t1, a1) in zip(keys, keys[1:]):
        if t <= t1:
            a = a0 + (a1 - a0) * smooth((t - t0) / (t1 - t0))
            break
    return {"chassis": ((a, 0, 0), (0, 0, 0))}


CLIPS = {   # name: (function, length, loop, key times)
    "park": (clip_park, 0.12, "loop", [0.12 * i / 6 for i in range(7)]),
    "drive": (clip_drive, ROLL, "loop", [ROLL * i / 6 for i in range(7)]),
    "steer_left": (clip_steer(1), 0.2, "hold", [0, 0.05, 0.1, 0.15, 0.2]),
    "steer_right": (clip_steer(-1), 0.2, "hold", [0, 0.05, 0.1, 0.15, 0.2]),
    "brake": (clip_brake, 0.15, "hold", [0, 0.05, 0.1, 0.15]),
    "launch": (clip_launch, 0.7, "once", [0, 0.06, 0.12, 0.18, 0.27, 0.36, 0.45, 0.55, 0.62, 0.7]),
}


def animations(bb):
    """The clips as Blockbench animations. The animator turns X and Y the opposite way to a group's rotation."""
    uuids = {g["name"]: g["uuid"] for g in bb["groups"]}
    out = []
    for name, (fn, length, loop, times) in CLIPS.items():
        tracks = {}
        for t in times:
            for bone, (rot, pos) in fn(t).items():
                tr = tracks.setdefault(bone, {"rotation": [], "position": []})
                tr["rotation"].append((t, {"x": round(-rot[0], 3), "y": round(-rot[1], 3), "z": round(rot[2], 3)}))
                tr["position"].append((t, {"x": round(-pos[0], 3), "y": round(pos[1], 3), "z": round(pos[2], 3)}))
        animators = {}
        for bone, tr in tracks.items():
            frames = []
            for channel, pts in tr.items():
                if channel == "position" and all(abs(v) < 1e-9 for _, p in pts for v in p.values()):
                    continue
                for t, p in pts:
                    frames.append({"channel": channel, "data_points": [p], "time": round(t, 4), "color": -1,
                                   "uuid": _uuid(f"{bb['name']}/{name}/{bone}/{channel}/{t:.4f}"),
                                   "interpolation": "linear"})
            animators[uuids[bone]] = {"name": bone, "type": "bone", "keyframes": frames}
        out.append({"uuid": _uuid(f"{bb['name']}/anim/{name}"), "name": name, "loop": loop, "override": True,
                    "length": round(length, 4), "snapping": 20, "selected": False, "anim_time_update": "",
                    "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators})
    return out


# ==== GIFs ==============================================================================================================

def timeline(name, t):
    pose, state = {}, "running"
    if name == "drive":
        pose.update(clip_drive(t))
    elif name == "steer":
        pose.update(clip_drive(t))
        if t < 0.5:
            pose.update(clip_steer(1)(t))
        elif t < 0.7:
            pose.update(clip_steer(1)(0.2 - (t - 0.5)))
        elif t < 1.2:
            pose.update(clip_steer(-1)(t - 0.7))
        else:
            pose.update(clip_steer(-1)(0.2 - (t - 1.2)))
    elif name == "brake":
        pose.update(clip_drive(t))
        if t >= 0.3:
            pose.update(clip_brake(t - 0.3))
            state = "braking"
    elif name == "launch":
        pose.update(clip_drive(t))
        pose.update(clip_launch(t))
    elif name == "park":
        pose.update(clip_park(t))
    return pose, state


def to_blender(p):
    return (float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16)


U = t2.U
GIFS = {   # name: (length, fps, view)
    "drive": (0.3, 50, {"location": (5.0, 3.6, 1.2), "target": to_blender((t2.S["track"] * U, t2.R * U, t2.ZF * U)),
                        "scale": 2.4}),
    "steer": (1.4, 20, {"location": (3.0, 7.5, 5.5), "target": to_blender((0, 0.6 * U, t2.ZF * U)), "scale": 4.6}),
    "brake": (1.0, 20, {"location": (16, 0, 0.9), "target": (0, 0, 0.9), "scale": 7.6}),
    "launch": (0.7, 20, {"location": (16, 0, 0.9), "target": (0, 0, 0.9), "scale": 7.6}),
}
ONLY = []
BUILD_LOCK = threading.Lock()


def frame(gif, i, t, m, bb, atlas, mk):
    pose, state = timeline(gif, t)
    bones = {g.name: g for g in m.groups}
    for g in m.groups:
        g.rotation = [0.0, 0.0, 0.0]
    offsets = {}
    for bone, (rot, pos) in pose.items():
        bones[bone].rotation = [float(v) for v in rot]
        offsets[bone] = np.array(pos, float)

    def offset(g):
        total = np.zeros(3)
        while g is not None:
            total += offsets.get(getattr(g, "name", None), 0)
            g = getattr(g, "parent", None)
        return total

    boxes = []
    for j, c in enumerate(m.cubes):
        boxes.append({"corners": (c.corners() + offset(c.group)).tolist(), "from": c.frm, "to": c.to,
                      "glow": c.mat in s4.GLOWING, "uv": bb["elements"][j]["faces"]})
    out = OUT / "_tmp" / gif / f"f{i:03d}"
    out.mkdir(parents=True, exist_ok=True)
    tex = a6.save(s6.tinted(atlas, mk, state), out / "atlas.png")
    view = dict(GIFS[gif][2], name="frame", player=False, res=(720, 540))
    job = out / "job.json"
    job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "views": [view]}),
                   encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    return out / "frame.png"


def build():
    m = s4.build_rig()
    keys = s4.island_keys(m)
    b4.SIZE = s4.ATLAS_W
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    return m, positions, height


def gifs(key="green"):
    m, positions, height = build()
    bb = json.loads((OUT / f"gt_mount_rig_{key}.bbmodel").read_text(encoding="utf-8"))
    atlas = Image.open(s6.OUT / key / f"gt_mount_rig_{key}.png")
    mk = s6.masks(m, positions, (height, s4.ATLAS_W))
    for gif, (length, fps, _) in GIFS.items():
        if ONLY and gif not in ONLY:
            continue
        times = [i / fps for i in range(int(round(length * fps)))]
        models = {}

        def job(it):
            i, t = it
            tid = threading.get_ident()
            if tid not in models:
                with BUILD_LOCK:                   # gt_take3 places flat details through module state
                    models[tid] = build()[0]
            return frame(gif, i, t, models[tid], bb, atlas, mk)

        with ThreadPoolExecutor(max_workers=6) as pool:
            paths = list(pool.map(job, enumerate(times)))
        seq = [Image.open(p).convert("RGB") for p in paths]
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in seq]
        path = OUT / f"{key}_{gif}.gif"
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / fps), loop=0, disposal=2)
        shutil.copyfile(paths[len(paths) // 2], OUT / f"{key}_{gif}_still.png")
        shutil.rmtree(OUT / "_tmp" / gif)
        print("gif", path.name, len(seq), "frames", flush=True)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"tyre_blocks": round(TYRE_BLOCKS, 3), "roll_seconds": ROLL,
              "speed_blocks_per_second": round(SPEED, 2), "clips": {}}
    for key in s6.PAINTS:
        bb = json.loads((s6.OUT / f"gt_mount_rig_{key}.bbmodel").read_text(encoding="utf-8"))
        bb["animations"] = animations(bb)
        p = OUT / f"gt_mount_rig_{key}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--no-server" not in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(p, folder / p.name)
    report["clips"] = {n: {"length": ln, "loop": lp} for n, (_, ln, lp, _) in CLIPS.items()}
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))
    ONLY.extend(a for a in argv if a in GIFS)
    if "gifs" in argv:
        gifs("green")


if __name__ == "__main__":
    main(sys.argv[1:])
