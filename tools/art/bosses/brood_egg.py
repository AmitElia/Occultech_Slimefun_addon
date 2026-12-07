"""Brood Mother's egg sac (bug-fix session, docs/boss-fixes/brood-mother.md), take 2: blockout, paint and clips in one
pass, the way Volley's ward was made (volley_ward_s2.py).

Take 1 (a sac on a wax plate with a candle on top, horizontal silk rings, eye cubes stuck on its sides) read as a
birthday cake and its eyes floated off the silk. Take 2 is a spider's egg sac and nothing else:

- one leaning silk cocoon: a broad bevelled belly with a narrower neck tipped 22.5 degrees to one side and a gathered
  tuft on top where it hung, with two torn threads still sticking up from the tuft;
- a lumpy clutch: two smaller sacs fused to the foot of the big one, so it is never a round symmetric cake;
- taut silk guy-lines from its sides down to the floor and a few loose threads on the floor: no plate under it;
- two slanting wraps of silk around the belly, crossing like a cocoon's binding (never level rings): hit 1 tears off
  `shard_0`, hit 2 `shard_1`, hit 3 plays `shatter` (BossFight.FightObject hides shard_N per hit);
- the spiderlings show through the silk as painted shadows with pairs of red eyes, drawn in the silk's own texture (no
  separate eye cubes).

Clips: rise (laid: it swells up and its lines draw taut), idle (a slow throb, the small sacs out of step), hit (squash
and jiggle), quiver (loop: the last 2 s before it hatches, BroodMother.HATCH_QUIVER), hatch (the neck tears and the
sac sags; BossFight retires it after 12 ticks), shatter (it bursts and collapses).

Output: docs/art/bosses/brood_mother/egg/ and src via brood_ship.py. Run from the repository root:
python tools/art/bosses/brood_egg.py
"""
import base64
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import FACES, Model, _uuid, pivot_matrix  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import broiler_s1 as bf, brood_s5 as s5, volley_crone_s2 as v2, volley_crone_s4 as v4, volley_crone_s7 as v7  # noqa: E402

OUT = ROOT / "docs/art/bosses/brood_mother/egg"
MODEL_ID = "occultech_brood_egg"
SIZE = 256
GLOW = ()

SILK = [(62, 52, 50), (110, 98, 86), (156, 142, 118), (196, 184, 156), (222, 212, 186), (240, 234, 214)]
RAMPS = {"silk": SILK, "veil": SILK[2:] + [(252, 250, 236)], "web": SILK[2:] + [(252, 250, 236)]}
EYE = (220, 34, 40)
LIGHT = np.array([-0.45, 1.0, -0.35]) / np.linalg.norm([-0.45, 1.0, -0.35])   # top-left, a little in front
SHAPE = __import__("os").environ.get("EGG_SHAPE", "cocoon")   # "cocoon" or "nod" (review takes)
SAC_FACES = ("sac_x", "sac_z", "sac_ey0", "sac_ey1", "sac_ey2", "sac_ey3")   # where spiderlings show through


def strand(group, name, at, yaw, pitch, length, mat):
    """A straight thread from `at`: yawed in its own bone, pitched (a multiple of 22.5) inside it."""
    g = group.group(f"{name}_bone", at, (0, yaw, 0))
    r = math.radians(pitch)
    c = (at[0] + math.cos(r) * length / 2, at[1] + math.sin(r) * length / 2, at[2])
    g.box(name, c, (length, 1, 1), mat, rotation=(0, 0, pitch))
    return g


def ends_apart(m):
    """bev's four edge pieces along an axis all end on the core boxes' planes and on each other's: give each piece
    its own end planes at both ends (distinct cuts in half texels, whole-texel lengths, at least one texel long)."""
    sets = {}
    for c in m.cubes:
        tail = c.name.rsplit("_", 1)[-1]
        if len(tail) == 3 and tail[0] == "e" and tail[2] in "0123":
            sets.setdefault((c.name.rsplit("_", 1)[0], tail[1]), []).append(c)
    for (_, ax), cubes in sets.items():
        axis = "xyz".index(ax)
        length = cubes[0].to[axis] - cubes[0].frm[axis]
        steps = [x / 2 for x in range(1, int(2 * length))] + [-0.5]   # short pieces may run half a texel past
        for combo in itertools.permutations([(lo, hi) for lo in steps for hi in steps
                                             if length - lo - hi >= 1 and (length - lo - hi) % 1 == 0], len(cubes)):
            if len({lo for lo, _ in combo}) == len(cubes) and len({hi for _, hi in combo}) == len(cubes):
                break
        else:
            raise SystemExit(f"no distinct ends for {cubes[0].name}")
        for c, (lo, hi) in zip(cubes, combo):
            c.frm[axis] += lo
            c.to[axis] -= hi


def build():
    m = Model(MODEL_ID)
    # a sheet of web on the floor under the clutch (only its top face is drawn: no fight with the ground)
    web = m.group("web", (0, 0, 0))
    web.box("floor_web", (0, 0.5, 0), (33, 1, 33), "web")
    sac = m.group("sac", (0, 0, 0))
    if SHAPE == "nod":
        # an upright egg: a tall bevelled mass and a smaller one on top, nodding a little, pinched where it hung
        bf.bev(sac, "sac", (0, 9.5, 0), (16, 19, 16), "silk", k=5)
        neck = sac.group("neck", (0, 15, 0), (0, 0, -10))
        bf.bev(neck, "neck", (0.5, 19.5, 0), (11, 9, 11), "silk", k=3)
        neck.box("pinch", (0.5, 24.5, 0), (4, 2, 4), "silk")
    else:
        # one tall, well-rounded bevelled mass: a cocoon (its top half is the bone that nods)
        bf.bev(sac, "sac", (0, 11, 0), (16, 22, 16), "silk", k=6)
        sac.group("neck", (0, 21, 0))
    cluster = m.group("cluster", (0, 0, 0))
    bf.bev(cluster, "kin_0", (-9, 3.5, 5), (8, 7, 8), "silk", k=2)
    bf.bev(cluster, "kin_1", (-3, 3.5, -9.5), (7, 7, 7), "silk", k=2)
    # threads anchoring it to the floor web, two to a side, straight in their side's bone (BetterModel hides a bone
    # but not its children, so a hit must find all of a side's threads in shard_N itself)
    for n, lines in enumerate((((1, 0, 10, -67.5), (0, 1, 7, -45)), ((-1, 0, 11, -67.5), (0, -1, 6, -45)))):
        g = sac.group(f"shard_{n}", (0, 0, 0), (0, 30, 0))
        for i, (dx, dz, h, pitch) in enumerate(lines):
            length = round(h / math.sin(math.radians(-pitch))) + 1
            r = math.radians(pitch)
            out, down = math.cos(r) * length / 2, math.sin(r) * length / 2
            at = (dx * 7.5, h, dz * 7.5)
            centre = (at[0] + dx * out, at[1] + down, at[2] + dz * out)
            if dx:
                g.box(f"line_{n}{i}", centre, (length, 1, 1), "veil", rotation=(0, 0, -pitch * -dx if dx < 0 else pitch))
            else:
                g.box(f"line_{n}{i}", centre, (1, 1, length), "veil", rotation=(-pitch if dz > 0 else pitch, 0, 0))
    v2.snap(m)
    ends_apart(m)
    return m


# ---------------------------------------------------------------------------------------------------- paint

NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0),
           "down": (0, -1, 0)}


def web_pattern(w, h, hub, spokes, rings):
    """A cut-out orb web drawn like a hand-made texture: straight one-texel spokes from the hub at multiples of 45
    degrees and octagonal rings round it. True where a thread is."""
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - hub[0], yy - hub[1]
    cheb, man = np.maximum(np.abs(dx), np.abs(dy)), np.abs(dx) + np.abs(dy)
    on = np.zeros((h, w), bool)
    for sx, sy in spokes:
        on |= (dx * sy == dy * sx) & (dx * sx + dy * sy >= 0)
    for r in rings:
        mm = r + r // 2
        on |= ((cheb == r) & (man <= mm)) | ((man == mm) & (cheb <= r))
    return on


def face_texels(cube, face, w, h, rnd, normal, cube_centre=(0, 0, 0)):
    """One face's texels (h x w x 4): silk lit from its real facing, fine fibres, spiderling shadows with red eyes;
    web and veils are cut-out threads."""
    ramp = RAMPS[cube.mat]
    out = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    lit = float(np.dot(normal, LIGHT))
    lv = np.full((h, w), 2.9 + 1.5 * max(0.0, lit) + 0.4 * min(0.0, lit)) + rnd.normal(0, 0.06, (h, w))
    if cube.mat == "silk":
        if face not in ("up", "down") and h > 2:
            lv -= 0.35 * (yy / (h - 1))
        # fine fibres crossing at a slant, only half a step lighter or darker
        for _ in range(max(1, (w * h) // 70)):
            y0, slope = rnd.uniform(-h, h), rnd.choice([-0.5, 0.5, 1.0])
            lv[np.abs(yy - (y0 + slope * xx)) < 0.5] += rnd.choice([-0.3, 0.3])
        idx = np.clip(np.round(lv), 0, len(ramp) - 1).astype(int)
        out[..., :3] = np.array(ramp)[idx]
        out[..., 3] = 255
        if cube.name in SAC_FACES and face not in ("up", "down") and w >= 6 and h >= 6:
            out_dir = np.array([cube_centre[0], 0.0, cube_centre[2]])
            if np.linalg.norm(out_dir) > 0.5 and np.dot(normal, out_dir / np.linalg.norm(out_dir)) > 0.6:
                # a curled spiderling seen through the silk: a darker body, legs bent round it, two red eyes
                cx, cy = rnd.uniform(0.35, 0.65) * (w - 1), rnd.uniform(0.3, 0.6) * (h - 1)
                body = ((xx - cx) / 1.6) ** 2 + ((yy - cy) / 1.1) ** 2 < 1
                out[body, :3] = (np.array(out[body, :3], float) * 0.62).astype(np.uint8)
                for a in (0.45, 1.15, 1.95, 2.7, 3.55, 4.3, 5.05, 5.8):
                    px, py = int(round(cx + math.cos(a) * 2.6)), int(round(cy + math.sin(a) * 1.9))
                    if 0 <= px < w and 0 <= py < h:
                        out[py, px, :3] = (np.array(out[py, px, :3], float) * 0.75).astype(np.uint8)
                ey, ex = int(round(cy)), int(round(cx - 1))
                for x in (ex, ex + 2):
                    if 0 <= x < w and 0 <= ey < h:
                        out[ey, x, :3] = EYE
        return out
    # cut-out web: only threads are drawn, the rest is clear; the thin sides of a sheet are clear
    if cube.mat == "web":
        if face != "up":
            return out
        c = (w - 1) // 2
        on = web_pattern(w, h, (c, c), [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)],
                         (6, 10, 14))
        on &= (np.maximum(np.abs(xx - c), np.abs(yy - c)) <= 15) & (np.abs(xx - c) + np.abs(yy - c) <= 22)
    else:
        # an anchor thread: solid silk, a touch lighter than the sac
        idx = np.clip(np.round(lv + 0.4), 0, len(ramp) - 1).astype(int)
        out[..., :3] = np.array(ramp)[idx]
        out[..., 3] = 255
        return out
    idx = np.clip(np.round(lv + 0.5), 0, len(ramp) - 1).astype(int)
    out[..., :3] = np.array(ramp)[idx]
    out[..., 3] = np.where(on, 255, 0)
    return out


def paint(model, positions, seed=7):
    rnd = np.random.default_rng(seed)
    mats = v7.matrices(model, {}, 0.0)
    atlas = np.zeros((SIZE, SIZE, 4), np.uint8)
    for (i, f), (x, y, w, h) in positions.items():
        c = model.cubes[i]
        rot = (mats[c.group.name] @ pivot_matrix(c.origin, c.rotation))[:3, :3]
        normal = rot @ np.array(NORMALS[f], float)
        m4 = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        centre = (m4 @ np.append((np.array(c.frm) + np.array(c.to)) / 2, 1))[:3]
        tex = face_texels(c, f, w, h, rnd, normal / np.linalg.norm(normal), centre)
        atlas[y:y + h, x:x + w] = tex
        if c.mat == "silk":
            # bleed a 1-pixel border against seams (not round cut-out web: its clear texels must stay clear)
            atlas[max(0, y - 1), x:x + w] = tex[0]
            atlas[min(SIZE - 1, y + h), x:x + w] = tex[-1]
            atlas[y:y + h, max(0, x - 1)] = tex[:, 0]
            atlas[y:y + h, min(SIZE - 1, x + w)] = tex[:, -1]
    return Image.fromarray(atlas, "RGBA")


# ---------------------------------------------------------------------------------------------------- clips

def clips():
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

    def lo(v):
        return max(0.35, v)

    def rise(t):
        # laid: the sac swells past full and settles, the small sacs follow, the lines draw taut
        g = sm(t / 0.45)
        over = 1 + 0.12 * math.sin(math.pi * min(1, max(0, (t - 0.3) / 0.35)))
        sy = lo(g * over)
        sxz = lo((0.6 + 0.4 * g) * (2 - over) ** 0.5)
        k = sm((t - 0.15) / 0.4)
        return {"sac": {"scale": (sxz, sy, sxz)},
                "cluster": {"scale": (lo(k),) * 3},
                "web": {"scale": (lo(sm(t / 0.5)), 1, lo(sm(t / 0.5)))},
                "neck": {"rotation": (0, 0, 12 * (1 - g))}}

    def idle(t):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * t / 1.6)          # a slow throb
        c = 0.5 - 0.5 * math.cos(2 * math.pi * (t / 1.6 + 0.4))  # the small sacs out of step
        return {"sac": {"scale": (1 + 0.035 * b, 1 - 0.02 * b, 1 + 0.035 * b)},
                "neck": {"rotation": (2.0 * math.sin(2 * math.pi * t / 3.2), 0, 2.5 * math.cos(2 * math.pi * t / 3.2))},
                "cluster": {"scale": (1 + 0.05 * c, 1 + 0.03 * c, 1 + 0.05 * c)}}

    def hit(t):
        d = math.exp(-t / 0.08)
        j = math.sin(2 * math.pi * 9 * t) * d
        return {"sac": {"scale": (1 + 0.1 * d, 1 - 0.14 * d, 1 + 0.1 * d)},
                "neck": {"rotation": (7 * j, 0, -6 * j)},
                "cluster": {"scale": (1 + 0.08 * d, 1 - 0.1 * d, 1 + 0.08 * d)}}

    def quiver(t):
        tw = math.sin(2 * math.pi * 11 * t) + 0.5 * math.sin(2 * math.pi * 17 * t + 1)
        bulge = 0.5 - 0.5 * math.cos(2 * math.pi * t / 0.5)
        kick = 0.5 - 0.5 * math.cos(2 * math.pi * (t / 0.5 + 0.5))
        return {"sac": {"scale": (1 + 0.05 * bulge, 1 + 0.03 * bulge, 1 + 0.05 * bulge)},
                "neck": {"rotation": (3 * tw, 0, 2.5 * tw)},
                "cluster": {"scale": (1 + 0.07 * kick, 1 + 0.05 * kick, 1 + 0.07 * kick)}}

    def hatch(t):
        # the neck tears and flops over, the sac bulges then deflates outwards, the wraps fall away
        b = sm(t / 0.12)
        sag = sm((t - 0.12) / 0.35)
        sy = (1 + 0.15 * b) * (1 - 0.55 * sag)
        sxz = (1 + 0.1 * b) * (1 + 0.22 * sag)
        return {"sac": {"scale": (sxz, lo(sy), sxz)},
                "neck": {"rotation": (0, 0, -55 * sag), "position": (3 * sag, -2 * sag, 0)},
                "cluster": {"scale": (1 + 0.15 * sag, lo(1 - 0.5 * sag), 1 + 0.15 * sag)},
                "shard_0": {"scale": (lo(1 - 0.6 * sag),) * 3},
                "shard_1": {"scale": (lo(1 - 0.6 * sag),) * 3}}

    def shatter(t):
        b = sm(t / 0.1)
        fall = sm((t - 0.1) / 0.35)
        s = (1 + 0.22 * b) * (1 - 0.62 * fall)
        return {"sac": {"scale": (lo(s * (1 + 0.5 * fall)), lo(s), lo(s * (1 + 0.5 * fall)))},
                "neck": {"rotation": (0, 0, -80 * fall), "position": (5 * fall, -4 * fall, 0)},
                "cluster": {"scale": (lo(1 + 0.2 * b - 0.6 * fall),) * 3},
                "web": {"scale": (1 + 0.15 * b, 1, 1 + 0.15 * b)}}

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
