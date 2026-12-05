"""Gallus effects, E3: the Missing Link's fight (plan: docs/art/bosses/gallus/effects/plan.md).

The flier's effects, on E2's toolkit (FloorDecals warnings drawn from the pack's own textures and timed as the plugin
animates them; vanilla particles at vanilla sizes; vanilla items on displays). The entity flies: each scene moves it
along the path the plugin would (altitude and speed below), and the clip plays on top.

| Scene | Clips | The warning | The effect |
|---|---|---|---|
| bomb_run | bomb_run, glide | the egg's shadow: a target growing where it will land, full as it lands | the egg (vanilla's, on a display) dropped from the Rider's hand, tumbling; the splat, shell crumbs and the yolk puddle (the slow zone) |
| swoop | swoop | the marked line on the floor, full as the dive starts, held through it | wingtip vapour trails, dust and grit blown off the floor where it skims low, feathers |
| screech | screech | a ring under it, full at the screech | a ring of gusts blown out round its head and a shockwave over the floor; the "hic!" |
| crash | crash, dazed | | feathers off as it stalls, the dust burst and the skid where it hits, the Rider's landing, stars round its head |
| takeoff | takeoff | | the downdraft: dust rings blown out over the floor on the jump and each big beat |

Run from tools/art: python bosses/gallus_fx_e3.py [scene ...] [--keys] [--at=t1,t2 --check=dir]
"""
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses import gallus_fx_e1 as e1, gallus_fx_e2 as e2  # noqa: E402
from bosses.gallus_fx_e1 import Rig, smooth, translate  # noqa: E402
from bosses.gallus_fx_e2 import (B, TAU, Chip, Drift, Item, Mover, Particle, Text, clamp01, cloud, crumbs, lane,  # noqa: E402
                                 lerp, splash, warning, wave, zone, GENERIC, GUST, EXPLOSION)

OUT = ROOT / "docs/art/bosses/gallus/effects/e3_missing_link"
FPS = 15
AT = None
CHECK = Path.cwd()

YELLOW, RED, SKY, GREY = (255, 210, 70), (255, 90, 60), (120, 220, 255), (220, 220, 220)


def ease(u):
    return smooth(clamp01(u))


# ==== the scenes ======================================================================================================

def posed_points(rig, clip, t, group, place, show=()):
    pts = [p for c, p in rig.posed(clip, t, place, show) if c.group.name == group]
    return np.concatenate(pts)


def scenes(rig):
    rng = np.random.default_rng(9)
    out = {}

    # BOMB RUN: gliding over at 9 blocks, 5 blocks a second; the egg goes at 1.95 s
    A, V, Z0 = 9.0, 4.0, 6.0

    def place_bomb(t):
        return translate(0, A * B, (Z0 - V * t) * B)
    t_rel = 1.95
    egg0 = posed_points(rig, "bomb_run", t_rel - 0.04, "rider_egg", place_bomb(t_rel - 0.04),
                        show=("rider_egg",)).mean(0)
    v0 = np.array([0.0, 1.0 * B, -V * B])                 # it keeps the bird's speed, tossed a little up
    egg = Mover(t_rel, egg0, v0)
    g = 20 * B
    t_fall = (v0[1] + math.sqrt(v0[1] ** 2 + 2 * g * (egg0[1] - 0.5 * B))) / g
    land = egg.at(t_rel + t_fall)
    land[1] = 0.4 * B
    t_land = t_rel + t_fall
    spin = np.array([1.0, 0.3, 0.2]) / np.linalg.norm([1.0, 0.3, 0.2])

    def egg_path(t):
        if not t_rel <= t < t_land:
            return None
        R = Rotation.from_rotvec(spin * 9 * (t - t_rel)).as_matrix()
        return egg.at(t), R, 1.5
    fx = warning(1.2, (land[0], land[2]), 2.2, int(round((t_land - 1.2) * 20)), YELLOW, "target")
    fx += splash(t_land, (land[0], land[2]), 2.4, (255, 220, 90))
    fx += zone(t_land + 0.05, (land[0], land[2]), 2.3, 120, "yolk")
    things = [Item("item/egg.png", egg_path)]
    things += crumbs(rng, t_land, land + np.array([0, 6, 0]), 26, 5.0, e2.SHELL, up=(0.8, 1.6), size=(0.14, 0.24))
    things += cloud(rng, t_land, land + np.array([0, 4, 0]), 8, 3.0, up=0.3, size=(0.5, 0.8))
    for k in range(10):                                   # the whistle of its fall: a puff behind it every 2 ticks
        tt = t_rel + 0.1 + k * 0.1
        if tt < t_land - 0.05:
            things.append(Particle(tt, egg.at(tt), (0, 0.5 * B, 0), 0.5, GENERIC, 0.4 * B, roll=rng.uniform(0, TAU)))
    out["bomb_run"] = dict(length=4.6, clips=[("bomb_run", 0.0, 2.6), ("glide", 2.6, 99)], place=place_bomb,
                           fx=fx, things=things,
                           view={"location": (46, 18, 24), "target": (0.0, 2.5, 5.5), "scale": 34.0},
                           player_at=(3.5, 3.0))

    # SWOOP: in at 8 blocks, dives along the line (1.1-1.8 s), skims at 1.2 blocks, climbs out
    def height(t):
        if t < 1.0:
            return 8.0
        if t < 1.45:
            return lerp(8.0, 1.2, ease((t - 1.0) / 0.45) ** 0.8)
        if t < 1.75:
            return 1.2
        return lerp(1.2, 7.5, ease((t - 1.75) / 0.8))

    def zpos(t):
        # 3 b/s cruising, 16 b/s through the dive, easing back
        if t < 1.0:
            return 12.0 - 3 * t
        if t < 1.9:
            return 9.0 - 16 * (t - 1.0)
        return 9.0 - 16 * 0.9 - 9 * (t - 1.9)

    def place_swoop(t):
        return translate(0, height(t) * B, zpos(t) * B)
    fx = lane(0.0, (0, 6 * B), (0, -1), 16.0, 3.0, 22, RED, hold=14)
    things = []
    for t in np.arange(1.0, 2.2, 0.05):                   # wingtip vapour: a puff left at each wingtip
        for side in ("left", "right"):
            pts = posed_points(rig, "swoop", t, f"hand_{side}", place_swoop(t))
            tip = pts[np.argmax(np.abs(pts[:, 0]))]
            things.append(Particle(t, tip, (0, 0, 0), 0.7, GENERIC, 0.55 * B, roll=rng.uniform(0, TAU), alpha=0.9))
    for t in np.arange(1.35, 1.85, 0.06):                 # where it skims, the floor blows out sideways
        z = zpos(t) * B
        for sd in (-1, 1):
            things += cloud(rng, t, (sd * 1.2 * B, 4, z), 2, 6.0, flat_dir=(sd, 0.25, 0.3), size=(0.6, 0.9),
                            life=(0.7, 1.0))
        things += crumbs(rng, t, np.array([0, 3, z]), 4, 4.0, e2.DIRT, up=(0.6, 1.2), size=(0.1, 0.18))
    for i in range(4):
        tt = 1.5 + 0.08 * i
        p0 = np.array([rng.uniform(-40, 40), height(tt) * B + 40, zpos(tt) * B + rng.uniform(0, 60)])
        things.append(Drift(tt, p0, (rng.normal() * 2 * B, 2 * B, 6 * B), 1.4, seed=200 + i))
    out["swoop"] = dict(length=3.2, clips=[("swoop", 0.0, 99)], place=place_swoop, fx=fx, things=things,
                        view={"location": (46, 4, 22), "target": (0.0, -1.0, 4.0), "scale": 38.0},
                        player_at=(2.8, -4.0))

    # SCREECH: hovering 5 blocks up; the screech at 1.0 s, the hiccup at 1.68 s
    A = 5.0

    def place_screech(t):
        return translate(0, A * B, 0)
    head = posed_points(rig, "screech", 1.0, "hi_head", place_screech(1.0)).mean(0)
    fx = warning(0.0, (0, 0), 9.0, 20, SKY, "wind")
    fx += wave(1.0, (0, 0), 1.0, 12.0, 14, SKY)
    things = []
    for i in range(16):                                   # a ring of gusts blown out round the head
        a = TAU * i / 16 + rng.uniform(-0.08, 0.08)
        d = np.array([math.cos(a), rng.uniform(-0.15, 0.1), math.sin(a)])
        things.append(Particle(1.0 + rng.uniform(0, 0.05), head + d * 1.2 * B, d * 11 * B, 0.6, GUST, 2.0 * B,
                               k=2.0, emit=True, roll=rng.uniform(0, TAU), fade=False))
    for i in range(10):
        a = TAU * i / 10
        d = np.array([math.cos(a), 0, math.sin(a)])
        things.append(Particle(1.05 + 0.15, d * 3 * B + np.array([0, 0.6 * B, 0]), d * 8 * B, 0.8, GENERIC, 0.8 * B,
                               k=1.5, roll=rng.uniform(0, TAU)))
    beak = posed_points(rig, "screech", 1.68, "jaw", place_screech(1.68)).mean(0)
    things.append(Text("hic!", lambda t: None if not 1.68 <= t < 2.6 else
                       (beak + np.array([0, 14 + 8 * (t - 1.68), -10]),
                        0.6 * B * (min(1.2, 0.3 + 4 * (t - 1.68)) if t < 1.9 else 1 - 0.7 * smooth((t - 2.3) / 0.3)))))
    out["screech"] = dict(length=3.0, clips=[("screech", 0.0, 99)], place=place_screech, fx=fx, things=things,
                          view={"location": (44, 36, 26), "target": (0.0, 0.0, 4.5), "scale": 34.0},
                          player_at=(5.0, 6.0))

    # CRASH: the stall 3 blocks up, the hit at 1.15 s, the sprawl, then dazed
    place0 = lambda t: np.eye(4)
    things, fx = [], []
    for i in range(4):                                    # frantic flapping: feathers off
        tt = 0.25 + 0.17 * i
        side = "left" if i % 2 else "right"
        p0 = posed_points(rig, "crash", tt, f"forearm_{side}", np.eye(4)).mean(0)
        things.append(Drift(tt, p0, (rng.normal() * 3 * B, 2 * B, rng.normal() * 3 * B), 1.4, seed=300 + i))
    body = posed_points(rig, "crash", 1.2, "body", np.eye(4))
    hit = body.mean(0)
    hit[1] = 4
    fx += splash(1.15, (hit[0], hit[2]), 3.0, (150, 110, 80))
    fx += wave(1.15, (hit[0], hit[2]), 2.0, 7.0, 12, GREY)
    things += [Particle(1.15, hit + np.array([0, 8, 0]), (0, 1.0 * B, 0), 0.8, EXPLOSION, 3.0 * B, alpha=0.9)]
    things += cloud(rng, 1.15, hit, 18, 7.0, up=0.15, size=(0.6, 1.0), spread=2.5)
    things += crumbs(rng, 1.15, hit, 22, 6.0, e2.DIRT)
    for i in range(8):                                    # the feathers knocked out by the hit
        p0 = hit + np.array([rng.uniform(-50, 50), rng.uniform(20, 50), rng.uniform(-40, 40)])
        things.append(Drift(1.17 + 0.03 * i, p0, (rng.normal() * 4 * B, 5 * B, rng.normal() * 4 * B), 1.4,
                            seed=320 + i))
    for t in np.arange(1.2, 1.7, 0.08):                   # the skid: dust left behind as it slides to a stop
        b = posed_points(rig, "crash", t, "body", np.eye(4))
        p = b[np.argmin(b[:, 1])].copy()
        p[1] = 3
        things += cloud(rng, t, p, 2, 1.5, up=0.4, size=(0.5, 0.8), life=(0.8, 1.2))
    rid = posed_points(rig, "crash", 1.9, "rider", np.eye(4))
    rl = rid.mean(0)
    rl[1] = 3
    things += cloud(rng, 1.85, rl, 6, 2.0, up=0.3, size=(0.35, 0.55))      # the Rider thumps down

    def star(i):
        def path(t):
            t_in = 1.7 + 0.08 * i
            if t < t_in:
                return None
            if t < 2.8:
                hd = posed_points(rig, "crash", t, "hi_head", np.eye(4)).mean(0)
            else:
                hd = posed_points(rig, "dazed", (t - 2.8) % 2.4, "hi_head", np.eye(4)).mean(0)
            a = TAU * (t / 1.3) + TAU * i / 4
            p = hd + np.array([math.cos(a) * 1.6 * B, 1.8 * B + 0.2 * B * math.sin(TAU * t / 0.9 + i),
                               math.sin(a) * 1.6 * B])
            u = (t - t_in) / 0.3
            s = 1.2 * (0.3 + 0.7 * smooth(u) + 0.25 * math.sin(math.pi * clamp01(u)))
            R = Rotation.from_euler("y", -a + math.pi / 2).as_matrix() @ Rotation.from_euler("z", 3 * t + i).as_matrix()
            return p, R, s
        return path
    things += [Item("item/nether_star.png", star(i)) for i in range(4)]
    out["crash"] = dict(length=5.2, clips=[("crash", 0.0, 2.8), ("dazed", 2.8, 99, 2.4)], place=place0, fx=fx,
                        things=things, view={"location": (44, 40, 26), "target": (0.0, 0.5, 3.0), "scale": 28.0},
                        player_at=(6.0, 6.0))

    # TAKEOFF: the jump at 0.65 s and three big beats; each pushes a ring of dust out over the floor
    things, fx = [], []
    for t0, n, sp, sz in ((0.65, 18, 7.0, (0.6, 1.0)), (0.95, 12, 5.0, (0.5, 0.8)), (1.25, 9, 4.0, (0.5, 0.7)),
                          (1.55, 6, 3.0, (0.4, 0.6))):
        things += cloud(rng, t0, (0, 3, 6), n, sp, up=0.1, size=sz, spread=1.5)
    things += crumbs(rng, 0.65, np.array([0, 3, 6]), 14, 4.0, e2.DIRT)
    fx += wave(0.65, (0, 6), 1.5, 6.0, 10, GREY)
    out["takeoff"] = dict(length=2.6, clips=[("takeoff", 0.0, 99)], place=place0, fx=fx, things=things,
                          view={"location": (44, 36, 24), "target": (0.0, 0.5, 3.0), "scale": 26.0},
                          player_at=(5.0, 5.5))
    return out


SHOWN = {
    "bomb_run": lambda t: ((("rider_sign", "sign_bomb") if t < 0.9 else ()) + (("rider_egg",) if 1.15 <= t < 1.95 else ())),
    "swoop": lambda t: ("rider_sign", "sign_swoop") if t < 1.0 else (),
    "screech": lambda t: ("rider_sign", "sign_screech") if t < 0.75 else (),
    "crash": lambda t: ("rider_sign", "sign_dazed") + (("ruffle", "ruffle_neck") if t >= 2.8 else ()) if t >= 1.95 else (),
    "takeoff": lambda t: (),
}
STRIP = {"bomb_run": [1.0, 1.7, 2.3, 2.75, 3.1, 4.2],
         "swoop": [0.5, 1.1, 1.4, 1.6, 1.9, 2.6],
         "screech": [0.4, 0.9, 1.1, 1.3, 1.75, 2.3],
         "crash": [0.5, 1.15, 1.3, 1.8, 2.6, 4.4],
         "takeoff": [0.4, 0.7, 0.9, 1.2, 1.6, 2.2]}


# ==== rendering ========================================================================================================

def frame_job(rig, name, sc, t):
    boxes = []
    for spec in sc["clips"]:
        clip, t0, t1 = spec[:3]
        if t0 <= t < t1:
            ct = t - t0
            if len(spec) > 3:
                ct %= spec[3]
            for c, pts in rig.posed(clip, ct, sc["place"](t), SHOWN[name](t)):
                boxes.append({"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": c.faces})
            break
    cam = e2.cam_dir(sc["view"])
    fx = []
    for d in sc["fx"]:
        fx += d.boxes(t)
    for th in sc["things"]:
        fx += th.boxes(t, cam)
    return boxes, fx


def render_scene(rig, name, sc):
    tmp = OUT / "_tmp" / name
    tmp.mkdir(parents=True, exist_ok=True)
    tex = tmp / "atlas.png"
    rig.texture.save(tex)
    times = AT if AT is not None else [float(t) for t in np.arange(0, sc["length"] + 1e-6, 1 / FPS)]

    def frame(it):
        i, t = it
        boxes, fx = frame_job(rig, name, sc, t)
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
    if AT is None:
        pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
        pal[0].save(OUT / f"{name}.gif", save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0,
                    disposal=2)
        picks = [min(len(frames) - 1, round(x * FPS)) for x in STRIP[name]]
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
        check.save(CHECK / f"{name}.png")
    for p in sorted(tmp.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    if not any((OUT / "_tmp").iterdir()):
        (OUT / "_tmp").rmdir()


def contact_sheet(names, title="Gallus effects, E3: the Missing Link's fight"):
    strips = [OUT / f"{n}_strip.png" for n in names if (OUT / f"{n}_strip.png").exists()]
    w, h = Image.open(strips[0]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(strips) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), title, font=sheet._font(26), fill=sheet.INK)
    for k, p in enumerate(strips):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), p.stem.replace("_strip", ""), font=sheet._font(18), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + lab))
    img.save(OUT / "sheet.png")


def report(sc_all):
    rep = {}
    cam = np.array([0, 0, 1.0])
    for name, sc in sc_all.items():
        displays, parts = 0, 0
        for t in np.arange(0, sc["length"], 0.05):
            displays = max(displays, sum(1 for d in sc["fx"] if d.boxes(t))
                           + sum(1 for th in sc["things"] if isinstance(th, (Drift, Item, Text)) and th.boxes(t, cam)))
            parts = max(parts, sum(1 for th in sc["things"] if isinstance(th, (Particle, Chip)) and th.boxes(t, cam)))
        rep[name] = {"peak_displays": int(displays), "peak_particles": int(parts)}
    return rep


def main(argv):
    global FPS, AT, CHECK
    e1.VOX = e1.feather_voxels()
    e2.DIRT = e2.block_colours("block/coarse_dirt.png", 6, 1)
    e2.SHELL = e2.block_colours("item/egg.png", 6, 2)
    if "--keys" in argv:
        FPS = 5
    for a in argv:
        if a.startswith("--at="):
            AT = [float(x) for x in a[5:].split(",")]
        if a.startswith("--check="):
            CHECK = Path(a[8:])
    OUT.mkdir(parents=True, exist_ok=True)
    rig = Rig(e1.MODELS["missing_link"])
    sc_all = scenes(rig)
    rep = report(sc_all)
    if AT is None:
        (OUT / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep))
    wanted = [a for a in argv if not a.startswith("--")]
    for name, sc in sc_all.items():
        if wanted and name not in wanted:
            continue
        render_scene(rig, name, sc)
        print("rendered", name, flush=True)
    if AT is None:
        contact_sheet(list(sc_all))


if __name__ == "__main__":
    main(sys.argv[1:])
