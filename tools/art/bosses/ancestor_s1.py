"""Gallus, the Ancestor (model 1 of 4), session 1: three body plans (docs/art/bosses/gallus/ancestor/plan.md).

The chicken jockey's prehistoric ancestor, full cartoon: a feathered dinosaur with vanilla's chicken face, a caveman
baby zombie on its back.
- A, the Rex: a classic tyrant. Horizontal body over huge drumstick thighs, a giant vanilla chicken head, comically
  tiny arms, a long tail ending in a chicken's tail fan.
- B, the Pot-belly: upright and fluffy, a pot belly on stubby legs, a long neck with a small head, long arms with
  huge sickle claws and feather fringes.
- C, the Raptor: long and low, a long S-neck, folded proto-wings, the sickle toe claw raised, a stiff tail with a
  wide feather fan.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from tools/art: python bosses/ancestor_s1.py [A] [B] [C]
"""
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Model  # noqa: E402
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s2 as v2  # noqa: E402
from bosses.dread_concepts import limb  # noqa: E402
from bosses.gallus_concepts import frame, lb, sub, world, rx, ry, rz, dirv  # noqa: E402
from bosses.gallus_r1 import prism, feather  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s1_concepts"
F0 = frame((0, 0, 0))
PALETTE = {
    "feather": (238, 236, 228), "feather2": (206, 202, 192), "feather_tip": (176, 170, 160),
    "skin": (150, 128, 100), "belly": (214, 196, 160), "leg": (230, 168, 52), "claw": (64, 54, 50),
    "beak": (238, 178, 50), "wattle": (204, 40, 40), "eye": (22, 20, 24), "comb": (196, 34, 40),
    # the caveman Rider
    "zskin": (82, 130, 62), "zface": (24, 40, 20), "pelt": (204, 138, 58), "pelt_dark": (120, 74, 36),
    "bone": (230, 222, 200), "vine": (78, 120, 50),
}


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def P(g, name, a, b, w, h, mat, up=(0, 1, 0), cham=0.3):
    prism(g, name, F0, a, b, w, h, mat, up, cham)


def chain(g, name, pts, ws, hs, mat, up=(0, 1, 0), mats=None, flush=False, cham=0.3):
    """Tapering prisms through points; each segment overlaps the next a little so the joints stay closed.
    flush: the points trace the TOP line (along `up`), so the top edge runs smooth and the taper steps only show
    underneath, where the eye forgives them."""
    for k in range(len(pts) - 1):
        a, b = np.asarray(pts[k], float), np.asarray(pts[k + 1], float)
        d = b - a
        if flush:
            u = np.asarray(up, float)
            u = _n(u - _n(d) * (u @ _n(d)))
            a, b = a - u * hs[k] / 2, b - u * hs[k] / 2
        P(g, f"{name}{k}", a - d * 0.1, b + d * 0.1, ws[k], hs[k], (mats or {}).get(k, mat), up, cham)


def fan(g, name, base, dirs, L, W, mat, normal, tip="feather_tip"):
    for k, d in enumerate(dirs):
        d = _n(d)
        feather(g, f"{name}{k}", F0, base, np.asarray(base, float) + d * L, W, normal, mat, tip, thick=0.8)


def chicken_head(g, name, at, s, pitch=0.0, yaw=0.0, beak=0.0, crest=None):
    """Vanilla's chicken head at a whole scale s (one vanilla pixel = s units): the 4 x 6 x 3 box, the 4 x 2 x 2 bill
    split upper and lower, the 2 x 2 x 2 wattle, the 1 x 1 eyes. at = the bottom of the head box at its back third
    (vanilla's neck pivot). Returns the head frame."""
    Fh = frame(at, ry(yaw) @ rx(pitch), s)
    lb(g, f"{name}_head", Fh, (-2, 0, -2.5), (2, 6, 0.5), "feather")
    Fu = sub(Fh, (0, 3, -2.5), rx(beak * 0.4))
    Fl = sub(Fh, (0, 3, -2.5), rx(-beak))
    lb(g, f"{name}_bill_up", Fu, (-2, 0, -2), (2, 1, 0), "beak")
    lb(g, f"{name}_bill_lo", Fl, (-2, -1, -2), (2, 0, 0), "beak")
    lb(g, f"{name}_wattle", sub(Fh, (0, 2, -2.5), rx(-beak)), (-1, -2, -1), (1, 0, 1), "wattle")
    for sd in (-1, 1):
        lb(g, f"{name}_eye{sd}", Fh, (sd * 1.0, 4, -2.56), (sd * 2.0, 5, -2.5), "eye")
        lb(g, f"{name}_eyes{sd}", Fh, (sd * 2.0, 4, -2.2), (sd * 2.06, 5, -1.2), "eye")
    if crest:  # a cartoon tuft: planes standing on the crown, fanning back
        top = world(Fh, (0, 6, -0.6))
        R = Fh[1]
        dirs = [R @ np.array([math.sin(math.radians(a)) * 0.35, 1.0, 0.25 + 0.5 * i]) for i, a in enumerate(crest)]
        fan(g, f"{name}_crest", top, dirs, s * 3.2, s * 1.1, "feather", R @ np.array([1.0, 0, 0]))
    return Fh


def caveman(g, name, seat, R=2.2, yaw=0.0, lean=0.0):
    """The stone-age Rider: vanilla's baby zombie (head 6, torso 4 x 6 x 2, limbs 2 x 6 x 2) at scale R astride the
    seat, a pelt over one shoulder, a bone through his hair, a bone club raised in the right hand, vine reins in the left.
    Returns the left hand's point (for the reins)."""
    F = frame(seat, ry(yaw), R)
    Fu = sub(F, (0, 0.4, 0), rx(-lean))
    lb(g, f"{name}_torso", Fu, (-2, 0, -1), (2, 6, 1), "zskin")
    lb(g, f"{name}_pelt", Fu, (-2.3, -0.4, -1.3), (2.3, 4.6, 1.3), "pelt")
    for k in range(4):  # one-shoulder strap, stepping diagonally across the chest as a single slanted plate later
        lb(g, f"{name}_strap{k}", Fu, (-1.6 + k * 0.9, 4.4 + k * 0.4, -1.35), (-0.6 + k * 0.9, 5.4 + k * 0.4, 1.35), "pelt")
    Fh = sub(Fu, (0, 6, 0), rx(-8))
    lb(g, f"{name}_head", Fh, (-3, 0, -3), (3, 6, 3), "zskin")
    for sd in (-1, 1):
        lb(g, f"{name}_eye{sd}", Fh, (sd * 0.8, 2.4, -3.06), (sd * 2.2, 3.4, -3.0), "zface")
    lb(g, f"{name}_mouth", Fh, (-1.6, 0.8, -3.06), (1.6, 1.4, -3.0), "zface")
    lb(g, f"{name}_hair", Fh, (-3.2, 5.0, -3.2), (3.2, 6.8, 3.2), "pelt_dark")
    lb(g, f"{name}_topknot", Fh, (-1.0, 6.6, -0.6), (1.0, 8.4, 1.4), "pelt_dark")
    lb(g, f"{name}_hairbone", Fh, (-4.4, 7.2, 0.0), (4.4, 7.9, 0.7), "bone")
    for sd in (-1, 1):
        lb(g, f"{name}_hairknob{sd}", Fh, (sd * 4.0 - 0.7, 6.8, -0.3), (sd * 4.0 + 0.7, 8.3, 1.0), "bone")
    out = {}
    for sd, (p, ab), key in ((-1, (70, 10), "l"), (1, (165, 25), "r")):
        S = np.array([sd * 3.0, 5.2, 0])
        d = dirv(p, ab, sd)
        limb(g, f"{name}_arm{key}", world(Fu, S - d * 0.8), world(Fu, S + d * 6), 2 * R, 2 * R, "zskin", side=Fu[1][:, 0])
        out[key] = world(Fu, S + d * 6)
        out["d" + key] = Fu[1] @ d
    for sd in (-1, 1):
        H = np.array([sd * 1.0, 0.2, 0])
        d = dirv(60, 45, sd)
        limb(g, f"{name}_leg{sd}", world(F, H), world(F, H + d * 6), 2 * R, 2 * R, "zskin", side=F[1][:, 0])
    # the bone club: a shaft and a big knob, held up and back
    h, d = out["r"], _n(out["dr"] + np.array([0, 0.3, 0.5]))
    limb(g, f"{name}_club", h - d * 2, h + d * 9 * R, 1.6 * R, 1.6 * R, "bone")
    P(g, f"{name}_clubknob", h + d * 7 * R, h + d * 11 * R, 4.2 * R, 4.2 * R, "bone", up=(0, 0, 1))
    return out["l"]


def leg(g, name, hip, knee, hock, ball, thigh_w, shin_w, foot_w, toe_L, toe_w, yaw_out=14, sickle=False):
    """Hip -> knee (a drumstick thigh), knee -> hock (shin), hock -> ball (the scaly metatarsus, vanilla's leg colour),
    three forward toes splayed and a short back toe."""
    hip, knee, hock, ball = (np.asarray(p, float) for p in (hip, knee, hock, ball))
    top = hip + (hip - knee) * 0.2                    # a drumstick: full and round at the hip, narrow at the knee
    P(g, f"{name}_thigh", top, hip + (knee - hip) * 0.55, thigh_w, thigh_w * 1.15, "feather", up=(0, 0, -1), cham=0.34)
    P(g, f"{name}_thigh2", hip + (knee - hip) * 0.4, knee, thigh_w * 0.68, thigh_w * 0.8, "feather", up=(0, 0, -1),
      cham=0.34)
    chain(g, f"{name}_shin", [knee, (knee + hock) / 2, hock], [shin_w, shin_w * 0.78], [shin_w, shin_w * 0.78], "skin",
          up=(0, 0, -1))
    P(g, f"{name}_meta", hock, ball, foot_w, foot_w, "leg", up=(0, 0, -1))
    sx = 1 if ball[0] >= 0 else -1
    for k, a in enumerate((-yaw_out, 0, yaw_out)):
        d = ry(-sx * 6 + a) @ np.array([0, 0, -1.0])
        tip = ball + d * toe_L + np.array([0, -ball[1] + toe_w * 0.5, 0])
        P(g, f"{name}_toe{k}", ball + np.array([0, -ball[1] + toe_w * 0.55, 0]), tip, toe_w, toe_w * 0.8, "leg")
        claw = tip + d * toe_w * 0.9
        P(g, f"{name}_claw{k}", tip - d * 0.5, claw, toe_w * 0.7, toe_w * 0.6, "claw")
    P(g, f"{name}_heel", ball + np.array([0, -ball[1] + toe_w * 0.5, 0]), ball + np.array([0, -ball[1] + toe_w * 0.5,
      toe_L * 0.4]), toe_w * 0.8, toe_w * 0.7, "leg")
    if sickle:  # the raptor's second-toe claw, held up off the ground
        b = ball + np.array([sx * toe_w * 0.6, -ball[1] + toe_w * 1.4, -toe_w * 0.6])
        chain(g, f"{name}_sickle", [b, b + np.array([0, toe_w * 1.6, -toe_w * 1.2]), b + np.array([0, toe_w * 1.2,
              -toe_w * 2.8])], [toe_w * 0.8, toe_w * 0.55], [toe_w * 0.9, toe_w * 0.6], "claw", up=(1, 0, 0))


def tail(g, name, pts, ws, hs, fan_dirs, fan_L, fan_W, fan_normal, flush=False):
    chain(g, name, pts, ws, hs, "skin", flush=flush)
    end = np.asarray(pts[-1], float) - (np.array([0, hs[-1] / 2, 0]) if flush else 0)
    fan(g, f"{name}_fan", end, fan_dirs, fan_L, fan_W, "feather", fan_normal)


def hackle(g, name, centre, radius, n, L, W, down=0.75, back=0.25, spread=150):
    """A cape of planes round the neck's base, hanging out and down (vanilla cold chicken's ruff, grown)."""
    c = np.asarray(centre, float)
    for k in range(n):
        a = math.radians(-spread / 2 + spread * k / (n - 1))
        out = np.array([math.sin(a), 0, -math.cos(a)])
        base = c + out * radius
        d = _n(out * (1 - down) + np.array([0, -down, back]))
        feather(g, f"{name}{k}", F0, base, base + d * L, W, np.cross(d, [0, 1, 0]) if abs(d[1]) < 0.99 else out,
                "feather", "feather_tip", thick=0.8)


# ==== the takes =========================================================================================================

def take_a(g):
    """The Rex: horizontal and chunky, a giant vanilla head, drumstick thighs, tiny arms, big feet."""
    P(g, "body", (0, 86, 36), (0, 92, -26), 56, 56, "feather")
    P(g, "chest", (0, 88, -10), (0, 92, -38), 50, 52, "feather")
    P(g, "belly", (0, 70, 12), (0, 72, -26), 44, 26, "belly")
    chain(g, "neck", [(0, 116, -24), (0, 124, -36), (0, 126, -46)], [36, 32], [34, 30], "feather", flush=True)
    hackle(g, "hackle", (0, 112, -30), 17, 6, 30, 14, down=0.8)
    chicken_head(g, "head", (0, 106, -48), 6, pitch=-4, beak=24, crest=(-25, 0, 25))
    for sd in (-1, 1):  # the tiny arms
        sh, el, wr = (sd * 20, 80, -38), (sd * 22, 72, -46), (sd * 21, 70, -54)
        chain(g, f"arm{sd}", [sh, el, wr], [7, 6], [7, 6], "skin", up=(0, 0, -1))
        fan(g, f"armfan{sd}", el, [(sd * 0.3, -1, 0.5), (sd * 0.3, -1, 0.0)], 10, 5, "feather", (1, 0, 0))
        for k in (-1, 1):
            P(g, f"finger{sd}{k}", wr, np.asarray(wr) + np.array([k * 1.5, -3, -3]), 2.4, 2.4, "claw")
        leg(g, f"leg{sd}", (sd * 21, 80, 10), (sd * 24, 50, -8), (sd * 24, 22, 12), (sd * 24, 5, 2), 30, 16, 11, 22, 7)
    tail(g, "tail", [(0, 112, 34), (0, 108, 60), (0, 102, 84), (0, 100, 104), (0, 104, 122)], [40, 30, 21, 13],
         [38, 29, 20, 13], [(0, 0.9, 0.7), (0, 0.55, 1), (0.5, 0.75, 0.8), (-0.5, 0.75, 0.8), (0, 1.2, 0.2)], 30, 11,
         (1, 0, 0), flush=True)
    lb(g, "saddle", F0, (-18, 117, -16), (18, 120, 8), "pelt")
    hand = caveman(g, "rider", (0, 120, -6), R=2.4, lean=10)
    limb(g, "rein", hand, np.array([0, 124, -74]), 1.2, 1.2, "vine")
    return "the Rex"


def take_b(g):
    """The Pot-belly: upright and fluffy, a pot belly on stubby legs, a long neck and a small head, big sickle claws."""
    P(g, "body", (0, 62, 20), (0, 116, -4), 52, 50, "feather", up=(0, 0, -1))
    P(g, "belly", (0, 56, 2), (0, 90, -20), 50, 34, "belly", up=(0, 0, -1), cham=0.34)
    P(g, "rump", (0, 58, 32), (0, 80, 22), 42, 32, "feather", up=(0, 0, -1))
    hackle(g, "ruff", (0, 112, -6), 20, 7, 26, 13, down=0.7, spread=140)
    chain(g, "neck", [(0, 110, -6), (0, 126, -10), (0, 138, -18), (0, 146, -28)], [24, 20, 17], [24, 20, 17],
          "feather")
    chicken_head(g, "head", (0, 140, -30), 5, pitch=-10, beak=14, crest=(-30, 0, 30))
    for sd in (-1, 1):  # long arms, a fringe of feathers, three giant claws
        sh, el, wr = (sd * 26, 104, -8), (sd * 33, 82, -18), (sd * 31, 66, -32)
        chain(g, f"arm{sd}", [sh, el, wr], [11, 9], [11, 9], "skin", up=(0, 0, -1))
        fan(g, f"armfringe{sd}", el, [(sd * 0.4, -1, 0.7), (sd * 0.4, -1, 0.3)], 20, 9, "feather", (1, 0, 0))
        for k, a in enumerate((-16, 0, 16)):
            d = ry(a) @ np.array([0, -0.55, -1.0])
            chain(g, f"claw{sd}{k}", [wr, np.asarray(wr) + _n(d) * 14, np.asarray(wr) + _n(d) * 24 + np.array([0, -8, 4])],
                  [4.5, 3], [5.5, 3.5], "claw", up=(1, 0, 0))
        leg(g, f"leg{sd}", (sd * 20, 64, 8), (sd * 23, 40, -6), (sd * 23, 18, 8), (sd * 23, 5, 0), 32, 17, 11, 20, 7)
    tail(g, "tail", [(0, 64, 34), (0, 62, 50), (0, 66, 62)], [24, 15], [24, 15],
         [(0, 1.4, 0.4), (0.5, 1.2, 0.6), (-0.5, 1.2, 0.6), (0.3, 0.7, 1), (-0.3, 0.7, 1)], 40, 13, (1, 0, 0))
    lb(g, "saddle", F0, (-16, 116, 6), (16, 119, 22), "pelt")
    hand = caveman(g, "rider", (0, 119, 15), R=2.4, lean=-6)
    limb(g, "rein", hand, np.array([0, 160, -52]), 1.2, 1.2, "vine")
    return "the Pot-belly"


def take_c(g):
    """The Raptor: long and low, a long S-neck, folded proto-wings, a sickle claw, a stiff fanned tail."""
    P(g, "body", (0, 70, 36), (0, 76, -20), 38, 40, "feather")
    P(g, "chest", (0, 70, -4), (0, 74, -26), 36, 38, "feather")
    chain(g, "neck", [(0, 92, -18), (0, 104, -30), (0, 112, -38), (0, 114, -50)], [24, 21, 18], [22, 19, 17],
          "feather", flush=True)
    hackle(g, "hackle", (0, 88, -22), 13, 6, 22, 10, down=0.8)
    chicken_head(g, "head", (0, 104, -50), 5, pitch=-4, beak=16, crest=(-20, 0, 20))
    for sd in (-1, 1):  # folded proto-wings: arms tucked, a fan of planes along the forearm
        sh, el, wr = (sd * 17, 74, -16), (sd * 21, 66, 0), (sd * 20, 72, -12)
        chain(g, f"arm{sd}", [sh, el, wr], [8, 7], [8, 7], "skin", up=(0, 0, -1))
        fan(g, f"wing{sd}", el, [(sd * 0.25, -0.1, 1), (sd * 0.25, -0.35, 1), (sd * 0.25, -0.6, 1)], 28, 10,
            "feather", (1, 0, 0))
        leg(g, f"leg{sd}", (sd * 16, 68, 10), (sd * 18, 44, -6), (sd * 18, 20, 14), (sd * 18, 5, 2), 24, 13, 9, 18, 6,
            sickle=True)
    tail(g, "tail", [(0, 90, 38), (0, 88, 60), (0, 86, 82), (0, 86, 104)], [28, 19, 12], [27, 18, 12],
         [(0.9, 0.5, 1), (0.45, 0.6, 1.3), (0, 0.65, 1.4), (-0.45, 0.6, 1.3), (-0.9, 0.5, 1)], 32, 13, (0, 1, -0.45),
         flush=True)
    lb(g, "saddle", F0, (-14, 90, -8), (14, 93, 12), "pelt")
    hand = caveman(g, "rider", (0, 93, 2), R=2.4, lean=16)
    limb(g, "rein", hand, np.array([0, 116, -76]), 1.2, 1.2, "vine")
    return "the Raptor"


TAKES = {"A": take_a, "B": take_b, "C": take_c}

# ==== renders ===========================================================================================================

VIEWS = [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
         {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
         {"name": "q_sil", "mode": "silhouette", "camera": "persp", "yaw": 40, "height": 3.0, "dist": 18, "player": True},
         {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": 40, "height": 3.0, "dist": 18, "player": True},
         {"name": "q_flat", "mode": "flat", "camera": "persp", "yaw": -38, "height": 3.6, "dist": 18, "player": True},
         {"name": "eye", "mode": "flat", "camera": "persp", "yaw": 20, "height": 1.62, "player": False, "lens": 22}]


def build(take):
    m = Model(f"ancestor_s1_{take}")
    g = m.group("root", (0, 0, 0))
    title = TAKES[take](g)
    return m, title


def render(take):
    m, title = build(take)
    d = OUT / take
    d.mkdir(parents=True, exist_ok=True)
    job = d / "render_job.json"
    views = [dict(v, dist=11) if v["name"] == "eye" else v for v in VIEWS]
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": views,
                               "res": [800, 700], "sky": (0.16, 0.15, 0.19)}), encoding="utf-8")
    r = subprocess.run([str(v2.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_render.py"), "--", str(job)], capture_output=True, text=True)
    if r.returncode or "RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()
    size = json.loads(r.stdout.split("RENDER_DONE", 1)[1].strip().splitlines()[0])["size_blocks"]
    return title, len(m.cubes), size


def main(args):
    v2.PALETTE.update(PALETTE)
    takes = [t for t in "ABC" if t in args] or list("ABC")
    with ThreadPoolExecutor(max_workers=3) as pool:
        info = dict(zip(takes, pool.map(render, takes)))
    tw, th, pad, top, lw = 330, 290, 10, 56, 200
    img = Image.new("RGB", (lw + len(VIEWS) * (tw + pad), top + len(takes) * (th + pad) + 20), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus, the Ancestor, session 1  (side, front, three-quarter, clay, colour, player's eye)",
            font=sheet._font(24), fill=sheet.INK)
    for r, t in enumerate(takes):
        y = top + r * (th + pad)
        title, n, size = info[t]
        dr.text((pad, y + th // 2 - 40), f"{t}, {title}\n{n} elements\n{size[0]} x {size[1]} x {size[2]}\nblocks (w, l, h)",
                font=sheet._font(17), fill=sheet.INK)
        for c, v in enumerate(VIEWS):
            img.paste(sheet._tile(OUT / t / f"{v['name']}.png", tw, th), (lw + c * (tw + pad), y))
    img.save(OUT / ("takes.png" if len(takes) == 3 else f"takes_{''.join(takes)}.png"))
    print(info)


if __name__ == "__main__":
    main(sys.argv[1:])
