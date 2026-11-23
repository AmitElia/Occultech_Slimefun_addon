"""GT convertible: a cinematic showcase GIF of the three paint jobs, in the showcase studio (the bosses' dark stage).

The reel (12 fps):
1. Reveal: the three parked side by side, lights on; the camera dollies in on the green one.
2. Green: driving at the camera, a low front tracking shot.
3. Matte black: a low side tracking shot as it overtakes the camera.
4. Grey: carving a circle with its front wheels turned, the camera chasing outside it.
5. Finale: all three in formation driving at the camera as it cranes up over them.

Every frame is the shipped models (session 6's painted atlases, taillights at their running tint) with the wheels
rolling for the distance driven and the front wheels steering. One Blender run builds the stage and renders every
frame (gt_showcase_blender.py).

Run from the repository root: python tools/art/mounts/gt_showcase.py [--test]
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosses import archevoker_s6 as a6, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.heartwood_showcase import palette  # noqa: E402
import gt_s4 as s4  # noqa: E402
import gt_s6 as s6  # noqa: E402
import gt_take3 as t2  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s8_ship/gt_showcase.gif"
TMP = OUT.parent / "_showcase"
FPS = 12
RES = (640, 360)
R = t2.R * t2.U / 16                               # tyre radius, blocks
WB = (t2.ZR - t2.ZF) * t2.U / 16                   # wheelbase, blocks
KEYS = ("green", "black", "grey")
LIGHTS = [
    {"kind": "AREA", "name": "key", "loc": (-7, 10, 10), "power": 1500, "size": 10},
    {"kind": "AREA", "name": "rim", "loc": (8, -11, 9), "power": 1300, "size": 9},
    {"kind": "AREA", "name": "fill", "loc": (7, 13, 5), "power": 450, "size": 8},
    {"kind": "AREA", "name": "back stage", "loc": (0, -16, 10), "power": 900, "size": 12, "target": (0, -16, 0)},
    {"kind": "AREA", "name": "front stage", "loc": (0, 14, 10), "power": 800, "size": 12, "target": (0, 14, 0)},
    {"kind": "SPOT", "name": "pool", "loc": (0, 0, 20), "power": 7000, "size": 3, "spot": 70},
]


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)]


def car_parts(m, keys, positions):
    """The model as parts for Blender: the chassis (everything sprung) and the four wheels, each with its pivot."""
    parts = {}
    for i, c in enumerate(m.cubes):
        g, part = c.group, "chassis"
        while g is not None and getattr(g, "name", None):
            if g.name.startswith("wheel_"):
                part = g.name
                break
            g = getattr(g, "parent", None)
        pivot = [0.0, 0.0, 0.0] if part == "chassis" else list(next(gg for gg in m.groups if gg.name == part).origin)
        uv = {}
        for f in v4.FACES if hasattr(v4, "FACES") else ("north", "south", "east", "west", "up", "down"):
            k = keys.get((i, f))
            if k is not None:
                x, y, w, h = positions[k]
                uv[f] = [x, y, x + w, y + h]
        parts.setdefault(part, {"pivot": pivot, "boxes": []})["boxes"].append(
            {"corners": c.corners().tolist(), "from": c.frm, "to": c.to, "uv": uv, "glow": c.mat in s4.GLOWING,
             "glass": c.mat == "glass"})
    return parts


def drive(start, heading, speed, t):
    """A car driving straight from `start` (x, y) at `heading` degrees, `speed` blocks a second, t seconds in."""
    h = math.radians(heading)
    d = speed * t
    return [start[0] - math.sin(h) * d, start[1] + math.cos(h) * d, 0.0], d


def state(pos, heading, dist, steer=0.0, visible=True, bank=0.0):
    return {"pos": pos, "heading": heading, "roll": -dist / R, "steer": steer, "visible": visible, "bank": bank}


HIDDEN = state([0, 200, 0], 0, 0, visible=False)


def reel():
    frames = []

    def add(n, fn):
        for i in range(n):
            frames.append(fn(i / max(n - 1, 1), i / FPS))

    # 1. reveal: parked in a fan, the camera dollies in on the green one
    def reveal(u, t):
        k = smooth(u)
        return {"cam": lerp([7.5, 21, 7.5], [2.6, 9.5, 1.3], k), "target": lerp([0, 0, 0.6], [0, 1.4, 0.75], k),
                "lens": 32 + 8 * k,
                "cars": {"black": state([-4.8, -0.6, 0], 14, 0), "green": state([0, 1.2, 0], 0, 0),
                         "grey": state([4.8, -0.6, 0], -14, 0)}}
    add(30, reveal)

    # 2. green at the camera: low front tracking
    def green_run(u, t):
        pos, d = drive((0, -18), 0, 10, t)
        k = smooth(u)
        cam = [pos[0] + 2.0 - 0.8 * k, pos[1] + 7.6 - 2.2 * k, 0.55]
        return {"cam": cam, "target": [pos[0], pos[1] + 1.2, 0.7], "lens": 30,
                "cars": {"green": state(pos, 0, d), "black": HIDDEN, "grey": HIDDEN}}
    add(32, green_run)

    # 3. matte black overtakes the camera: low side tracking
    def black_pass(u, t):
        pos, d = drive((0, -12), 0, 10, t)
        cam = [5.4, -7 + 6.5 * t, 0.85]
        return {"cam": cam, "target": [pos[0], pos[1], 0.75], "lens": 32,
                "cars": {"black": state(pos, 0, d), "green": HIDDEN, "grey": HIDDEN}}
    add(32, black_pass)

    # 4. grey carves a circle, front wheels turned, the camera chasing outside it
    def grey_circle(u, t):
        rad, w = 7.0, 1.05
        th = 1.2 + w * t
        pos = [rad * math.cos(th), rad * math.sin(th), 0.0]
        heading = math.degrees(th)
        steer = min(25.0, math.degrees(math.atan(WB / rad)))
        cth = th - 0.62
        cam = [12.5 * math.cos(cth), 12.5 * math.sin(cth), 2.3 - 0.8 * u]
        return {"cam": cam, "target": [pos[0], pos[1], 0.6], "lens": 34,
                "cars": {"grey": state(pos, heading, rad * w * t, steer, bank=-1.5), "green": HIDDEN, "black": HIDDEN}}
    add(32, grey_circle)

    # 5. finale: the three in formation at the camera, the camera craning up over them
    def finale(u, t):
        k = smooth(u)
        g, dg = drive((0, -21), 0, 9, t)
        b, db = drive((-3.8, -26), 0, 9, t)
        r, dr = drive((3.8, -26), 0, 9, t)
        cam = lerp([0.8, 15, 0.7], [0.5, 15.5, 15.5], k)
        target = lerp([g[0], g[1] + 1, 0.8], [0, g[1] - 2.5, 0], k)
        return {"cam": cam, "target": target, "lens": 30,
                "cars": {"green": state(g, 0, dg), "black": state(b, 0, db), "grey": state(r, 0, dr)}}
    add(44, finale)
    return frames


def build_job(frames, only=None):
    m = s4.build_rig()
    keys = s4.island_keys(m)
    b4.SIZE = s4.ATLAS_W
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    mk = s6.masks(m, positions, (height, s4.ATLAS_W))
    parts = car_parts(m, keys, positions)
    TMP.mkdir(parents=True, exist_ok=True)
    cars = []
    for key in KEYS:
        atlas = Image.open(s6.OUT / key / f"gt_mount_rig_{key}.png")
        tex = a6.save(s6.tinted(atlas, mk, "running"), TMP / f"{key}.png")
        cars.append({"key": key, "texture": str(tex), "parts": parts})
    job = {"out": (TMP / "frames").as_posix(), "res": list(RES), "lights": LIGHTS, "cars": cars, "frames": frames,
           "samples": 24}
    if only is not None:
        job["only"] = only
    path = TMP / "job.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    return path


def main(argv):
    frames = reel()
    only = [29, 45, 75, 110, 150, len(frames) - 1] if "--test" in argv else None
    if "--assemble" in argv:                            # the frames are rendered: just make the GIF
        r = None
    else:
        if TMP.exists() and "--test" not in argv:
            shutil.rmtree(TMP)
        job = build_job(frames, only)
    r = None if "--assemble" in argv else subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/mounts/gt_showcase_blender.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r is not None and (r.returncode or "SHOWCASE_RENDER_DONE" not in r.stdout):
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    fdir = TMP / "frames"
    if only is not None:
        ims = [Image.open(fdir / f"f{i:04d}.png").convert("RGB").resize((480, 270)) for i in only]
        sheet = Image.new("RGB", (960, 270 * ((len(ims) + 1) // 2)))
        for j, im in enumerate(ims):
            sheet.paste(im, ((j % 2) * 480, (j // 2) * 270))
        sheet.save(TMP / "test_sheet.png")
        print("test sheet", TMP / "test_sheet.png")
        return
    seq = [Image.open(fdir / f"f{i:04d}.png").convert("RGB") for i in range(len(frames))]
    pal = Image.new("P", (1, 1))                        # one palette for the whole reel (the glows sampled apart)
    colours = palette(seq)
    pal.putpalette(colours + [0] * (768 - len(colours)))
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in seq]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    seq[len(seq) // 2].save(OUT.with_name("gt_showcase_still.png"))
    print("gif", OUT, len(seq), "frames", round(OUT.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main(sys.argv[1:])
