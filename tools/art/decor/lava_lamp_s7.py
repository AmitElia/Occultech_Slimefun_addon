"""Lava lamp, session 7: the wax loop (plan: docs/art/decor/lava_lamp/plan.md).

Authored as motion, not poses: each blob runs one life cycle per loop, written as a function of its phase, and the
clip is that function sampled densely.

The wax: the pool on the bulb, and four blobs (bones glow_wax_b1..b4), each its own size, phase and path. One cycle:
- in the pool: a speck inside the pool (hidden);
- swell: a dome grows out of the pool (the pool heaves with it);
- neck: the dome stretches up, thinning at its base;
- pinch: it snaps free and round, overshooting a little;
- rise: slowly, a little stretched while it moves fastest, wobbling side to side;
- cool: it flattens under the cap (or, for the small one, stops mid-way and turns back);
- sink: slowly at first, stretched downward;
- merge: it squashes into the pool, which bulges as it swallows it.
Rising blobs keep to one side of the glass and sinking ones to the other, so they pass rather than collide. Where
the glass narrows a blob is squeezed thinner and taller (its volume kept), never through the glass.

BetterModel plays one clip per model, so the whole wax is one looping clip, named `idle` (BetterModel plays idle
by itself and restarts it when the model is rebuilt on a chunk or server load). Keys every 0.1 s, linear; the report
gives the worst gap between the keys and the motion.

Writes docs/art/decor/lava_lamp/s7_animation/: the seven colourway models with the clip, lit GIFs (real time, and a
3x preview), the report. With `install`, copies the models into run-mythic-b (the session 6 test mobs show them).
Run from the repository root: python tools/art/decor/lava_lamp_s7.py [install] [nogif]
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
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit.bbmodel import _uuid, pivot_matrix  # noqa: E402
from bosses import archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
import lava_lamp_s2 as s2  # noqa: E402
import lava_lamp_s4 as s4  # noqa: E402
import lava_lamp_s5 as s5  # noqa: E402
import lava_lamp_s6 as s6  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s7_animation"
LOOP = 28.0                     # seconds
STEP = 0.1                      # seconds between keys
FLIP_X = True                   # BetterModel reads position keys with x mirrored (the Orrery's finding)
GLASS_R = s5.GLASS_R            # blocks -> blocks
CAP_FLOOR = s2.CAP[0]           # the underside of the cap, blocks
POOL_Y = 0.31
INSET = 0.03                    # blocks kept between a blob and the glass

# name, rest centre (blocks), size, phase, how high it climbs (None: up to the cap), its side of the glass (degrees)
BLOBS = [
    ("b1", 0.42, 1.00, 0.00, None, 30),
    ("b2", 0.56, 0.78, 0.27, 0.74, 150),
    ("b3", 0.70, 1.18, 0.51, None, 240),
    ("b4", 0.84, 0.90, 0.76, None, 320),
]
BASE_R, BASE_RY = 0.065, 0.06   # every blob's rest size (blocks), before its own size
LOOP_FRAME = [("pool", POOL_Y, 0.15, 0.025)] + [(n, y, BASE_R, BASE_RY) for n, y, *_ in BLOBS]


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def span(u, a, b):
    return (u - a) / (b - a)


def lerp(a, b, f):
    return a + (b - a) * f


def blob_state(u, size, climb, angle, seed):
    """(centre y in blocks, sideways offset in blocks along the blob's side, sx, sy) at phase u (0..1)."""
    top = climb if climb is not None else CAP_FLOOR - BASE_RY * size * 0.62 - 0.012
    wob = 0.012 * math.sin(2 * math.pi * (3 * u) + seed)
    if u < 0.06:                                             # in the pool
        y, side, sx, sy = POOL_Y + 0.002, 0.0, 0.22, 0.18
    elif u < 0.18:                                           # swell: a dome out of the pool
        f = smooth(span(u, 0.06, 0.18))
        y, side, sx, sy = lerp(POOL_Y + 0.002, 0.36, f), 0.0, lerp(0.22, 1.08, f), lerp(0.18, 0.78, f)
    elif u < 0.26:                                           # neck: stretching up, thinning
        f = smooth(span(u, 0.18, 0.26))
        y, side, sx, sy = lerp(0.36, 0.43, f), 0.01 * f, lerp(1.08, 0.80, f), lerp(0.78, 1.42, f)
    elif u < 0.30:                                           # pinch: snaps round, overshooting
        f = smooth(span(u, 0.26, 0.30))
        y, side, sx, sy = lerp(0.43, 0.47, f), 0.01 + 0.01 * f, lerp(0.80, 1.07, f), lerp(1.42, 0.90, f)
    elif u < 0.60:                                           # rise
        f = span(u, 0.30, 0.60)
        g = f * f * (3 - 2 * f) * 0.85 + f * 0.15            # slow out of the pinch, slow into the top
        speed = 6 * f * (1 - f)                              # 0 at the ends, 1.5 at the middle
        settle = 1 + 0.07 * math.exp(-f * 18) * math.cos(f * 40)   # the pinch's overshoot dying out
        sy = (1 + 0.1 * speed) * (0.90 + 0.10 * min(1, f * 12)) * settle
        y, side, sx, sy = lerp(0.47, top, g), 0.02 + wob, 1 / math.sqrt(sy), sy
    elif u < 0.68:                                           # cool: flattens under the cap, or stops and turns
        f = smooth(span(u, 0.60, 0.64))
        if climb is None:
            sy = lerp(1.0, 0.66, f)
            y = CAP_FLOOR - BASE_RY * size * sy - 0.006
            sx = 1 / math.sqrt(sy)
        else:
            y, sx, sy = top + 0.004 * math.sin(math.pi * span(u, 0.60, 0.68)), 1.0, 1.0
        side = lerp(0.02, -0.02, smooth(span(u, 0.60, 0.68))) + wob
    elif u < 0.93:                                           # sink: slow at first, stretched downward
        f = span(u, 0.68, 0.93)
        start = CAP_FLOOR - BASE_RY * size * 0.66 - 0.006 if climb is None else top
        g = f * f * (3 - 2 * f) * 0.7 + f * f * 0.3
        sy0 = 0.66 if climb is None else 1.0
        sy = lerp(sy0, 1.0, smooth(f * 4)) * (1 + 0.12 * math.sin(math.pi * f))
        y, side, sx = lerp(start, 0.37, g), -0.02 + wob, 1 / math.sqrt(sy)
    else:                                                    # merge: squashes into the pool
        f = smooth(span(u, 0.93, 1.0))
        y, side = lerp(0.37, POOL_Y + 0.002, f), lerp(-0.02, 0.0, f)
        sx, sy = lerp(1.0, 0.22, f) * (1 + 0.3 * math.sin(math.pi * f)), lerp(1.0, 0.18, f)
    sx, sy = sx * size, sy * size
    side *= min(1.0, max(0.0, (0.86 - y) / 0.22))             # the glass narrows to the top: drift to the middle
    # squeeze where the glass narrows: thinner and taller, the volume (sx^2 * sy) kept
    r = BASE_R
    room = min(GLASS_R(y + d) for d in (-BASE_RY * sy * 0.6, 0.0, BASE_RY * sy * 0.6)) - INSET - abs(side)
    if r * sx > room:
        new = max(0.2, room / r)
        sy = min(sy * (sx / new) ** 2, 1.35 * size)
        sx = new
    y = min(y, CAP_FLOOR - BASE_RY * sy - 0.006)              # never into the cap
    return y, side, sx, sy


def pool_state(t):
    """The pool heaves as a dome swells out of it and bulges as a blob merges back."""
    sy, sxz = 1.0, 1.0
    for _, _, size, phase, _, _ in BLOBS:
        u = (t / LOOP + phase) % 1.0
        sy += 0.55 * size * math.sin(math.pi * min(1, max(0, span(u, 0.06, 0.22)))) ** 2
        sy += 0.7 * size * math.sin(math.pi * min(1, max(0, span(u, 0.92, 1.0)))) ** 2
        sxz -= 0.04 * size * math.sin(math.pi * min(1, max(0, span(u, 0.06, 0.22))))
    return sxz, sy


def pose(t):
    """bone -> (position offset in units, scale) at time t."""
    out = {}
    for name, rest, size, phase, climb, angle in BLOBS:
        u = (t / LOOP + phase) % 1.0
        y, side, sx, sy = blob_state(u, size, climb, angle, phase * 7)
        a = math.radians(angle)
        out[f"glow_wax_{name}"] = (np.array([side * math.cos(a), y - rest, side * math.sin(a)]) * 16,
                                   np.array([sx, sy, sx]))
    sxz, sy = pool_state(t)
    out["glow_wax_pool"] = (np.zeros(3), np.array([sxz, sy, sxz]))
    return out


def keys(model_name):
    times = [round(i * STEP, 4) for i in range(int(round(LOOP / STEP)) + 1)]
    tracks = {}
    for t in times:
        for bone, (p, s) in pose(t % LOOP if t < LOOP else 0.0).items():
            tr = tracks.setdefault(bone, {"position": [], "scale": []})
            tr["position"].append((t, (-p[0] if FLIP_X else p[0], p[1], p[2])))
            tr["scale"].append((t, tuple(s)))
    animators = {}
    for bone, ch in tracks.items():
        frames = []
        for channel, ks in ch.items():
            for t, v in ks:
                frames.append({"channel": channel, "data_points": [{"x": str(round(v[0], 4)), "y": str(round(v[1], 4)),
                                                                    "z": str(round(v[2], 4))}],
                               "time": t, "color": -1, "interpolation": "linear",
                               "uuid": _uuid(f"{model_name}/idle/{bone}/{channel}/{t}")})
        animators[_uuid(f"{model_name}/group/{bone}")] = {"name": bone, "type": "bone", "keyframes": frames}
    return {"uuid": _uuid(f"{model_name}/anim/idle"), "name": "idle", "loop": "loop", "override": False,
            "length": LOOP, "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "",
            "start_delay": "", "loop_delay": "", "animators": animators}


def sampled_pose(t):
    """What the game shows at t: the keys, linearly between them."""
    i = int(t // STEP)
    f = (t - i * STEP) / STEP
    a, b = pose(i * STEP % LOOP), pose(((i + 1) * STEP) % LOOP)
    return {k: (a[k][0] * (1 - f) + b[k][0] * f, a[k][1] * (1 - f) + b[k][1] * f) for k in a}


def interpolation_error():
    worst = (0.0, "")
    for t in np.arange(0, LOOP, 0.05):
        exact, keyed = pose(t), sampled_pose(t)
        for k in exact:
            d = float(np.abs(exact[k][0] - keyed[k][0]).max()) / 16
            if d > worst[0]:
                worst = (d, f"{k} at {t:.2f}s")
    return worst


def clearance():
    """The smallest gap (blocks) between any blob's side and the glass, and any blob's top and the cap, over the loop."""
    glass, cap = 9.0, 9.0
    for t in np.arange(0, LOOP, 0.05):
        for name, rest, size, phase, climb, angle in BLOBS:
            u = (t / LOOP + phase) % 1.0
            y, side, sx, sy = blob_state(u, size, climb, angle, phase * 7)
            for d in (-0.6, 0.0, 0.6):
                yy = y + d * BASE_RY * sy
                glass = min(glass, GLASS_R(yy) - abs(side) - BASE_R * sx)
            cap = min(cap, CAP_FLOOR - (y + BASE_RY * sy))
    return round(glass, 4), round(cap, 4)


# ---- models -----------------------------------------------------------------------------------------------------

def build(model_name, colourway):
    base, core, liquid, metal = s6.COLOURWAYS[colourway]
    s6.set_colours(s6.ramp(base, core), liquid, metal)
    saved = s2.FRAMES["rising"]
    s2.FRAMES["rising"] = LOOP_FRAME
    try:
        m = s4.rig()
    finally:
        s2.FRAMES["rising"] = saved
    m.name = model_name
    keys_, _ = s4.island_keys(m)
    atlas, positions, _, height = s5.build_atlas(m, keys_)
    path = OUT / "models" / f"{model_name}.png"
    atlas.save(path)
    a4.GLOWING = s4.GLOWING
    lo, hi = m.bounds()
    hitbox = ((float(lo[0]), 0.0, float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb, _ = a4.textured_bbmodel(m, keys_, positions, path, s4.ATLAS_W, height, hitbox)
    bb["name"] = bb["model_identifier"] = model_name
    bb["animations"] = [keys(model_name)]
    (OUT / "models" / f"{model_name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n",
                                                           encoding="utf-8")
    return m, bb, path


# ---- the lit GIF ------------------------------------------------------------------------------------------------

VIEW = {"name": "frame", "location": (3.2, 4.6, 1.5), "target": (0, 0, 0.6), "scale": 1.3, "player": False,
        "res": (420, 560)}


def frame(m, bb, atlas, t, i, tmp):
    p = sampled_pose(t)
    boxes = []
    for j, c in enumerate(m.cubes):
        g = c.group
        mat = np.eye(4)
        if g.name in p:
            off, s = p[g.name]
            o = np.array(g.origin)
            S = np.diag(s)
            mat[:3, :3] = S
            mat[:3, 3] = o + off - S @ o
        local = mat @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        boxes.append({"corners": (local @ pts)[:3].T.tolist(), "from": c.frm, "to": c.to,
                      "glow": c.mat in s4.GLOWING, "uv": bb["elements"][j]["faces"]})
    out = tmp / f"f{i:03d}"
    out.mkdir(parents=True, exist_ok=True)
    job = out / "job.json"
    job.write_text(json.dumps({"texture": str(atlas), "out": out.as_posix(), "boxes": boxes, "views": [VIEW],
                               "translucent": True}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    return out / "frame.png"


def gif(m, bb, atlas, name, fps=5):
    tmp = OUT / "_tmp" / name
    times = list(np.arange(0, LOOP, 1 / fps))
    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(lambda it: frame(m, bb, atlas, it[1], it[0], tmp), enumerate(times)))
    frames = [Image.open(p).convert("RGB") for p in paths]
    small = [f.crop((70, 10, 350, 550)).resize((210, 405), Image.LANCZOS) for f in frames]   # ~4 MB a GIF
    pal = [f.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in small]
    for suffix, ms in (("", int(1000 / fps)), ("_3x", int(1000 / fps / 3))):
        pal[0].save(OUT / f"{name}{suffix}.gif", save_all=True, append_images=pal[1:], duration=ms, loop=0,
                    optimize=True)
    strip = Image.new("RGB", (frames[0].width * 8, frames[0].height))
    for k in range(8):
        strip.paste(frames[int(k * len(frames) / 8)], (k * frames[0].width, 0))
    strip.save(OUT / f"{name}_strip.png")
    shutil.rmtree(tmp)


def main(argv):
    (OUT / "models").mkdir(parents=True, exist_ok=True)
    report = {"loop_s": LOOP, "key_step_s": STEP}
    worst = interpolation_error()
    report["worst_key_gap_blocks"] = f"{worst[0]:.4f} ({worst[1]})"
    report["clearance_glass_cap_blocks"] = clearance()
    built = {}
    for cw in s6.COLOURWAYS:
        built[cw] = build(f"lava_lamp_{cw}", cw)
    (OUT / "anim_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    if "nogif" not in argv:
        for cw in ("classic", "soul"):
            m, bb, path = built[cw]
            gif(m, bb, path, f"loop_{cw}")
    if "install" in argv:
        for cw in s6.COLOURWAYS:
            shutil.copyfile(OUT / "models" / f"lava_lamp_{cw}.bbmodel", s4.SERVER_MODELS / f"lava_lamp_{cw}.bbmodel")
        print("installed")


if __name__ == "__main__":
    main(sys.argv[1:])
