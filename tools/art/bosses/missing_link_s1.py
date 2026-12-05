"""Gallus, the Missing Link (model 2 of 4), session 1: three body plans (docs/art/bosses/gallus/ancestor/plan.md).

The middle of the backwards evolution: the dinosaur has learned to fly. A lean flier with clawed wings and a long
feathered tail, the aviator Rider on its back with a basket of eggs to drop on the players. Full cartoon. All three are
shown in flight, wings spread, about 3 blocks up (the blue figure on the floor is a player).
- A, the Archaeopteryx: the textbook missing link. Broad round wings with three clawed fingers on each leading edge,
  a long bony tail feathered down both sides like a frond, a toothy beak.
- B, the Four-winger (after Microraptor): long flight feathers on its legs as well as its arms, so it flies like a
  biplane, four wings in an X; a long thin tail ending in a diamond fan.
- C, the Gangly Glider: a small round body, a long goose neck, enormous narrow wings like an albatross, big orange feet
  dangling, a stubby tail. The awkward flier: the egg sack slung under its belly is its bomb bay.

Model units: 16 = one block, y up, facing -z, the right side is +x.
Run from tools/art: python bosses/missing_link_s1.py [A] [B] [C]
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
from bosses.gallus_r1 import feather  # noqa: E402
from bosses.ancestor_s1 import P, chain, fan, chicken_head, hackle, F0, _n, PALETTE as A_PALETTE  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s1_concepts"
PALETTE = dict(A_PALETTE, **{
    "wing": (214, 206, 190), "wing_tip": (120, 112, 104),           # flight feathers, darker toward the tips
    "leather": (124, 80, 44), "leather_dk": (78, 50, 30), "goggle": (240, 186, 70), "scarf": (206, 50, 44),
    "egg": (246, 240, 222), "wicker": (186, 140, 80), "tooth": (250, 248, 240), "rope": (160, 130, 90),
})


# ==== shared parts ======================================================================================================

def wing(g, name, sd, shoulder, elbow, wrist, tip, prim, sec, W, claws=False, mat="wing", tipmat="wing_tip"):
    """An arm chain spread in flight, the flight feathers as planes facing up: primaries off the hand (wrist to tip),
    swept back and out; secondaries off the forearm, straight back; a covert row over their roots. claws: three clawed
    fingers poking forward out of the leading edge at the wrist."""
    sh, el, wr, tp = (np.asarray(p, float) for p in (shoulder, elbow, wrist, tip))
    chain(g, f"{name}_arm", [sh, el, wr, tp], [9, 7, 5], [8, 6, 4], "feather", up=(0, 1, 0))
    up = (0, 1, 0)
    for k, L in enumerate(prim):
        f = k / max(1, len(prim) - 1)
        base = wr + (tp - wr) * f
        d = _n(np.array([sd * (0.15 + 0.55 * f), 0.0, 1.0]))
        feather(g, f"{name}_prim{k}", F0, base, base + d * L, W, up, mat, tipmat, thick=1)
    for k, L in enumerate(sec):
        f = (k + 0.5) / len(sec)
        base = el + (wr - el) * f
        feather(g, f"{name}_sec{k}", F0, base, base + np.array([sd * 0.05, -0.02, 1.0]) * L, W * 1.1, up, mat,
                tipmat, thick=1)
    for k in range(3):                                   # coverts: a shorter row over the roots, a texel higher
        f = (k + 0.5) / 3
        base = sh + (wr - sh) * f + np.array([0, 1.2, 0])
        feather(g, f"{name}_cov{k}", F0, base, base + np.array([0, -0.05, 1.0]) * sec[0] * 0.55, W * 1.2, up,
                "feather", "feather", thick=1)
    if claws:
        for k, a in enumerate((-20, 0, 20)):
            d = _n(ry(sd * a) @ np.array([sd * 0.35, 0, -1.0]))
            chain(g, f"{name}_claw{k}", [wr, wr + d * 8, wr + d * 13 + np.array([0, -3, 0])], [3, 2], [3.5, 2.2],
                  "claw", up=(1, 0, 0))


def trailing_leg(g, name, hip, knee, hock, foot, toe_L=12, toe_w=4.5, dangle=False):
    """A leg in flight: tucked and trailing back (or dangling straight down), the toes curled."""
    hip, knee, hock, foot = (np.asarray(p, float) for p in (hip, knee, hock, foot))
    P(g, f"{name}_thigh", hip + np.array([0, 4, 0]), knee, 16, 18, "feather", up=(0, 0, -1), cham=0.34)
    chain(g, f"{name}_shin", [knee, hock], [8], [8], "skin", up=(0, 0, -1))
    P(g, f"{name}_meta", hock, foot, 6, 6, "leg", up=(0, 0, -1))
    d = _n(foot - hock)
    side = _n(np.cross(d, [0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0]))
    for k, a in enumerate((-0.45, 0, 0.45)):
        tdir = _n(d + side * a + (np.array([0, 0, -0.9]) if dangle else np.array([0, -0.4, 0])))
        tip = foot + tdir * toe_L
        P(g, f"{name}_toe{k}", foot, tip, toe_w, toe_w * 0.8, "leg")
        P(g, f"{name}_tclaw{k}", tip - tdir, tip + tdir * 3, toe_w * 0.6, toe_w * 0.5, "claw")


def aviator(g, name, seat, R=2.4, lean=0.0):
    """The aviator Rider: vanilla's baby zombie (head 6, torso 4 x 5 x 2, limbs 2 x 5 x 2) at R, a leather flying jacket
    and a cap with ear flaps, goggles pushed up on the forehead, a red scarf streaming back, the reins in his left hand
    and an egg held up in his right, ready to drop."""
    F = frame(seat, np.eye(3), R)
    Fu = sub(F, (0, 0.4, 0), rx(-lean))
    lb(g, f"{name}_torso", Fu, (-2, 0, -1), (2, 5, 1), "zskin")
    lb(g, f"{name}_jacket", Fu, (-2.3, -0.3, -1.3), (2.3, 4.8, 1.3), "leather")
    lb(g, f"{name}_collar", Fu, (-2.4, 4.2, -1.4), (2.4, 5.2, 1.4), "leather_dk")
    Fh = sub(Fu, (0, 5, 0), rx(-6))
    lb(g, f"{name}_head", Fh, (-3, 0, -3), (3, 6, 3), "zskin")
    for sd in (-1, 1):
        lb(g, f"{name}_eye{sd}", Fh, (sd * 0.8, 2.4, -3.06), (sd * 2.2, 3.4, -3.0), "zface")
    lb(g, f"{name}_cap", Fh, (-3.3, 4.2, -3.3), (3.3, 6.6, 3.3), "leather")
    for sd in (-1, 1):
        lb(g, f"{name}_flap{sd}", Fh, (sd * 3.0 - 0.3, 1.2, -1.4), (sd * 3.0 + 0.3 * sd, 4.4, 1.4), "leather")
        lb(g, f"{name}_goggle{sd}", Fh, (sd * 1.7 - 1.1, 4.4, -3.6), (sd * 1.7 + 1.1, 5.8, -3.1), "goggle")
    lb(g, f"{name}_strap", Fh, (-3.35, 4.7, -3.35), (3.35, 5.4, 3.35), "leather_dk")
    # the scarf: knotted at the throat, two tails streaming back and up in the wind
    knot = world(Fu, (0.6, 4.6, -1.4))
    for k, (dx, dy, L) in enumerate(((0.4, 0.5, 16), (0.7, 0.15, 13))):
        d = _n(np.array([dx, dy, 1.0]))
        feather(g, f"{name}_scarf{k}", F0, knot, knot + d * L * R / 2.4, 3.2 * R / 2.4, (0, 1, 0), "scarf", "scarf",
                thick=0.8)
    hands = {}
    for sd, side, (p, ab) in ((-1, "l", (75, 10)), (1, "r", (175, 25))):
        Sh = np.array([sd * 3.0, 4.4, 0])
        d = dirv(p, ab, sd)
        limb(g, f"{name}_arm{side}", world(Fu, Sh - d * 0.6), world(Fu, Sh + d * 5), 2 * R, 2 * R, "leather",
             side=Fu[1][:, 0])
        hands[side] = world(Fu, Sh + d * 5)
    for sd in (-1, 1):
        H = np.array([sd * 1.0, 0.2, 0])
        d = dirv(55, 50, sd)
        limb(g, f"{name}_leg{sd}", world(F, H), world(F, H + d * 4), 2 * R, 2 * R, "leather_dk", side=F[1][:, 0])
    egg(g, f"{name}_egg", hands["r"] + np.array([0, 4, 0]), 6)
    return hands["l"]


def egg(g, name, at, h):
    at = np.asarray(at, float)
    P(g, name, at - np.array([0, h / 2, 0]), at + np.array([0, h / 2, 0]), h * 0.72, h * 0.72, "egg", up=(0, 0, 1),
      cham=0.36)


def basket(g, name, at, w=18, d=14, h=9):
    """A wicker basket of eggs strapped behind the saddle (the bomb load)."""
    at = np.asarray(at, float)
    lb(g, f"{name}_body", F0, at + np.array([-w / 2, 0, -d / 2]), at + np.array([w / 2, h, d / 2]), "wicker")
    lb(g, f"{name}_rim", F0, at + np.array([-w / 2 - 1, h - 1, -d / 2 - 1]), at + np.array([w / 2 + 1, h + 0.6,
       d / 2 + 1]), "rope")
    for k, (x, z) in enumerate(((-4.5, -2.5), (0.5, 1.5), (4.5, -2.0), (-1.5, -3.5))):
        egg(g, f"{name}_egg{k}", at + np.array([x, h + 2, z]), 6)


def toothy(g, Fh, name):
    """The missing link's joke: a row of little teeth along the upper bill."""
    for k, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
        lb(g, f"{name}_tooth{k}", Fh, (x - 0.22, 2.55, -4.35), (x + 0.22, 3.0, -3.95), "tooth")


# ==== the takes =========================================================================================================

def take_a(g):
    """The Archaeopteryx: broad round wings with clawed fingers, a long feathered frond of a tail, a toothy beak."""
    y = 54
    P(g, "body", (0, y, 30), (0, y + 4, -22), 34, 34, "feather")
    P(g, "chest", (0, y + 1, -8), (0, y + 5, -30), 32, 34, "feather")
    P(g, "belly", (0, y - 12, 14), (0, y - 10, -22), 28, 14, "belly")
    chain(g, "neck", [(0, y + 12, -26), (0, y + 18, -38), (0, y + 20, -48)], [20, 17], [19, 16], "feather", flush=True)
    hackle(g, "hackle", (0, y + 10, -28), 12, 5, 16, 9, down=0.6, back=0.6)
    Fh = chicken_head(g, "head", (0, y + 14, -50), 5, pitch=-6, beak=22, crest=(-25, 0, 25))
    toothy(g, Fh, "head")
    for sd in (-1, 1):
        wing(g, f"wing{sd}", sd, (sd * 15, y + 8, -16), (sd * 44, y + 13, -8), (sd * 72, y + 18, -16),
             (sd * 100, y + 22, -10), prim=(52, 50, 46, 40, 34), sec=(46, 46, 44, 40, 34), W=13, claws=True)
        trailing_leg(g, f"leg{sd}", (sd * 12, y - 6, 12), (sd * 14, y - 14, 20), (sd * 14, y - 16, 38),
                     (sd * 13, y - 15, 50))
    # the tail: a long bony tail, feathered down both sides like a frond
    pts = [(0, y + 2, 30), (0, y, 56), (0, y - 2, 84), (0, y - 2, 112), (0, y - 1, 138)]
    chain(g, "tail", pts, [16, 12, 9, 6], [15, 11, 8, 6], "skin")
    for k in range(1, len(pts)):
        base = np.asarray(pts[k], float) - np.array([0, 0, 8])
        L = 30 - 3 * k
        for sd in (-1, 1):
            feather(g, f"frond{k}{sd}", F0, base, base + np.array([sd * 0.85, 0, 0.55]) * L, 8, (0, 1, 0), "wing",
                    "wing_tip", thick=1)
    fan(g, "tail_tip", np.asarray(pts[-1], float), [(0, 0.05, 1), (0.35, 0.05, 1), (-0.35, 0.05, 1)], 26, 9, "wing",
        (0, 1, 0), tip="wing_tip")
    lb(g, "saddle", F0, (-14, y + 16, -14), (14, y + 19, 6), "leather")
    hand = aviator(g, "rider", (0, y + 19, -6), lean=12)
    basket(g, "basket", (0, y + 17, 14))
    limb(g, "rein", hand, np.array([0, y + 24, -72]), 1.2, 1.2, "leather_dk")
    return "the Archaeopteryx"


def take_b(g):
    """The Four-winger: flight feathers on the legs too, four wings in an X like a biplane; a long thin tail with a
    diamond fan."""
    y = 56
    P(g, "body", (0, y, 26), (0, y + 3, -20), 30, 30, "feather")
    P(g, "chest", (0, y + 1, -6), (0, y + 4, -26), 28, 30, "feather")
    chain(g, "neck", [(0, y + 10, -22), (0, y + 16, -34), (0, y + 18, -44)], [17, 15], [16, 14], "feather", flush=True)
    hackle(g, "hackle", (0, y + 8, -24), 10, 5, 14, 8, down=0.5, back=0.7)
    Fh = chicken_head(g, "head", (0, y + 12, -46), 5, pitch=-6, beak=16, crest=(-15, 0, 15, 30))
    toothy(g, Fh, "head")
    for sd in (-1, 1):
        # the upper wings: long and narrow, swept
        wing(g, f"wing{sd}", sd, (sd * 13, y + 8, -14), (sd * 40, y + 14, -4), (sd * 66, y + 20, -10),
             (sd * 96, y + 26, 2), prim=(56, 54, 50, 44, 36), sec=(40, 40, 38, 34), W=11, claws=True)
        # the hind wings: the legs stretched back and out, long feathers fanned off the shins and feet
        hip, knee, hock, foot = (sd * 11, y - 4, 12), (sd * 22, y - 8, 26), (sd * 34, y - 10, 44), (sd * 42, y - 10, 58)
        trailing_leg(g, f"leg{sd}", hip, knee, hock, foot)
        for k, f in enumerate((0.2, 0.5, 0.8)):
            base = np.asarray(knee, float) + (np.asarray(foot, float) - np.asarray(knee, float)) * f
            d = _n(np.array([sd * (0.5 + 0.3 * f), -0.05, 1.0]))
            feather(g, f"hind{sd}{k}", F0, base, base + d * (38 - 6 * k), 10, (0, 1, 0), "wing", "wing_tip", thick=1)
    chain(g, "tail", [(0, y + 2, 26), (0, y + 1, 54), (0, y, 84), (0, y, 112)], [12, 8, 5], [11, 8, 5], "skin")
    end = np.array([0, y, 112.0])
    fan(g, "tail_fan", end, [(0, 0.02, 1), (0.45, 0.02, 1), (-0.45, 0.02, 1), (0.9, 0.02, 1), (-0.9, 0.02, 1)], 26, 9,
        "wing", (0, 1, 0), tip="wing_tip")
    lb(g, "saddle", F0, (-12, y + 14, -12), (12, y + 17, 6), "leather")
    hand = aviator(g, "rider", (0, y + 17, -4), lean=14)
    basket(g, "basket", (0, y + 15, 14), w=16, d=12)
    limb(g, "rein", hand, np.array([0, y + 22, -66]), 1.2, 1.2, "leather_dk")
    return "the Four-winger"


def take_c(g):
    """The Gangly Glider: a small round body, a long goose neck, huge narrow albatross wings, the feet dangling, a
    stubby tail; the eggs in a net sack slung under its belly."""
    y = 62
    P(g, "body", (0, y - 2, 20), (0, y + 2, -16), 34, 32, "feather", cham=0.36)
    P(g, "belly", (0, y - 12, 10), (0, y - 10, -12), 28, 14, "belly", cham=0.36)
    chain(g, "neck", [(0, y + 8, -16), (0, y + 20, -26), (0, y + 30, -30), (0, y + 38, -40), (0, y + 40, -52)],
          [16, 14, 13, 12], [16, 14, 13, 12], "feather")
    Fh = chicken_head(g, "head", (0, y + 36, -54), 5, pitch=-12, beak=12, crest=(-30, 0, 30))
    toothy(g, Fh, "head")
    for sd in (-1, 1):
        # albatross wings: very long straight arms, a narrow chord of short feathers along the whole length
        wing(g, f"wing{sd}", sd, (sd * 15, y + 6, -10), (sd * 52, y + 12, -6), (sd * 96, y + 16, -8),
             (sd * 136, y + 18, -2), prim=(34, 32, 30, 28, 26, 24), sec=(28, 28, 28, 28, 28, 26), W=10)
        # the feet dangling under it, big and orange (the gag)
        trailing_leg(g, f"leg{sd}", (sd * 10, y - 8, 6), (sd * 12, y - 18, 2), (sd * 12, y - 34, 6),
                     (sd * 12, y - 46, 4), toe_L=16, toe_w=6, dangle=True)
    chain(g, "tail", [(0, y + 2, 18), (0, y + 4, 34)], [14], [12], "skin")
    fan(g, "tail_fan", np.array([0, y + 4, 34.0]), [(0, 0.2, 1), (0.5, 0.2, 1), (-0.5, 0.2, 1)], 18, 9, "wing",
        (0, 1, 0), tip="wing_tip")
    # the bomb bay: a rope net of eggs slung under its belly, the Rider pulls a cord to open it
    sack = np.array([0, y - 26, 2.0])
    P(g, "sack", sack, sack + np.array([0, 12, 0]), 20, 16, "rope", up=(0, 0, 1), cham=0.36)
    for k, (x, z) in enumerate(((-5, -3), (5, -2), (0, 4), (-4, 5), (5, 5))):
        egg(g, f"sack_egg{k}", sack + np.array([x, 6 + (k % 2) * 3, z]) + np.array([0, 0, 0]) * 1.0, 6)
    for k, x in enumerate((-8, 8)):
        limb(g, f"sack_rope{k}", sack + np.array([x, 11, 0]), np.array([x * 0.8, y - 10, 0]), 1.2, 1.2, "rope")
    lb(g, "saddle", F0, (-13, y + 14, -10), (13, y + 17, 10), "leather")
    hand = aviator(g, "rider", (0, y + 17, 0), lean=-4)
    limb(g, "rein", hand, np.array([0, y + 44, -60]), 1.2, 1.2, "leather_dk")
    return "the Gangly Glider"


TAKES = {"A": take_a, "B": take_b, "C": take_c}

# ==== renders ===========================================================================================================

VIEWS = [{"name": "side", "mode": "silhouette", "camera": "ortho_side", "player": True},
         {"name": "front", "mode": "silhouette", "camera": "ortho_front", "player": True},
         {"name": "top", "mode": "silhouette", "camera": "persp", "yaw": 0, "height": 21, "dist": 1.0, "lens": 30, "player": True},
         {"name": "q_clay", "mode": "clay", "camera": "persp", "yaw": 40, "height": 11, "dist": 14, "player": True},
         {"name": "q_flat", "mode": "flat", "camera": "persp", "yaw": -38, "height": 11, "dist": 14, "player": True},
         {"name": "below", "mode": "flat", "camera": "persp", "yaw": 25, "height": 1.62, "player": False, "lens": 22,
          "dist": 14}]


def build(take):
    m = Model(f"missing_link_s1_{take}")
    g = m.group("root", (0, 0, 0))
    title = TAKES[take](g)
    return m, title


def render(take):
    m, title = build(take)
    d = OUT / take
    d.mkdir(parents=True, exist_ok=True)
    job = d / "render_job.json"
    job.write_text(json.dumps({"boxes": m.render_json(v2.PALETTE), "out": d.as_posix(), "views": VIEWS,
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
    dr.text((pad, 12), "Gallus, the Missing Link, session 1  (side, front, from above, clay, colour, from below)",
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
