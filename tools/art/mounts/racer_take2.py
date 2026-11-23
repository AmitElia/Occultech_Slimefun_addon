"""F1 racer mount, session 1 take 2: take B (Active Aero), bigger, with a cockpit built round a vanilla rider.

The user picked B and asked for: a bigger car, no rider clipping through the car, no front wheels clipping through
the front wing, and a clear view from the seat. So:
- the car is scaled 1.4x (a 2026 car at 1.4 m a "metre": 6.9 blocks long, 2.7 wide). Design numbers below are still
  in car metres; P() scales them. The rider stays vanilla size (0.9 units a pixel).
- the cockpit is built round the riding pose: its opening is wider than the rider's arms (a vanilla player is about
  twice as broad as a real driver), the legs run under a dash cover, the seat is raised so the eye sits above the
  halo's hoop (the hoop crosses the lower view like an onboard camera's), and the airbox stands behind the helmet.
- the front wing sits far enough ahead that the front tyres clear it at full lock (25 degrees).
- check(): measured, not eyeballed. Rider points outside the cockpit opening must be hidden inside the body; the
  head may touch nothing; the front tyres at both full locks may touch nothing but their suspension.

Session 5 (2026-11-21): the sidepods taller (0.32) and nearly flat-sided, the cover and ramps with smaller chamfers,
so the livery's lettering has flat panels to sit on (a 3x5 font needs 5 flat texel rows).

Model units: 16 = one block, y up, the car faces -z, its right side is +x.
Run from the repository root: python tools/art/mounts/racer_take2.py [quick]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402
import racer_concepts as rc  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s1_take2"
SCALE = 1.4
U = 16.0 * SCALE                            # units per car metre
rc.U = U                                    # the shared helpers (plate, wheel) measure in car metres too
PX = 0.9                                    # a player pixel in units
LOCK = 25.0                                 # full steering lock, degrees

# the rider, in units: hips over the seat, a little behind the cockpit's middle
HIPS = np.array([0.0, 6.5, 0.10 * U])
EYE = HIPS + (0, 15.1, 0)                   # vanilla eye height above the hips (1.62 blocks - 12 pixels of leg)

# the car (car metres)
WB, TRACK_F, TRACK_R = 3.4, 0.76, 0.75
DIA_F, DIA_R, TW_F, TW_R = 0.70, 0.71, 0.27, 0.37
ZF, ZR = -WB / 2, WB / 2
COCK_IN = 0.36                              # the opening's inner half width: the rider's arms reach 0.32
COCK_WALL = 0.06
COCK_Z0, COCK_Z1 = -0.44, 0.27              # the opening, front (the dash) to back (the seat back)
RIM_Y = 0.62
HALO_Y = 0.70                                # 0.80 until the in-game ride: lowered so the hoop passes under the driver's eye
FW_Z = -2.55                                # the front wing's main plane
AIRBOX_Z, AIRBOX_TOP = 0.50, 1.07
COVER_END = 1.85
RW_Z, RW_HALF, RW_TOP = 2.15, 0.50, 1.02
FLOOR_HALF = 0.74
T = 1.0                                     # wing and floor thickness, units

P = rc.P
plate, wheel, rider = rc.plate, rc.wheel, rc.rider


def build(m, pose, steer=None, first_person=False):
    drive = pose == "drive"
    g = m.group("racer", (0, 0, 0))
    rf, rr = DIA_F / 2, DIA_R / 2
    tub_half = COCK_IN + COCK_WALL

    # ---- floor -------------------------------------------------------------------------------------------------------
    fl = g.group("floor", (0, 0, 0))
    y0, f0, f1 = 0.035, -0.82, ZR - 0.45
    fl.box("floor_mid", tuple(P(0, y0, (f0 + 0.3 + f1) / 2)), (2 * FLOOR_HALF * U, T, (f1 - f0 - 0.3) * U), "carbon")
    fl.box("floor_nose", tuple(P(0, y0, f0 + 0.15)), (2 * FLOOR_HALF * 0.72 * U, T, 0.3 * U), "carbon")
    for sd in (-1, 1):
        fl.box(f"edge{sd}", tuple(P(sd * (FLOOR_HALF - 0.02), y0 + 0.04, (f0 + 0.3 + f1) / 2)),
               (T, 0.08 * U, (f1 - f0 - 0.3) * U), "carbon")
    plate(fl, "diffuser", -FLOOR_HALF * 0.62, FLOOR_HALF * 0.62, 0.15, ZR + 0.05, 0.75, -16, "carbon", T)
    for i, x in enumerate((-0.3, -0.11, 0.11, 0.3)):
        fl.box(f"strake{i}", tuple(P(x, 0.15, ZR + 0.05)), (T, 0.2 * U, 0.6 * U), "carbon")
    fl.box("plank", tuple(P(0, 0.01, (f0 + f1) / 2)), (0.3 * U, 0.6, (f1 - f0) * U), "body_dark")

    # ---- the tub: a cockpit tub round the rider, a dash cover over his legs, the footwell narrowing to the nose ------
    b = g.group("body", (0, 0, 0))
    zc, lc = (COCK_Z0 + COCK_Z1) / 2, COCK_Z1 - COCK_Z0
    for sd in (-1, 1):
        # the walls: thin at the opening, filled out below to the sidepods
        b.box(f"cockpit_wall{sd}", tuple(P(sd * (COCK_IN + COCK_WALL / 2), (0.1 + RIM_Y) / 2, zc)),
              (COCK_WALL * U, (RIM_Y - 0.1) * U, lc * U), "body")
        b.box(f"cockpit_rim{sd}", tuple(P(sd * (COCK_IN + 0.02), RIM_Y + 0.015, zc)), (0.06 * U, 0.03 * U + 0.4,
              lc * U), "carbon")
    b.box("cockpit_floor", tuple(P(0, 0.12, zc - 0.25)), (2 * COCK_IN * U, 0.16 * U, (lc + 0.5) * U), "carbon")
    b.box("seat_back", tuple(P(0, 0.4, COCK_Z1 + 0.07)), (2 * tub_half * U, 0.6 * U, 0.14 * U), "body")
    # the dash: from the opening's front edge forward over the legs, then the footwell tapering into the nose
    oseg(b, "dash", P(0, 0.40, COCK_Z0 + 0.02), P(0, 0.40, COCK_Z0 - 0.42), 2 * tub_half * U, 0.44 * U, "body",
         0.28, extra=1)
    oseg(b, "footwell", P(0, 0.38, COCK_Z0 - 0.4), P(0, 0.36, ZF + 0.3), 2 * tub_half * 0.66 * U, 0.4 * U, "body",
         0.3, extra=1)
    b.box("cockpit_lip", tuple(P(0, 0.6, COCK_Z0 - 0.02)), (2 * COCK_IN * 0.9 * U, 0.06 * U, 0.1 * U), "carbon")
    b.box("steering_wheel", tuple(P(0, 0.52, COCK_Z0 + 0.06)), (0.24 * U, 0.12 * U, 0.6), "carbon")

    # ---- nose ------------------------------------------------------------------------------------------------------
    root, tip = P(0, 0.36, ZF + 0.3), P(0, 0.17, FW_Z - 0.08)
    mid = (root + tip) / 2 + (0, 0.04 * U, 0)
    oseg(b, "nose1", root, mid, 0.34 * U, 0.3 * U, "body", 0.32, extra=1)
    oseg(b, "nose2", mid, tip, 0.22 * U, 0.2 * U, "body", 0.35, extra=1)

    # ---- front wing: three elements; the flaps flatten in straight-line mode ----------------------------------------
    fw = g.group("front_wing", tuple(P(0, 0.1, FW_Z)))
    half, neutral = 0.86, 0.22
    for i, (y, dz, ch, ang) in enumerate([(0.08, 0.0, 0.28, 3), (0.15, 0.15, 0.17, 20), (0.23, 0.25, 0.13, 38)]):
        a = ang * (0.25 if (drive and i > 0) else 1.0)
        for sd in (-1, 1):
            x0, x1 = sorted((sd * neutral, sd * (half - 0.03)))
            plate(fw, f"fw{i}{sd}", x0, x1, y, FW_Z + dz, ch, a, "wing", T)
        if i == 0:
            plate(fw, "fw_neutral", -neutral, neutral, y + 0.03, FW_Z, ch, 2, "wing", T)
    for sd in (-1, 1):
        fw.box(f"fw_end{sd}", tuple(P(sd * half, 0.16, FW_Z + 0.08)), (T, 0.26 * U, 0.34 * U), "wing")
        fw.box(f"fw_foot{sd}", tuple(P(sd * (half - 0.05), 0.04, FW_Z + 0.08)), (0.1 * U, T, 0.34 * U), "wing")
        limb(b, f"pylon{sd}", P(sd * 0.06, 0.2, FW_Z + 0.2), P(sd * 0.07, 0.1, FW_Z + 0.12), 1, 3, "carbon")

    # ---- sidepods (slim, high inlets) and mirrors -------------------------------------------------------------------
    for sd in (-1, 1):
        x = sd * (tub_half + 0.14)
        oseg(b, f"pod{sd}", P(x, 0.46, -0.3), P(x * 0.97, 0.46, 0.3), 0.3 * U, 0.32 * U, "body", 0.1)
        oseg(b, f"ramp{sd}", P(x * 0.97, 0.43, 0.25), P(x * 0.7, 0.28, 1.35), 0.28 * U, 0.18 * U, "body", 0.12)
        b.box(f"inlet{sd}", tuple(P(x, 0.51, -0.47)), (0.2 * U, 0.13 * U, 0.05 * U), "inlet")
        b.box(f"undercut{sd}", tuple(P(x * 0.96, 0.2, 0.0)), (0.2 * U, 0.16 * U, 0.7 * U), "carbon")
        mx = sd * (tub_half + 0.16)
        b.box(f"mirror{sd}", tuple(P(mx, 0.7, -0.4)), (0.16 * U, 0.07 * U, 0.06 * U), "carbon")
        limb(b, f"mirror_stalk{sd}", P(sd * (tub_half + 0.02), RIM_Y, -0.36), P(mx, 0.68, -0.4), 1, 1, "carbon")

    # ---- airbox behind the helmet, engine cover, crash structure ------------------------------------------------------
    oseg(b, "airbox", P(0, RIM_Y, AIRBOX_Z), P(0, AIRBOX_TOP - 0.07, AIRBOX_Z + 0.02), 0.28 * U, 0.3 * U, "body", 0.3,
         extra=2)
    b.box("airbox_inlet", tuple(P(0, AIRBOX_TOP - 0.16, AIRBOX_Z - 0.15)), (0.16 * U, 0.12 * U, 0.6), "inlet")
    b.box("roll_hoop_cap", tuple(P(0, AIRBOX_TOP - 0.02, AIRBOX_Z + 0.03)), (0.2 * U, 0.05 * U, 0.3 * U), "carbon")
    oseg(b, "cover1", P(0, AIRBOX_TOP - 0.17, AIRBOX_Z + 0.14), P(0, 0.58, 1.2), 0.36 * U, 0.34 * U, "body", 0.14,
         extra=1)
    oseg(b, "cover2", P(0, 0.58, 1.15), P(0, 0.40, COVER_END), 0.22 * U, 0.24 * U, "body", 0.14, extra=1)
    b.box("crash", tuple(P(0, 0.36, COVER_END + 0.25)), (0.16 * U, 0.14 * U, 0.5 * U), "carbon")
    b.box("rain_light", tuple(P(0, 0.34, COVER_END + 0.51)), (0.1 * U, 0.06 * U, 0.6), "light")
    oseg(b, "gearbox", P(0, 0.32, ZR - 0.6), P(0, 0.32, COVER_END), 0.22 * U, 0.22 * U, "carbon", 0.3)

    # ---- halo: the hoop wide of the helmet, below the eye; the pillar on the dash ------------------------------------
    hw = COCK_IN - 0.04
    pts = [(0, HALO_Y, -0.52), (hw * 0.62, HALO_Y, -0.45), (hw, HALO_Y - 0.01, -0.22), (hw + 0.01, HALO_Y - 0.04, 0.05),
           (hw + 0.02, RIM_Y, 0.24)]
    limb(b, "halo_pillar", P(0, 0.5, COCK_Z0 - 0.16), P(0, HALO_Y, -0.53), 1.5, 1.3, "halo", extra=1)
    for sd in (-1, 1):
        for i in range(len(pts) - 1):
            a_, b_ = pts[i], pts[i + 1]
            limb(b, f"halo{sd}{i}", P(sd * a_[0], a_[1], a_[2]), P(sd * b_[0], b_[1], b_[2]), 1.5, 1.5, "halo",
                 side=(0, 1, 0), extra=1)

    # ---- rear wing: flap flat in straight-line mode -----------------------------------------------------------------
    rw = g.group("rear_wing", tuple(P(0, 0.8, RW_Z)))
    for sd in (-1, 1):
        ep_h = RW_TOP - 0.4
        fbox(rw, f"rw_end{sd}", P(sd * RW_HALF, 0.4 + ep_h / 2, RW_Z + 0.02), (0, 0, 1), (0, 1, 0),
             (0.58 * U, ep_h * U, T), "wing")
        fbox(rw, f"rw_end_top{sd}", P(sd * RW_HALF, RW_TOP - 0.02, RW_Z - 0.15), (0, 0.6, 1), (0, 1, -0.6),
             (0.25 * U, 0.06 * U, T), "wing")
    plate(rw, "rw_main", -RW_HALF, RW_HALF, RW_TOP - 0.2, RW_Z + 0.02, 0.32, 8, "wing", T)
    plate(rw, "rw_flap", -RW_HALF, RW_HALF, RW_TOP - 0.08, RW_Z + 0.18, 0.2, 6 if drive else 38, "wing", T)
    limb(rw, "rw_pylon", P(0, 0.42, COVER_END + 0.1), P(0, RW_TOP - 0.24, RW_Z), T, 2.5, "carbon")

    # ---- wheels and suspension ---------------------------------------------------------------------------------------
    st = (LOCK if drive else 0.0) if steer is None else steer
    wh = g.group("wheels", (0, 0, 0))
    for sd in (-1, 1):
        wheel(wh, f"wheel_f{sd}", P(sd * TRACK_F, rf, ZF), TW_F, DIA_F, st)
        wheel(wh, f"wheel_r{sd}", P(sd * TRACK_R, rr, ZR), TW_R, DIA_R, 0.0)
        upf = P(sd * (TRACK_F - TW_F / 2 - 0.04), rf, ZF)
        for lvl, y in (("lo", rf - 0.14), ("up", rf + 0.1)):
            for dz in (-0.2, 0.22):
                limb(b, f"wb_f_{lvl}{sd}{dz}", P(sd * 0.14, y + 0.05, ZF + dz), upf + (0, (y - rf) * U, 0), 1, 1,
                     "susp")
        limb(b, f"push_f{sd}", upf + (0, -0.12 * U, 0), P(sd * 0.14, 0.5, ZF + 0.12), 1, 1, "susp")
        upr = P(sd * (TRACK_R - TW_R / 2 - 0.04), rr, ZR)
        for lvl, y in (("lo", rr - 0.14), ("up", rr + 0.12)):
            for dz in (-0.25, 0.1):
                limb(b, f"wb_r_{lvl}{sd}{dz}", P(sd * 0.12, y, ZR + dz), upr + (0, (y - rr) * U, 0), 1, 1, "susp")

    if drive:
        r = g.group("rider", (0, 0, 0))
        rider(r, HIPS)
        if first_person:                                     # your own head isn't drawn in first person
            for c in [c for c in m.cubes if c.name == "r_head"]:
                m.cubes.remove(c)
                r.children.remove(c)
    return P(0, 0.7, -0.1)


# ==== the clip check =====================================================================================================

def _inside(cube, pts, shrink=0.05):
    c = cube.corners()
    o, ax, ay, az = c[0], c[4] - c[0], c[2] - c[0], c[1] - c[0]
    res = np.ones(len(pts), bool)
    for a in (ax, ay, az):
        L = np.linalg.norm(a)
        if L < 1e-6:
            return np.zeros(len(pts), bool)
        t = (pts - o) @ a / L
        res &= (t > shrink) & (t < L - shrink)
    return res


def _surface(cube, step=0.5):
    """Points on a cube's faces, about step apart."""
    c = cube.corners()
    o, ax, ay, az = c[0], c[4] - c[0], c[2] - c[0], c[1] - c[0]
    out = []
    for (u, v, w) in ((ax, ay, az), (ay, az, ax), (az, ax, ay)):
        nu = max(2, int(np.linalg.norm(u) / step) + 1)
        nv = max(2, int(np.linalg.norm(v) / step) + 1)
        for i in np.linspace(0, 1, nu):
            for j in np.linspace(0, 1, nv):
                for k in (0.0, 1.0):
                    out.append(o + u * i + v * j + w * k)
    return np.array(out)


def check():
    """Rider and steering clearances; returns lines for the README."""
    lines = []
    m = Model("racer_check")
    build(m, "drive")
    car = [c for c in m.cubes if not c.name.startswith("r_")]
    in_open = lambda p: ((np.abs(p[:, 0]) < COCK_IN * U) & (p[:, 2] > COCK_Z0 * U) & (p[:, 2] < COCK_Z1 * U))
    bad_out, bad_head, total = 0, 0, 0
    for c in [c for c in m.cubes if c.name.startswith("r_")]:
        pts = _surface(c)
        total += len(pts)
        hidden = np.zeros(len(pts), bool)
        for k in car:
            hidden |= _inside(k, pts)
        if c.name == "r_head":
            bad_head += int(hidden.sum())
        else:
            bad_out += int((~hidden & ~in_open(pts)).sum())
    lines.append(f"rider: {bad_out} of {total} surface points poke out of the body outside the cockpit opening; "
                 f"{bad_head} head points inside the car")
    for lock in (-LOCK, LOCK):
        m = Model("racer_lock")
        build(m, "park", steer=lock)
        tyres = [c for c in m.cubes if c.name.startswith("wheel_f") and "_tyre" in c.name]
        others = [c for c in m.cubes if not c.name.startswith("wheel_") and not c.name.startswith(("wb_f", "push_f"))]
        hits = set()
        for t_ in tyres:
            pts = _surface(t_, 0.6)
            for k in others:
                if _inside(k, pts).any():
                    hits.add(k.name)
        lines.append(f"front tyres at {lock:+.0f} degrees lock touch: {', '.join(sorted(hits)) or 'nothing'}")
    lo, hi = m.bounds()
    lines.append("size (blocks, w x h x l): " + " x ".join(f"{float(v) / 16:.2f}" for v in (hi - lo)[[0, 1, 2]]))
    lines.append(f"eye {EYE[1] / U:.2f} car-m up, hoop {HALO_Y:.2f}: the hoop is {(EYE[1] - HALO_Y * U):.1f} units "
                 f"below the eye")
    return lines


# ==== render =============================================================================================================

LABELS = {"hero": "three-quarter", "sil_side": "side, silhouette", "sil_front": "front, silhouette",
          "sil_top": "top, silhouette (full lock)", "rear": "three-quarter rear", "low": "a player's eye",
          "cockpit": "the cockpit", "fp": "first person (fov 70)"}


def views(focus, drive, quick):
    vs = [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 38, "height": 2.6, "dist": 7.2, "target_z": 0.6},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "sil_front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    ]
    if quick:
        return vs
    vs += [
        {"name": "sil_top", "mode": "silhouette", "camera": "ortho_top", "player": False},
        {"name": "rear", "mode": "flat", "camera": "persp", "yaw": 145, "height": 2.4, "dist": 8.0, "target_z": 0.6,
         "player": False},
        {"name": "low", "mode": "clay", "camera": "persp", "yaw": -55, "height": 1.62, "dist": 8.0, "target_z": 0.5,
         "player": False},
        {"name": "cockpit", "mode": "flat", "camera": "persp", "yaw": 30, "height": 1.6, "dist": 3.0, "lens": 38,
         "target": [float(v) for v in focus], "player": False},
    ]
    return vs


def fp_view():
    eye = [float(v) for v in EYE]
    return {"name": "fp", "mode": "flat", "camera": "persp", "lens": 20, "eye": eye,
            "look": [eye[0], eye[1] - 6, eye[2] - 100], "player": False}


def main(args):
    quick = "quick" in args
    v2.PALETTE.update(rc.PALETTE)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for pose in ("park",) if quick else ("park", "drive"):
        m = Model(f"racer_B2_{pose}")
        focus = build(m, pose)
        d = OUT / pose
        if d.exists():
            shutil.rmtree(d)
        vs = views(focus, pose == "drive", quick)
        v2.run_blender(m.render_json(v2.PALETTE), d, vs)
        names = [v["name"] for v in vs]
        if pose == "drive" and not quick:
            mf = Model("racer_B2_fp")
            build(mf, pose, first_person=True)
            v2.run_blender(mf.render_json(v2.PALETTE), d / "fp", [fp_view()])
            shutil.move(str(d / "fp" / "fp.png"), str(d / "fp.png"))
            shutil.rmtree(d / "fp")
            names.append("fp")
        print(pose, m.stats())
        rows.append((pose, names))
    tw, th, pad, top = 400, 310, 10, 56
    ncol = max(len(r[1]) for r in rows)
    img = Image.new("RGB", (pad + ncol * (tw + pad), top + len(rows) * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "F1 racer, session 1 take 2: B, Active Aero, at 1.4x", font=sheet._font(26), fill=sheet.INK)
    for r, (pose, names) in enumerate(rows):
        for c, name in enumerate(names):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            img.paste(sheet._tile(OUT / pose / f"{name}.png", tw, th), (x, y))
            label = "parked" if pose == "park" else "driving (full lock, flaps open)"
            dr.text((x, y + th + 5), f"{label}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / f"sheet{'_quick' if quick else ''}.png")
    for line in check():
        print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
