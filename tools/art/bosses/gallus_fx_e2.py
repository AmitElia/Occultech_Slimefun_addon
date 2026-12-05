"""Gallus effects, E2: the Ancestor's fight (plan: docs/art/bosses/gallus/effects/plan.md).

Every attack gets its real warning on the floor, drawn with the decals the plugin already has (boss/FloorDecals: the
warning ring, the lane, the sector, the travelling wave, the splash), timed exactly as FloorDecals animates them. The
impacts are vanilla: particles (cloud, poof, explosion, gust, sweep, crit, block crumbs, dust pillars) and vanilla items
on item displays (feather, flint, nether star). Every effect leaves the model's real part, read from the posed rig.

| Scene | Clips | The warning | The impact |
|---|---|---|---|
| stomp | stomp | a SLAM ring under the lifted foot, full at contact | two shockwave rings to jump, a ring of dust pillars, crumbs, a dust cloud, feathers shaken off |
| roar | roar | a 70-degree cone in front, full at the bawk | gusts rolling down the cone, a cloud streak, neck feathers blown out, the tiny "bawk." |
| peck | peck | the lane, full at the first peck, held through the fifth | per peck: a pock mark, crumbs and a chip of the floor block |
| tail_whip | tail_whip | a 120-degree sector behind-left, full as the tail sweeps | sweep particles along the tail fan's path, tail feathers flung, dust kicked up under it |
| rider | bonk, throw | (the bonk hits a climber) a small ring where the pebble lands | crits off the club; the flint pebble on its arc with a smoke trail, its landing |
| hat | hat_crack, hat_off | | eggshell crumbs at the crack and as it flies; the landing; the hat crumbling away at the end |
| dazed | dazed | | the plop's dust ring; nether stars circling the lolling head |

Run from tools/art: python bosses/gallus_fx_e2.py [scene ...] [--keys]
"""
import json
import math
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import ancestor_s4 as as4, volley_crone_s4 as v4  # noqa: E402
from bosses import gallus_fx_e1 as e1  # noqa: E402
from bosses.gallus_fx_e1 import Rig, basis, smooth, translate  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/effects/e2_ancestor"
DECALS = ROOT / "docs/art/session-g"
TAU = 2 * math.pi
FPS = 15
AT = None                     # --at t1,t2: render just those times into CHECK (a quick look)
CHECK = Path.cwd()
B = 16.0                      # texels a block
FLOOR_Y = 0.25                # decals lie just over the floor (FloorDecals.WARNING_HEIGHT)


def clamp01(x):
    return min(1.0, max(0.0, x))


def lerp(a, b, u):
    return a + (b - a) * u


def srgb_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def box(lo, hi):
    return [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


# ==== sprites: vanilla textures drawn as the game draws them ==========================================================

_JAR = None
_SPRITES = {}


def jar_image(path):
    global _JAR
    if _JAR is None:
        _JAR = zipfile.ZipFile(as4.VANILLA)
    return Image.open(_JAR.open("assets/minecraft/textures/" + path)).convert("RGBA")


def runs_of(im, quant=0.04):
    """Row runs of one colour (and alpha) of an RGBA image, in a unit square centred on 0: (x0, x1, y0, y1, linear
    colour, alpha). Colours quantised a little so a frame doesn't need hundreds of materials."""
    a = np.array(im)
    h, w = a.shape[:2]
    out = []
    for y in range(h):
        x = 0
        while x < w:
            if a[y, x, 3] < 8:
                x += 1
                continue
            x1 = x
            while x1 + 1 < w and np.abs(a[y, x1 + 1].astype(int) - a[y, x].astype(int)).max() < 6:
                x1 += 1
            col = tuple(float(v) for v in srgb_lin(np.round(a[y, x, :3] / 255.0 / quant) * quant))
            out.append(((x - w / 2) / w, (x1 + 1 - w / 2) / w, (h / 2 - y - 1) / h, (h / 2 - y) / h, col,
                        round(a[y, x, 3] / 255.0, 1)))
            x = x1 + 1
    return out


def sprite(path):
    if path not in _SPRITES:
        _SPRITES[path] = runs_of(jar_image(path))
    return _SPRITES[path]


def text_sprite(text):
    """A small line of text, white with the game's dark drop shadow (a text display)."""
    key = "text:" + text
    if key not in _SPRITES:
        font = ImageFont.load_default()
        w = int(font.getlength(text)) + 2
        im = Image.new("RGBA", (w, 12))
        d = ImageDraw.Draw(im)
        d.text((1, 1), text, font=font, fill=(60, 60, 60, 255))
        d.text((0, 0), text, font=font, fill=(255, 255, 255, 255))
        im = im.crop(im.getbbox())
        a = np.array(im)
        a[..., 3] = np.where(a[..., 3] > 100, 255, 0)
        _SPRITES[key] = (runs_of(Image.fromarray(a)), im.width / im.height)
    return _SPRITES[key]


def sprite_boxes(runs, pos, R, size, tint=(1, 1, 1), alpha=1.0, emit=False, thick=1 / 16, aspect=1.0):
    """Boxes for one sprite: `size` texels tall, centred at pos, its face turned by R (local +z out of the face).
    thick = 1/16 of its size for an item display (extruded one pixel), thinner for a particle."""
    out = []
    tint = np.asarray(tint, float)
    for x0, x1, y0, y1, col, a in runs:
        lo = np.array([x0 * aspect, y0, -thick / 2])
        hi = np.array([x1 * aspect, y1, thick / 2])
        w = pos + (np.array(box(lo, hi)) * size) @ R.T
        c = tuple(float(v) for v in np.clip(np.asarray(col) * tint, 0, 1))
        al = round(min(1.0, a * alpha), 1)
        if al < 0.05:
            continue
        out.append({"corners": w.tolist(), "color": c, "alpha": al, "emit": emit})
    return out


# ==== the floor decals, timed as boss/FloorDecals animates them =======================================================

def decal_runs(name, tint):
    """A decal texture (32 px for a whole decal) tinted like FloorDecals.visible: the brightest channel at least 140."""
    key = ("decal", name, None if tint is None else tuple(tint))
    if key not in _SPRITES:
        f = DECALS / name / "face.png"
        if not f.exists():
            f = DECALS / name / "face_0.png"       # an animated zone: its first frame
        im = np.array(Image.open(f).convert("RGBA")).astype(float)
        if tint is not None:                       # zones show their own colours (FloorDecals.zone: no tint)
            t = np.array(tint, float)
            if t.max() < 140:
                t = t * 140 / max(1.0, t.max())
            im[..., :3] = im[..., :3] * t / 255.0
        _SPRITES[key] = runs_of(Image.fromarray(im.clip(0, 255).astype(np.uint8)), quant=0.03)
    return _SPRITES[key]


class Decal:
    """One FloorDecals display: model `name`, tinted, lying flat at `at` (texels, x z), its north edge turned to `dir`.
    size(tick) -> (across x, along z) in blocks, or None once it's removed; shift(tick) moves it along dir (texels)."""

    def __init__(self, name, at, direction, tint, size, shift=lambda tk: 0.0, layer=0, emit=True):
        self.name, self.at, self.tint, self.size, self.shift, self.layer = name, np.array(at, float), tint, size, shift, layer
        self.emit = emit
        d = np.array(direction, float)
        self.f = d / np.linalg.norm(d)                     # where the texture's top (north) points
        self.r = np.array([-self.f[1], self.f[0]])         # its right

    def boxes(self, t):
        tk = t * 20
        s = self.size(tk)
        if s is None or min(s) < 0.04:
            return []
        sx, sz = s[0] * B, s[1] * B
        c = self.at + self.f * self.shift(tk)
        y = FLOOR_Y + 0.12 * self.layer
        out = []
        for x0, x1, y0, y1, col, a in decal_runs(self.name, self.tint):
            pts = []
            for u in (x0, x1):
                for v in (y0, y1):
                    p = c + self.r * u * sx + self.f * v * sz
                    pts.append(p)
            # a thin flat slab: 8 corners from the 4 floor points
            corners = []
            for u in (0, 1):
                for yy in (y, y + 0.06):
                    for v in (0, 1):
                        p = pts[u * 2 + v]
                        corners.append([p[0], yy, p[1]])
            out.append({"corners": corners, "color": tuple(float(v) for v in col), "alpha": a, "emit": self.emit})
        return out


def ramp(tk, t0, t1, a, b):
    """FloorDecals' interpolated move: from a at tick t0 to b at tick t1 (linear, as display interpolation is)."""
    return lerp(a, b, clamp01((tk - t0) / max(1e-6, t1 - t0)))


def warning(t0, at, radius, ticks, tint, mark=None):
    """FloorDecals.warning: the ring at 0.6 snaps out to the edge (2 -> 8 ticks), the fill grows to it by `ticks`, the
    mark grows in the middle; all removed at ticks + 2."""
    A = radius * 2
    ms = min(1.8, max(0.9, radius * 0.7))
    live = lambda tk: 0 <= tk - t0 * 20 <= ticks + 2

    def sz(f):
        return lambda tk: (lambda v: (v, v))(f(tk - t0 * 20)) if live(tk) else None
    out = [Decal("floor_warning_fill", at, (0, -1), tint, sz(lambda k: ramp(k, 2, ticks, 0.01, A))),
           Decal("floor_warning_ring", at, (0, -1), tint, sz(lambda k: ramp(k, 2, 8, A * 0.6, A)), layer=1)]
    if mark:
        out.append(Decal("floor_mark_" + mark, at, (0, -1), tint, sz(lambda k: ramp(k, 2, 8, 0.01, ms)), layer=2))
    return out


def sector(t0, origin, direction, reach, arc, ticks, tint, hold=0):
    A = reach * 2
    live = lambda tk: 0 <= tk - t0 * 20 <= ticks + 2 + hold

    def sz(f):
        return lambda tk: (lambda v: (v, v))(f(tk - t0 * 20)) if live(tk) else None
    return [Decal(f"floor_warning_sector{arc}_fill", origin, direction, tint, sz(lambda k: ramp(k, 2, ticks, 0.01, A))),
            Decal(f"floor_warning_sector{arc}", origin, direction, tint, sz(lambda k: ramp(k, 2, 8, 0.01, A)), layer=1)]


def lane(t0, origin, direction, length, width, ticks, tint, hold=0):
    live = lambda tk: 0 <= tk - t0 * 20 <= ticks + 2 + hold
    fill_len = lambda tk: ramp(tk - t0 * 20, 2, ticks, 0.01, length)
    out_len = lambda tk: ramp(tk - t0 * 20, 2, 8, 0.01, length)
    return [Decal("floor_warning_lane_fill", origin, direction, tint,
                  lambda tk: (width, fill_len(tk)) if live(tk) else None, shift=lambda tk: fill_len(tk) * B / 2),
            Decal("floor_warning_lane", origin, direction, tint,
                  lambda tk: (width, out_len(tk)) if live(tk) else None, shift=lambda tk: out_len(tk) * B / 2, layer=1)]


def wave(t0, at, r_from, r_to, ticks, tint, hold=0):
    return [Decal("floor_wave", at, (0, -1), tint,
                  lambda tk: (lambda v: (v, v))(ramp(tk - t0 * 20, 2, ticks, 2 * r_from, 2 * r_to))
                  if 0 <= tk - t0 * 20 <= ticks + 2 + hold else None)]


def zone(t0, at, radius, ticks, name, glows=False):
    """FloorDecals.zone: the zone's own texture, untinted, unfolding over 2-8 ticks, shrinking away over its last 6."""
    def sz(tk):
        k = tk - t0 * 20
        if not 0 <= k <= ticks + 2:
            return None
        end = max(3, ticks - 6)
        v = ramp(k, 2, 8, 0.01, 2 * radius) if k < end else ramp(k, end, end + 6, 2 * radius, 0.01)
        return v, v
    return [Decal("floor_zone_" + name, at, (0, -1), None, sz, layer=-1, emit=glows)]


def splash(t0, at, radius, tint):
    def sz(tk):
        k = tk - t0 * 20
        if not 0 <= k <= 20:
            return None
        v = ramp(k, 1, 4, 0.01, 2 * radius) if k < 10 else ramp(k, 10, 18, 2 * radius, 0.01)
        return v, v
    return [Decal("floor_splash", at, (0, -1), tint, sz)]


# ==== particles and displays ==========================================================================================

class Mover:
    """A thing thrown at t0 from p0 with velocity v0 (texels, s): v' = g - k v. Closed form, so any time is exact."""

    def __init__(self, t0, p0, v0, g=-20 * B, k=0.0):
        self.t0, self.p0, self.v0, self.g, self.k = t0, np.array(p0, float), np.array(v0, float), g, k

    def at(self, t):
        tau = t - self.t0
        G = np.array([0, self.g, 0])
        if self.k < 1e-6:
            return self.p0 + self.v0 * tau + 0.5 * G * tau * tau
        e = (1 - math.exp(-self.k * tau)) / self.k
        return self.p0 + (self.v0 - G / self.k) * e + G / self.k * tau


class Particle:
    """A vanilla particle: a camera-facing sprite (or a sequence of them, the frames of its animation), its side
    `size` texels, moving as a Mover. It fades and shrinks as vanilla's do; it stops on the floor."""

    def __init__(self, t0, p0, v0, life, frames, size, g=0.0, k=0.0, tint=(1, 1, 1), alpha=1.0, emit=False,
                 grow=1.0, fade=True, roll=0.0, flat=None):
        self.m = Mover(t0, p0, v0, g, k)
        self.t0, self.life, self.frames, self.size = t0, life, frames, size
        self.tint, self.alpha, self.emit, self.grow, self.fade, self.roll, self.flat = (tint, alpha, emit, grow, fade,
                                                                                        roll, flat)

    def boxes(self, t, cam):
        u = (t - self.t0) / self.life
        if not 0 <= u < 1:
            return []
        p = self.m.at(t)
        s = self.size * lerp(1.0, self.grow, u)
        p[1] = max(p[1], s * 0.3)
        fr = self.frames[min(len(self.frames) - 1, int(u * len(self.frames)))]
        R = self.flat if self.flat is not None else basis(cam, self.roll)
        a = self.alpha * ((1 - smooth((u - 0.55) / 0.45)) if self.fade else 1.0)
        return sprite_boxes(sprite(fr), p, R, s, self.tint, a, self.emit, thick=0.02)


class Chip:
    """A crumb of the floor block (vanilla's block particle, or a block display chip): a small tumbling cube that falls,
    bounces once and settles. Coloured from the block's own texture."""

    def __init__(self, t0, p0, v0, size, colour, life=1.4, seed=0):
        rng = np.random.default_rng(seed)
        self.m = Mover(t0, p0, v0)
        self.t0, self.size, self.colour, self.life = t0, size, colour, life
        self.axis = rng.normal(size=3)
        self.axis /= np.linalg.norm(self.axis)
        self.spin = rng.uniform(6, 12)
        vy, y0, g = v0[1], p0[1], 20 * B
        disc = vy * vy + 2 * g * max(0.0, y0 - size / 2)
        self.t_land = t0 + (vy + math.sqrt(disc)) / g          # when it reaches the floor

    def boxes(self, t, cam):
        tau = t - self.t0
        if not 0 <= tau < self.life:
            return []
        if t < self.t_land:
            p = self.m.at(t)
            R = Rotation.from_rotvec(self.axis * self.spin * tau).as_matrix()
        else:
            p = self.m.at(self.t_land)
            p[1] = self.size / 2
            R = Rotation.from_rotvec(self.axis * self.spin * (self.t_land - self.t0)).as_matrix()
        s = self.size * (1 - 0.7 * smooth((tau - (self.life - 0.35)) / 0.35))
        w = p + (np.array(box([-0.5] * 3, [0.5] * 3)) * s) @ R.T
        return [{"corners": w.tolist(), "color": self.colour}]


class Drift:
    """A vanilla feather on an item display, knocked off and drifting down (E1's drift rule): v' = -k (v - wind), the
    wind a slow fall that sways; the feather rocks with the sway, lands flat, lies a moment, shrinks to 0.3 and goes."""

    def __init__(self, t0, p0, v0, scale, seed=0, fall=1.6):
        rng = np.random.default_rng(seed)
        self.t0, self.scale = t0, scale
        self.sway = rng.uniform(0.9, 1.5)
        amp = rng.uniform(0.35, 0.6) * B
        sd = rng.uniform(0, TAU)
        sd = np.array([math.cos(sd), 0, math.sin(sd)])
        self.phase = rng.uniform(0, TAU)
        self.yaw = rng.uniform(0, TAU)
        self.axis = rng.normal(size=3)
        self.axis /= np.linalg.norm(self.axis)
        self.spin0 = rng.uniform(5, 10)
        self.linger = rng.uniform(0.4, 0.9)
        f = rng.uniform(0.85, 1.15) * fall * B
        dt, p, v, t = 1 / 120, np.array(p0, float), np.array(v0, float), 0.0
        self.pts = [p.copy()]
        while t < 9:
            w = TAU / self.sway
            wind = sd * amp * w * math.cos(w * t + self.phase) + np.array([0, -f, 0])
            v = v + (-2.6 * (v - wind) + np.array([0, -4.0 * B, 0]) * math.exp(-1.5 * t)) * dt
            p = p + v * dt
            t += dt
            if p[1] <= 0.6 and t > 0.1:
                p[1] = 0.6
                self.pts.append(p.copy())
                break
            self.pts.append(p.copy())
        self.dt, self.landed = dt, t

    def boxes(self, t, cam):
        tau = t - self.t0
        if tau < 0:
            return []
        k = int(tau / self.dt)
        Rflat = (Rotation.from_euler("y", self.yaw) * Rotation.from_euler("x", -math.pi / 2)).as_matrix()
        if k < len(self.pts):
            p = self.pts[k]
            w = TAU / self.sway
            spin = Rotation.from_rotvec(self.axis * self.spin0 * (1 - math.exp(-2 * tau)) / 2)
            rock = Rotation.from_euler("y", self.yaw) * Rotation.from_euler("x", -math.pi / 2 + 0.6 * math.cos(w * tau + self.phase))
            f = smooth((tau - 0.2) / 0.8)
            R = (spin if f < 0.5 else rock).as_matrix()
            from scipy.spatial.transform import Slerp
            R = Slerp([0, 1], Rotation.from_quat(np.stack([spin.as_quat(), rock.as_quat()])))(f).as_matrix()
            return e1.feather_boxes(p, R, self.scale * clamp01(0.5 + tau * 4))
        tl = tau - self.landed
        if tl > self.linger + 0.5:
            return []
        return e1.feather_boxes(self.pts[-1], Rflat, self.scale * (1 - 0.7 * smooth((tl - self.linger) / 0.5)))


class Item:
    """An item display moved by the plugin: path(t) -> (position, turn, scale) or None."""

    def __init__(self, tex, path):
        self.tex, self.path = tex, path

    def boxes(self, t, cam):
        s = self.path(t)
        if s is None:
            return []
        p, R, sc = s
        return sprite_boxes(sprite(self.tex), p, R, sc * B, thick=1 / 16)


class Text:
    """A text display (billboarded), popping in with an overshoot."""

    def __init__(self, text, path):
        self.text, self.path = text, path

    def boxes(self, t, cam):
        s = self.path(t)
        if s is None:
            return []
        p, h = s
        runs, aspect = text_sprite(self.text)
        return sprite_boxes(runs, p, basis(cam, 0.0), h, emit=True, thick=0.03, aspect=aspect)


# ==== vanilla's particles, as the plugin spawns them ==================================================================

GENERIC = [f"particle/generic_{i}.png" for i in range(7, -1, -1)]   # cloud and poof: the puff shrinks as it fades
EXPLOSION = [f"particle/explosion_{i}.png" for i in range(16)]
GUST = [f"particle/gust_{i}.png" for i in range(12)]
SWEEP = [f"particle/sweep_{i}.png" for i in range(8)]
CRIT = ["particle/critical_hit.png"]
SMOKE = [f"particle/big_smoke_{i}.png" for i in range(12)]


def block_colours(path="block/coarse_dirt.png", n=6, seed=0):
    a = np.array(jar_image(path)).reshape(-1, 4)
    a = a[a[:, 3] > 200, :3] / 255.0
    rng = np.random.default_rng(seed)
    return [tuple(float(v) for v in srgb_lin(a[i])) for i in rng.choice(len(a), n)]


DIRT = None
SHELL = None


def cloud(rng, t0, at, n, speed, up=0.4, spread=1.0, size=(0.45, 0.75), life=(0.8, 1.4), flat_dir=None, g=0.0):
    """CLOUD particles: white puffs pushed out (horizontally, or along flat_dir), slowing (vanilla's 0.96 a tick drag)."""
    out = []
    for i in range(n):
        if flat_dir is None:
            a = rng.uniform(0, TAU)
            d = np.array([math.cos(a), up * rng.uniform(0.3, 1), math.sin(a)])
        else:
            d = np.array(flat_dir, float) + rng.normal(size=3) * spread * 0.3
        d /= np.linalg.norm(d)
        p0 = np.array(at, float) + rng.normal(size=3) * B * 0.3 * spread
        p0[1] = max(p0[1], 4)
        out.append(Particle(t0 + rng.uniform(0, 0.06), p0, d * speed * B * rng.uniform(0.7, 1.2), rng.uniform(*life),
                            GENERIC, rng.uniform(*size) * B, g=g, k=0.8, roll=rng.uniform(0, TAU)))
    return out


def crumbs(rng, t0, at, n, speed, colours, up=(0.6, 1.0), size=(0.1, 0.2), cone=None):
    """BLOCK (or ITEM) crumbs: little squares of the block's texture flung out, falling."""
    out = []
    for i in range(n):
        if cone is None:
            a = rng.uniform(0, TAU)
            d = np.array([math.cos(a), rng.uniform(*up), math.sin(a)])
        else:
            d = np.array(cone, float) + rng.normal(size=3) * 0.45
        d /= np.linalg.norm(d)
        out.append(Chip(t0, np.array(at, float) + rng.normal(size=3) * 2, d * speed * B * rng.uniform(0.6, 1.2),
                        rng.uniform(*size) * B, colours[rng.integers(len(colours))], life=rng.uniform(0.9, 1.5),
                        seed=int(rng.integers(1 << 30))))
    return out


def pillars(rng, t0, at, radius, n, colours):
    """DUST_PILLAR (the mace smash's ring): crumbs of the floor block shooting up in a ring and falling back."""
    out = []
    for i in range(n):
        a = TAU * i / n + rng.uniform(-0.1, 0.1)
        d = np.array([math.cos(a), 0, math.sin(a)])
        p0 = np.array(at, float) + d * radius * B * rng.uniform(0.85, 1.15)
        p0[1] = 2
        for j in range(3):
            out.append(Chip(t0 + 0.03 * j, p0 + rng.normal(size=3) * 3, (d * 1.5 + np.array([0, 1, 0]) * rng.uniform(5, 8)) * B,
                            rng.uniform(0.18, 0.3) * B, colours[rng.integers(len(colours))], life=rng.uniform(1.0, 1.4),
                            seed=int(rng.integers(1 << 30))))
    return out


# ==== where the effects leave the model ===============================================================================

def part_points(rig, clip, t, group, show=()):
    pts = [p for c, p in rig.posed(clip, t, show=show) if c.group.name == group]
    return np.concatenate(pts)


def lowest(rig, clip, t, group):
    p = part_points(rig, clip, t, group)
    return p[np.argmin(p[:, 1])]


def farthest(rig, clip, t, group, frm):
    p = part_points(rig, clip, t, group)
    return p[np.argmax(np.linalg.norm(p - np.asarray(frm), axis=1))]


def floor_at(p):
    return np.array([p[0], p[2]])


# ==== the scenes ======================================================================================================

ORANGE, SKY, RED, YELLOW, GREY = (255, 150, 50), (120, 220, 255), (255, 90, 60), (255, 200, 60), (230, 230, 230)
TELL = {"stomp": (0.0, 1.3), "roar": (0.0, 0.85), "peck": (0.0, 0.75), "whip": (0.0, 0.75)}


def tell(pic, t):
    up, down = TELL[pic]
    return ("rider_sign", f"sign_{pic}") if up <= t < down + 0.15 else ()


def scenes(rig):
    rng = np.random.default_rng(5)
    out = {}
    view = {"location": (44, 46, 26), "target": (1.0, 0.5, 4.5), "scale": 34.0}

    # STOMP: the right foot comes down at 1.2 s
    foot = lowest(rig, "stomp", 1.2, "foot_right")
    at = floor_at(foot)
    fx = warning(0.0, at, 5.0, 24, ORANGE, "slam")
    fx += wave(1.2, at, 1.5, 11.0, 18, ORANGE) + wave(1.45, at, 1.5, 8.0, 16, ORANGE)
    fx += splash(1.2, at, 2.6, (150, 110, 80))
    things = pillars(rng, 1.2, foot, 2.2, 14, DIRT) + crumbs(rng, 1.2, foot, 24, 6, DIRT)
    things += cloud(rng, 1.2, foot + np.array([0, 6, 0]), 16, 7, up=0.15, size=(0.6, 1.0))
    things += [Particle(1.2, foot + np.array([0, 10, 0]), (0, 1.2 * B, 0), 0.8, EXPLOSION, 3.2 * B, alpha=0.9)]
    for i in range(3):
        p0 = np.array([rng.uniform(-30, 30), rng.uniform(100, 130), rng.uniform(-20, 40)])
        things.append(Drift(1.25 + 0.06 * i, p0, (rng.normal() * 3 * B, 3 * B, rng.normal() * 3 * B), 1.6, seed=40 + i))
    out["stomp"] = dict(length=3.4, clips=[("stomp", 0.0, 2.3), ("idle", 2.3, 99)], show=lambda t: tell("stomp", t),
                        fx=fx, things=things, view=view, player_at=(-6.5, 6.0))

    # ROAR: the cone at 1.27 s
    jaw = farthest(rig, "roar", 1.27, "jaw", (0, 130, 0))
    fwd = np.array([0.0, -1.0])
    origin = np.array([0.0, -24.0])
    fx = sector(0.0, origin, fwd, 10.0, 70, 25, SKY)
    things = [Text("bawk.", lambda t: None if not 1.27 <= t < 2.4 else
                   (jaw + np.array([0, 10 + 6 * (t - 1.27), -8]), 0.55 * B * min(1.25, 0.3 + 3.5 * (t - 1.27))
                    if t < 1.5 else 0.55 * B * (1 - 0.7 * smooth((t - 2.1) / 0.3))))]
    for i in range(20):
        # the blast rolls from the beak down to the floor along the cone: four rows of gusts, each row a beat later
        row = i % 4
        d = rng.uniform(-0.5, 0.5)
        dist = 1.5 + 2.4 * row + rng.uniform(-0.5, 0.5)
        h = lerp(jaw[1] / B - 1.0, 1.2, clamp01(dist / 8.0)) + rng.uniform(-0.6, 0.6)
        p = np.array([math.sin(d) * dist * B, h * B, jaw[2] - math.cos(d) * dist * B])
        things.append(Particle(1.27 + dist / 16, p, (math.sin(d) * 5 * B, -1.5 * B, -math.cos(d) * 5 * B), 0.6, GUST,
                               2.0 * B, emit=True, roll=rng.uniform(0, TAU), fade=False))
    things += cloud(rng, 1.27, jaw + np.array([0, -6, -10]), 24, 14, spread=1.2, flat_dir=(0, -0.7, -1),
                    size=(0.6, 1.0), life=(0.7, 1.1))
    for i in range(7):
        p0 = np.array([rng.uniform(-14, 14), rng.uniform(112, 140), rng.uniform(-50, -30)])
        v = np.array([rng.uniform(-0.4, 0.4), rng.uniform(-0.1, 0.3), -1]) * 11 * B
        things.append(Drift(1.3 + 0.04 * i, p0, v, 1.4, seed=60 + i))
    out["roar"] = dict(length=3.4, clips=[("roar", 0.0, 2.6), ("idle", 2.6, 99)], show=lambda t: tell("roar", t),
                       fx=fx, things=things, view={"location": (46, 34, 24), "target": (0, 4.5, 5.0), "scale": 30.0},
                       player_at=(4.0, 9.5))

    # PECK: five pecks into the lane, from 0.73 s
    contacts = [0.73, 0.97, 1.21, 1.45, 1.69]
    fx = lane(0.0, (0, -16), (0, -1), 5.0, 2.6, 15, RED, hold=int((contacts[-1] - 0.75) * 20))
    things = []
    for k, tc in enumerate(contacts):
        tip = lowest(rig, "peck", tc, "jaw")
        fx += splash(tc, floor_at(tip), 0.7, (90, 70, 55))
        things += crumbs(rng, tc, tip + np.array([0, 2, 0]), 10, 4.5, DIRT, up=(1.2, 2.0))
        things += cloud(rng, tc, tip + np.array([0, 3, 0]), 3, 2.0, up=0.6, size=(0.35, 0.55), life=(0.6, 0.9))
        things.append(Chip(tc, tip + np.array([0, 4, 0]), (rng.uniform(-2, 2) * B, 6 * B, rng.uniform(1, 3) * B),
                           0.32 * B, DIRT[k % len(DIRT)], life=1.5, seed=90 + k))
    out["peck"] = dict(length=2.8, clips=[("peck", 0.0, 2.4), ("idle", 2.4, 99)], show=lambda t: tell("peck", t),
                       fx=fx, things=things, view={"location": (26, 48, 38), "target": (0, 2.0, 2.5), "scale": 22.0},
                       player_at=(3.2, 6.5))

    # TAIL WHIP: the sweep 0.8-1.0 s, round behind and to its left
    ang = math.radians(-30)
    back = np.array([math.sin(ang), math.cos(ang)])
    fx = sector(0.0, (0, 8), back, 9.5, 120, 16, YELLOW, hold=4)
    things = []
    prev = None
    for t in np.arange(0.78, 1.1, 0.02):
        tip = farthest(rig, "tail_whip", t, "tail_fan", (0, 100, 8))
        if prev is not None and np.linalg.norm(tip - prev) > 4:
            tang = (tip - prev) / np.linalg.norm(tip - prev)
            n = np.cross(tang, [0, 1, 0])
            n /= np.linalg.norm(n) + 1e-9
            things.append(Particle(t, tip, tang * 2 * B, 0.4, SWEEP, 2.4 * B, emit=True, fade=False,
                                   roll=rng.uniform(-0.4, 0.4)))
            if len(things) % 2 == 0:
                fl = np.array([tip[0], 4.0, tip[2]])
                things += cloud(rng, t + 0.05, fl, 3, 3.0, up=0.3, size=(0.5, 0.8), flat_dir=(tang[0], 0.2, tang[2]))
        prev = tip
    t_fl = [0.9, 0.93, 0.96, 0.99, 1.02]
    for i, t in enumerate(t_fl):
        a, b = (farthest(rig, "tail_whip", t + dt, "tail_fan", (0, 100, 8)) for dt in (0.0, 0.03))
        v = (b - a) / 0.03 * 0.6 + np.array([0, 3 * B, 0])
        things.append(Drift(t, a, v, 1.6, seed=120 + i))
    out["tail_whip"] = dict(length=2.8, clips=[("tail_whip", 0.0, 2.2), ("idle", 2.2, 99)],
                            show=lambda t: tell("whip", t), fx=fx, things=things,
                            view={"location": (40, -44, 34), "target": (-2.0, -3.0, 4.5), "scale": 32.0},
                            player_at=(-5.5, -7.0))

    # RIDER: the bonk (contact 0.42 s), then the throw (release 0.45 s after it starts at 0.9 s)
    club = farthest(rig, "bonk", 0.42, "rider_arm_right", (9, 142, -18))
    things = []
    for i in range(20):
        d = rng.normal(size=3)
        d[1] = abs(d[1])
        d /= np.linalg.norm(d)
        things.append(Particle(0.42, club, d * rng.uniform(3, 6) * B, rng.uniform(0.4, 0.7), CRIT,
                               rng.uniform(0.15, 0.25) * B, g=-6 * B, k=2.0, emit=True, tint=(1.0, 0.95, 0.8),
                               fade=False))
    t_rel = 0.9 + 0.45
    hand = farthest(rig, "throw", 0.45, "rider_arm_right", (9, 142, -18))
    land = np.array([5.5 * B, 0.3 * B, -8.0 * B])
    T = 0.85
    v0 = (land - hand - 0.5 * np.array([0, -20 * B, 0]) * T * T) / T
    peb = Mover(t_rel, hand, v0)
    spin = rng.normal(size=3)
    spin /= np.linalg.norm(spin)

    def pebble(t):
        if t < t_rel:
            return None
        if t < t_rel + T:
            return peb.at(t), Rotation.from_rotvec(spin * 14 * (t - t_rel)).as_matrix(), 0.8
        u = t - t_rel - T
        hop = Mover(0, land, (1.2 * B, 3 * B, -1.0 * B))
        p = hop.at(min(u, 0.3)) if u < 0.3 else hop.at(0.3) * [1, 0, 1] + [0, land[1], 0]
        k = 1 - 0.7 * smooth((u - 0.9) / 0.35)
        if u > 1.25:
            return None
        R = Rotation.from_rotvec(spin * 14 * T).as_matrix() if u < 0.3 else \
            (Rotation.from_euler("y", 0.7) * Rotation.from_euler("x", -math.pi / 2)).as_matrix()
        return p, R, 0.8 * k
    things.append(Item("item/flint.png", pebble))
    for k in range(14):
        tt = t_rel + 0.04 + k * 0.055
        if tt < t_rel + T:
            things.append(Particle(tt, peb.at(tt), (0, 0.4 * B, 0), 0.6, GENERIC, 0.4 * B, roll=rng.uniform(0, TAU)))
    fx = warning(0.9, floor_at(land), 1.3, int(round((0.45 + T) * 20)), ORANGE)
    fx += splash(t_rel + T, floor_at(land), 1.1, (150, 110, 80))
    things += crumbs(rng, t_rel + T, land, 12, 4, DIRT) + cloud(rng, t_rel + T, land, 5, 2.5, size=(0.4, 0.6))
    out["rider"] = dict(length=3.4, clips=[("bonk", 0.0, 0.9), ("throw", 0.9, 1.9), ("idle", 1.9, 99)],
                        show=lambda t: (), fx=fx, things=things,
                        view={"location": (46, 36, 26), "target": (2.0, 2.5, 5.0), "scale": 28.0},
                        player_at=(5.5, 9.5))

    # HAT: the crack (hat_crack at 0), then the knock-off (hat_off from 1.2 s), the landing, the crumble at its end
    things, fx = [], []
    pc = part_points(rig, "hat_crack", 0.12, "hat_cracked", show=("hat_cracked",)).mean(0)
    things += crumbs(rng, 0.1, pc + np.array([0, 6, 0]), 18, 4.5, SHELL, up=(0.8, 1.6), size=(0.14, 0.22))
    things += cloud(rng, 0.1, pc, 4, 1.5, size=(0.35, 0.5), life=(0.5, 0.8))
    t_off = 1.2
    p_fly = part_points(rig, "hat_off", 0.1, "hat_cracked", show=("hat_cracked",)).mean(0)
    things += crumbs(rng, t_off + 0.08, p_fly, 14, 4, SHELL, up=(0.5, 1.4), size=(0.12, 0.2))
    things += [Particle(t_off + 0.08, p_fly, (0, 0, 0), 0.6, EXPLOSION, 2.2 * B, alpha=0.7)]
    for k, tt in enumerate(np.arange(0.2, 1.0, 0.12)):
        pk = part_points(rig, "hat_off", tt, "hat_cracked", show=("hat_cracked",)).mean(0)
        things += crumbs(rng, t_off + tt, pk, 2, 0.8, SHELL, up=(-0.2, 0.3), size=(0.12, 0.18))
    p_land = part_points(rig, "hat_off", 1.12, "hat_cracked", show=("hat_cracked",))
    pl = p_land.mean(0)
    pl[1] = 4
    fx += splash(t_off + 1.1, floor_at(pl), 1.6, (150, 110, 80))
    things += cloud(rng, t_off + 1.1, pl, 8, 3.5, up=0.2, size=(0.5, 0.8)) + crumbs(rng, t_off + 1.1, pl, 10, 4, DIRT)
    things += crumbs(rng, t_off + 1.1, pl + np.array([0, 10, 0]), 8, 3, SHELL)
    t_end = t_off + 1.9
    pe = part_points(rig, "hat_off", 1.9, "hat_cracked", show=("hat_cracked",)).mean(0)
    things += crumbs(rng, t_end, pe, 26, 3.5, SHELL, up=(0.8, 1.8), size=(0.14, 0.24))
    things += cloud(rng, t_end, pe, 8, 2.0, up=0.6, size=(0.5, 0.8))
    things += [Particle(t_end, pe + np.array([0, 4, 0]), (0, 0.8 * B, 0), 0.7, EXPLOSION, 2.6 * B, alpha=0.85)]
    out["hat"] = dict(length=4.3, clips=[("hat_crack", 0.0, 0.7), ("idle", 0.7, 1.2), ("hat_off", 1.2, t_end),
                                         ("idle", t_end, 99)],
                      show=lambda t: ("hat_cracked", "-hat_whole")
                      + (("crest_bare", "-crest_hat") if t >= t_off + 0.08 else ())
                      + (("-hat",) if t >= t_end else ()), fx=fx, things=things,
                      view={"location": (30, 50, 26), "target": (-3.0, 1.0, 5.0), "scale": 28.0},
                      player_at=(6.0, 6.0))

    # DAZED: the plop, then the stars round its lolling head
    things, fx = [], []
    t_plop = 1.9
    body = part_points(rig, "dazed", t_plop + 0.1, "body")
    bl = body[np.argmin(body[:, 1])].copy()
    bl[1] = 4
    things += cloud(rng, t_plop, bl, 18, 6.5, up=0.12, size=(0.6, 1.0), spread=2.5)
    things += crumbs(rng, t_plop, bl, 16, 5, DIRT)
    fx += wave(t_plop, floor_at(bl), 2.0, 7.0, 12, (200, 200, 200))

    def star(i):
        def path(t):
            t_in = 2.2 + 0.08 * i
            if t < t_in:
                return None
            head = part_points(rig, "dazed", min(t, 2.8), "hi_head").mean(0)
            a = TAU * (t / 1.3) + TAU * i / 4
            p = head + np.array([math.cos(a) * 2.2 * B, 2.4 * B + 0.25 * B * math.sin(TAU * t / 0.9 + i), math.sin(a) * 1.9 * B])
            u = (t - t_in) / 0.3
            s = 1.5 * (0.3 + 0.7 * smooth(u) + 0.25 * math.sin(math.pi * clamp01(u)))
            R = Rotation.from_euler("y", -a + math.pi / 2).as_matrix() @ Rotation.from_euler("z", 3 * t + i).as_matrix()
            return p, R, s
        return path
    things += [Item("item/nether_star.png", star(i)) for i in range(4)]
    out["dazed"] = dict(length=4.4, clips=[("dazed", 0.0, 99)],
                        show=lambda t: ("ruffle", "ruffle_neck", "rider_sign", "sign_dazed", "-hat", "crest_bare", "-crest_hat"),
                        fx=fx, things=things,
                        view={"location": (44, 40, 26), "target": (-1.0, 1.0, 3.5), "scale": 26.0},
                        player_at=(6.0, 6.5))
    return out


# ==== rendering ========================================================================================================

def cam_dir(view):
    """The direction toward the camera in model coordinates (the renderer maps model x y z to x, -z, y)."""
    loc, tgt = np.array(view["location"], float), np.array(view["target"], float)
    d = loc - tgt
    m = np.array([d[0], d[2], -d[1]])
    return m / np.linalg.norm(m)


def frame_job(rig, sc, t):
    boxes = []
    for clip, t0, t1 in sc["clips"]:
        if t0 <= t < t1:
            for c, pts in rig.posed(clip, t - t0, show=sc["show"](t)):
                boxes.append({"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": c.faces})
            break
    cam = cam_dir(sc["view"])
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
    times = [float(t) for t in np.arange(0, sc["length"] + 1e-6, 1 / FPS)]
    if AT is not None:
        times = AT

    def frame(it):
        i, t = it
        boxes, fx = frame_job(rig, sc, t)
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
    if AT is not None:
        w, h = frames[0].size
        check = Image.new("RGB", (w * len(frames), h))
        for k, fr in enumerate(frames):
            check.paste(fr, (k * w, 0))
        check.save(CHECK / f"{name}.png")
        return
    pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
    pal[0].save(OUT / f"{name}.gif", save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0,
                disposal=2)
    picks = [min(len(frames) - 1, round(x * FPS)) for x in STRIP[name]]
    strip = Image.new("RGB", (frames[0].width // 2 * len(picks), frames[0].height // 2))
    for k, j in enumerate(picks):
        fr = frames[j]
        strip.paste(fr.resize((fr.width // 2, fr.height // 2)), (k * fr.width // 2, 0))
    strip.save(OUT / f"{name}_strip.png")
    for p in sorted(tmp.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()


STRIP = {"stomp": [0.5, 1.0, 1.27, 1.45, 1.75, 2.4],
         "roar": [0.5, 1.1, 1.33, 1.5, 1.8, 2.4],
         "peck": [0.4, 0.75, 0.99, 1.47, 1.75, 2.3],
         "tail_whip": [0.4, 0.75, 0.88, 0.97, 1.1, 1.6],
         "rider": [0.44, 0.6, 1.4, 1.8, 2.25, 2.6],
         "hat": [0.15, 0.4, 1.35, 1.9, 2.35, 3.2],
         "dazed": [1.0, 1.95, 2.2, 2.7, 3.4, 4.2]}


def contact_sheet(names):
    strips = [OUT / f"{n}_strip.png" for n in names if (OUT / f"{n}_strip.png").exists()]
    w, h = Image.open(strips[0]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(strips) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus effects, E2: the Ancestor's fight (floor warnings, vanilla impacts)",
            font=sheet._font(26), fill=sheet.INK)
    for k, p in enumerate(strips):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), p.stem.replace("_strip", ""), font=sheet._font(18), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + lab))
    img.save(OUT / "sheet.png")


def report(rig, sc_all):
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
    global FPS, DIRT, SHELL
    e1.VOX = e1.feather_voxels()
    DIRT = block_colours("block/coarse_dirt.png", 6, 1)
    SHELL = block_colours("item/egg.png", 6, 2)
    if "--keys" in argv:
        FPS = 5
    global AT, CHECK
    for a in argv:
        if a.startswith("--at="):
            AT = [float(x) for x in a[5:].split(",")]
        if a.startswith("--check="):
            CHECK = Path(a[8:])
    OUT.mkdir(parents=True, exist_ok=True)
    rig = Rig(e1.MODELS["ancestor"])
    sc_all = scenes(rig)
    rep = report(rig, sc_all)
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
