"""Gallus effects, E1: the transformations (plan: docs/art/bosses/gallus/effects/plan.md).

Between the phases the old form vanishes into a ball of ruffled feathers and the next form bursts out of it. The
feathers are vanilla's own feather item (minecraft:feather) on item displays the plugin moves: no new art, and every
player knows the sprite at a glance.

The effect, in four beats (the same for every change, sized and timed per change):
1. **Shedding.** The old form shudders through its hit clip; feathers tear off its body one after another and spiral out
   round it, settling onto the surface of a ball.
2. **The ball.** A dense, spinning ball of feathers in two layers, each feather tilted at its own angle (ruffled). It
   draws in as it gathers itself (the anticipation). The model swap happens here, hidden inside.
3. **The burst.** The feathers blast outward, tumbling, with a puff of cloud, and the new form comes out in its arrival
   clip.
4. **The drift.** Each feather slows to a falling-leaf drift: swaying from side to side and rocking with the sway,
   then lands flat, lies a moment and shrinks away.

| Change | From | To | Ball |
|---|---|---|---|
| T1, 65% | the Ancestor (flinch) | the Missing Link (takeoff, out of the top) | 9 blocks across, 110 feathers |
| T2, 35% | the Missing Link (crash) | the Broiler (spawn: thrown up by the burst, drops into its crouch) | 7 blocks, 96 feathers |
| T3, 12% | the Broiler (winded) | the Last Cluck (pop) | 6 blocks collapsing to 1.6 blocks, 72 feathers: the poof and the pop |

The motion model here is the spec for the plugin (session 8 ports it to Java): every feather's path is the same few
rules with its own seeded numbers, so the plugin can run it server-side and send one transformation per feather every
few ticks with client interpolation.

Run from tools/art: python bosses/gallus_fx_e1.py [t1 t2 t3] [--keys]
"""
import base64
import io
import json
import math
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation, Slerp

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import ancestor_s4 as as4, volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/effects/e1_transformations"
GAL = ROOT / "docs/art/bosses/gallus"
MODELS = {"ancestor": GAL / "ancestor/s7_animation/occultech_gallus_ancestor_rig.bbmodel",
          "missing_link": GAL / "missing_link/s7_animation/occultech_gallus_missing_link_rig.bbmodel",
          "broiler": GAL / "broiler/s7_animation/occultech_gallus_broiler_rig.bbmodel",
          "last_cluck": GAL / "last_cluck/s7_animation/occultech_gallus_last_cluck.bbmodel"}
TAU = 2 * math.pi
FPS = 15


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def bump(t, a, b):
    return math.sin(math.pi * (t - a) / (b - a)) ** 2 if a < t < b else 0.0


# ==== a phase model, read back from its session 7 .bbmodel ===========================================================

class Rig:
    """The rest geometry, the embedded atlas and the clips of a shipped-to-be .bbmodel."""

    def __init__(self, path):
        bb = json.loads(Path(path).read_text(encoding="utf-8"))
        self.texture = Image.open(io.BytesIO(base64.b64decode(bb["textures"][0]["source"].split(",", 1)[1])))
        self.texture = self.texture.convert("RGBA")
        els = {e["uuid"]: e for e in bb["elements"]}
        self.groups, self.cubes = [], []

        def walk(node, parent, chain):
            g = SimpleNamespace(name=node["name"], origin=node["origin"], rotation=node.get("rotation", [0, 0, 0]),
                                parent=parent)
            self.groups.append(g)
            chain = chain + ((node["name"], node.get("visibility", True)),)
            for ch in node["children"]:
                if isinstance(ch, dict):
                    walk(ch, g, chain)
                else:
                    e = els[ch]
                    if e["name"] == "hitbox":
                        continue
                    self.cubes.append(SimpleNamespace(name=e["name"], frm=e["from"], to=e["to"], origin=e["origin"],
                                                      rotation=e.get("rotation", [0, 0, 0]), group=g,
                                                      faces=e["faces"], chain=chain))
        for node in bb["outliner"]:
            walk(node, None, ())
        self.clips = {}
        for a in bb["animations"]:
            tr = {}
            for an in a["animators"].values():
                for k in an["keyframes"]:
                    d = k["data_points"][0]
                    v = (float(d["x"]), float(d["y"]), float(d["z"]))
                    if k["channel"] == "rotation":
                        v = (-v[0], -v[1], v[2])
                    elif k["channel"] == "position":
                        v = (-v[0], v[1], v[2])
                    tr.setdefault(an["name"], {}).setdefault(k["channel"], []).append(
                        (k["time"], v, k["interpolation"]))
            for ch in tr.values():
                for keys in ch.values():
                    keys.sort(key=lambda k: k[0])
            self.clips[a["name"]] = (a["length"], tr)

    def posed(self, clip, t, place=np.eye(4), show=()):
        """(cube, 8 corners in texels) at time t of a clip (held at its last frame after it ends). `show` names hidden
        variant bones to show, and "-bone" hides a shown one (as Mythic does)."""
        length, tr = self.clips[clip]
        mats = matrices(self, tr, min(t, length))
        for c in self.cubes:
            if not all((vis or name in show) and "-" + name not in show for name, vis in c.chain):
                continue
            M = place @ mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
            lo, hi = np.array(c.frm), np.array(c.to)
            pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
            yield c, (M @ pts)[:3].T


# ==== the vanilla feather ==============================================================================================

def feather_voxels():
    """minecraft:feather as the game draws it on an item display: the 16 x 16 sprite extruded one pixel thick, 1 block
    across at scale 1, centred on the display. Runs of one colour along a row are merged into one box."""
    with zipfile.ZipFile(as4.VANILLA) as jar:
        im = np.array(Image.open(jar.open("assets/minecraft/textures/item/feather.png")).convert("RGBA"))
    runs = []
    for y in range(16):
        x = 0
        while x < 16:
            if im[y, x, 3] == 0:
                x += 1
                continue
            x1 = x
            while x1 + 1 < 16 and tuple(im[y, x1 + 1]) == tuple(im[y, x]):
                x1 += 1
            srgb = im[y, x, :3] / 255.0
            lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
            runs.append(((x - 8) / 16, (x1 + 1 - 8) / 16, (8 - y - 1) / 16, (8 - y) / 16, tuple(lin)))
            x = x1 + 1
    return runs


VOX = None


def feather_boxes(pos, R, scale):
    """Coloured boxes (texel coordinates) for one feather display at pos (texels), turned R, scaled `scale`."""
    out = []
    for x0, x1, y0, y1, col in VOX:
        lo = np.array([x0, y0, -1 / 32])
        hi = np.array([x1, y1, 1 / 32])
        pts = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        w = pos + (pts * 16 * scale) @ R.T
        out.append({"corners": w.tolist(), "color": col})
    return out


# ==== the motion model (the plugin's spec) ============================================================================

def fib_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)


def basis(n, roll):
    """A turn whose local +z is the direction n, the sprite rolled by `roll` round it."""
    n = n / np.linalg.norm(n)
    a = np.array([0, 1, 0]) if abs(n[1]) < 0.9 else np.array([1, 0, 0])
    x = np.cross(a, n)
    x /= np.linalg.norm(x)
    y = np.cross(n, x)
    B = np.stack([x, y, n], 1)
    return B @ Rotation.from_euler("z", roll).as_matrix()


class Storm:
    """One transformation's feathers. Times in seconds, lengths in texels (16 a block).

    centre, radius   the ball; `shrink` > 0 collapses it to radius * (1 - shrink) during the ball (the T3 poof)
    t_shed           shedding starts (each feather leaves the body somewhere in the next 0.7 s)
    t_ball           every feather is on the ball
    t_burst          the burst
    emit             (lo, hi) of the old form's body: where the feathers tear off
    """

    def __init__(self, n, centre, radius, scale, t_shed, t_ball, t_burst, emit, shrink=0.0, burst_speed=13.0,
                 seed=1, end_centre=None):
        rng = np.random.default_rng(seed)
        self.C0 = np.array(centre, float)
        self.C1 = np.array(end_centre if end_centre is not None else centre, float)
        self.n, self.C, self.R, self.scale, self.shrink = n, np.array(centre, float), radius, scale, shrink
        self.t_shed, self.t_ball, self.t_burst = t_shed, t_ball, t_burst
        self.dirs = fib_sphere(n)
        self.layer = np.where(np.arange(n) % 3 == 0, 0.8, 1.0)              # an inner layer fills the gaps
        self.roll = rng.uniform(0, TAU, n)
        tilt_axis = rng.normal(size=(n, 3))
        self.tilt = [Rotation.from_rotvec(np.cross(d, a) / (np.linalg.norm(np.cross(d, a)) + 1e-9)
                                          * rng.uniform(0.25, 0.65)).as_matrix()
                     for d, a in zip(self.dirs, tilt_axis)]                    # ruffled: 15-37 degrees off flat
        self.size = rng.uniform(0.8, 1.2, n)
        self.t_emit = t_shed + rng.uniform(0, 0.8, n) ** 1.5
        lo, hi = np.array(emit[0], float), np.array(emit[1], float)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        self.emit = np.array([mid + d / np.abs(d / np.maximum(half, 1e-6)).max() * 0.9 for d in self.dirs])
        self.spin_axis = rng.normal(size=(n, 3))
        self.spin_axis /= np.linalg.norm(self.spin_axis, axis=1, keepdims=True)
        self.spin0 = rng.uniform(5, 11, n)                                     # rad/s at the burst
        self.speed = burst_speed * 16 * rng.uniform(0.75, 1.25, n)
        self.sway = rng.uniform(0.9, 1.6, n)                                   # s per sway
        self.sway_amp = rng.uniform(0.35, 0.7, n) * 16
        self.sway_dir = rng.uniform(0, TAU, n)
        self.phase = rng.uniform(0, TAU, n)
        self.fall = rng.uniform(0.85, 1.15, n) * max(1.6, 0.4 * radius / 16) * 16                              # texels/s: a feather's slow fall
        self.yaw = rng.uniform(0, TAU, n)
        self.linger = rng.uniform(0.5, 1.2, n)
        self.omega = 2.2                                                       # the ball's spin, rad/s
        self._flight()

    def centre(self, t):
        return self.C0 + (self.C1 - self.C0) * smooth((t - self.t_ball) / max(1e-6, self.t_burst - 0.3 - self.t_ball))

    def radius(self, t):
        R = self.R * (1 - self.shrink * smooth((t - self.t_ball) / max(1e-6, self.t_burst - 0.3 - self.t_ball)))
        squeeze = 0.14 * smooth((t - (self.t_burst - 0.4)) / 0.32) if t < self.t_burst else 0.0
        return R * (1 - squeeze + 0.03 * math.sin(TAU * 2.2 * t))

    def slot(self, i, t):
        a = self.omega * t
        Ry = Rotation.from_euler("y", a).as_matrix()
        d = Ry @ self.dirs[i]
        return self.centre(t) + d * self.radius(t) * self.layer[i], d, Ry

    def slot_turn(self, i, t):
        _, d, Ry = self.slot(i, t)
        jit = Rotation.from_euler("z", 0.25 * math.sin(TAU * 1.7 * t + self.phase[i])).as_matrix()
        return Ry @ self.tilt[i] @ basis(self.dirs[i], self.roll[i]) @ jit

    def _flight(self):
        """The burst and the drift, integrated once: v' = -k (v - wind), the wind being a slow fall that sways."""
        dt = 1 / 120
        self.track = []
        for i in range(self.n):
            p, d, _ = self.slot(i, self.t_burst)
            v = d * self.speed[i] + np.array([0, 3.5 * 16, 0])
            sd = np.array([math.cos(self.sway_dir[i]), 0, math.sin(self.sway_dir[i])])
            pts, t, landed = [], 0.0, None
            while t < 12.0:
                w = 2 * math.pi / self.sway[i]
                wind = sd * self.sway_amp[i] * w * math.cos(w * t + self.phase[i]) + np.array([0, -self.fall[i], 0])
                k = 2.6
                v = v + (-k * (v - wind) + np.array([0, -4.0 * 16, 0]) * math.exp(-1.5 * t)) * dt
                p = p + v * dt
                if p[1] <= 0.6 and t > 0.1:
                    p[1] = 0.6
                    landed = t
                    pts.append(p.copy())
                    break
                pts.append(p.copy())
                t += dt
            self.track.append((np.array(pts), dt, t if landed is None else landed))

    def state(self, i, t):
        """(position, turn, scale) of feather i at time t, or None while it isn't there."""
        s0 = self.scale * self.size[i]
        if t < self.t_emit[i]:
            return None
        if t < self.t_burst:
            slot, _, _ = self.slot(i, t)
            u = smooth((t - self.t_emit[i]) / max(0.2, self.t_ball - self.t_emit[i]))
            a = self.omega * t
            C = self.centre(t)
            e = Rotation.from_euler("y", a - self.omega * self.t_emit[i]).as_matrix() @ (self.emit[i] - self.C0) + self.C0
            out = (slot - C) / max(1e-6, np.linalg.norm(slot - C))
            p = e + (slot - e) * u + out * 0.35 * self.R * math.sin(math.pi * u)  # flung out, then pulled onto the ball
            R = self.slot_turn(i, t)
            if u < 1:
                R = Rotation.from_rotvec(self.spin_axis[i] * (1 - u) * 6).as_matrix() @ R
            return p, R, s0 * (0.6 + 0.4 * smooth(u * 2))
        pts, dt, landed = self.track[i]
        tau = t - self.t_burst
        k = int(tau / dt)
        R0 = self.slot_turn(i, self.t_burst)
        if k < len(pts):
            p = pts[k]
            spin = Rotation.from_rotvec(self.spin_axis[i] * self.spin0[i] * (1 - math.exp(-2 * tau)) / 2).as_matrix()
            Rs = spin @ R0
            w = 2 * math.pi / self.sway[i]
            rock = 0.6 * math.cos(w * tau + self.phase[i])
            Rd = (Rotation.from_euler("y", self.yaw[i]) * Rotation.from_euler("x", -math.pi / 2 + rock)).as_matrix()
            f = smooth((tau - 0.3) / 0.9)
            R = Slerp([0, 1], Rotation.from_matrix([Rs, Rd]))(f).as_matrix()
            return p, R, s0
        # landed: lies flat, waits, shrinks to 0.3 and is removed
        tl = tau - landed
        if tl > self.linger[i] + 0.5:
            return None
        p = pts[-1].copy()
        Rf = (Rotation.from_euler("y", self.yaw[i]) * Rotation.from_euler("x", -math.pi / 2)).as_matrix()
        shrink = 1 - 0.7 * smooth((tl - self.linger[i]) / 0.5)
        return p, Rf, s0 * shrink


# ==== the scenes =======================================================================================================

def bbox(rig, clip, t, place=np.eye(4)):
    pts = np.concatenate([p for _, p in rig.posed(clip, t, place)])
    return pts.min(0), pts.max(0)


def translate(x, y, z):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def ball_for(lo, hi):
    """A ball round the old form: its radius from the body's size, the feather count and size from the radius."""
    c = (lo + hi) / 2
    R = 0.55 * float(max(hi - lo))
    n = int(1.8 * (R / 16) ** 2) + 30
    return c, R, n, 0.5 * R / 16


def scenes(rigs):
    """name -> dict: length, the old and new forms (rig, clip, shown from, until, placement, clip start), the storm,
    the camera."""
    out = {}
    # T1: the Ancestor shudders and is swallowed; the Missing Link takes off out of the burst
    lo, hi = bbox(rigs["ancestor"], "flinch", 0.2)
    c, R, n, sc = ball_for(lo, hi)
    out["t1_ancestor_to_missing_link"] = dict(
        length=7.0, old=("ancestor", "flinch", 0.0, 1.4, np.eye(4), 0.0),
        new=("missing_link", "takeoff", 2.2, 99, np.eye(4), 2.2),
        storm=Storm(n, (0, c[1], c[2]), R, sc, 0.15, 1.3, 2.2, (lo, hi), seed=11),
        view={"location": (40, 50, 20), "target": (0, -0.5, 6.5), "scale": 44.0}, player_at=(9.0, -7.0))
    # T2: the Missing Link crashes; the ball swallows the crash; the Broiler is thrown up by the burst and drops in
    lo, hi = bbox(rigs["missing_link"], "crash", 2.0)
    c, R, n, sc = ball_for(lo, hi)
    out["t2_missing_link_to_broiler"] = dict(
        length=7.5, old=("missing_link", "crash", 0.0, 2.5, np.eye(4), 0.0),
        new=("broiler", "spawn", 3.2, 99, np.eye(4), 3.2),
        storm=Storm(n, (0, max(c[1], R * 0.75), c[2]), R, sc, 1.4, 2.4, 3.2, (lo, hi), seed=22),
        view={"location": (40, 50, 20), "target": (0, -0.5, 6.0), "scale": 44.0}, player_at=(9.0, -7.0))
    # T3: the Broiler sits down winded; the ball collapses round it, smaller and smaller, then the pop
    lo, hi = bbox(rigs["broiler"], "winded", 1.9)
    c, R, n, sc = ball_for(lo, hi)
    out["t3_broiler_to_last_cluck"] = dict(
        length=6.5, old=("broiler", "winded", 0.0, 1.4, np.eye(4), 0.0),
        new=("last_cluck", "pop", 2.7, 99, np.eye(4), 2.7),
        storm=Storm(n, (0, c[1], c[2]), R, sc, 0.3, 1.3, 2.7, (lo, hi), shrink=1 - 1.4 * 16 / R, burst_speed=15.0,
                    seed=33, end_centre=(0, 1.4 * 16, 0)),
        view={"location": (34, 42, 17), "target": (0, -0.5, 5.0), "scale": 36.0}, player_at=(7.0, -6.0))
    return out


def shrink_scale(storm, t):
    """In the collapsing ball the feathers shrink with it (never under 0.3 of their size)."""
    if storm.shrink:
        return max(0.4, storm.radius(t) / storm.R)   # and they stay small: the Last Cluck is a real-size chicken
    return 1.0


def clouds(storm, t):
    """Vanilla's cloud and poof particles: a dense churn inside the ball (it hides the model swap) and a puff at the
    burst. Drawn as soft white boxes."""
    out = []
    rng = np.random.default_rng(7)
    R = storm.radius(t)
    C = storm.centre(t)
    fill = smooth((t - (storm.t_ball - 0.4)) / 0.4) * (1 - smooth((t - storm.t_burst) / 0.25))
    if fill > 0.01:
        for k in range(22):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            d = Rotation.from_euler("y", 1.4 * t + k).as_matrix() @ d
            c = C + d * R * rng.uniform(0.1, 0.62)
            s = R * rng.uniform(0.45, 0.7)
            lo, hi = c - s / 2, c + s / 2
            out.append({"corners": [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])],
                        "color": (0.93, 0.93, 0.93), "alpha": 0.75 * fill})
    u = t - storm.t_burst
    if 0 <= u < 0.9:
        Rb = storm.radius(storm.t_burst)
        for k in range(16):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            c = storm.centre(storm.t_burst) + d * Rb * (0.4 + 0.9 * smooth(u / 0.6))
            s = (0.3 + 0.5 * smooth(u / 0.5)) * Rb * rng.uniform(0.7, 1.3)
            lo, hi = c - s / 2, c + s / 2
            out.append({"corners": [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])],
                        "color": (0.95, 0.95, 0.95), "alpha": 0.55 * (1 - smooth(u / 0.9))})
    return out


# ==== rendering ========================================================================================================

def atlas(rigs, names):
    """One texture for a scene's models, stacked; returns the image and each model's v offset."""
    ims = [rigs[n].texture for n in names]
    W = max(i.width for i in ims)
    H = sum(i.height for i in ims)
    img = Image.new("RGBA", (W, H))
    offs, y = {}, 0
    for n, im in zip(names, ims):
        img.paste(im, (0, y))
        offs[n] = y
        y += im.height
    return img, offs


def frame_job(rigs, sc, t, offs):
    boxes = []
    for which in ("old", "new"):
        name, clip, t0, t1, place, start = sc[which]
        if not t0 <= t < t1:
            continue
        for c, pts in rigs[name].posed(clip, max(0.0, t - start), place):
            uv = {f: dict(v, uv=[v["uv"][0], v["uv"][1] + offs[name], v["uv"][2], v["uv"][3] + offs[name]])
                  for f, v in c.faces.items()}
            boxes.append({"corners": pts.tolist(), "from": c.frm, "to": c.to, "glow": False, "uv": uv})
    st = sc["storm"]
    fx = []
    k = shrink_scale(st, t)
    for i in range(st.n):
        s = st.state(i, t)
        if s is not None:
            fx += feather_boxes(s[0], s[1], s[2] * k)
    fx += clouds(st, t)
    return boxes, fx


def render_scene(rigs, name, sc):
    tmp = OUT / "_tmp" / name
    tmp.mkdir(parents=True, exist_ok=True)
    img, offs = atlas(rigs, [sc["old"][0], sc["new"][0]])
    tex = tmp / "atlas.png"
    img.save(tex)
    times = [float(t) for t in np.arange(0, sc["length"] + 1e-6, 1 / FPS)]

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
    pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for fr in frames]
    pal[0].save(OUT / f"{name}.gif", save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0,
                disposal=2)
    picks = [min(len(frames) - 1, round(x * FPS)) for x in strip_times(sc)]
    strip = Image.new("RGB", (frames[0].width // 2 * len(picks), frames[0].height // 2))
    for k, j in enumerate(picks):
        fr = frames[j]
        strip.paste(fr.resize((fr.width // 2, fr.height // 2)), (k * fr.width // 2, 0))
    strip.save(OUT / f"{name}_strip.png")
    for p in sorted(tmp.rglob("*"), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()


def strip_times(sc):
    st = sc["storm"]
    return [0.0, st.t_shed + 0.6, st.t_ball + 0.3, st.t_burst + 0.12, st.t_burst + 0.9, st.t_burst + 2.6]


def contact_sheet(names):
    strips = [OUT / f"{n}_strip.png" for n in names if (OUT / f"{n}_strip.png").exists()]
    w, h = Image.open(strips[0]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(strips) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus effects, E1: the transformations (shed, ball, burst, drift)", font=sheet._font(26),
            fill=sheet.INK)
    for k, p in enumerate(strips):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), p.stem.replace("_strip", ""), font=sheet._font(18), fill=sheet.DIM)
        img.paste(Image.open(p), (pad, y + lab))
    img.save(OUT / "sheet.png")


def report(sc_all):
    rep = {}
    for name, sc in sc_all.items():
        st = sc["storm"]
        peak = max(sum(st.state(i, t) is not None for i in range(st.n)) for t in np.arange(0, sc["length"], 0.1))
        gone = next((round(float(t), 1) for t in np.arange(st.t_burst, 12, 0.1)
                     if all(st.state(i, t) is None for i in range(st.n))), None)
        rep[name] = {"feathers": st.n, "peak_displays": int(peak), "ball_blocks": round(2 * st.R / 16, 1),
                     "shed": st.t_shed, "ball": st.t_ball, "burst": st.t_burst, "all_gone": gone,
                     "swap": sc["old"][3]}
    return rep


def main(argv):
    global VOX, FPS
    VOX = feather_voxels()
    if "--keys" in argv:
        FPS = 5
    OUT.mkdir(parents=True, exist_ok=True)
    rigs = {k: Rig(p) for k, p in MODELS.items()}
    sc_all = scenes(rigs)
    wanted = [a for a in argv if not a.startswith("--")]
    rep = report(sc_all)
    (OUT / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1))
    for name, sc in sc_all.items():
        if wanted and not any(name.startswith(w) for w in wanted):
            continue
        render_scene(rigs, name, sc)
        print("rendered", name, flush=True)
    contact_sheet(list(sc_all))


if __name__ == "__main__":
    main(sys.argv[1:])
