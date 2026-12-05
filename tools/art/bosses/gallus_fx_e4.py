"""Gallus effects, E4: the Broiler's fight (plan: docs/art/bosses/gallus/effects/plan.md).

The heavy one, on E2's toolkit and E3's renderer. Everything it does lands with weight: dust, shockwaves and a lot of
feathers (it's a broiler).

| Scene | Clips | The warning | The effect |
|---|---|---|---|
| belly_flop | belly_flop | the landing ring under it, full at the splat | the jump's dust, the splat's explosion of dust, two shockwave rings to jump, feathers bounced off by the jiggle |
| slap | slap | the swept arc on its right, full at the swat | sweep particles along the real wing tip, the wind of it blown out, wing feathers flung |
| charge | idle, charge | the charge lane, full as it sets off | a dust puff and grit from every footfall, feathers shaken loose |
| lay_egg | lay_egg | | dust and a feather or two on each push, the plop and a puff as the egg lands |
| hits | flinch, feathers_lost | | feathers knocked off by every hit, and the low-health shake throwing a burst of them |
| winded | winded, dazed | | the thump as it drops onto its hocks, the Rider's slide, the stars |

Run from tools/art: python bosses/gallus_fx_e4.py [scene ...] [--keys] [--at=t1,t2 --check=dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import gallus_fx_e1 as e1, gallus_fx_e2 as e2, gallus_fx_e3 as e3  # noqa: E402
from bosses.gallus_fx_e1 import Rig, smooth, translate  # noqa: E402
from bosses.gallus_fx_e2 import (B, TAU, Drift, Item, Particle, clamp01, cloud, crumbs, lane, sector,  # noqa: E402
                                 splash, warning, wave, EXPLOSION, SWEEP)

OUT = ROOT / "docs/art/bosses/gallus/effects/e4_broiler"
ORANGE, YELLOW, RED, GREY = (255, 150, 50), (255, 200, 60), (255, 90, 60), (220, 220, 220)
FEATHER = 1.9            # a feather knocked off the Broiler, in blocks: sized to the form


def pts(rig, clip, t, group, place=np.eye(4), show=()):
    return np.concatenate([p for c, p in rig.posed(clip, t, place, show) if c.group.name == group])


def footfalls(rig, clip, t0, t1, place, step=1 / 60):
    """(time, side, point) each time a foot comes down onto the floor in [t0, t1) (scene time; the clip loops)."""
    out = []
    length = rig.clips[clip][0]
    for side in ("left", "right"):
        prev = None
        for t in np.arange(t0, t1, step):
            p = pts(rig, clip, (t - t0) % length, f"foot_{side}", place(t))
            y = p[:, 1].min()
            if prev is not None and prev > 1.5 >= y:
                q = p[np.argmin(p[:, 1])].copy()
                out.append((float(t), side, q))
            prev = y
    return out


def stars(head, t_in, n=4, radius=2.4, up=2.6, size=1.7):
    def star(i):
        def path(t):
            ti = t_in + 0.08 * i
            if t < ti:
                return None
            a = TAU * (t / 1.3) + TAU * i / n
            p = head(t) + np.array([math.cos(a) * radius * B, up * B + 0.25 * B * math.sin(TAU * t / 0.9 + i),
                                    math.sin(a) * radius * B])
            u = (t - ti) / 0.3
            s = size * (0.3 + 0.7 * smooth(u) + 0.25 * math.sin(math.pi * clamp01(u)))
            R = Rotation.from_euler("y", -a + math.pi / 2).as_matrix() @ Rotation.from_euler("z", 3 * t + i).as_matrix()
            return p, R, s
        return path
    return [Item("item/nether_star.png", star(i)) for i in range(n)]


def knocked(rng, t, at, n, speed=4.0, seed=0):
    """Feathers knocked off at a point: thrown up and out, then E1's drift."""
    out = []
    for i in range(n):
        v = np.array([rng.normal() * speed, rng.uniform(2.5, 5), rng.normal() * speed]) * B
        out.append(Drift(t + 0.02 * i, np.asarray(at, float) + rng.normal(size=3) * 8, v, FEATHER, seed=seed + i,
                         fall=2.2))
    return out


def scenes(rig):
    rng = np.random.default_rng(13)
    out = {}
    still = lambda t: np.eye(4)

    # BELLY FLOP: the jump at 0.9 s, the splat at 1.5 s
    fx = warning(0.0, (0, 0), 7.0, 30, ORANGE, "slam")
    fx += wave(1.5, (0, 0), 3.0, 15.0, 20, ORANGE) + wave(1.8, (0, 0), 3.0, 11.0, 18, ORANGE)
    fx += splash(1.5, (0, 0), 5.0, (150, 110, 80))
    things = cloud(rng, 0.9, (0, 4, -10), 10, 4.0, up=0.15, size=(0.6, 0.9), spread=2.0)
    things += [Particle(1.5, np.array([x * B, 12, z * B]), (0, 1.2 * B, 0), 0.9, EXPLOSION, 3.6 * B, alpha=0.9)
               for x, z in ((-5, 1), (5, 1), (0, -4), (0, 5))]
    things += cloud(rng, 1.5, (0, 4, 0), 26, 9.0, up=0.12, size=(0.7, 1.1), spread=4.0)
    things += crumbs(rng, 1.5, np.array([0, 4, 0]), 30, 7.0, e2.DIRT, size=(0.15, 0.28))
    things += knocked(rng, 1.55, (0, 60, 0), 8, speed=5, seed=400)
    out["belly_flop"] = dict(length=3.6, clips=[("belly_flop", 0.0, 2.8), ("idle", 2.8, 99)], place=still,
                             fx=fx, things=things,
                             view={"location": (44, 40, 30), "target": (0.0, 0.5, 4.5), "scale": 38.0},
                             player_at=(8.5, 4.5))

    # SLAP: the right wing swats round its right side (1.0-1.1 s)
    fx = sector(0.0, (0, 0), (1, 0), 9.0, 120, 20, YELLOW, hold=3)
    things, prev = [], None
    for t in np.arange(0.93, 1.2, 0.02):
        p = pts(rig, "slap", t, "forearm_right")
        tip = p[np.argmax(np.linalg.norm(p[:, [0, 2]], axis=1))]
        if prev is not None and np.linalg.norm(tip - prev) > 4:
            tang = (tip - prev) / np.linalg.norm(tip - prev)
            things.append(Particle(t, tip, tang * 2 * B, 0.4, SWEEP, 2.6 * B, emit=True, fade=False,
                                   roll=rng.uniform(-0.4, 0.4)))
            fl = np.array([tip[0], 5.0, tip[2]])
            things += cloud(rng, t + 0.04, fl, 2, 6.0, flat_dir=(tang[0], 0.1, tang[2]), size=(0.6, 0.9))
        prev = tip
    p = pts(rig, "slap", 1.05, "forearm_right")
    things += knocked(rng, 1.05, p[np.argmax(p[:, 0])], 4, speed=5, seed=420)
    out["slap"] = dict(length=2.5, clips=[("slap", 0.0, 1.9), ("idle", 1.9, 99)], place=still, fx=fx, things=things,
                       view={"location": (40, 44, 32), "target": (2.5, 0.0, 4.5), "scale": 34.0},
                       player_at=(8.5, 2.0))

    # CHARGE: the lane, then it thunders down it at 9 blocks a second
    t_go, speed = 0.8, 9.0

    def place_charge(t):
        return translate(0, 0, -max(0.0, t - t_go) * speed * B)
    fx = lane(0.0, (0, -3 * B), (0, -1), 16.0, 5.0, 16, RED, hold=22)
    things = []
    for t, side, q in footfalls(rig, "charge", t_go, 2.8, place_charge):
        q[1] = 4
        things += cloud(rng, t, q, 4, 3.0, up=0.5, size=(0.6, 0.9), life=(0.8, 1.2))
        things += crumbs(rng, t, q, 5, 3.5, e2.DIRT, up=(1.0, 1.8))
    for k, t in enumerate((1.3, 1.8, 2.3)):
        p = pts(rig, "charge", (t - t_go) % 0.72, "body", place_charge(t)).mean(0)
        things += knocked(rng, t, p + np.array([0, 30, 40]), 1, speed=2, seed=440 + k)
    out["charge"] = dict(length=2.8, clips=[("idle", 0.0, t_go), ("charge", t_go, 99, 0.72)], place=place_charge,
                         fx=fx, things=things,
                         view={"location": (46, 4, 26), "target": (0.0, 9.0, 4.5), "scale": 44.0},
                         player_at=(4.5, 14.0))

    # LAY EGG: three pushes (about 1.0, 1.35, 1.7 s), the egg drops at 1.9 s
    things, fx = [], []
    for k, t in enumerate((1.0, 1.35, 1.7)):
        things += cloud(rng, t, (0, 4, 20), 4, 2.5, up=0.2, size=(0.5, 0.8))
        things += knocked(rng, t, (0, 110, 60), 1, speed=2, seed=460 + k)
    egg = pts(rig, "lay_egg", 2.0, "laid_egg", show=("laid_egg",)).mean(0)
    egg[1] = 4
    things += cloud(rng, 1.98, egg, 10, 3.5, up=0.4, size=(0.5, 0.8))
    things += crumbs(rng, 1.98, egg, 10, 3.0, e2.DIRT)
    things += [Particle(1.98, egg + np.array([0, 6, 0]), (0, 0.6 * B, 0), 0.6, EXPLOSION, 2.0 * B, alpha=0.7)]
    fx += splash(1.98, (egg[0], egg[2]), 1.6, (240, 230, 200))
    out["lay_egg"] = dict(length=3.4, clips=[("lay_egg", 0.0, 3.0), ("idle", 3.0, 99)], place=still, fx=fx,
                          things=things, view={"location": (-30, -44, 26), "target": (0.0, -0.5, 4.0), "scale": 30.0},
                          player_at=(-5.0, -6.0))

    # HITS: a flinch, another, then the low-health hit and its shake
    things, fx = [], []
    for k, t in enumerate((0.05, 1.05)):
        p = pts(rig, "flinch", 0.08, "chest").mean(0)
        things += knocked(rng, t, p + np.array([rng.uniform(-20, 20), 10, -30]), 3, speed=4, seed=480 + 10 * k)
        things += cloud(rng, t, p + np.array([0, 0, -30]), 3, 2.0, up=0.5, size=(0.4, 0.6), life=(0.5, 0.8))
    for k, t in enumerate(np.linspace(2.25, 2.75, 14)):          # the shake throws the loose feathers out
        body = pts(rig, "feathers_lost", t - 2.0, "body").mean(0)
        a = TAU * k / 14
        d = np.array([math.cos(a), 0.6, math.sin(a)])
        things.append(Drift(t, body + d * 60, d * 7 * B, FEATHER, seed=500 + k, fall=2.2))
    things += cloud(rng, 2.3, pts(rig, "feathers_lost", 0.3, "body").mean(0), 10, 4.0, up=0.6, size=(0.6, 0.9))
    out["hits"] = dict(length=4.6, clips=[("flinch", 0.0, 0.5), ("idle", 0.5, 1.0), ("flinch", 1.0, 1.5),
                                          ("idle", 1.5, 2.0), ("feathers_lost", 2.0, 3.0), ("idle", 3.0, 99)],
                       place=still, fx=fx, things=things,
                       view={"location": (44, 40, 28), "target": (0.0, 0.0, 5.0), "scale": 32.0},
                       player_at=(7.5, 5.0))

    # WINDED: knocked back, drops onto its hocks (1.0 s), the Rider slides off; then dazed with the stars
    things, fx = [], []
    things += cloud(rng, 1.0, (0, 4, 10), 20, 7.0, up=0.12, size=(0.7, 1.0), spread=3.0)
    things += crumbs(rng, 1.0, np.array([0, 4, 10]), 18, 5.0, e2.DIRT)
    fx += wave(1.0, (0, 10), 3.0, 9.0, 12, GREY)
    things += knocked(rng, 1.02, (0, 90, 10), 5, speed=4, seed=540)
    rid = pts(rig, "winded", 1.7, "rider").mean(0)
    rid[1] = 3
    things += cloud(rng, 1.6, rid, 6, 2.0, up=0.3, size=(0.45, 0.6))

    def head(t):
        if t < 2.0:
            return pts(rig, "winded", t, "br_head").mean(0)
        return pts(rig, "dazed", (t - 2.0) % 2.4, "br_head").mean(0)
    things += stars(head, 1.6)
    out["winded"] = dict(length=4.8, clips=[("winded", 0.0, 2.0), ("dazed", 2.0, 99, 2.4)], place=still, fx=fx,
                         things=things, view={"location": (44, 40, 28), "target": (0.0, 0.0, 5.0), "scale": 32.0},
                         player_at=(7.5, 5.0))
    return out


SHOWN = {
    "belly_flop": lambda t: (("rider_sign", "sign_flop") if t < 1.0 else ()) + (("rider_hat_worn", "-rider_hat") if t >= 0.9 else ()),
    "slap": lambda t: (("rider_sign", "sign_slap") if t < 1.05 else ()) + (("rider_hat_worn", "-rider_hat") if t >= 0.95 else ()),
    "charge": lambda t: ("rider_hat_worn", "-rider_hat") if t >= 0.8 else (),
    "lay_egg": lambda t: (("rider_sign", "sign_egg") if t < 1.0 else ()) + ("rider_hat_worn", "-rider_hat")
    + (("laid_egg",) if t >= 1.9 else ()),
    "hits": lambda t: ("ruffle", "ruffle_neck", "-loose_tail") if t >= 2.2 else (),
    "winded": lambda t: ("rider_hat_worn", "-rider_hat") + (("rider_sign", "sign_dazed") if t >= 1.5 else ()),
}
STRIP = {"belly_flop": [0.6, 1.2, 1.55, 1.75, 2.1, 2.9],
         "slap": [0.5, 0.95, 1.03, 1.1, 1.3, 1.9],
         "charge": [0.4, 0.9, 1.3, 1.7, 2.1, 2.7],
         "lay_egg": [0.6, 1.0, 1.7, 2.0, 2.3, 3.2],
         "hits": [0.12, 0.6, 1.15, 2.35, 2.7, 3.6],
         "winded": [0.6, 1.05, 1.4, 1.9, 2.8, 4.2]}


def main(argv):
    e1.VOX = e1.feather_voxels()
    e2.DIRT = e2.block_colours("block/coarse_dirt.png", 6, 1)
    e2.SHELL = e2.block_colours("item/egg.png", 6, 2)
    e3.OUT, e3.SHOWN, e3.STRIP = OUT, SHOWN, STRIP
    if "--keys" in argv:
        e3.FPS = 5
    for a in argv:
        if a.startswith("--at="):
            e3.AT = [float(x) for x in a[5:].split(",")]
        if a.startswith("--check="):
            e3.CHECK = Path(a[8:])
    OUT.mkdir(parents=True, exist_ok=True)
    rig = Rig(e1.MODELS["broiler"])
    sc_all = scenes(rig)
    rep = e3.report(sc_all)
    if e3.AT is None:
        (OUT / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep))
    wanted = [a for a in argv if not a.startswith("--")]
    for name, sc in sc_all.items():
        if wanted and name not in wanted:
            continue
        e3.render_scene(rig, name, sc)
        print("rendered", name, flush=True)
    if e3.AT is None:
        e3.contact_sheet(list(sc_all), "Gallus effects, E4: the Broiler's fight")


if __name__ == "__main__":
    main(sys.argv[1:])
