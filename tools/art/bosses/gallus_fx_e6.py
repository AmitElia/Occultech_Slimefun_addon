"""Gallus effects, E6: the shared rules (plan: docs/art/bosses/gallus/effects/plan.md).

The hit feathers and the low-health shed, for the two forms that didn't get them yet (the Broiler's are E4's `hits`,
the Last Cluck's E5's `flutter`), and one sheet of all four side by side. The sounds are a table, sounds.yml.

| Scene | Clips | The effect |
|---|---|---|
| ancestor_hits | flinch x3 | 1-3 feathers (1.6 blocks) knocked off the chest by each hit and a small puff; the low-health hit shows the ruffles and throws 10 |
| link_hits | fly, flinch x2, feathers_lost | the same in the air (1.4 blocks); the shudder throws 12 off the wings and body |

Run from tools/art: python bosses/gallus_fx_e6.py [scene ...] [--keys] [--at=t1,t2 --check=dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import gallus_fx_e1 as e1, gallus_fx_e2 as e2, gallus_fx_e3 as e3  # noqa: E402
from bosses.gallus_fx_e1 import Rig, translate  # noqa: E402
from bosses.gallus_fx_e2 import B, TAU, Drift, cloud  # noqa: E402
from bosskit import sheet  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/effects/e6_shared"
EFFECTS = ROOT / "docs/art/bosses/gallus/effects"
FEATHER = {"ancestor": 1.6, "missing_link": 1.4, "broiler": 1.9, "last_cluck": 0.45}
HOVER = 4.0


def pts(rig, clip, t, group, place=np.eye(4), show=()):
    return np.concatenate([p for c, p in rig.posed(clip, t, place, show) if c.group.name == group])


def front(p, share=0.25):
    """The middle of the front of a part (the model faces -z)."""
    z = np.quantile(p[:, 2], share)
    return p[p[:, 2] <= z].mean(0)


def knocked(rng, t, at, n, size, speed, seed, fall):
    out = []
    for i in range(n):
        v = np.array([rng.normal() * speed, rng.uniform(2.5, 5), rng.normal() * speed - 1.5]) * B
        out.append(Drift(t + 0.02 * i, np.asarray(at, float) + rng.normal(size=3) * 6, v, size, seed=seed + i,
                         fall=fall))
    return out


def shed(rng, t0, t1, centre, n, size, seed, fall, out=7.0, reach=40):
    """The low-health shed: n feathers thrown out in a ring over [t0, t1] from a moving centre (a function of t)."""
    res = []
    for k, t in enumerate(np.linspace(t0, t1, n)):
        a = TAU * k / n + rng.uniform(-0.2, 0.2)
        d = np.array([math.cos(a), rng.uniform(0.3, 0.8), math.sin(a)])
        res.append(Drift(t, centre(t) + d * reach, d * out * B, size, seed=seed + k, fall=fall))
    return res


def scenes(rigs):
    rng = np.random.default_rng(29)
    out = {}

    # THE ANCESTOR: two hits, then the low-health hit (2.0 s): ruffles out and a burst of feathers
    rig = rigs["ancestor"]
    size = FEATHER["ancestor"]
    things = []
    for k, (t, n) in enumerate(((0.05, 2), (1.05, 3), (2.05, 3))):
        chest = front(pts(rig, "flinch", 0.08, "body"))
        things += knocked(rng, t, chest + np.array([0, 6, -22]), n, size, 4.0, 700 + 10 * k, 2.0)
        things += cloud(rng, t, chest + np.array([0, 0, -26]), 3, 2.0, up=0.5, size=(0.45, 0.65), life=(0.5, 0.8))
    body = lambda t: pts(rig, "flinch", min(t - 2.0, 0.44), "body").mean(0)
    things += shed(rng, 2.1, 2.45, body, 10, size, 740, 2.0, reach=45)
    things += cloud(rng, 2.12, body(2.12), 8, 3.5, up=0.6, size=(0.6, 0.9))
    out["ancestor_hits"] = dict(
        rig="ancestor", length=4.4, place=lambda t: np.eye(4), fx=[], things=things,
        clips=[("flinch", 0.0, 0.45), ("idle", 0.45, 1.0), ("flinch", 1.0, 1.45), ("idle", 1.45, 2.0),
               ("flinch", 2.0, 2.45), ("idle", 2.45, 99)],
        view={"location": (44, 40, 26), "target": (-1.0, 0.5, 4.5), "scale": 30.0}, player_at=(7.0, 5.0))

    # THE MISSING LINK, hovering 4 blocks up: two hits, then feathers_lost (2.0 s) and its shudder
    rig = rigs["missing_link"]
    size = FEATHER["missing_link"]
    place = lambda t: translate(0, HOVER * B, 0)
    things = []
    for k, t in enumerate((0.05, 1.05)):
        chest = front(pts(rig, "flinch", 0.08, "body", place(t)))
        things += knocked(rng, t, chest + np.array([0, 4, -4]), 2 + k, size, 3.5, 800 + 10 * k, 1.9)
        things += cloud(rng, t, chest + np.array([0, 0, -10]), 3, 2.0, up=0.4, size=(0.4, 0.6), life=(0.5, 0.8))
    for side in ("left", "right"):                       # two out of each wing, where the loose feathers were
        tip = lambda t, s=side: pts(rig, "feathers_lost", t - 2.0, f"hand_{s}", place(t)).mean(0)
        things += shed(rng, 2.12, 2.3, tip, 2, size, 830 + (side == "left") * 5, 1.9, out=5.0, reach=10)
    body = lambda t: pts(rig, "feathers_lost", min(t - 2.0, 0.89), "body", place(t)).mean(0)
    things += shed(rng, 2.2, 2.7, body, 8, size, 850, 1.9, reach=30)
    things += cloud(rng, 2.15, body(2.15), 8, 3.0, up=0.3, size=(0.55, 0.8))
    out["link_hits"] = dict(
        rig="missing_link", length=4.6, place=place, fx=[], things=things,
        clips=[("flinch", 0.0, 0.45), ("fly", 0.45, 1.0, 0.9), ("flinch", 1.0, 1.45), ("fly", 1.45, 2.0, 0.9),
               ("feathers_lost", 2.0, 2.9), ("fly", 2.9, 99, 0.9)],
        view={"location": (44, 36, 24), "target": (0.0, 0.5, 4.5), "scale": 30.0}, player_at=(5.0, 6.0))
    return out


SHOWN = {
    "ancestor_hits": lambda t: ("ruffle", "ruffle_neck") if t >= 2.08 else (),
    "link_hits": lambda t: ("ruffle", "ruffle_neck", "-loose_left", "-loose_right") if t >= 2.08 else (),
}
STRIP = {"ancestor_hits": [0.15, 0.6, 1.2, 2.15, 2.5, 3.4],
         "link_hits": [0.15, 0.6, 1.2, 2.2, 2.6, 3.5]}


def sheet_of_forms():
    """One sheet, a row per form: E6's two scenes and the Broiler's and the Last Cluck's from E4 and E5."""
    rows = [("The Ancestor (feathers 1.6 blocks)", OUT / "ancestor_hits_strip.png"),
            ("The Missing Link (1.4)", OUT / "link_hits_strip.png"),
            ("The Broiler (1.9): E4's hits", EFFECTS / "e4_broiler/hits_strip.png"),
            ("The Last Cluck (0.45, vanilla): E5's flutter", EFFECTS / "e5_last_cluck/flutter_strip.png")]
    rows = [(n, p) for n, p in rows if p.exists()]
    w, h = Image.open(rows[0][1]).size
    pad, top, lab = 10, 56, 26
    img = Image.new("RGB", (w + 2 * pad, top + len(rows) * (h + lab + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Gallus effects, E6: hit feathers and the low-health shed, every form", font=sheet._font(26),
            fill=sheet.INK)
    for k, (name, p) in enumerate(rows):
        y = top + k * (h + lab + pad)
        dr.text((pad, y), name, font=sheet._font(18), fill=sheet.DIM)
        im = Image.open(p)
        img.paste(im.resize((w, h)) if im.size != (w, h) else im, (pad, y + lab))
    img.save(OUT / "sheet.png")


def main(argv):
    e1.VOX = e1.feather_voxels()
    e3.OUT, e3.SHOWN, e3.STRIP = OUT, SHOWN, STRIP
    if "--keys" in argv:
        e3.FPS = 5
    for a in argv:
        if a.startswith("--at="):
            e3.AT = [float(x) for x in a[5:].split(",")]
        if a.startswith("--check="):
            e3.CHECK = Path(a[8:])
    OUT.mkdir(parents=True, exist_ok=True)
    rigs = {k: Rig(e1.MODELS[k]) for k in ("ancestor", "missing_link")}
    sc_all = scenes(rigs)
    rep = e3.report(sc_all)
    if e3.AT is None:
        (OUT / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep))
    wanted = [a for a in argv if not a.startswith("--")]
    for name, sc in sc_all.items():
        if wanted and name not in wanted:
            continue
        e3.render_scene(rigs[sc["rig"]], name, sc)
        print("rendered", name, flush=True)
    if e3.AT is None:
        sheet_of_forms()


if __name__ == "__main__":
    main(sys.argv[1:])
