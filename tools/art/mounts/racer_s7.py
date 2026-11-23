"""F1 racer mount, session 7: animation (plan: docs/art/mounts/racer/plan.md).

The clips, on session 6's three models (Eclipse, Sunset, Arcane). None has a BetterModel built-in name (idle, walk...):
the Mythic skills play them all with priorities (the Subawu and Volcano Toad lesson: a built-in name's predicate
flickers under a rider and restarts the clip).

| Clip | Loop | Bones | Priority (session 8) |
|---|---|---|---|
| park | loop 0.1 s | chassis: the engine idling, a quick shiver | 0 |
| drive | loop 0.3 s | the four wheels turning once (they roll, not slide, at SPEED); the chassis rumbling | 1 |
| steer_left / steer_right | hold, 0.2 s in | the front knuckles 25 degrees, the steering wheel 60 | 2 |
| drs_open / drs_close | hold, 0.25 s | the flaps flattening / closing again | 2 |
| brake | hold, 0.15 s in | the chassis diving 1.2 degrees | 3 |
| launch | once, 0.6 s | the chassis squatting 1.4 degrees, then settling | 3 |

The tints (session 6) are not clips: the skills set them (the rain light blinking at 4 Hz, the brakes hot under
braking, warm after). The GIFs show them together with the clips.

SPEED (blocks a second) is what the wheels' roll is made for: the tyre is one block across, so one turn covers pi
blocks; 10.47 b/s is one turn every 0.3 s (60 degrees a tick: the client interpolates between ticks, so the five
spokes are seen turning forward). Session 8 sets the carrier's speed to it (MovementSpeed 0.873 at 12 b/s a point).

Run from the repository root: python tools/art/mounts/racer_s7.py [gifs] [--no-server]
"""
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid  # noqa: E402
from bosses import archevoker_s6 as a6, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
import racer_s3 as s3  # noqa: E402
import racer_s4 as s4  # noqa: E402
import racer_s5 as s5  # noqa: E402
import racer_s6 as s6  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s7_animation"
ROLL = 0.3                                     # seconds a wheel takes to turn once
SPEED = math.pi / ROLL                         # blocks a second (the tyre is one block across)
WHEELS = ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr")


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ==== the clips: bone -> (rotation in the group convention, degrees; position, units) at time t ======================

def clip_park(t):
    y = 0.12 * math.sin(2 * math.pi * t / 0.1) ** 2
    return {"chassis": ((0, 0, 0), (0, y, 0))}


def clip_drive(t):
    a = -360.0 * (t % ROLL) / ROLL                       # forward: the tyres' tops toward the nose (-z)
    out = {w: ((a, 0, 0), (0, 0, 0)) for w in WHEELS}
    p = (t % ROLL) / ROLL
    out["chassis"] = ((0, 0, 0), (0, 0.18 * math.sin(2 * math.pi * p) + 0.08 * math.sin(6 * math.pi * p), 0))
    return out


def clip_steer(side):
    def f(t):
        k = smooth(t / 0.2)
        return {"steer_fl": ((0, side * 25 * k, 0), (0, 0, 0)), "steer_fr": ((0, side * 25 * k, 0), (0, 0, 0)),
                "steering_wheel": ((0, 0, side * 60 * k), (0, 0, 0))}
    return f


def clip_drs(opening):
    def f(t):
        k = smooth(t / 0.25)
        k = k if opening else 1 - k
        return {"fw_flap1": ((15 * k, 0, 0), (0, 0, 0)), "fw_flap2": ((28.5 * k, 0, 0), (0, 0, 0)),
                "rw_flap": ((32 * k, 0, 0), (0, 0, 0))}
    return f


def clip_brake(t):
    return {"chassis": ((-1.2 * smooth(t / 0.15), 0, 0), (0, -0.1 * smooth(t / 0.15), 0))}


def clip_launch(t):
    keys = [(0, 0.0), (0.15, 1.4), (0.4, -0.3), (0.6, 0.0)]
    for (t0, a0), (t1, a1) in zip(keys, keys[1:]):
        if t <= t1:
            a = a0 + (a1 - a0) * smooth((t - t0) / (t1 - t0))
            break
    else:
        a = 0.0
    return {"chassis": ((a, 0, 0), (0, 0, 0))}


# name: (function, length, loop, key times)
CLIPS = {
    "park": (clip_park, 0.1, "loop", [0, 0.05, 0.1]),
    "drive": (clip_drive, ROLL, "loop", [ROLL * i / 6 for i in range(7)]),
    "steer_left": (clip_steer(1), 0.2, "hold", [0, 0.05, 0.1, 0.15, 0.2]),
    "steer_right": (clip_steer(-1), 0.2, "hold", [0, 0.05, 0.1, 0.15, 0.2]),
    "drs_open": (clip_drs(True), 0.25, "hold", [0, 0.05, 0.1, 0.15, 0.2, 0.25]),
    "drs_close": (clip_drs(False), 0.25, "hold", [0, 0.05, 0.1, 0.15, 0.2, 0.25]),
    "brake": (clip_brake, 0.15, "hold", [0, 0.05, 0.1, 0.15]),
    "launch": (clip_launch, 0.6, "once", [0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6]),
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
                if all(abs(v) < 1e-9 for _, p in pts for v in p.values()) and channel == "position":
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
    """A GIF's state at t: bone poses (clips layered by priority) and the tint state."""
    pose, tint = {}, "racing"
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
    elif name == "drs_brake":
        pose.update(clip_drive(t))
        if t < 0.6:
            pose.update(clip_drs(True)(t))
        else:
            pose.update(clip_drs(False)(t - 0.6))
            pose.update(clip_brake(t - 0.6))
            tint = "braking" if t < 1.1 else "cooling"
        if t >= 1.1:
            pose["chassis"] = ((0, 0, 0), (0, 0, 0))
    elif name == "launch":
        pose.update(clip_drive(t))
        pose.update(clip_launch(t))
    return pose, tint


GIFS = {   # name: (length, fps, view)
    "drive": (0.3, 50, {"location": (4.6, 3.6, 1.3), "target": s6.to_blender((17, 8, -38)), "scale": 2.3}),
    "steer": (1.4, 20, {"location": (3.5, 6.5, 5.0), "target": s6.to_blender((0, 8, -40)), "scale": 4.2}),
    "drs_brake": (1.5, 20, {"location": (-3.6, -5.2, 2.2), "target": s6.to_blender((0, 14, 40)), "scale": 4.0}),
    "launch": (0.6, 20, {"location": (14, 0, 0.8), "target": (0, 0, 0.8), "scale": 7.9}),
}
ONLY = []
RAIN_BLINK = 0.125                             # the rain light: 4 Hz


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
            total += offsets.get(g.name, 0)
            g = g.parent
        return total

    boxes = []
    for j, c in enumerate(m.cubes):
        boxes.append({"corners": (c.corners() + offset(c.group)).tolist(), "from": c.frm, "to": c.to,
                      "glow": c.mat in ("light", "brake") or c.group.name == "glow_halo",
                      "uv": bb["elements"][j]["faces"]})
    img = s6.tinted(atlas, mk, state)
    if int(t / RAIN_BLINK) % 2:                          # the blink's dark half
        img[mk["rain"], :3] *= 80 / 255
    out = OUT / "_tmp" / gif / f"f{i:03d}"
    out.mkdir(parents=True, exist_ok=True)
    tex = a6.save(img, out / "atlas.png")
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


def build(key):
    m = s4.build_rig()
    s6.add_variant_parts(m, glow_halo=key == "arcane")
    m.name = f"racer_mount_rig_{key}"
    keys = island_keys(m)
    b4.SIZE = s5.ATLAS_W
    positions, used, _ = b4.pack({k: (k[2] * s5.K, k[3] * s5.K) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    return m, positions, height


def gifs(key="eclipse"):
    m, positions, height = build(key)
    bb = json.loads((s6.OUT / f"racer_mount_rig_{key}.bbmodel").read_text(encoding="utf-8"))
    atlas = Image.open(s6.OUT / key / f"racer_mount_rig_{key}.png")
    mk = s6.masks(m, positions, (height, s5.ATLAS_W))
    for gif, (length, fps, _) in GIFS.items():
        if ONLY and gif not in ONLY:
            continue
        times = [i / fps for i in range(int(round(length * fps)))]
        # one model per worker: frames pose its bones
        models = {}

        def job(it):
            i, t = it
            import threading
            tid = threading.get_ident()
            if tid not in models:
                models[tid] = build(key)[0]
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
    report = {"speed_blocks_per_second": round(SPEED, 3), "roll_seconds": ROLL,
              "movement_speed_at_12_per_point": round(SPEED / 12, 3), "clips": {}}
    for key in s5.LIVERIES:
        src = s6.OUT / f"racer_mount_rig_{key}.bbmodel"
        bb = json.loads(src.read_text(encoding="utf-8"))
        bb["animations"] = animations(bb)
        p = OUT / f"racer_mount_rig_{key}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--no-server" not in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(p, folder / p.name)
    report["clips"] = {n: {"length": l, "loop": lp} for n, (_, l, lp, _) in CLIPS.items()}
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))
    ONLY.extend(a for a in argv if a in GIFS)
    if "gifs" in argv:
        gifs("eclipse")


if __name__ == "__main__":
    main(sys.argv[1:])
