"""Brood Mother's egg sac (bug-fix session, docs/boss-fixes/brood-mother.md): blockout, paint and clips in one pass,
the way Volley's ward was made (volley_ward_s2.py).

The sacs are fight objects she lays two at a time (3 hits each); left alone, each hatches three cave spiders after
6 s. So the model must read as "a clutch about to hatch - smash it":

- a fat silk sac, an octagonal prism with chamfered shoulders (a cross plus four 45-degree plates, never stepped
  tiers), cream silk over a dark inside: the shadows of curled spiderlings show through it;
- two silk bands wrap it at a slant: hit 1 tears off `shard_0`, hit 2 `shard_1`, hit 3 plays `shatter`
  (BossFight.FightObject hides shard_N per hit, as for the ward);
- her signature on it: a stub of melted candle pressed into the top, lit (a glow_ flame), its wax running down the
  silk, and a pool of wax and silk under the sac with tethers of silk pinning it to the floor;
- pairs of red eyes (glow_eyes, full-bright like hers) peek through gaps in the silk.

Clips: rise (laid: it swells up out of its puddle), idle (a slow throb), hit (squash and jiggle), quiver (loop: the
last 2 s before it hatches, BroodMother.HATCH_QUIVER: it twitches and bulges), hatch (it splits and sags as the
spiderlings climb out; BossFight retires it after 12 ticks), shatter (burst and collapse).

Output: docs/art/bosses/brood_mother/egg/ and src via brood_ship.py. Run from the repository root:
python tools/art/bosses/brood_egg.py
"""
import base64
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import FACES, Model, _uuid  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import broiler_s1 as bf, brood_s5 as s5, volley_crone_s2 as v2, volley_crone_s4 as v4, volley_crone_s7 as v7  # noqa: E402

OUT = ROOT / "docs/art/bosses/brood_mother/egg"
MODEL_ID = "occultech_brood_egg"
SIZE = 256
GLOW = ("flame", "eye")

SILK = [(70, 58, 48), (122, 108, 88), (168, 154, 126), (204, 192, 162), (226, 216, 188), (242, 236, 214)]
RAMPS = {"silk": SILK, "band": SILK[1:] + [(252, 250, 236)], "wax": s5.RAMP["wax"], "candle": s5.RAMP["candle"],
         "wick": s5.RAMP["wick"], "flame": s5.RAMP["flame"], "eye": [(120, 16, 22), (190, 30, 40), (232, 44, 44),
                                                                    (255, 120, 100)]}


def ring(group, name, y, half, mat):
    """A thin octagonal wrap of silk at height y round a mass of half-width `half` (in its bone's frame)."""
    side = round(2 * (half + 1) * math.tan(math.pi / 8)) + 1
    r = half + 0.5
    for i in range(8):
        a = i * math.pi / 4
        x, z = math.sin(a) * r, math.cos(a) * r
        if i % 2 == 0:
            size = (side, 2, 1) if i % 4 == 0 else (1, 2, side)
            group.box(f"{name}_{i}", (x, y, z), size, mat)
        else:
            # half a texel up: where neighbours overlap their tops and bottoms must not share a plane
            group.box(f"{name}_{i}", (x, y + 0.5, z), (side, 2, 1), mat, rotation=(0, 45 if i % 4 == 1 else -45, 0))


def build():
    m = Model(MODEL_ID)
    base = m.group("base", (0, 0, 0))
    # the puddle: wax poured over a mat of silk
    base.box("pool_wax", (1, 1, 0), (22, 2, 18), "wax")
    base.box("pool_silk", (-1.5, 0.75, 1), (18, 1, 22), "silk", rotation=(0, 22.5, 0))
    sac = m.group("sac", (0, 2, 0))
    # a teardrop: a broad bevelled belly with a narrower bevelled top, leaning a touch
    bf.bev(sac, "belly", (0, 9.5, 0), (18, 15, 18), "silk", k=4)
    bf.bev(sac, "top", (0.25, 18, -0.25), (13, 10, 13), "silk", k=3)
    # wax running down from the candle over the silk
    for i, (x, z, top, length) in enumerate(((2.75, -6.0, 21, 7), (-6.0, 1.5, 19, 9), (5.0, 4.5, 20, 6), (-1.0, 6.4, 22, 5))):
        sac.box(f"drip_{i}", (x, top - length / 2, z), (1, length, 1), "wax")
    candle = sac.group("candle", (0.5, 23, -0.5), (0, 0, 22.5))
    candle.box("candle", (0.5, 26, -0.5), (3, 5, 3), "candle")
    candle.box("wax_cuff", (0.5, 23.5, -0.5), (5, 1, 5), "wax")
    candle.box("wick", (0.5, 29, -0.5), (1, 1, 1), "wick")
    flame = candle.group("glow_flame", (0.5, 29.5, -0.5))
    flame.box("flame", (0.5, 31, -0.5), (2, 3, 2), "flame")
    flame.box("flame_core", (0.5, 30.5, -0.5), (1, 1, 3), "flame")
    eyes = sac.group("glow_eyes", (0, 9, 0))
    for i, (x, y, z) in enumerate(((-1.5, 10, -9.2), (1.0, 10, -9.2), (9.2, 7, 2.5), (9.2, 7, 0.0), (-9.2, 12, -0.5),
                                   (-9.2, 12, 2.0), (2.0, 6, 9.2), (-0.5, 6, 9.2))):
        eyes.box(f"eye_{i}", (x, y, z), (1, 1, 1), "eye")
    # silk wraps at a slant: one tears off per hit
    band0 = m.group("shard_0", (0, 11, 0), (22.5, 0, 0))
    ring(band0, "wrap_0", 11, 9, "band")
    band1 = m.group("shard_1", (0, 8, 0), (0, 0, -22.5))
    ring(band1, "wrap_1", 8, 9, "band")
    # tethers pinning it to the floor, at 45 degrees
    for i, a in enumerate((20, 95, 160, 215, 290, 340)):
        r = math.radians(a)
        x, z = math.cos(r) * 11.5, math.sin(r) * 11.5
        g = base.group(f"tether_{i}", (x, 2.5, z), (0, -a if a <= 180 else 360 - a, 0))
        g.box(f"tether_{i}", (x, 2.5, z), (7, 1, 1), "band", rotation=(0, 0, -22.5))
    v2.snap(m)
    # bev's edge pieces end on the planes of each other and of the core boxes: each a different texel shorter
    for c in m.cubes:
        name = c.name.rsplit("_", 1)[-1]
        if len(name) == 3 and name[0] == "e" and name[2] in "0123":
            axis = "xyz".index(name[1])
            cut = min((int(name[2]) + 1) / 2, (c.to[axis] - c.frm[axis] - 1) / 2)   # each ends on a plane of its own
            c.frm[axis] += cut
            c.to[axis] -= cut
    return m


# ---------------------------------------------------------------------------------------------------- paint

def noise(w, h, rnd, scale=1.0):
    return rnd.normal(0, scale, (h, w))


def face_texels(cube, face, w, h, rnd):
    """One face's texels (h x w x 4)."""
    mat = cube.mat
    ramp = RAMPS[mat]
    out = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    lv = np.full((h, w), len(ramp) * 0.62)
    if mat in ("silk", "band"):
        # smooth silk: a soft even sheen with a few fine strands crossing it at a slant
        lv = np.full((h, w), 4.0) + noise(w, h, rnd, 0.12)
        for _ in range(max(1, (w * h) // 40)):
            y0, slope = rnd.uniform(-h, h), rnd.choice([-0.5, 0.5])
            line = np.abs(yy - (y0 + slope * xx)) < 0.5
            lv[line] += rnd.choice([-0.7, 0.7])
        if mat == "silk" and face in ("north", "south", "east", "west"):
            if w >= 6 and h >= 6:
                # the shadow of a curled spiderling inside: a dark body and splayed legs
                cx, cy = rnd.uniform(w * 0.3, w * 0.7), rnd.uniform(h * 0.35, h * 0.65)
                body = ((xx - cx) / 1.6) ** 2 + ((yy - cy) / 1.2) ** 2 < 1
                lv[body] = 1.6
                for a in np.linspace(0.3, 2 * math.pi + 0.3, 8, endpoint=False):
                    for r in (2.0, 3.0):
                        px, py = int(round(cx + math.cos(a) * r)), int(round(cy + math.sin(a) * r * 0.8))
                        if 0 <= px < w and 0 <= py < h:
                            lv[py, px] = 2.4
        if face == "down":
            lv -= 0.8
        if mat == "band":
            lv += 0.6
    elif mat == "wax":
        lv = np.full((h, w), 4.0) + noise(w, h, rnd, 0.4)
        if face in ("north", "south", "east", "west"):
            lv += 1.2 * (1 - yy / max(1, h - 1)) - 0.6          # fresh at the top, older lower down
            lv[(xx + yy * 3) % 7 == 0] += 1.0                   # sheen spots
        if face == "up":
            lv += 1
    elif mat == "candle":
        lv = np.full((h, w), 3.0) + noise(w, h, rnd, 0.25)
        if face in ("north", "south", "east", "west"):
            lv[:, : max(1, w // 3)] -= 1.0                       # vanilla's two-column candle shading
            lv[0, :] += 1.0
    elif mat == "wick":
        lv = np.full((h, w), 1.0)
    elif mat == "flame":
        lv = 4.2 - 3.2 * (yy / max(1, h - 1)) if face not in ("up", "down") else np.full((h, w), 3.0)
        lv = (len(ramp) - 1) - lv + 0.5 if False else lv
        lv = np.where(yy == h - 1, 4.0, lv) if face not in ("up", "down") else lv
        lv = np.clip(1.0 + 3.0 * (yy / max(1, h - 1)), 0, 4) if face not in ("up", "down") else lv
    elif mat == "eye":
        lv = np.full((h, w), 2.0)
        if face in ("north", "south", "east", "west"):
            lv = np.full((h, w), 3.0)
    idx = np.clip(np.round(lv), 0, len(ramp) - 1).astype(int)
    out[..., :3] = np.array(ramp)[idx]
    out[..., 3] = 255
    return out


def paint(model, positions, seed=7):
    rnd = np.random.default_rng(seed)
    atlas = np.zeros((SIZE, SIZE, 4), np.uint8)
    for (i, f), (x, y, w, h) in positions.items():
        tex = face_texels(model.cubes[i], f, w, h, rnd)
        atlas[y:y + h, x:x + w] = tex
        # bleed a 1-pixel border against seams
        atlas[max(0, y - 1), x:x + w] = tex[0]
        atlas[min(SIZE - 1, y + h), x:x + w] = tex[-1]
        atlas[y:y + h, max(0, x - 1)] = tex[:, 0]
        atlas[y:y + h, min(SIZE - 1, x + w)] = tex[:, -1]
    return Image.fromarray(atlas, "RGBA")


# ---------------------------------------------------------------------------------------------------- clips

def clips():
    zero, one = (0, 0, 0), (1, 1, 1)
    FPS = 20

    def sampled(length, fn, loop=False):
        """fn(t) -> {bone: {channel: vec}} sampled every frame into linear keys."""
        tracks = {}
        n = int(round(length * FPS))
        for k in range(n + 1):
            t = k / FPS
            for bone, chans in fn(t).items():
                for chn, v in chans.items():
                    tracks.setdefault(bone, {}).setdefault(chn, []).append((round(t, 3), tuple(float(a) for a in v), "linear"))
        if loop:
            for chans in tracks.values():
                for keys in chans.values():
                    keys[-1] = (keys[-1][0], keys[0][1], "linear")
        return tracks

    def sm(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    def rise(t):
        # out of its puddle: the pool spreads, the sac swells past full and settles, the flame catches
        g = sm(t / 0.45)
        over = 1 + 0.12 * math.sin(math.pi * min(1, max(0, (t - 0.3) / 0.35)))
        sy = max(0.35, g * over)
        sxz = max(0.35, (0.6 + 0.4 * g) * (2 - over) ** 0.5)
        f = max(0.35, sm((t - 0.45) / 0.2))
        return {"base": {"scale": (0.4 + 0.6 * sm(t / 0.25),) * 3},
                "sac": {"scale": (sxz, sy, sxz), "position": (0, -6 * (1 - g), 0)},
                "glow_flame": {"scale": (f, f, f)}}

    def idle(t):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * t / 1.6)          # a slow throb
        return {"sac": {"scale": (1 + 0.04 * b, 1 - 0.025 * b, 1 + 0.04 * b),
                        "rotation": (1.2 * math.sin(2 * math.pi * t / 3.2), 0, 1.2 * math.cos(2 * math.pi * t / 3.2))},
                "glow_flame": {"scale": ((0.94, 1.1, 0.94), (1.04, 0.92, 1.04), (1.0, 1.05, 1.0), (0.97, 1.08, 0.97))[int(t * 8) % 4]},
                "glow_eyes": {"position": (0, 0, 0)}}

    def hit(t):
        d = math.exp(-t / 0.08)
        j = math.sin(2 * math.pi * 9 * t) * d
        return {"sac": {"scale": (1 + 0.12 * d, 1 - 0.16 * d, 1 + 0.12 * d), "rotation": (6 * j, 0, -5 * j)}}

    def quiver(t):
        tw = math.sin(2 * math.pi * 11 * t) + 0.5 * math.sin(2 * math.pi * 17 * t + 1)
        bulge = 0.5 - 0.5 * math.cos(2 * math.pi * t / 0.5)
        return {"sac": {"scale": (1 + 0.05 * bulge, 1 + 0.03 * bulge, 1 + 0.05 * bulge), "rotation": (2.5 * tw, 0, 2.0 * tw)},
                "glow_flame": {"scale": (1 + 0.1 * bulge, 1 + 0.25 * bulge, 1 + 0.1 * bulge)},
                "glow_eyes": {"scale": (1.4, 1.4, 1.4)}}

    def hatch(t):
        # split and sag: the sac bulges, then deflates outwards as the spiderlings climb out
        b = sm(t / 0.12)
        sag = sm((t - 0.12) / 0.35)
        sy = (1 + 0.15 * b) * (1 - 0.6 * sag)
        sxz = (1 + 0.1 * b) * (1 + 0.25 * sag)
        return {"sac": {"scale": (sxz, max(0.35, sy), sxz)},
                "shard_0": {"position": (0, 0, -6 * sag), "rotation": (35 * sag, 0, 0), "scale": (max(0.35, 1 - 0.6 * sag),) * 3},
                "shard_1": {"position": (0, 0, 6 * sag), "rotation": (-35 * sag, 0, 0), "scale": (max(0.35, 1 - 0.6 * sag),) * 3},
                "glow_flame": {"scale": (max(0.35, 1 - sag),) * 3}, "glow_eyes": {"position": (0, -30 * sm((t - 0.1) / 0.1), 0)}}

    def shatter(t):
        b = sm(t / 0.1)
        fall = sm((t - 0.1) / 0.35)
        s = (1 + 0.25 * b) * (1 - 0.65 * fall)
        return {"sac": {"scale": (max(0.35, s * (1 + 0.5 * fall)), max(0.35, s), max(0.35, s * (1 + 0.5 * fall)))},
                "candle": {"position": (5 * fall, -10 * fall, 3 * fall), "rotation": (0, 0, -70 * fall)},
                "glow_flame": {"scale": (max(0.35, 1 - fall),) * 3}, "glow_eyes": {"position": (0, -30 * fall, 0)},
                "base": {"scale": (1 + 0.2 * b, 1, 1 + 0.2 * b)}}

    return {"rise": (0.7, "once", sampled(0.7, rise)), "idle": (3.2, "loop", sampled(3.2, idle, True)),
            "hit": (0.35, "once", sampled(0.35, hit)), "quiver": (1.0, "loop", sampled(1.0, quiver, True)),
            "hatch": (0.6, "hold", sampled(0.6, hatch)), "shatter": (0.6, "hold", sampled(0.6, shatter))}


def build_bbmodel():
    model = build()
    clash = flicker_pairs(model.cubes)
    old = (v4.SIZE, v4.HEIGHT)
    v4.SIZE, v4.HEIGHT = SIZE, SIZE
    try:
        rects = [((i, f), *v4.face_size(c, f)) for i, c in enumerate(model.cubes) for f in FACES]
        positions, used = v4.pack(rects)
    finally:
        v4.SIZE, v4.HEIGHT = old
    atlas = paint(model, positions)
    OUT.mkdir(parents=True, exist_ok=True)
    atlas_path = OUT / f"{MODEL_ID}.png"
    atlas.save(atlas_path)
    alpha = np.array(atlas)[..., 3]
    texture = {"name": atlas_path.name, "path": "", "folder": "", "namespace": "", "id": "0", "group": "",
               "width": SIZE, "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "particle": False,
               "use_as_default": True, "layers_enabled": False, "render_mode": "default", "render_sides": "auto",
               "frame_time": 1, "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False,
               "visible": True, "internal": True, "saved": False, "uuid": _uuid(MODEL_ID + "/atlas"),
               "source": "data:image/png;base64," + base64.b64encode(atlas_path.read_bytes()).decode()}
    bb = model.to_bbmodel(texture_size=(SIZE, SIZE), textures=(texture,))
    for i, element in enumerate(bb["elements"]):
        for f in FACES:
            x, y, w, h = positions[(i, f)]
            element["faces"][f] = {"uv": [x, y, x + w, y + h], "texture": 0}
        if model.cubes[i].mat in GLOW:
            element["light_emission"] = 15
    clip_set = clips()
    bb["animations"] = v7.blockbench_animations(model, clip_set, MODEL_ID)
    for a in bb["animations"]:
        a["override"] = False
    path = OUT / f"{MODEL_ID}.bbmodel"
    path.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    return model, bb, atlas_path, clip_set, {"clash": clash[:5], "rows_used": used,
                                             "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
                                             "cubes": len(model.cubes), "size_blocks": model.stats()["size_blocks"]}


def main():
    _, _, _, _, info = build_bbmodel()
    print(json.dumps(info))


if __name__ == "__main__":
    main()
