"""Fog machine, session 8: the shipped model and item icons (plan: docs/art/decor/fog_machine/plan.md).

The fog machine ships inside Occultech as a block, like the lava lamp and the strobe: the item places an invisible
barrier, the plugin draws the model there as a BetterModel prop turned to the placement facing, and runs the fog
itself (session 7's lean sprites, session 2's textures, tinted per item: session 6). This writes what the plugin bundles:
- src/main/models/occultech_fog_machine.bbmodel: session 5's paint, with the clips `cycle` (session 7, 15 s), `run`
  (the steady mode) and `still` (off); the heater and LED are tinted from code;
- docs/art/decor/fog_machine/s8_ship/icons/fog_machine_<colour>.png: 16x16 item icons, one per fog colour and party
  (build_pack.py packs them as item models occultech:fog_machine_<colour>), and a sheet of them at 8x.
No hitbox bone: the barrier is what players click and break.
Run from the repository root: python tools/art/decor/fog_ship.py
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import _uuid  # noqa: E402
import lava_lamp_ship as lamp_ship  # noqa: E402
import fog_s4 as s4  # noqa: E402
import fog_s5 as s5  # noqa: E402
import fog_s6 as s6  # noqa: E402
import fog_s7 as s7  # noqa: E402

MODELS = ROOT / "src/main/models"
OUT = ROOT / "docs/art/decor/fog_machine/s8_ship"
WORK = Path(__import__("tempfile").gettempdir()) / "fog_ship"
NAME = "occultech_fog_machine"
COLOURS = list(s6.COLOURS) + ["party"]


def still(model):
    return {"uuid": _uuid(f"{model}/anim/still"), "name": "still", "loop": "loop", "override": False, "length": 1.0,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": {_uuid(f"{model}/group/fan"): {"name": "fan", "type": "bone", "keyframes": [
                {"channel": "rotation", "data_points": [{"x": "0", "y": "0", "z": "0"}], "time": t, "color": -1,
                 "interpolation": "linear", "uuid": _uuid(f"{model}/still/{t}")} for t in (0.0, 1.0)]}}}


def model():
    m = s4.rig(NAME)
    keys, _ = s4.island_keys(m)
    atlas, positions, used, height = s5.build_atlas(m, keys)
    path = WORK / f"{NAME}.png"
    atlas.save(path)
    bb = s5.model(NAME, m, keys, positions, path, height)
    lamp_ship.strip_hitbox(bb)
    bb["animations"] = [s7.clip(NAME, "cycle", s7.CYCLE, s7.fan_speed)[0],
                        s7.clip(NAME, "run", 1.0, lambda t: s7.RUN_SPEED)[0], still(NAME)]
    (MODELS / f"{NAME}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    return [g.name for g in m.groups]


# ---- 16x16 icons: the fogger, a puff of its fog in front -----------------------------------------------------------

ICON = [
    "................",
    "................",
    ".....TTTTTT.....",
    ".....T....T.....",
    "...hHHHHHHHHh...",
    "...CccccccccC...",
    "...CcSScGcccC...",
    "...CcSSccccvC...",
    "...CccccccvvC...",
    "ffOCcccccccvC...",
    "fffOcckcccccC...",
    "ffOCccccccccC...",
    "...CCCCCCCCCC...",
    "...t.......t....",
    "................",
    "................",
]
PALETTE = {"T": (118, 118, 130), "h": (74, 74, 84), "H": (96, 96, 108), "C": (30, 30, 36), "c": (44, 44, 52),
           "S": (60, 200, 255), "G": (70, 255, 110), "v": (10, 10, 12), "O": (255, 150, 50), "k": (200, 204, 212),
           "t": (34, 34, 38)}


CLOUD = [" fff ", "fffff", "fFFff", "fFFff", "fffff", " fff "]     # rows 7-12, columns 0-4


def icon(colour):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(ICON):                              # the fogger, two pixels right
        for x, ch in enumerate(row):
            if ch in ".f" or x + 2 > 15:
                continue
            px[x + 2, y] = PALETTE[ch] + (255,)
    for y, row in enumerate(CLOUD):
        for x, ch in enumerate(row):
            if ch == " ":
                continue
            name = colour if colour != "party" else ("pink", "orange", "yellow", "green", "cyan", "violet")[y]
            h = s6.COLOURS[name]
            c = ((h >> 16) & 255, (h >> 8) & 255, h & 255)
            if ch == "F":
                c = tuple(min(255, int(v + (255 - v) * 0.6)) for v in c)
            px[x, y + 7] = c + (255,)
    return img


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (OUT / "icons").mkdir(parents=True, exist_ok=True)
    bones = model()
    for c in COLOURS:
        icon(c).save(OUT / "icons" / f"fog_machine_{c}.png")
    icons = [Image.open(OUT / "icons" / f"fog_machine_{c}.png") for c in COLOURS]
    sheet = Image.new("RGBA", (len(icons) * 144, 144), (139, 139, 139, 255))
    for i, im in enumerate(icons):
        sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 144 + 8, 8))
    sheet.save(OUT / "icons_sheet.png")
    print("bones", bones, "icons", len(icons))


if __name__ == "__main__":
    main()
