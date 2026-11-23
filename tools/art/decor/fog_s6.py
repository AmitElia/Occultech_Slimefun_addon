"""Fog machine, session 6: the fog colours (plan: docs/art/decor/fog_machine/plan.md).

The variants are fog colours on one fogger, like the strobe's light colours: the puffs (session 2's textures, near-
white) are tinted in game through their custom model data colour (the pack's item definitions read it as tint 0).
A tint only darkens, so the colours are pale; white leans a little cool to offset the warm block light the sprites are
lit by. `party` steps through the colours (FogSpike.PARTY).

Checks: for each colour, a cloud's core (two stage-0 puffs overlapping) over a night floor (L* 5) and a dark room
(L* 20): how far apart in value it stays (it should be 15 or more to read).

Writes docs/art/decor/fog_machine/s6_variants/ (palette.png, palette_report.json).
Run from the repository root: python tools/art/decor/fog_s6.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
import strobe_s4 as st4  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s6_variants"
FX = ROOT / "docs/art/decor/fog_machine/s2_spike/fx"
COLOURS = {   # the same as debug/FogSpike.COLOURS
    "white": 0xE2ECFF, "pink": 0xFFAADC, "red": 0xFF7A78, "orange": 0xFFAA64, "yellow": 0xFFE682,
    "green": 0x8CFFA0, "cyan": 0x82F0FF, "blue": 0x8CAAFF, "violet": 0xC896FF,
}
ROOMS = {"night (L* 5)": 5, "dark room (L* 20)": 20, "mid (L* 45)": 45}


def rgb(h):
    return np.array(((h >> 16) & 255, (h >> 8) & 255, h & 255), float)


def core(tint, room_l):
    """Two stage-0 puffs over each other at their centre (alpha 120 each), tinted, over a grey room."""
    puff = np.array(Image.open(FX / "fog_puff_a0.png").convert("RGBA"), float)
    c = puff[32, 32]
    col = c[:3] * tint / 255
    a = c[3] / 255
    room = np.full(3, st4.srgb_of(room_l))
    once = a * col + (1 - a) * room
    return a * col + (1 - a) * once


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, h in COLOURS.items():
        report[name] = {"tint": "#%06X" % h, "tint_value": round(v4.luminance(rgb(h)))}
        for rname, l in ROOMS.items():
            report[name][rname] = round(abs(v4.luminance(core(rgb(h), l)) - l))
    (OUT / "palette_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for n, r in report.items():
        print(n, r)

    # a swatch per colour: a little cloud of puffs over a night floor, a dark room and a mid room
    tile, pad, top = 200, 12, 56
    names = list(COLOURS) + ["party"]
    img = Image.new("RGB", (pad + len(names) * (tile + pad), top + len(ROOMS) * (tile + pad) + 30), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Fog machine, session 6: the fog colours, over a night floor, a dark room and a mid room",
            font=sheet._font(24), fill=sheet.INK)
    puffs = [Image.open(FX / f"fog_puff_{s}{k}.png").convert("RGBA") for s in "ab" for k in range(4)]
    rng = np.random.default_rng(4)
    layout = [(rng.uniform(20, 160), rng.uniform(60, 150), rng.uniform(0.9, 1.9), int(rng.integers(0, 8)))
              for _ in range(16)]
    party = ["pink", "red", "orange", "yellow", "green", "cyan", "blue", "violet"]
    for c, name in enumerate(names):
        for r, l in enumerate(ROOMS.values()):
            v = int(st4.srgb_of(l))
            cell = Image.new("RGBA", (tile, tile), (v, v, int(v * 1.1), 255))
            for i, (x, y, s, k) in enumerate(layout):
                h = COLOURS[party[i % len(party)]] if name == "party" else COLOURS[name]
                p = np.array(puffs[k], float)
                p[..., :3] *= rgb(h) / 255
                im = Image.fromarray(p.astype(np.uint8), "RGBA").resize((int(64 * s), int(64 * s)), Image.BILINEAR)
                cell.alpha_composite(im, (int(x - 32 * s + 32), int(y - 32 * s + 10)))
            img.paste(cell.convert("RGB"), (pad + c * (tile + pad), top + r * (tile + pad)))
        dr.text((pad + c * (tile + pad), top + len(ROOMS) * (tile + pad)), name, font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "palette.png")


if __name__ == "__main__":
    main()
