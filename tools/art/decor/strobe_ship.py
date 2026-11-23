"""Strobe, session 8: the shipped models and item icons (plan: docs/art/decor/strobe/plan.md).

The strobe ships inside Occultech as a block, like the lava lamp: the item places an invisible barrier, the plugin
draws the model there as a BetterModel prop and puts a light beside it. This writes what the plugin bundles:
- src/main/models/occultech_strobe.bbmodel: standing on a floor, with every program as a clip (session 7) and
  `idle` = sweep;
- src/main/models/occultech_strobe_ceiling.bbmodel: the same, hung from a ceiling (session 3's turned `mount` bone);
- docs/art/decor/strobe/s8_ship/icons/strobe_<light>.png: the 16x16 item icons, one per light colour and party
  (build_pack.py packs them as item models occultech:strobe_<light>), and a sheet of them at 8x.

One model pair for every light colour: the plugin tints the `lens` and `beam` bones (session 6). No hitbox bone: the
barrier is what players click and break.
Run from the repository root: python tools/art/decor/strobe_ship.py
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lava_lamp_ship as lamp_ship  # noqa: E402
import strobe_s5 as s5  # noqa: E402
import strobe_s6 as s6  # noqa: E402
import strobe_s7 as s7  # noqa: E402

MODELS = ROOT / "src/main/models"
OUT = ROOT / "docs/art/decor/strobe/s8_ship"
WORK = Path(__import__("tempfile").gettempdir()) / "strobe_ship"
LIGHTS = list(s6.COLOURS) + ["party"]


def models():
    m = s5.rig()
    keys = s5.casing_keys(m)
    atlas, positions, _, height, where = s5.build_atlas(m, keys)
    path = WORK / "strobe_atlas.png"
    atlas.save(path)
    bones = 0
    for hung in (False, True):
        name = "occultech_strobe" + ("_ceiling" if hung else "")
        rig = s5.rig(name, hung)
        bb = s5.to_bb(rig, name, keys, positions, path, height, where, clip=False)
        lamp_ship.strip_hitbox(bb)
        bb["animations"] = [s7.clip(name, s7.DEFAULT, "idle")] + [s7.clip(name, p) for p in s7.PROGRAMS]
        (MODELS / f"{name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
        bones = len([g for g in rig.groups if any(hasattr(c, "frm") for c in g.children)])
    return bones


# ---- 16x16 icons ------------------------------------------------------------------------------------------------------

ICON = [
    "................",
    ".....KKKKKK.....",
    "....KkBBBBkK....",
    "..YKBBLLLLBBKY..",
    "..YKBLLhLLLBKY..",
    "..YKBLLLLLLBKY..",
    "..YKBLLLLLLBKY..",
    "..YKBBLLLLBBKY..",
    "..Y.KkBBBBkK.Y..",
    "..Y..KKKKKK..Y..",
    "..yYYYYYYYYYYy..",
    "......CCCC......",
    "...DddddddddD...",
    "...DdSSSdgarD...",
    "...DDDDDDDDDD...",
    "...f........f...",
]
PALETTE = {
    "K": (40, 40, 48), "k": (64, 64, 74), "B": (150, 150, 162), "Y": (86, 86, 98), "y": (60, 60, 70),
    "C": (210, 214, 222), "D": (40, 40, 48), "d": (58, 58, 68), "S": (80, 220, 255), "f": (28, 28, 32),
    "g": (76, 200, 96), "a": (245, 180, 48), "r": (220, 64, 52),
}


def icon(light):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(ICON):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch in "Lh":
                if light == "party":            # four colours, one per quarter of the lens
                    quarter = ["red", "amber", "cyan", "violet"][(y >= 5) * 2 + (x >= 8)]
                    col = s6.COLOURS[quarter]
                else:
                    col = s6.COLOURS[light]
                if ch == "h":
                    col = tuple(min(255, int(c + (255 - c) * 0.7)) for c in col)
                px[x, y] = col + (255,)
            else:
                px[x, y] = PALETTE[ch] + (255,)
    return img


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (OUT / "icons").mkdir(parents=True, exist_ok=True)
    bones = models()
    for light in LIGHTS:
        icon(light).save(OUT / "icons" / f"strobe_{light}.png")
    icons = [Image.open(OUT / "icons" / f"strobe_{light}.png") for light in LIGHTS]
    sheet = Image.new("RGBA", (len(icons) * 144, 144), (139, 139, 139, 255))     # the inventory's slot grey
    for i, im in enumerate(icons):
        sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 144 + 8, 8))
    sheet.save(OUT / "icons_sheet.png")
    print("bones with cubes", bones, "icons", len(icons))
    print("occultech_strobe.bbmodel occultech_strobe_ceiling.bbmodel")


if __name__ == "__main__":
    main()
