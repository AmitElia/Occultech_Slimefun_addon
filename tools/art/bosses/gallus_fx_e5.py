"""Gallus effects, E5: the Last Cluck and the eggs (plan: docs/art/bosses/gallus/effects/plan.md).

A real-size chicken jockey now, so vanilla's particles are at home: a cloud puff is as big as its head. Three rigs
play together here (the jockey, the eggs, the chick), each with its own clips and variant bones (as last_cluck_s7
shows them).

| Scene | Rigs and clips | The warning | The effect |
|---|---|---|---|
| seeds | jockey: idle, peck, chicken_out | | a player's seeds tossed onto the floor (vanilla wheat seeds); each peck takes one; the chicken-out's flap |
| flutter | jockey: flutter, ruffled | | the hit; vanilla feathers bursting out over the `puff` bone and drifting down; the low-health shake throws more |
| hatch | egg: wobble, then chick: hatch, idle | the hatch timer: a ring round the egg, full as it hatches | shell chips knocked off on each bout of rocking; the crack and its shell crumbs; a puff where the hat lands |
| splat | egg: land, splat | | the shell bursting, crumbs and a yellow splash round the model's own yolk puddle (the slow zone) |
| smash | egg: wobble, smash | | a hatch egg hit before it hatches: crits and shell crumbs |
| golden | jockey: lay_golden; egg: golden_idle, crack_open | | the golden egg's glints (vanilla wax-on sparkles) from the moment it's laid; the crack-open's burst of gold nuggets |

Run from tools/art: python bosses/gallus_fx_e5.py [scene ...] [--keys] [--at=t1,t2 --check=dir]
"""
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses import gallus_fx_e1 as e1, gallus_fx_e2 as e2, gallus_fx_e3 as e3  # noqa: E402
from bosses import last_cluck_s7 as lc7  # noqa: E402
from bosses.gallus_fx_e1 import Rig, smooth, translate  # noqa: E402
from bosses.gallus_fx_e2 import (B, TAU, Chip, Drift, Item, Mover, Particle, clamp01, cloud, crumbs, splash,  # noqa: E402
                                 warning, zone, CRIT, EXPLOSION, GENERIC)

OUT = ROOT / "docs/art/bosses/gallus/effects/e5_last_cluck"
LC = ROOT / "docs/art/bosses/gallus/last_cluck/s7_animation"
RIGS = {"cluck": LC / "occultech_gallus_last_cluck.bbmodel", "chick": LC / "occultech_gallus_chick.bbmodel",
        "egg": LC / "occultech_gallus_egg.bbmodel"}
FEATHER = 0.45                    # a real chicken's feather, in blocks
GLOW = ["particle/glow.png"]      # WAX_ON (and SCRAPE, GLOW): a soft four-point sparkle
WAX_ON = (0.91, 0.55, 0.08)       # vanilla's colour for wax-on
ORANGE = (255, 150, 50)


def pts(rig, clip, t, group, place=np.eye(4), show=()):
    return np.concatenate([p for c, p in rig.posed(clip, t, place, show) if c.group.name == group])


def poof(rng, t, at, n, speed=1.2, size=(0.25, 0.4), up=0.4, life=(0.5, 0.8)):
    """POOF at a chicken's scale: small white puffs."""
    return cloud(rng, t, at, n, speed, up=up, size=size, life=life, spread=0.3)


def feathers(rng, t, at, n, speed=2.5, seed=0, spread=0.12):
    out = []
    for i in range(n):
        d = rng.normal(size=3)
        d[1] = abs(d[1]) + 0.4
        d /= np.linalg.norm(d)
        out.append(Drift(t + spread * rng.uniform(0, 1), np.asarray(at, float) + rng.normal(size=3) * 2,
                         d * speed * B * rng.uniform(0.7, 1.2), FEATHER, seed=seed + i, fall=0.7))
    return out


def scenes(rigs):
    rng = np.random.default_rng(17)
    C = lc7.clips("cluck")
    E = lc7.clips("egg")
    K = lc7.clips("chick")
    out = {}
    still = np.eye(4)

    # SEEDS: tossed by a player at 0.1 s; the hen pecks them up from 0.6 s, then chickens out at 3.0 s
    hand = np.array([2.3 * B, 1.3 * B, -2.6 * B])
    spots = [np.array([x, 0.3, z]) for x, z in ((-3, -17), (2, -19), (-1, -21), (4, -16), (0, -18), (-4, -20))]
    seeds = []
    for k, s in enumerate(spots):
        T = 0.45 + 0.04 * k
        v0 = (s - hand - 0.5 * np.array([0, -20 * B, 0]) * T * T) / T
        seeds.append((Mover(0.1, hand, v0), 0.1 + T, s, rng.uniform(0, TAU)))
    pecks = [0.6 + c + 1.2 * k for k in range(2) for c in (0.15, 0.5, 0.7)]

    def seed_path(k):
        mv, t_land, spot, yaw = seeds[k]
        t_eat = pecks[k]

        def path(t):
            if t < 0.1 or t > t_eat + 0.12:
                return None
            if t < t_land:
                return mv.at(t), Rotation.from_rotvec([0, 0, 9 * t]).as_matrix(), 0.35
            R = (Rotation.from_euler("y", yaw) * Rotation.from_euler("x", -math.pi / 2)).as_matrix()
            return spot, R, 0.35 * (1 - 0.7 * smooth((t - t_eat) / 0.12))
        return path
    things = [Item("item/wheat_seeds.png", seed_path(k)) for k in range(len(spots))]
    things += feathers(rng, 3.15, (0, 16, 0), 3, speed=2.0, seed=600)
    things += poof(rng, 3.15, (0, 8, 2), 4, speed=1.5)
    out["seeds"] = dict(length=4.4, rigs=["cluck"], clips=[
        ("cluck", "idle", 0.0, 0.6, None, still, C["idle"][3]),
        ("cluck", "peck", 0.6, 3.0, 1.2, still, C["peck"][3]),
        ("cluck", "chicken_out", 3.0, 4.0, None, still, C["chicken_out"][3]),
        ("cluck", "idle", 4.0, 99, 2.4, still, C["idle"][3])],
        fx=[], things=things, view={"location": (9, 2, 5), "target": (0.6, 0.6, 0.8), "scale": 5.6},
        player_at=(2.6, 2.6))

    # FLUTTER: a hit (0 s), the flutter; then the low-health hit (1.6 s), the shake
    things = []
    body = pts(rigs["cluck"], "flutter", 0.1, "body").mean(0)
    for i in range(6):
        d = rng.normal(size=3)
        d[1] = abs(d[1])
        d /= np.linalg.norm(d)
        things.append(Particle(0.0, body + np.array([0, 0, -6]), d * 2.5 * B, 0.5, CRIT, 0.15 * B, g=-6 * B, k=2.0,
                               emit=True, tint=(1.0, 0.95, 0.8), fade=False))
    things += feathers(rng, 0.06, body, 8, speed=3.0, seed=620)
    things += poof(rng, 0.9, (0, 2, 0), 5, speed=1.5, up=0.1)               # the landing
    body2 = pts(rigs["cluck"], "ruffled", 0.3, "body").mean(0)
    things += feathers(rng, 1.82, body2, 14, speed=3.5, seed=640, spread=0.4)
    things += poof(rng, 1.85, body2, 5, speed=1.2)
    out["flutter"] = dict(length=4.4, rigs=["cluck"], clips=[
        ("cluck", "flutter", 0.0, 1.1, None, still, C["flutter"][3]),
        ("cluck", "idle", 1.1, 1.6, None, still, C["idle"][3]),
        ("cluck", "ruffled", 1.6, 2.6, None, still, C["ruffled"][3]),
        ("cluck", "idle", 2.6, 99, 2.4, still, lambda t: ("ruffle", "ruffle_neck", "-loose_tail"))],
        fx=[], things=things, view={"location": (8, 7, 5), "target": (0.0, 0.0, 1.0), "scale": 4.4},
        player_at=(-1.5, 1.7))

    # HATCH: the timer ring over the wobble (3 s, 60 ticks), the chick swapped in at 3 s
    fx = warning(0.0, (0, 0), 1.0, 60, ORANGE)
    things = []
    for k, t in enumerate((0.45, 1.5, 2.45, 2.8)):
        things += crumbs(rng, t, (0, 8, 0), 2 + k, 1.2, e2.SHELL, up=(1.0, 2.0), size=(0.06, 0.1))
    things += crumbs(rng, 3.0, np.array([0, 9, 0]), 10, 1.8, e2.SHELL, up=(1.0, 2.0), size=(0.06, 0.12))
    things += poof(rng, 3.0, (0, 8, 0), 6, speed=1.2)
    hat = pts(rigs["chick"], "hatch", 2.0, "shell_hat", show=("shell_hat",))
    hl = hat.mean(0)
    hl[1] = 2
    things += poof(rng, 3.0 + 1.95, hl, 3, speed=0.8, size=(0.2, 0.3))
    out["hatch"] = dict(length=6.0, rigs=["egg", "chick"], clips=[
        ("egg", "wobble", 0.0, 3.0, None, still, E["wobble"][3]),
        ("chick", "hatch", 3.0, 5.2, None, still, K["hatch"][3]),
        ("chick", "idle", 5.2, 99, 2.4, still, K["idle"][3])],
        fx=fx, things=things, view={"location": (8, 7, 5), "target": (0.0, 0.0, 0.45), "scale": 3.4},
        player_at=(-1.2, 1.4))

    # SPLAT: dropped on the run, it lands (0.6 s) and bursts (0.7 s): the yolk puddle, the slow zone
    things, fx = [], []
    things += crumbs(rng, 0.7, np.array([0, 4, 0]), 14, 2.2, e2.SHELL, up=(0.8, 1.6), size=(0.06, 0.12))
    things += poof(rng, 0.7, (0, 3, 0), 4, speed=1.0, size=(0.2, 0.35))
    fx += splash(0.7, (0, 0), 0.9, (255, 220, 90))
    out["splat"] = dict(length=2.6, rigs=["egg"], clips=[
        ("egg", "land", 0.0, 0.6, None, still, E["land"][3]),
        ("egg", "splat", 0.6, 99, None, still, E["splat"][3])],
        fx=fx, things=things, view={"location": (8, 7, 6), "target": (0.0, 0.0, 0.4), "scale": 3.4},
        player_at=(-1.2, 1.4))

    # SMASH: a hatch egg hit before it hatches (1.0 s)
    things = []
    for i in range(6):
        d = rng.normal(size=3)
        d[1] = abs(d[1])
        d /= np.linalg.norm(d)
        things.append(Particle(1.0, np.array([0, 8, -3]), d * 2 * B, 0.5, CRIT, 0.15 * B, g=-6 * B, k=2.0, emit=True,
                               tint=(1.0, 0.95, 0.8), fade=False))
    things += crumbs(rng, 1.08, np.array([0, 6, 0]), 16, 2.0, e2.SHELL, up=(0.8, 1.8), size=(0.06, 0.12))
    things += poof(rng, 1.08, (0, 5, 0), 5, speed=1.2)
    out["smash"] = dict(length=2.4, rigs=["egg"], clips=[
        ("egg", "wobble", 0.0, 1.0, None, still, E["wobble"][3]),
        ("egg", "smash", 1.0, 99, None, still, E["smash"][3])],
        fx=[], things=things,
        view={"location": (8, 7, 6), "target": (0.0, 0.0, 0.4), "scale": 3.0}, player_at=(-1.1, 1.3))

    # GOLDEN: laid at 1.55 s; then (the egg rig in its place) it waits glinting and cracks open at 5.0 + 0.82 s
    egg_at = pts(rigs["cluck"], "lay_golden", 2.0, "golden_egg", show=("golden_egg",))
    gx, gz = egg_at[:, 0].mean(), egg_at[:, 2].mean()
    egg_place = translate(gx, 0, gz)
    things = []
    for k, t in enumerate(np.arange(1.6, 5.8, 0.12)):         # WAX_ON glints round it, a couple a tick-pair
        a = rng.uniform(0, TAU)
        p = np.array([gx + math.cos(a) * rng.uniform(3, 6), rng.uniform(2, 11), gz + math.sin(a) * rng.uniform(3, 6)])
        things.append(Particle(t, p, (0, 0.4 * B, 0), 0.6, GLOW, 0.22 * B, tint=WAX_ON, emit=True,
                               roll=rng.uniform(0, TAU)))
    t_burst = 5.0 + 0.82
    for i in range(9):                                          # the burst: gold nuggets flung out, glinting
        a = TAU * i / 9 + rng.uniform(-0.2, 0.2)
        v = np.array([math.cos(a) * rng.uniform(1.5, 2.5), rng.uniform(3, 4.5), math.sin(a) * rng.uniform(1.5, 2.5)]) * B
        mv = Mover(t_burst, (gx, 6, gz), v)
        spin = rng.normal(size=3)

        def nug(t, mv=mv, spin=spin, i=i):
            tau = t - t_burst
            if tau < 0 or tau > 1.6:
                return None
            vy = mv.v0[1]
            t_l = (vy + math.sqrt(vy * vy + 2 * 20 * B * 3)) / (20 * B)
            if tau < t_l:
                return mv.at(t), Rotation.from_rotvec(spin * 8 * tau).as_matrix(), 0.3
            p = mv.at(t_burst + t_l)
            p[1] = 1
            R = (Rotation.from_euler("y", i) * Rotation.from_euler("x", -math.pi / 2)).as_matrix()
            return p, R, 0.3 * (1 - 0.7 * smooth((tau - 1.3) / 0.3))
        things.append(Item("item/gold_nugget.png", nug))
    for i in range(14):
        d = rng.normal(size=3)
        d[1] = abs(d[1]) + 0.3
        d /= np.linalg.norm(d)
        things.append(Particle(t_burst, np.array([gx, 6, gz]), d * 3 * B, 0.7, GLOW, 0.25 * B, g=-4 * B, k=1.5,
                               tint=WAX_ON, emit=True, roll=rng.uniform(0, TAU)))
    things += [Particle(t_burst, np.array([gx, 7, gz]), (0, 0.5 * B, 0), 0.6, EXPLOSION, 1.2 * B, alpha=0.6)]
    out["golden"] = dict(length=7.6, rigs=["cluck", "egg"], clips=[
        ("cluck", "lay_golden", 0.0, 99, None, still, lambda t: C["lay_golden"][3](t) if t < 2.6 else ("last_feather",)),
        ("egg", "golden_idle", 2.6, 5.0, 2.0, egg_place, E["golden_idle"][3]),
        ("egg", "crack_open", 5.0, 99, None, egg_place, E["crack_open"][3])],
        hide={"cluck": lambda t: ("-golden_egg",) if t >= 2.6 else ()},
        fx=[], things=things, view={"location": (7, -6, 5), "target": (0.0, -0.3, 0.7), "scale": 4.6},
        player_at=(1.6, 1.9))
    return out


STRIP = {"seeds": [0.3, 0.75, 1.3, 2.3, 3.3, 3.9],
         "flutter": [0.08, 0.35, 0.7, 1.95, 2.3, 3.3],
         "hatch": [0.5, 2.5, 3.05, 4.0, 5.0, 5.8],
         "splat": [0.3, 0.65, 0.75, 0.9, 1.4, 2.4],
         "smash": [0.6, 1.0, 1.1, 1.25, 1.6, 2.2],
         "golden": [1.6, 2.4, 3.5, 5.6, 5.9, 6.6]}


# ==== rendering: several rigs in one scene ============================================================================

def frame_job(rigs, sc, t, offs):
    boxes = []
    active = {}
    for rn, clip, t0, t1, loop, place, show in sc["clips"]:
        if t0 <= t < t1:                       # a rig shows only while one of its clips plays (the chick replaces the egg)
            active[rn] = (clip, t0, loop, place, show)
    for rn, (clip, t0, loop, place, show) in active.items():
        ct = t - t0
        if loop:
            ct %= loop
        sh = tuple(show(ct)) + tuple(sc.get("hide", {}).get(rn, lambda t: ())(t))
        for c, p in rigs[rn].posed(clip, ct, place, sh):
            uv = {f: dict(v, uv=[v["uv"][0], v["uv"][1] + offs[rn], v["uv"][2], v["uv"][3] + offs[rn]])
                  for f, v in c.faces.items()}
            boxes.append({"corners": p.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": uv})
    cam = e2.cam_dir(sc["view"])
    fx = []
    for d in sc["fx"]:
        fx += d.boxes(t)
    for th in sc["things"]:
        fx += th.boxes(t, cam)
    return boxes, fx


def render_scene(rigs, name, sc):
    tmp = OUT / "_tmp" / name
    tmp.mkdir(parents=True, exist_ok=True)
    img, offs = e1.atlas(rigs, sc["rigs"])
    tex = tmp / "atlas.png"
    img.save(tex)
    times = e3.AT if e3.AT is not None else [float(t) for t in np.arange(0, sc["length"] + 1e-6, 1 / e3.FPS)]

    def frame(it):
        i, t = it
        boxes, fx = frame_job(rigs, sc, t, offs)
        out = tmp / f"f{i:03d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "fx": fx,
                                   "views": [dict(sc["view"], name="frame", player=True, res=(640, 480))],
                                   "player_at": sc["player_at"]}), encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return out / "frame.png"

    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(frame, enumerate(times)))
    frames = [Image.open(p).convert("RGB") for p in paths]
    if e3.AT is None:
        pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
        pal[0].save(OUT / f"{name}.gif", save_all=True, append_images=pal[1:], duration=int(1000 / e3.FPS), loop=0,
                    disposal=2)
        picks = [min(len(frames) - 1, round(x * e3.FPS)) for x in STRIP[name]]
        strip = Image.new("RGB", (frames[0].width // 2 * len(picks), frames[0].height // 2))
        for k, j in enumerate(picks):
            fr = frames[j]
            strip.paste(fr.resize((fr.width // 2, fr.height // 2)), (k * fr.width // 2, 0))
        strip.save(OUT / f"{name}_strip.png")
    else:
        w, h = frames[0].size
        check = Image.new("RGB", (w * len(frames), h))
        for k, fr in enumerate(frames):
            check.paste(fr, (k * w, 0))
        check.save(e3.CHECK / f"{name}.png")
    for p in sorted((OUT / "_tmp").rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    (OUT / "_tmp").rmdir()


def main(argv):
    e1.VOX = e1.feather_voxels()
    e2.DIRT = e2.block_colours("block/coarse_dirt.png", 6, 1)
    e2.SHELL = [c for c in e2.block_colours("item/egg.png", 24, 2) if max(c) > 0.4][:6]   # no dark outline pixels
    e3.OUT, e3.STRIP = OUT, STRIP
    if "--keys" in argv:
        e3.FPS = 5
    for a in argv:
        if a.startswith("--at="):
            e3.AT = [float(x) for x in a[5:].split(",")]
        if a.startswith("--check="):
            e3.CHECK = Path(a[8:])
    OUT.mkdir(parents=True, exist_ok=True)
    rigs = {k: Rig(p) for k, p in RIGS.items()}
    sc_all = scenes(rigs)
    rep = e3.report(sc_all)
    if e3.AT is None:
        (OUT / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep))
    wanted = [a for a in argv if not a.startswith("--")]
    for name, sc in sc_all.items():
        if wanted and name not in wanted:
            continue
        render_scene(rigs, name, sc)
        print("rendered", name, flush=True)
    if e3.AT is None:
        e3.contact_sheet(list(sc_all), "Gallus effects, E5: the Last Cluck and the eggs")


if __name__ == "__main__":
    main(sys.argv[1:])
