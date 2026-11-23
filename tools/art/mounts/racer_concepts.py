"""F1 racer mount, session 1: three takes on a modern Formula 1 car as cuboid blockouts.

A rideable car in the same family as the Subawu (a model worn by a carrier mob, BetterModel seats, rolling wheels),
but built here in code like the bosses so its proportions can be measured and iterated. No team's car or livery is
copied: the shape follows the generic rules every modern car shares (halo, airbox, sidepods, ground-effect floor,
multi-element wings, exposed wheels on wishbones); colour stays neutral until the livery session.

- A, Ground Effect (the 2022-25 cars): long and low, 5.6 blocks; wheel covers, winglets over the front tyres, a full
  width four-element front wing, downwash sidepods sloping to the floor, a shark fin and a beam wing.
- B, Active Aero (the 2026 cars): shorter and narrower (wheelbase 3.4), narrower front tyres, no covers, no beam wing,
  slim sidepods with high inlets; front and rear wing flaps that open flat on the straights (the driving row): an
  animation the car can actually do in game.
- C, Arcade: the same car read for Minecraft at 30 blocks: a shorter wheelbase, big tyres, thick wings, chunky
  sidepods and airbox, the halo as one bold bar. Toy-like, the Subawu's spirit.

Both rows hold the same car: parked (empty), then driving (a seated player in vanilla's riding pose, front wheels
steered, B's flaps open). The rider's hips sit 1 unit above the ground, so his helmet sits in the halo like a real
driver's while his legs run inside the tub.

Model units: 16 = one block = one metre, y up, the car faces -z, its right side is +x.
Run from the repository root: python tools/art/mounts/racer_concepts.py [A] [B] [C] [quick]
"""
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.monarch_s1 import octo  # noqa: E402
from bosses.heartwood_s1 import _n  # noqa: E402
from bosses.dread_concepts import fbox, limb, oseg  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s1_concepts"
U = 16.0                                    # units per metre
PALETTE = {
    "body": (206, 206, 212), "body_dark": (150, 150, 158), "carbon": (52, 52, 58), "wing": (70, 70, 78),
    "tyre": (30, 30, 34), "rim": (104, 104, 112), "cover": (64, 64, 72), "halo": (40, 40, 46),
    "inlet": (14, 14, 18), "glass": (120, 150, 170), "light": (220, 40, 40), "susp": (36, 36, 40),
    "rider": (96, 126, 170), "rider_head": (200, 160, 120), "helmet": (240, 200, 60),
}
PARK, DRIVE = "park", "drive"


def P(x, y, z):
    return np.array([x, y, z], float) * U


# ==== the car, from a spec ===============================================================================================

SPECS = {
    "A": dict(title="Ground Effect", wb=3.6, track_f=0.80, track_r=0.78, dia_f=0.72, dia_r=0.72, tw_f=0.30, tw_r=0.40,
              covers=True, winglets=True, fw_half=0.95, fw_elems=4, fw_z=-2.45, nose_tip=-2.55, sidepod="downwash",
              fin=True, beam=True, rw_half=0.50, rw_top=0.96, rw_z=2.2, t=1.0, flaps=False, halo_t=1.0,
              airbox=(0.30, 1.0), cover_end=1.95, floor_half=0.78),
    "B": dict(title="Active Aero", wb=3.4, track_f=0.76, track_r=0.75, dia_f=0.70, dia_r=0.71, tw_f=0.27, tw_r=0.37,
              covers=False, winglets=False, fw_half=0.86, fw_elems=3, fw_z=-2.3, nose_tip=-2.42, sidepod="slim",
              fin=False, beam=False, rw_half=0.48, rw_top=0.95, rw_z=2.05, t=1.0, flaps=True, halo_t=1.0,
              airbox=(0.28, 0.98), cover_end=1.8, floor_half=0.72),
    "C": dict(title="Arcade", wb=2.9, track_f=0.86, track_r=0.86, dia_f=0.90, dia_r=0.96, tw_f=0.42, tw_r=0.50,
              covers=False, winglets=False, fw_half=0.95, fw_elems=2, fw_z=-2.05, nose_tip=-2.12, sidepod="chunky",
              fin=False, beam=False, rw_half=0.56, rw_top=1.12, rw_z=1.85, t=2.0, flaps=False, halo_t=2.0,
              airbox=(0.42, 1.1), cover_end=1.6, floor_half=0.80),
}


def plate(g, name, x0, x1, y, z, chord, ang, mat, t=1.0):
    """A wing element in metres: spans x0..x1 at height y, its chord's middle at z, pitched ang degrees (trailing
    edge up). t: thickness in units."""
    a = math.radians(ang)
    return fbox(g, name, P((x0 + x1) / 2, y, z), (1, 0, 0), (0, math.sin(a), math.cos(a)),
                ((x1 - x0) * U, chord * U, t), mat)


def disc(g, name, c, width, dia, mat, sides=16):
    """A regular polygon along x: sides/2 bars across the flats, each a step apart; together they fill it."""
    n = sides // 2
    bar = dia * math.tan(math.pi / sides)
    for i in range(n):
        g.box(f"{name}{i}", tuple(c), (width, dia, bar + 0.02), mat, rotation=(180.0 * i / n, 0, 0))


def wheel(g, name, c, width, dia, steer=0.0, cover=False, arcade=False):
    """A sixteen-sided tyre, an octagonal rim showing on both faces (or a flat cover), a hub nut."""
    c = np.array(c, float)
    w, d = width * U, dia * U
    o = g.group(name, tuple(c), (0, steer, 0))
    disc(o, name + "_tyre", c, w, d, "tyre", 16)
    rd = d * (0.66 if arcade else 0.64)
    disc(o, name + "_rim", c, w + 0.3, rd, "cover" if cover else "rim", 8)
    if not cover:
        disc(o, name + "_hub", c, w + 0.6, rd * 0.36, "light" if arcade else "carbon", 8)
    return o


def rider(g, hips):
    """A player in vanilla's riding pose (legs 81 degrees forward and 18 out, arms 36 forward), 0.9 units a pixel."""
    px = 0.9
    h = np.array(hips, float)
    fbox(g, "r_body", h + (0, 6 * px, 0), (1, 0, 0), (0, 1, 0), (8 * px, 12 * px, 4 * px), "rider")
    fbox(g, "r_head", h + (0, 16 * px, 0), (1, 0, 0), (0, 1, 0), (8 * px, 8 * px, 8 * px), "helmet")
    for s in (-1, 1):
        a = math.radians(18)
        dl = _n(np.array([s * math.sin(a) * 0.98, -0.16, -math.cos(a)]))
        p = h + (s * 2 * px, 0, 0)
        limb(g, f"r_leg{s}", p, p + dl * 12 * px, 4 * px, 4 * px, "rider")
        sh = h + (s * 6 * px, 10 * px, 0)
        da = np.array([0, -math.cos(math.radians(36)), -math.sin(math.radians(36))])
        limb(g, f"r_arm{s}", sh + (0, 2 * px, 0), sh + da * 10 * px, 4 * px, 4 * px, "rider")


def build(m, take, pose):
    s = SPECS[take]
    g = m.group("racer", (0, 0, 0))
    drive = pose == DRIVE
    arcade = take == "C"
    t = s["t"]
    zf, zr = -s["wb"] / 2, s["wb"] / 2                     # the axles
    rf, rr = s["dia_f"] / 2, s["dia_r"] / 2

    # ---- floor: plank, a wide middle, tapering ends, edge lips, the diffuser ramping up at the back -----------------
    fh = s["floor_half"]
    fl = g.group("floor", (0, 0, 0))
    y0 = 0.035
    f0, f1 = -0.78, zr - 0.45                                # the floor's leading edge and its end
    fl.box("floor_mid", tuple(P(0, y0, (f0 + 0.3 + f1) / 2)), (2 * fh * U, t, (f1 - f0 - 0.3) * U), "carbon")
    fl.box("floor_nose", tuple(P(0, y0, f0 + 0.15)), (2 * fh * 0.7 * U, t, 0.3 * U), "carbon")
    for sd in (-1, 1):
        fl.box(f"edge{sd}", tuple(P(sd * (fh - 0.02), y0 + 0.04, (f0 + 0.3 + f1) / 2)), (t, 0.08 * U,
               (f1 - f0 - 0.3) * U), "carbon")
    plate(fl, "diffuser", -fh * 0.62, fh * 0.62, 0.15, zr + 0.05, 0.75, -16, "carbon", t)
    for i, x in enumerate((-0.32, -0.12, 0.12, 0.32)):
        fl.box(f"strake{i}", tuple(P(x * fh / 0.78, 0.15, zr + 0.05)), (t, 0.2 * U, 0.6 * U), "carbon")
    fl.box("plank", tuple(P(0, 0.01, -0.1 + (zr - 0.45) / 2 - 0.3)), (0.3 * U, 0.6, (zr - 0.45 + 0.6) * U), "body_dark")

    # ---- the tub: footwell, cockpit walls, seat bulkhead -------------------------------------------------------------
    b = g.group("body", (0, 0, 0))
    tub_w = 0.56 if arcade else 0.50
    oseg(b, "footwell", P(0, 0.34, zf + 0.35), P(0, 0.40, -0.55), tub_w * 0.78 * U, 0.42 * U, "body", 0.3, extra=1)
    cock_z0, cock_z1 = -0.62, 0.22
    for sd in (-1, 1):
        fbox(b, f"cockpit_wall{sd}", P(sd * (tub_w / 2 - 0.05), 0.36, (cock_z0 + cock_z1) / 2), (1, 0, 0), (0, 1, 0),
             (0.14 * U, 0.5 * U, (cock_z1 - cock_z0) * U), "body")
        fbox(b, f"cockpit_rim{sd}", P(sd * (tub_w / 2 - 0.09), 0.62, (cock_z0 + cock_z1) / 2), (1, 0, 0), (0, 1, 0),
             (0.08 * U, 0.03 * U + 0.5, (cock_z1 - cock_z0) * U), "carbon")
    b.box("cockpit_floor", tuple(P(0, 0.12, -0.2)), ((tub_w - 0.08) * U, 0.16 * U, 0.9 * U), "carbon")
    b.box("cockpit_front", tuple(P(0, 0.48, cock_z0 - 0.02)), (tub_w * 0.8 * U, 0.2 * U, 0.12 * U), "body")
    b.box("seat_back", tuple(P(0, 0.42, cock_z1 + 0.06)), (tub_w * U, 0.6 * U, 0.16 * U), "body")
    b.box("wheel_col", tuple(P(0, 0.5, -0.5)), (0.22 * U, 0.12 * U, 0.05 * U + 0.5), "carbon")     # steering wheel

    # ---- nose: two tapering pieces down to the wing ------------------------------------------------------------------
    nose_root = P(0, 0.40, zf + 0.35)
    mid = P(0, 0.30, (zf + 0.35 + s["nose_tip"]) / 2 + 0.05)
    tip = P(0, 0.17 if not arcade else 0.22, s["nose_tip"])
    oseg(b, "nose1", nose_root, mid, tub_w * 0.62 * U, 0.3 * U, "body", 0.32, extra=1)
    oseg(b, "nose2", mid, tip, tub_w * 0.44 * U, 0.2 * U, "body", 0.35, extra=1)

    # ---- front wing: a raised neutral middle, outboard elements stepping up and back, endplates ---------------------
    fw = g.group("front_wing", tuple(P(0, 0.1, s["fw_z"])))
    half = s["fw_half"]
    neutral = 0.24 if not arcade else 0.2
    elems = [(0.08, 0.0, 0.30, 3), (0.15, 0.2, 0.2, 18), (0.24, 0.32, 0.16, 36), (0.34, 0.41, 0.12, 54)]
    if arcade:
        elems = [(0.12, 0.0, 0.34, 6), (0.23, 0.24, 0.26, 26)]
    for i, (y, dz, ch, ang) in enumerate(elems[:s["fw_elems"]]):
        open_ = drive and s["flaps"] and i > 0
        a = ang * (0.25 if open_ else 1.0)
        z = s["fw_z"] + dz
        for sd in (-1, 1):
            x0, x1 = sorted((sd * neutral, sd * (half - 0.03)))
            plate(fw, f"fw{i}{sd}", x0, x1, y, z, ch, a, "wing", t)
        if i == 0:
            plate(fw, "fw_neutral", -neutral, neutral, y + 0.03, z, ch, 2, "wing", t)
    for sd in (-1, 1):
        ep_len = 0.58 if not arcade else 0.5
        fw.box(f"fw_end{sd}", tuple(P(sd * half, 0.16, s["fw_z"] + 0.2)), (t, 0.26 * U, ep_len * U), "wing")
        fw.box(f"fw_foot{sd}", tuple(P(sd * (half - 0.05), 0.04, s["fw_z"] + 0.18)), (0.1 * U, t, ep_len * U), "wing")
    for sd in (-1, 1):                                       # the nose pylons onto the wing
        limb(b, f"pylon{sd}", P(sd * 0.06, 0.2, s["nose_tip"] + 0.25), P(sd * 0.07, 0.1, s["nose_tip"] + 0.2), 1, 3,
             "carbon")

    # ---- sidepods -------------------------------------------------------------------------------------------------
    for sd in (-1, 1):
        x = sd * (tub_w / 2 + 0.2)
        if s["sidepod"] == "downwash":
            oseg(b, f"pod{sd}", P(x * 1.02, 0.44, -0.4), P(x, 0.44, 0.35), 0.44 * U, 0.3 * U, "body", 0.22)
            oseg(b, f"ramp{sd}", P(x * 0.98, 0.42, 0.3), P(x * 0.72, 0.2, 1.4), 0.38 * U, 0.2 * U, "body", 0.22)
            b.box(f"inlet{sd}", tuple(P(x * 1.04, 0.52, -0.52)), (0.26 * U, 0.1 * U, 0.06 * U), "inlet")
            b.box(f"undercut{sd}", tuple(P(x, 0.17, -0.1)), (0.3 * U, 0.12 * U, 0.6 * U), "carbon")
        elif s["sidepod"] == "slim":
            oseg(b, f"pod{sd}", P(x * 0.94, 0.47, -0.3), P(x * 0.9, 0.44, 0.25), 0.34 * U, 0.24 * U, "body", 0.22)
            oseg(b, f"ramp{sd}", P(x * 0.9, 0.44, 0.2), P(x * 0.62, 0.28, 1.3), 0.3 * U, 0.18 * U, "body", 0.22)
            b.box(f"inlet{sd}", tuple(P(x * 0.95, 0.53, -0.47)), (0.22 * U, 0.14 * U, 0.06 * U), "inlet")
            b.box(f"undercut{sd}", tuple(P(x * 0.95, 0.2, 0.0)), (0.22 * U, 0.16 * U, 0.7 * U), "carbon")
        else:
            oseg(b, f"pod{sd}", P(x * 1.05, 0.38, -0.4), P(x * 1.0, 0.36, 0.9), 0.42 * U, 0.46 * U, "body", 0.3)
            b.box(f"inlet{sd}", tuple(P(x * 1.05, 0.42, -0.62)), (0.34 * U, 0.24 * U, 0.06 * U), "inlet")
        # mirrors on stalks
        mx = sd * (tub_w / 2 + 0.17)
        b.box(f"mirror{sd}", tuple(P(mx, 0.7, -0.42)), (0.16 * U, 0.07 * U + (1 if arcade else 0), 0.06 * U), "carbon")
        limb(b, f"mirror_stalk{sd}", P(mx * 0.75, 0.6, -0.36), P(mx, 0.68, -0.42), 1, 1, "carbon")

    # ---- airbox, engine cover, fin ----------------------------------------------------------------------------------
    aw, atop = s["airbox"]
    oseg(b, "airbox", P(0, 0.62, 0.34), P(0, atop - 0.07, 0.36), aw * U, 0.3 * U, "body", 0.3, extra=2)
    b.box("airbox_inlet", tuple(P(0, atop - 0.16, 0.19)), (aw * 0.55 * U, 0.12 * U, 0.04 * U + 0.4), "inlet")
    b.box("roll_hoop_cap", tuple(P(0, atop - 0.02, 0.38)), (aw * 0.7 * U, 0.05 * U, 0.3 * U), "carbon")
    ce = s["cover_end"]
    oseg(b, "cover1", P(0, atop - 0.17, 0.5), P(0, 0.58, 1.15), aw * 1.25 * U, 0.34 * U, "body", 0.3, extra=1)
    oseg(b, "cover2", P(0, 0.58, 1.1), P(0, 0.40, ce), aw * 0.75 * U, 0.24 * U, "body", 0.3, extra=1)
    if s["fin"]:
        fin = [(0.55, atop - 0.02), (1.2, atop - 0.12), (1.8, 0.78)]
        for i in range(2):
            (z0, y0_), (z1, y1) = fin[i], fin[i + 1]
            fbox(b, f"fin{i}", P(0, (y0_ + y1) / 2 - 0.08, (z0 + z1) / 2), (0, 0, 1), (0, 1, 0),
                 ((z1 - z0) * U + 0.5, 0.2 * U, t), "body")
    b.box("crash", tuple(P(0, 0.36, ce + 0.25)), (0.16 * U, 0.14 * U, 0.5 * U), "carbon")
    b.box("rain_light", tuple(P(0, 0.34, ce + 0.51)), (0.1 * U, 0.06 * U, 0.6), "light")

    # ---- halo: a centre pillar and a hoop round the cockpit ----------------------------------------------------------
    ht = s["halo_t"]
    hy = 0.86 if not arcade else 0.9
    pts = [(0, hy, -0.47), (0.17, hy, -0.4), (0.25, hy - 0.01, -0.2), (0.26, hy - 0.04, 0.02), (0.26, 0.6, 0.2)]
    limb(b, "halo_pillar", P(0, 0.56, -0.62), P(0, hy, -0.48), 1.2 * ht, 1.0 * ht, "halo", extra=1)
    for sd in (-1, 1):
        for i in range(len(pts) - 1):
            a_, b_ = pts[i], pts[i + 1]
            limb(b, f"halo{sd}{i}", P(sd * a_[0], a_[1], a_[2]), P(sd * b_[0], b_[1], b_[2]), 1.2 * ht, 1.2 * ht,
                 "halo", side=(0, 1, 0), extra=1)

    # ---- rear wing: endplates, main plane and flap (open while driving on B), beam wing, a centre pylon ------------
    rw = g.group("rear_wing", tuple(P(0, 0.8, s["rw_z"])))
    rh, rz, top = s["rw_half"], s["rw_z"], s["rw_top"]
    for sd in (-1, 1):
        ep_h = top - 0.4
        fbox(rw, f"rw_end{sd}", P(sd * rh, 0.4 + ep_h / 2, rz + 0.02), (0, 0, 1), (0, 1, 0),
             (0.58 * U, ep_h * U, t), "wing")
        if not arcade:
            fbox(rw, f"rw_end_top{sd}", P(sd * rh, top - 0.02, rz - 0.15), (0, 0.6, 1), (0, 1, -0.6),
                 (0.25 * U, 0.06 * U, t), "wing")
    plate(rw, "rw_main", -rh, rh, top - 0.2, rz + 0.02, 0.32 if not arcade else 0.36, 8, "wing", t)
    flap_ang = 6 if (drive and s["flaps"]) else 38
    plate(rw, "rw_flap", -rh, rh, top - 0.08, rz + 0.18, 0.2 if not arcade else 0.24, flap_ang, "wing", t)
    if s["beam"]:
        plate(rw, "beam1", -rh + 0.02, rh - 0.02, 0.38, rz + 0.08, 0.16, 6, "wing", t)
        plate(rw, "beam2", -rh + 0.02, rh - 0.02, 0.45, rz + 0.2, 0.12, 24, "wing", t)
    limb(rw, "rw_pylon", P(0, 0.42, ce + 0.1), P(0, top - 0.24, rz), 1.0 * t, 2.5, "carbon", side=(1, 0, 0))

    # ---- wheels and suspension ---------------------------------------------------------------------------------------
    steer = 14.0 if drive else 0.0
    wh = g.group("wheels", (0, 0, 0))
    for sd in (-1, 1):
        cf = P(sd * s["track_f"], rf, zf)
        cr = P(sd * s["track_r"], rr, zr)
        wheel(wh, f"wheel_f{sd}", cf, s["tw_f"], s["dia_f"], steer, s["covers"], arcade)
        wheel(wh, f"wheel_r{sd}", cr, s["tw_r"], s["dia_r"], 0.0, s["covers"], arcade)
        # front: wishbones from the tub to the upright, a pushrod
        upf = P(sd * (s["track_f"] - s["tw_f"] / 2 - 0.04), rf, zf)
        for lvl, y in (("lo", rf - 0.14), ("up", rf + 0.1)):
            for dz in (-0.2, 0.22):
                limb(b, f"wb_f_{lvl}{sd}{dz}", P(sd * tub_w * 0.32, y + 0.05, zf + dz),
                     upf + (0, (y - rf) * U, 0), 1, 1, "susp")
        limb(b, f"push_f{sd}", upf + (0, -0.12 * U, 0), P(sd * tub_w * 0.3, 0.52, zf + 0.12), 1, 1, "susp")
        # rear: from the gearbox
        upr = P(sd * (s["track_r"] - s["tw_r"] / 2 - 0.04), rr, zr)
        for lvl, y in (("lo", rr - 0.14), ("up", rr + 0.12)):
            for dz in (-0.25, 0.1):
                limb(b, f"wb_r_{lvl}{sd}{dz}", P(sd * 0.12, y, zr + dz), upr + (0, (y - rr) * U, 0), 1, 1, "susp")
        if s["covers"]:                                      # A: brake-duct winglets over the front tyres
            fbox(wh, f"winglet{sd}", cf + (0, (rf + 0.03) * U, 0.1 * U), (1, 0, 0), (0, 0.35, 1),
                 (s["tw_f"] * 0.8 * U, 0.16 * U, 1), "wing")
            limb(wh, f"winglet_post{sd}", cf + (-sd * s["tw_f"] * 0.4 * U, rf * U * 0.3, 0),
                 cf + (-sd * s["tw_f"] * 0.4 * U, (rf + 0.03) * U, 0.1 * U), 1, 1, "wing")
    # the gearbox under the cover
    oseg(b, "gearbox", P(0, 0.32, zr - 0.6), P(0, 0.32, ce), 0.22 * U, 0.22 * U, "carbon", 0.3)

    if drive:
        rider(g, P(0, 0.06, -0.06))
    return P(0, 0.7, -0.2)                                   # the cockpit, for the close-up


# ==== render ===========================================================================================================

LABELS = {"hero": "three-quarter", "sil_side": "side, silhouette", "sil_front": "front, silhouette",
          "sil_top": "top, silhouette", "rear": "three-quarter rear", "low": "a player's eye", "cockpit": "the cockpit"}
POSE_NAMES = {PARK: "parked", DRIVE: "driving (rider, steer, flaps)"}


def views(m, focus, quick):
    vs = [
        {"name": "hero", "mode": "flat", "camera": "persp", "yaw": 38, "height": 2.0, "dist": 5.4, "target_z": 0.45},
        {"name": "sil_side", "mode": "silhouette", "camera": "ortho_side", "player": False},
        {"name": "sil_front", "mode": "silhouette", "camera": "ortho_front", "player": False},
    ]
    if quick:
        return vs
    return vs + [
        {"name": "sil_top", "mode": "silhouette", "camera": "ortho_top", "player": False},
        {"name": "rear", "mode": "flat", "camera": "persp", "yaw": 145, "height": 2.0, "dist": 6.8, "target_z": 0.45,
         "player": False},
        {"name": "low", "mode": "clay", "camera": "persp", "yaw": -55, "height": 1.62, "dist": 6.5, "target_z": 0.4,
         "player": False},
        {"name": "cockpit", "mode": "flat", "camera": "persp", "yaw": 25, "height": 1.5, "dist": 2.6, "lens": 38,
         "target": [float(v) for v in focus], "player": False},
    ]


def main(args):
    quick = "quick" in args
    takes = [t for t in "ABC" if t in args] or list("ABC")
    v2.PALETTE.update(PALETTE)
    for take in takes:
        title = SPECS[take]["title"]
        rows = []
        for pose in (PARK,) if quick else (PARK, DRIVE):
            m = Model(f"racer_{take}_{pose}")
            focus = build(m, take, pose)
            d = OUT / take / pose
            if d.exists():
                shutil.rmtree(d)
            vs = views(m, focus, quick)
            v2.run_blender(m.render_json(v2.PALETTE), d, vs)
            lo, hi = m.bounds()
            print(take, pose, "size (blocks)", [round(float(v) / 16, 2) for v in hi - lo], "cubes", len(m.cubes))
            rows.append((pose, [v["name"] for v in vs]))
        tw, th, pad, top = 400, 310, 10, 56
        ncol = max(len(r[1]) for r in rows)
        img = Image.new("RGB", (pad + ncol * (tw + pad), top + len(rows) * (th + 30 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"F1 racer, session 1: take {take}, {title}", font=sheet._font(26), fill=sheet.INK)
        for r, (pose, names) in enumerate(rows):
            for c, name in enumerate(names):
                x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
                img.paste(sheet._tile(OUT / take / pose / f"{name}.png", tw, th), (x, y))
                dr.text((x, y + th + 5), f"{POSE_NAMES[pose]}: {LABELS[name]}", font=sheet._font(16), fill=sheet.DIM)
        img.save(OUT / f"take_{take}{'_quick' if quick else ''}.png")
    if not quick and len(takes) == 3:
        compare()


def compare():
    tw, th, pad, top = 520, 400, 12, 60
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 34 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "F1 racer, session 1: three takes side by side", font=sheet._font(26), fill=sheet.INK)
    for c, take in enumerate("ABC"):
        for r, pose in enumerate((PARK, DRIVE)):
            x, y = pad + c * (tw + pad), top + r * (th + 34 + pad)
            img.paste(sheet._tile(OUT / take / pose / "hero.png", tw, th), (x, y))
            dr.text((x, y + th + 6), f"{take}, {SPECS[take]['title']}: {POSE_NAMES[pose]}", font=sheet._font(17),
                    fill=sheet.DIM)
    img.save(OUT / "compare.png")


if __name__ == "__main__":
    main(sys.argv[1:])
