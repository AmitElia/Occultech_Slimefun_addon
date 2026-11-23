"""Lava lamp, session 8: the shipped models and item icons (plan: docs/art/decor/lava_lamp/plan.md).

The lamp ships inside Occultech as a block: the item places an invisible barrier, the plugin draws the model there as
a BetterModel prop (no MythicMobs) and puts a light above it. This writes what the plugin bundles:
- src/main/models/occultech_lava_lamp_<colourway>.bbmodel: the lamp switched on, with session 7's `idle` wax loop;
- src/main/models/occultech_lava_lamp_<colourway>_off.bbmodel: switched off. The wax is one matte lump settled in the
  bottom, its bones are NOT tagged glow_ (session 6: a glow_ bone stays lit in the dark), the liquid pale;
- docs/art/decor/lava_lamp/s8_ship/icons/lava_lamp_<colourway>.png: the 16x16 item icons (build_pack.py packs them as
  item models occultech:lava_lamp_<colourway>), and a sheet of them at 8x.

No hitbox bone: the barrier is what players click and break; a prop at a location has no carrier to pass hits to.
Run from the repository root: python tools/art/decor/lava_lamp_ship.py
"""
import colorsys
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosses import archevoker_s4 as a4  # noqa: E402
import lava_lamp_s2 as s2  # noqa: E402
import lava_lamp_s4 as s4  # noqa: E402
import lava_lamp_s5 as s5  # noqa: E402
import lava_lamp_s6 as s6  # noqa: E402
import lava_lamp_s7 as s7  # noqa: E402

MODELS = ROOT / "src/main/models"
OUT = ROOT / "docs/art/decor/lava_lamp/s8_ship"
WORK = Path(__import__("tempfile").gettempdir()) / "lava_lamp_ship"   # atlases: embedded in the models


def off_colours(base, liquid):
    """The wax cold and matte (darker, duller), the liquid pale and nearly clear."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in base))

    def shade(lf, sf):
        return tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(h, min(1, l * lf), min(1, s * sf)))
    ramp = [(0.80, shade(0.80, 0.70)), (9.0, shade(0.62, 0.70))]
    pale = tuple(int(round(c * 0.45 + p * 0.55)) for c, p in zip(liquid, (244, 240, 226)))
    return ramp, pale


def strip_hitbox(bb):
    bb["elements"] = [e for e in bb["elements"] if e["name"] != "hitbox"]
    bb["groups"] = [g for g in bb["groups"] if g["name"] != "ob_hitbox"]
    bb["outliner"] = [o for o in bb["outliner"] if not (isinstance(o, dict) and o["name"] == "ob_hitbox")]


def model(model_id, frame, wax_ramp, liquid, metal, glowing):
    s6.set_colours(wax_ramp, liquid, metal)
    saved = s2.FRAMES["rising"]
    s2.FRAMES["rising"] = frame
    try:
        m = s4.rig()
    finally:
        s2.FRAMES["rising"] = saved
    m.name = model_id
    keys, _ = s4.island_keys(m)
    atlas, positions, _, height = s5.build_atlas(m, keys)      # painted while the bones still say which blob is which
    if not glowing:
        for g in m.groups:
            if g.name.startswith("glow_"):
                g.name = g.name[len("glow_"):]
    path = WORK / f"{model_id}.png"
    atlas.save(path)
    a4.GLOWING = s4.GLOWING if glowing else ()
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height, ((0, 0, 0), (1, 1, 1)))
    strip_hitbox(bb)
    bb["name"] = bb["model_identifier"] = model_id
    if glowing:
        bb["animations"] = [s7.keys(model_id)]
    (MODELS / f"{model_id}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    return len(m.groups)


# ---- 16x16 icons ------------------------------------------------------------------------------------------------

ICON = [
    ".......LL.......",
    "......SSSS......",
    "......SSSS......",
    "......gggg......",
    "......gHwg......",
    ".....gHwwGg.....",
    ".....GHwWGG.....",
    ".....GHGGGG.....",
    "....GGHGoWGG....",
    "....GGowWWGG....",
    ".....GowwwG.....",
    "......pppp......",
    "......RRRR......",
    ".....SSSSSS.....",
    ".....sSSSSS.....",
    "....RRRRRRRR....",
]


def icon(colourway):
    base, core, liquid, metal = s6.COLOURWAYS[colourway]
    shell, ring, ring_hi, lid, lid_hi = s6.METALS[metal]
    ramp = s6.ramp(base, core)
    liq = np.array(liquid, float)
    colours = {
        "L": lid_hi, "S": shell, "s": tuple(int(c * 0.82) for c in shell), "R": ring,
        "G": tuple(int(c) for c in liq * 0.93), "g": tuple(int(c) for c in liq * 0.85),
        "H": tuple(int(c) for c in liq + (255 - liq) * 0.6),
        "W": ramp[0][1], "w": ramp[1][1], "o": ramp[2][1], "p": ramp[3][1],
    }
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(ICON):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = colours[ch] + (255,)
    # a darker rim on the glass where it meets the outside, like vanilla's outlined items
    for y, row in enumerate(ICON):
        for x, ch in enumerate(row):
            if ch in "Gg" and (row[x - 1] == "." or row[x + 1] == "."):
                r, g, b, a = px[x, y]
                px[x, y] = (int(r * 0.72), int(g * 0.72), int(b * 0.72), a)
    return img


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (OUT / "icons").mkdir(parents=True, exist_ok=True)
    written = []
    for cw, (base, core, liquid, metal) in s6.COLOURWAYS.items():
        bones = model(f"occultech_lava_lamp_{cw}", s7.LOOP_FRAME, s6.ramp(base, core), liquid, metal, True)
        ramp, pale = off_colours(base, liquid)
        model(f"occultech_lava_lamp_{cw}_off", s6.OFF_FRAME, ramp, pale, metal, False)
        icon(cw).save(OUT / "icons" / f"lava_lamp_{cw}.png")
        written += [f"occultech_lava_lamp_{cw}.bbmodel", f"occultech_lava_lamp_{cw}_off.bbmodel"]
        print(cw, "bones", bones)
    icons = [Image.open(OUT / "icons" / f"lava_lamp_{cw}.png") for cw in s6.COLOURWAYS]
    sheet = Image.new("RGBA", (len(icons) * 144, 144), (139, 139, 139, 255))   # the inventory's slot grey
    for i, im in enumerate(icons):
        sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 144 + 8, 8))
    sheet.save(OUT / "icons_sheet.png")
    print("\n".join(written))


if __name__ == "__main__":
    main()
