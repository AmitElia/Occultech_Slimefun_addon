"""Christmas set: one showcase frame. Every shipped piece (the exported Nexo item models, as players get them) dressed
into a room, and a player in the given skin sitting in the red armchair in the middle, arms up.

python tools/art/xmas/showcase.py <skin.png> <name>       (from the repository root, after f7_nexo.py)
Writes docs/art/furniture/christmas/f8_ship/showcase_<name>.png. The skin isn't copied anywhere.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosses import volley_crone_s4 as v4  # noqa: E402
import f1_style as f1  # noqa: E402

ASSETS = ROOT / "docs/art/furniture/christmas/f7_nexo/Nexo/pack/assets/christmas_furniture"
OUT = ROOT / "docs/art/furniture/christmas/f8_ship"
FACES = ("north", "south", "east", "west", "up", "down")
CENTRE = np.array([6.5 * 16, 0.0, 2.5 * 16])        # the room's middle (model units) goes to the render origin


# ==== the atlas ===============================================================================================================

class Atlas:
    """Shelf-packs every texture into one image; pixel (0, 0) stays clear for faces with no texture."""

    def __init__(self, width=2048):
        self.w, self.x, self.y, self.row = width, 2, 0, 2
        self.parts, self.at = [], {}

    def add(self, key, img):
        if key in self.at:
            return self.at[key]
        img = img.convert("RGBA")
        if self.x + img.width + 2 > self.w:
            self.x, self.y = 2, self.y + self.row + 2
            self.row = 0
        self.at[key] = (self.x, self.y + 2)
        self.parts.append((img, self.at[key]))
        self.x += img.width + 2
        self.row = max(self.row, img.height + 2)
        return self.at[key]

    def image(self):
        h = self.y + self.row + 4
        out = Image.new("RGBA", (self.w, h), (0, 0, 0, 0))
        for img, pos in self.parts:
            out.paste(img, pos)
        return out


def rot(axis, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def box_corners(lo, hi):
    return np.array([[(lo, hi)[xi][0], (lo, hi)[yi][1], (lo, hi)[zi][2]] for xi in (0, 1) for yi in (0, 1)
                     for zi in (0, 1)], float)


BOXES = []
USED = set()


def emit(corners, lo, hi, uv, glow=False):
    """corners in model units (world), uv: face -> [u0, v0, u1, v1] in atlas pixels (or None)."""
    BOXES.append({"corners": (corners - CENTRE).tolist(), "from": list(map(float, lo)), "to": list(map(float, hi)),
                  "glow": glow,
                  "uv": {f: {"uv": uv.get(f) or [0, 0, 0, 0], "texture": 0} for f in FACES}})


# ==== the furniture ==============================================================================================================

def item(atlas, name, block, yaw=0, scale=1.0):
    """One exported item model in a block: `block` (x, y, z), turned `yaw` degrees about the block's centre (0: its
    front faces -z; -90: its back to -x; 90: its back to +x), the tree at its display scale."""
    USED.add(name)
    model = json.loads((ASSETS / "models/item" / f"{name}.json").read_text(encoding="utf-8"))
    tex = Image.open(ASSETS / "textures/item" / f"{name}.png")
    size = tex.width
    ox, oy = atlas.add(name, tex.crop((0, 0, size, size)))           # an animated strip: its first frame
    k = size / 16
    yaw_m = rot("y", yaw)
    base = np.array(block, float) * 16
    for el in model["elements"]:
        lo, hi = np.array(el["from"], float), np.array(el["to"], float)
        corners = box_corners(lo, hi)
        if "rotation" in el:
            r = el["rotation"]
            o = np.array(r["origin"], float)
            corners = (corners - o) @ rot(r["axis"], r["angle"]).T + o
        pivot = np.array([8.0, 0.0, 8.0])
        corners = pivot + (corners - pivot) * scale
        corners = (corners - pivot) @ yaw_m.T + pivot + base
        uv = {f: [ox + fd["uv"][0] * k, oy + fd["uv"][1] * k, ox + fd["uv"][2] * k, oy + fd["uv"][3] * k]
              for f, fd in el["faces"].items()}
        emit(corners, lo, hi, uv, el.get("light_emission", 0) > 0)


def block(atlas, tex_name, x, y, z):
    ox, oy = atlas.add("v_" + tex_name, Image.fromarray(np.asarray(f1.vanilla(tex_name), np.uint8)))
    lo, hi = np.array([x, y, z], float) * 16, np.array([x + 1, y + 1, z + 1], float) * 16
    emit(box_corners(lo, hi), lo, hi, {f: [ox, oy, ox + 16, oy + 16] for f in FACES})


# ==== the player ====================================================================================================================

def skin_faces(u, v, w, h, d):
    """Minecraft's skin layout for a w x h x d box at (u, v): the face name -> [u0, v0, u1, v1] for this renderer's
    face orientation (the player faces -z; their right side is +x)."""
    return {"up": [u + d + w, v + d, u + d, v], "down": [u + d + w, v, u + d + 2 * w, v + d],
            "east": [u, v + d, u + d, v + d + h], "north": [u + d, v + d, u + d + w, v + d + h],
            "west": [u + d + w, v + d, u + 2 * d + w, v + d + h], "south": [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h]}


def part(atlas, lo, hi, uv_at, inflate, pose, place):
    """A skin box lo..hi (player units, feet at 0), inflated, posed (a function on corner arrays) and placed."""
    lo, hi = np.array(lo, float) - inflate, np.array(hi, float) + inflate
    w, h, d = [int(round(t)) for t in (np.array(hi) - np.array(lo) - 2 * inflate)]
    sx, sy = atlas.at["skin"]
    uv = {f: [q + (sx if i % 2 == 0 else sy) for i, q in enumerate(r)] for f, r in skin_faces(*uv_at, w, h, d).items()}
    emit(place(pose(box_corners(lo, hi))), lo, hi, uv)


def player(atlas, skin, seat_top, at):
    """Sitting (legs forward, the hips on the cushion) with both arms raised in a V: 'look what I made!'."""
    atlas.add("skin", skin)
    # slim (3 px) or classic (4 px) arms: a slim skin leaves the 4th column of the arm's front strip clear
    arm_w = 3 if np.asarray(skin)[20:32, 54:56, 3].max() == 0 else 4
    hip = 12.0
    base = np.array([at[0], seat_top + 2 - hip, at[1]], float)    # the hips 2 px over the cushion: thighs rest on it

    def place(c):
        return c + base

    def about(pivot, *turns):
        def f(c):
            out = c - pivot
            for axis, deg in turns:
                out = out @ rot(axis, deg).T
            return out + pivot
        return f

    still = about(np.zeros(3))
    head = about(np.array([0, 24, 0]), ("x", -6))                # chin up a little
    shoulder_r, shoulder_l = np.array([5, 22, 0]), np.array([-5, 22, 0])
    # arms thrown up and out to the sides in a wide V (45 degrees above level), a little forward: "ta-da!"
    arm_r = about(shoulder_r, ("x", 25), ("z", 135))
    arm_l = about(shoulder_l, ("x", 25), ("z", -135))
    leg = lambda px: about(np.array([px, hip, 0]), ("x", 90))    # noqa: E731  thighs forward, as Minecraft sits
    # body, head, arms, legs (inner layer, then the outer layer inflated)
    for lay, inf_head, inf in ((0, 0.0, 0.0), (1, 0.5, 0.25)):
        part(atlas, (-4, 24, -4), (4, 32, 4), (32, 0) if lay else (0, 0), inf_head, head, place)
        part(atlas, (-4, 12, -2), (4, 24, 2), (16, 32) if lay else (16, 16), inf, still, place)
        part(atlas, (4, 12, -2), (4 + arm_w, 24, 2), (40, 32) if lay else (40, 16), inf, arm_r, place)
        part(atlas, (-4 - arm_w, 12, -2), (-4, 24, 2), (48, 48) if lay else (32, 48), inf, arm_l, place)
        part(atlas, (0, 0, -2), (4, 12, 2), (0, 32) if lay else (0, 16), inf, leg(2), place)
        part(atlas, (-4, 0, -2), (0, 12, 2), (0, 48) if lay else (16, 48), inf, leg(-2), place)


# ==== the room ========================================================================================================================

W = 12                                              # the room: x 0..W inside, side walls at -1 and W + 1
DINING_TOP, COFFEE_TOP, SLEIGH_SEAT = 16.0 / 16, 8.6 / 16, 9.5 / 16


def room(atlas):
    for x in range(-1, W + 2):
        for z in range(-3, 7):
            block(atlas, "dark_oak_planks", x, -1, z)
        for y in range(0, 4):
            block(atlas, "spruce_planks", x, y, 6)
    for z in range(1, 6):
        for y in range(0, 4):
            block(atlas, "spruce_planks", -1, y, z)
            block(atlas, "spruce_planks", W + 1, y, z)


def dress(atlas):
    # the wall top: icicle caps all along
    for x in range(-1, W + 2):
        item(atlas, "xmas_icicles", (x, 4, 6))
    # the lit garland round the top of the room: corner to corner, down both side walls to its ends
    item(atlas, "xmas_garland_corner_right_lit", (0, 3, 5))
    for x in range(1, W):
        item(atlas, "xmas_garland_lit", (x, 3, 5))
    item(atlas, "xmas_garland_corner_left_lit", (W, 3, 5))
    for z in (4, 3):
        item(atlas, "xmas_garland_lit", (0, 3, z), yaw=-90)
        item(atlas, "xmas_garland_lit", (W, 3, z), yaw=90)
    item(atlas, "xmas_garland_end_right_lit", (0, 3, 2), yaw=-90)
    item(atlas, "xmas_garland_end_left_lit", (W, 3, 2), yaw=90)
    # the plain garland below it in both corners
    item(atlas, "xmas_garland_corner_right", (0, 2, 5))
    item(atlas, "xmas_garland", (1, 2, 5))
    item(atlas, "xmas_garland_end_left", (2, 2, 5))
    item(atlas, "xmas_garland_end_right", (0, 2, 4), yaw=-90)
    item(atlas, "xmas_garland_corner_left", (W, 2, 5))
    item(atlas, "xmas_garland", (W - 1, 2, 5))
    item(atlas, "xmas_garland_end_right", (W - 2, 2, 5))
    item(atlas, "xmas_garland_end_left", (W, 2, 4), yaw=90)
    # the back wall: the wreath above the chair, string lights and stockings either side
    item(atlas, "xmas_wreath", (6, 2, 5))
    for x in (4, 7):
        item(atlas, "xmas_string_lights", (x, 2, 5))
    for x in (3, 9):
        item(atlas, "xmas_stocking", (x, 2, 5))
    # the floor. The middle: the red armchair, side tables, ottomans as footstools either side, candy canes behind.
    item(atlas, "xmas_armchair_red", (6, 0, 2))
    item(atlas, "xmas_side_table_red", (5, 0, 2))
    item(atlas, "xmas_side_table_green", (7, 0, 2))
    item(atlas, "xmas_ottoman_red", (4, 0, 2))
    item(atlas, "xmas_ottoman_green", (8, 0, 2))
    item(atlas, "xmas_candy_cane", (5, 0, 4))
    item(atlas, "xmas_candy_cane", (7, 0, 4))
    # along the back wall: the two dining tables, each with a present on it
    item(atlas, "xmas_dining_table_red", (3, 0, 5))
    item(atlas, "xmas_dining_table_green", (8, 0, 5))
    # the front: the coffee tables, the middle left clear so the chair is seen whole
    item(atlas, "xmas_coffee_table_red", (2, 0, 0))
    item(atlas, "xmas_coffee_table_green", (9, 0, 0))
    # the picture's right (low x): the tree with presents under it
    item(atlas, "xmas_tree", (1, 0, 4), scale=2.0)
    # the picture's left (high x): the sleigh side on, the green armchair, the snowman and his snow
    item(atlas, "xmas_sleigh", (11, 0, 2), yaw=90)
    item(atlas, "xmas_armchair_green", (10, 0, 4))
    item(atlas, "xmas_snowman", (12, 0, 4))
    item(atlas, "xmas_snow_cubes", (11, 0, 4))
    # a dozen presents, every shape and colour shown at least once (the full range is in showroom_presents.png)
    p = "xmas_present_"
    for name, x, top, z in [("stacked_red", 0, 0, 3), ("cube_gold", 2, 0, 3), ("tall_blue", 0, 0, 2),
                            ("long_green", 1, 0, 2), ("flat_purple", 2, 0, 2),
                            ("cube_white", 3, DINING_TOP, 5), ("stacked_green", 9, DINING_TOP, 5),
                            ("flat_gold", 2, COFFEE_TOP, 0), ("cube_purple", 10, COFFEE_TOP, 0),
                            ("tall_red", 10.4, SLEIGH_SEAT, 2), ("long_white", 11.6, 8.5 / 16, 2),
                            ("tall_purple", 9, 0, 4)]:
        item(atlas, p + name, (x, top, z), yaw=90 if 10 < x < 12 and z == 2 else 0)
    missing = {q.stem for q in (ASSETS / "models/item").glob("*.json")
               if "present" not in q.stem and not q.stem.startswith("xmas_tree_")} - USED   # custom trees: f11
    if missing:
        raise SystemExit(f"not in the showcase: {sorted(missing)}")


def main(argv):
    skin_path, name = Path(argv[0]), argv[1]
    skin = Image.open(skin_path).convert("RGBA").crop((0, 0, 64, 64))
    atlas = Atlas()
    room(atlas)
    dress(atlas)
    player(atlas, skin, seat_top=10, at=(6.5 * 16, 2 * 16 + 8 - 0.06 * 16))   # as Nexo seats you (f7_nexo.seat)
    work = OUT / "_showcase"
    work.mkdir(parents=True, exist_ok=True)
    tex_path = work / "atlas.png"
    atlas.image().save(tex_path)
    # Blender: (x, -z, y) / 16, the room centred on the origin; the camera stands in front (-z) looking in
    views = [{"name": f"showcase_{name}", "location": (0.0, 8.6, 4.6), "target": (0.0, -1.0, 1.05), "scale": 1,
              "player": False, "lens": 23, "res": (1920, 1080)},
             {"name": f"showcase_{name}_close", "location": (0.7, 3.4, 1.85), "target": (0.0, 0.1, 1.2), "scale": 1,
              "player": False, "lens": 34, "res": (1920, 1080)}]
    job = work / "job.json"
    job.write_text(json.dumps({"texture": str(tex_path), "out": OUT.as_posix(), "boxes": BOXES, "views": views,
                               "player_at": (99, 99)}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    import shutil
    shutil.rmtree(work)
    print(OUT / f"showcase_{name}.png", OUT / f"showcase_{name}_close.png", len(BOXES), "boxes")


if __name__ == "__main__":
    main(sys.argv[1:])
