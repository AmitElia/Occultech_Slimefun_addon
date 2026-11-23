"""Strobe, session 7: the motion programs (plan: docs/art/decor/strobe/plan.md).

Each program is one looping clip (BetterModel plays one clip on a model at a time; the block code picks the clip).
Motion is authored as curves of the beam's aim, pan(t) and tilt(t), not poses: smooth periodic curves whose periods
divide the loop (so every loop closes), and for the snappy program eased moves with a small overshoot and settle.
Keys are sampled every STEP seconds, linear.

The user's rule: the beam always faces away from the surface the strobe is mounted on, so the tilt stays within 20
to 160 degrees above the base (over the top, never towards the floor or ceiling). The hung model plays the same clips
(session 3). Flashing and the party colours come from the block code (part visibility, tint), not clips.

| program  | loop | what it does |
| sweep    | 8 s  | side to side over the front in an arc, rising towards the sides (the default: `idle`) |
| circle   | 6 s  | a full turn at a steady lean, breathing in and out: a cone of light |
| figure8  | 10 s | a lying figure eight over the front (pan and tilt at 1:2) |
| scan     | 8 s  | moves briskly between four aims, overshoots a little and settles, holds, moves on |
| ballyhoo | 12 s | big swings over the top, front to back: the showy one |
| drift    | 24 s | a slow wander, for a calm room |
| still    | 2 s  | straight up, for flash programs |

Writes docs/art/decor/strobe/s7_animation/ (anim_report.json, the curve sheet, the models). With `install`, copies
the program test models (strobe_p_<program>: that program as idle) and a Mythic pack into run-mythic-b.
Run from the repository root: python tools/art/decor/strobe_s7.py [install]
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import _uuid  # noqa: E402
import strobe_s3 as s3  # noqa: E402
import strobe_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s7_animation"
SERVER = ROOT / "run-mythic-b/plugins"
STEP = 0.1
TILT_MIN, TILT_MAX = 20.0, 160.0
TAU = 2 * math.pi


def smoother(p):
    p = min(max(p, 0.0), 1.0)
    return p * p * p * (p * (6 * p - 15) + 10)


def ease_over(p, over=0.06, reach=0.8):
    """0 -> 1: eases in, runs past the target by `over` at `reach` of the move, then settles back (no jump in speed
    at the start, unlike easeOutBack)."""
    p = min(max(p, 0.0), 1.0)
    if p < reach:
        return (1 + over) * smoother(p / reach)
    return 1 + over - over * smoother((p - reach) / (1 - reach))


def sweep(t):
    swing = math.sin(TAU * t / 8)
    return 70 * swing, 42 + 22 * swing * swing          # an arc: rising a little towards each side


def circle(t):
    return 360 * t / 6, 58 + 8 * math.sin(TAU * t / 3)


def figure8(t):
    return 60 * math.sin(TAU * t / 10), 72 + 26 * math.sin(2 * TAU * t / 10)


SCAN_AIMS = [(-45, 38), (45, 52), (-45, 66), (45, 52)]    # (pan, tilt) held in turn, 2 s each
SCAN_MOVE = 1.0                                            # seconds to get there; the rest is the hold


def scan(t):
    k = int(t // 2) % 4
    a, b = SCAN_AIMS[k - 1], SCAN_AIMS[k]
    e = ease_over((t - 2 * (t // 2)) / SCAN_MOVE)
    return a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e


def ballyhoo(t):
    return 120 * math.sin(TAU * t / 12), 90 + 62 * math.sin(2 * TAU * t / 12)


def drift(t):
    return (85 * math.sin(TAU * t / 24) + 25 * math.sin(3 * TAU * t / 24 + 1.0),
            82 + 34 * math.sin(2 * TAU * t / 24 + 0.5) + 6 * math.sin(5 * TAU * t / 24))


def still(t):
    return 0.0, 90.0


PROGRAMS = {"sweep": (8, sweep), "circle": (6, circle), "figure8": (10, figure8), "scan": (8, scan),
            "ballyhoo": (12, ballyhoo), "drift": (24, drift), "still": (2, still)}
DEFAULT = "sweep"


def _aim(pan, tilt):
    p, t = math.radians(pan), math.radians(tilt)
    return np.array([math.sin(p) * math.cos(t), math.sin(t), -math.cos(p) * math.cos(t)])


def times(loop):
    return [round(i * STEP, 4) for i in range(int(round(loop / STEP)) + 1)]


def check(name):
    loop, f = PROGRAMS[name]
    fine = np.arange(0, loop, 0.01)
    tilts = [f(t)[1] for t in fine]
    speed = 0.0
    for a, b in zip(fine, fine[1:]):
        da, db = _aim(*f(a)), _aim(*f(b))
        speed = max(speed, math.degrees(math.acos(np.clip(da @ db, -1, 1))) / (b - a))
    p0, t0 = f(0.0)
    p1, t1 = f(loop)
    closes = abs(((p1 - p0 + 180) % 360) - 180) < 1e-6 and abs(t1 - t0) < 1e-6
    keys = times(loop)
    err = 0.0
    for t in fine:                                     # the game's linear in-between against the curve
        i = min(int(t // STEP), len(keys) - 2)
        u = (t - keys[i]) / STEP
        pa, ta = f(keys[i])
        pb, tb = f(keys[i + 1])
        lin = _aim(pa + (pb - pa) * u, ta + (tb - ta) * u)
        err = max(err, math.degrees(math.acos(np.clip(lin @ _aim(*f(t)), -1, 1))))
    return {"loop_s": loop, "tilt_range": [round(float(min(tilts)), 1), round(float(max(tilts)), 1)],
            "inside_20_160": bool(TILT_MIN - 1e-6 <= min(tilts) and max(tilts) <= TILT_MAX + 1e-6),
            "top_speed_deg_per_s": round(speed), "loop_closes": bool(closes), "worst_key_error_deg": round(float(err), 2)}


def clip(model, name, clip_name=None):
    loop, f = PROGRAMS[name]
    clip_name = clip_name or name
    frames = {"yoke": [], "head": []}
    for t in times(loop):
        pan, tilt = f(t)
        frames["yoke"].append((t, (0, -pan, 0)))
        frames["head"].append((t, (s3.TILT_SIGN * tilt, 0, 0)))
    animators = {}
    for bone, ks in frames.items():
        animators[_uuid(f"{model}/group/{bone}")] = {"name": bone, "type": "bone", "keyframes": [
            {"channel": "rotation", "data_points": [{"x": str(round(v[0], 3)), "y": str(round(v[1], 3)),
                                                     "z": str(round(v[2], 3))}],
             "time": t, "color": -1, "interpolation": "linear", "uuid": _uuid(f"{model}/{clip_name}/{bone}/{t}")}
            for t, v in ks]}
    return {"uuid": _uuid(f"{model}/anim/{clip_name}"), "name": clip_name, "loop": "loop", "override": False,
            "length": loop, "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "",
            "start_delay": "", "loop_delay": "", "animators": animators}


# ---- the curve sheet -------------------------------------------------------------------------------------------------

def curve_sheet(path):
    """Per program: where the beam points, seen from above (centre = straight up, rim = level; front at the top),
    coloured by time; and pan and tilt against time."""
    w, h, pad, top = 360, 300, 12, 56
    img = Image.new("RGB", (pad + len(PROGRAMS) * (w + pad), top + h + 40), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Strobe, session 7: the programs (beam aim from above, and pan / tilt over one loop)",
            font=sheet._font(24), fill=sheet.INK)
    for c, (name, (loop, f)) in enumerate(PROGRAMS.items()):
        x0 = pad + c * (w + pad)
        cx, cy, R = x0 + w // 2, top + 110, 100
        dr.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(90, 88, 100))
        dr.ellipse((cx - R * 70 / 90, cy - R * 70 / 90, cx + R * 70 / 90, cy + R * 70 / 90), outline=(60, 58, 70))
        dr.text((cx - 18, cy - R - 16), "front", font=sheet._font(12), fill=sheet.DIM)
        pts = []
        for t in np.arange(0, loop + 1e-9, loop / 400):
            d = _aim(*f(t))
            el = math.degrees(math.asin(np.clip(d[1], -1, 1)))
            r = R * (90 - el) / 90
            hz = math.hypot(d[0], d[2]) or 1
            pts.append((cx + r * d[0] / hz, cy + r * d[2] / hz, t / loop))
        for (xa, ya, ua), (xb, yb, _) in zip(pts, pts[1:]):
            col = tuple(int(v) for v in np.array((255, 200, 80)) * (1 - ua) + np.array((90, 180, 255)) * ua)
            dr.line((xa, ya, xb, yb), fill=col, width=2)
        gy0, gh = top + 228, 60                         # pan (orange) and tilt (blue) over the loop
        dr.rectangle((x0 + 10, gy0, x0 + w - 10, gy0 + gh), outline=(60, 58, 70))
        for series, col, lo, hi in ((0, (255, 170, 60), -180, 180), (1, (110, 170, 255), 0, 180)):
            line = []
            for i in range(200):
                t = loop * i / 199
                v = f(t)[series]
                if series == 0:
                    v = ((v + 180) % 360) - 180
                line.append((x0 + 10 + (w - 20) * i / 199, gy0 + gh - gh * (v - lo) / (hi - lo)))
            for a, b in zip(line, line[1:]):
                if abs(a[1] - b[1]) < gh * 0.8:
                    dr.line((a, b), fill=col, width=1)
        dr.text((x0 + 10, top + h + 8), f"{name} ({loop} s)", font=sheet._font(17), fill=sheet.INK)
    img.save(path)


# ---- models and the test pack --------------------------------------------------------------------------------------

def models(keys, positions, path, height, where):
    """The shipping pair (every program as a clip, `idle` = the default) and one test model per program."""
    out = {}
    for hung in (False, True):
        name = "strobe" + ("_ceiling" if hung else "")
        m = s5.rig(name, hung)
        bb = s5.to_bb(m, name, keys, positions, path, height, where, clip=False)
        bb["animations"] = [clip(name, DEFAULT, "idle")] + [clip(name, p) for p in PROGRAMS]
        out[name] = bb
    for p in PROGRAMS:
        name = f"strobe_p_{p}"
        m = s5.rig(name, False)
        bb = s5.to_bb(m, name, keys, positions, path, height, where, clip=False)
        bb["animations"] = [clip(name, p, "idle")]
        out[name] = bb
    return out


def mythic():
    mobs, skills = [], []
    for p in PROGRAMS:
        M = f"STROBE_P_{p.upper()}"
        mobs.append(f"""{M}:
  Type: COW
  Display: '&bStrobe ({p})'
  Health: 20
  Options:
    NoAI: true
    Invincible: false
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
  Skills:
  - skill{{s={M}_PLACE}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad
""")
        skills.append(f"""{M}_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s={M}_SETUP}}
{M}_SETUP:
  Skills:
  - model{{m=strobe_p_{p};st=false}} @self
""")
    return "\n".join(mobs), "\n".join(skills)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md" and not old.name.startswith("ingame"):
            old.unlink()
    report = {p: check(p) for p in PROGRAMS}
    report["default"] = DEFAULT
    report["key_step_s"] = STEP
    (OUT / "anim_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for p in PROGRAMS:
        print(p, report[p])
    curve_sheet(OUT / "curves.png")

    m = s5.rig()
    keys = s5.casing_keys(m)
    atlas, positions, used, height, where = s5.build_atlas(m, keys)
    path = OUT / "strobe_atlas.png"
    atlas.save(path)
    built = models(keys, positions, path, height, where)
    (OUT / "models").mkdir(exist_ok=True)
    for name in ("strobe", "strobe_ceiling"):
        (OUT / "models" / f"{name}.bbmodel").write_text(json.dumps(built[name], separators=(",", ":")) + "\n",
                                                        encoding="utf-8")
    if "install" in argv:
        dst = SERVER / "BetterModel/models"
        for name, bb in built.items():
            (dst / f"{name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
        mobs, skills = mythic()
        pack = SERVER / "MythicMobs/Packs/StrobePrograms"
        if pack.exists():
            shutil.rmtree(pack)
        (pack / "Mobs").mkdir(parents=True)
        (pack / "Skills").mkdir(parents=True)
        (pack / "packinfo.yml").write_text("Name: StrobePrograms\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
        (pack / "Mobs/StrobePrograms.yml").write_text(mobs, encoding="utf-8")
        (pack / "Skills/StrobePrograms.yml").write_text(skills, encoding="utf-8")
        print("installed", list(built))


if __name__ == "__main__":
    main(sys.argv[1:])
