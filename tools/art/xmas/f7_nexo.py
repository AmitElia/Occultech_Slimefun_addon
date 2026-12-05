"""Christmas set, F7: the Nexo pack (plan: docs/art/furniture/christmas/plan.md).

Every approved piece of F1-F6, exported as Nexo furniture:
- a plain vanilla item model per item (assets/christmas_furniture/models/item/<id>.json) with its own square texture
  (assets/christmas_furniture/textures/item/<id>.png), painted by the same painters at the same density (16 texels a block);
- lit pieces (the tree, lit garlands, string lights) get an animated texture: three frames stacked, `.mcmeta`
  frametime 8, the bulb colours taking turns dimming (F3);
- the Nexo item configs (items/christmas_furniture.yml): furniture with a hitbox, seats, lights, rotation and placing.

Vanilla item models allow element turns of -45..45 degrees only (22.5 steps), so a box turned 67.5, 90, 112.5 or 135
degrees is written as the same box turned 90 degrees less with its two sides swapped (a box turned 90 degrees is the
box with its sides swapped). Elements must lie within -16..32 units: the tree (2.9 blocks tall) is written at half
size and shown at scale 2; anything a fraction over is nudged in.

Model space: a block is 0..16 on each axis, the furniture's own block; floor pieces stand on y = 0 centred at
(8, 8), wall pieces hang with their back against z = 16, the front is -z. Offsets, seat heights, hitboxes and
lights were checked in game on Canvas + Nexo 1.29.1 (F7, docs/art/furniture/christmas/f7_nexo/README.md).

Writes docs/art/furniture/christmas/f7_nexo/Nexo/ (pack/ and items/, ready to copy into plugins/Nexo/), a preview
sheet of the textures and a report. Run from the repository root: python tools/art/xmas/f7_nexo.py
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import FACES, Model  # noqa: E402
from bosses import brood_s4 as b4  # noqa: E402
import f1_style as f1  # noqa: E402
import f2_seating as f2  # noqa: E402
import f3_greenery as f3  # noqa: E402
import f4_winter as f4  # noqa: E402
import f5_sled as f5  # noqa: E402
import f6_presents as f6  # noqa: E402
import f8_recipes  # noqa: E402
import f9_zfight  # noqa: E402
import f10_present_gui  # noqa: E402
import f11_tree_head  # noqa: E402
import lava_lamp_s5 as l5  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f7_nexo"
NEXO = OUT / "Nexo"
NS = "christmas_furniture"
GLOW = {"star"} | {f"bulb{k}" for k in range(5)}


def paint(c, f, p, n):
    """Routes a cube to the session that painted it (each session's override chains to the earlier ones)."""
    if "@" in c.mat:
        base = c.mat.split("@")[0]
        if base in ("paper", "paper_lid", "gold"):
            return f6.paint(c, f, p, n)
        return f2.paint(c, f, p, n)
    return f6.paint(c, f, p, n)


f1.paint = paint


# ==== the items ===========================================================================================================

def tagged(builder, variant):
    def build(m):
        builder(m)
        for g in m.groups:
            f2.colour(g, variant)
    return build


def group_cubes(m, skip=("room",)):
    return [c for c in m.cubes if c.group.name not in skip and not c.mat.startswith("v_")]


def wall(dx, dy):
    return (dx, dy, -32.0)


FLOOR = {"floor": True, "wall": False, "roof": False}
WALL = {"floor": False, "wall": True, "roof": False}

ITEMS = []


RIDER_LIFT = 0.76          # Nexo's seat puts a rider's hips about this far above the seat point (measured in game, F7)
THIGH = 2 / 16             # a sitting player's thighs are centred on the hips: lift them half a thigh onto the cushion


def seat(x, top, z):
    """A Nexo seat string for a cushion whose top is `top` blocks above the floor (thighs resting on it)."""
    return f"{x},{round(top + THIGH - RIDER_LIFT, 3)},{z}"


def item(id_, name, build, offset, placing=FLOOR, hitbox=("barrier: 0,0,0",), seats=(), lights=(), lit=False,
         scale=1.0, storage=0):
    ITEMS.append(dict(id=id_, name=name, build=build, offset=offset, placing=placing, hitbox=list(hitbox),
                      seats=list(seats), lights=list(lights), lit=lit, scale=scale, storage=storage))


# Garlands and string lights get a barrier as hitbox: its side is a block face, so the next piece can be placed against
# it in mid-air (Nexo turns a wall piece to face the player, not the face clicked). Nexo drops a light inside a barrier,
# so a lit piece lights the block under it. Their lights don't switch: a right-click on a switchable piece toggles it and a
# sneak + right-click turns it, which leaves no click to place the next piece against it (tested, Nexo 1.29.1).
HANG = ["barrier: 0,0,0"]
HANG_LIGHT = ["0,-1,0 10"]


for v in ("red", "green"):
    item(f"xmas_armchair_{v}", f"{v.title()} Velvet Armchair", tagged(lambda m: f1.armchair(m, (0, 0)), v), (8, 0, 8),
         seats=[seat(0, 10 / 16, -0.06)])   # cushion top 10/16; back against the pillow
    item(f"xmas_ottoman_{v}", f"{v.title()} Velvet Ottoman", lambda m, v=v: f2.ottoman(m, (0, 0), v), (8, 0, 8),
         seats=[seat(0, 10 / 16, 0)])
    item(f"xmas_side_table_{v}", f"Side Table ({v.title()} Doily)", lambda m, v=v: f2.side_table(m, (0, 0), v), (8, 0, 8))
    item(f"xmas_coffee_table_{v}", f"Coffee Table ({v.title()} Runner)", lambda m, v=v: f2.coffee_table(m, (0, 0), v),
         (16, 0, 8), hitbox=["barriers:", "  - 0,0,0", "  - 1,0,0"])
    item(f"xmas_dining_table_{v}", f"Dining Table ({v.title()} Runner)", lambda m, v=v: f2.dining_table(m, (0, 0), v),
         (16, 0, 8), hitbox=["barriers:", "  - 0,0,0", "  - 1,0,0"])
item("xmas_tree", "Christmas Tree", lambda m: f1.tree(m, (0, 0)), (8, 0, 8),
     hitbox=["barriers:", "  - 0,0,0", "  - 0,1,0"], lights=["0,2,0 12"], lit=True, scale=0.5)
for lit in (False, True):
    s = "_lit" if lit else ""
    t = " (Lit)" if lit else ""
    item(f"xmas_garland{s}", f"Garland{t}", lambda m, lit=lit: f3.garland_straight(m, 0, 44, lit), (8, -32, -32),
         placing=WALL, hitbox=HANG, lights=HANG_LIGHT if lit else [], lit=lit)
    for side, hand in ((1, "right"), (-1, "left")):     # side wall on the viewer's right / left
        item(f"xmas_garland_corner_{hand}{s}", f"Garland Corner, {hand.title()}{t}",
             lambda m, lit=lit, side=side: f3.garland_corner(m, 44, lit, side), (56 + (side < 0) * 16, -32, -32),
             placing=WALL, hitbox=HANG, lights=HANG_LIGHT if lit else [], lit=lit)
    for side, hand in ((1, "left"), (-1, "right")):     # the bow at the viewer's left / right: a run's left / right end
        item(f"xmas_garland_end_{hand}{s}", f"Garland End, {hand.title()}{t}",
             lambda m, lit=lit, side=side: f3.garland_end(m, 0, 44, lit, side), (8, -32, -32),
             placing=WALL, hitbox=HANG, lights=HANG_LIGHT if lit else [], lit=lit)
item("xmas_wreath", "Wreath", lambda m: f3.wreath(m, 0, 36), (8, -27, -32), placing=WALL,
     hitbox=["interaction: 0,0,0 1,1"])
item("xmas_string_lights", "String Lights", lambda m: f3.string_lights(m, 0, 24), (0, -10, -32), placing=WALL,
     hitbox=["barriers:", "  - 0,0,0", "  - 1,0,0"], lights=["0,-1,0 10", "1,-1,0 10"], lit=True)
for who in f11_tree_head.HEADS:                    # custom trees: a player's head instead of the star
    item(f"xmas_tree_{who.lower()}", f"{who}'s Christmas Tree", f11_tree_head.tree(who), (8, 0, 8),
         hitbox=["barriers:", "  - 0,0,0", "  - 0,1,0"], lights=["0,2,0 12"], lit=True, scale=0.5)
item("xmas_snowman", "Snowman", lambda m: f4.snowman(m, (0, 0)), (8, 0, 8), hitbox=["barriers:", "  - 0,0,0", "  - 0,1,0"])
item("xmas_snow_cubes", "Snow Cubes", lambda m: f4.snowballs(m, (0, 0)), (8, 0, 8))
item("xmas_candy_cane", "Candy Cane", lambda m: f4.candy_cane(m, (0, 0)), (8, 0, 8),
     hitbox=["interaction: 0,0,0 0.8,1.85"])
item("xmas_icicles", "Icicle Snow Cap", lambda m: f4.icicle_cap(m, (0, 0), 0), (8, 0, 8),
     hitbox=["interaction: 0,0,0 1,0.3"])
item("xmas_stocking", "Stocking", lambda m: f4.stocking(m, 0, 30), (8, -18, -32), placing=WALL,
     hitbox=["interaction: 0,0,0 0.6,1.1"])
item("xmas_sleigh", "Sleigh", tagged(f5.sled, "green"), (8, 0, 8),
     hitbox=["barriers:", "  - 0,0,-1", "  - 0,0,0", "  - 0,0,1"], seats=[seat(0, f5.SEATS["front"], -0.4), seat(0, f5.SEATS["back"], 0.7)])
for shape in ("cube", "flat", "long", "tall", "stacked"):
    for scheme in f6.SCHEMES:
        item(f"xmas_present_{shape}_{scheme}", f"{scheme.title()} Present ({shape.title()})",
             lambda m, shape=shape, scheme=scheme: f6.present(m, shape, scheme, 0, 0), (8, 0, 8),
             storage=f10_present_gui.ROWS[shape])


# ==== geometry: vanilla-legal elements ======================================================================================

def normalise(c):
    """Turns over 45 degrees become a turn 90 less with the box's two sides across that axis swapped (about its own
    centre). Returns the axis index and angle."""
    rot = [float(r) for r in c.rotation]
    axes = [i for i in range(3) if abs(rot[i]) > 1e-6]
    if not axes:
        return None, 0.0
    if len(axes) > 1:
        raise SystemExit(f"{c.name}: turned about two axes {rot}")
    a = axes[0]
    ang = rot[a]
    k = round(ang / 90)
    ang -= 90 * k
    if ang <= -45 - 1e-6:
        ang += 90
        k -= 1
    elif ang > 45 + 1e-6:
        ang -= 90
        k += 1
    if k % 2:
        i, j = [x for x in range(3) if x != a]
        lo, hi = np.array(c.frm, float), np.array(c.to, float)
        centre, half = (lo + hi) / 2, (hi - lo) / 2
        half[i], half[j] = half[j], half[i]
        c.frm, c.to = list(centre - half), list(centre + half)
    new = [0.0, 0.0, 0.0]
    new[a] = ang
    c.rotation = new
    return (a if abs(ang) > 1e-6 else None), ang


def place(cubes, offset, scale):
    """Moves the piece into its block (offset), scales about (8, 0, 8), and nudges anything a fraction over the
    -16..32 bounds back in."""
    off = np.array(offset, float)
    for c in cubes:
        lo, hi = np.array(c.frm, float) + off, np.array(c.to, float) + off
        org = np.array(c.origin, float) + off
        pivot = np.array([8.0, 0.0, 8.0])
        lo, hi, org = pivot + (lo - pivot) * scale, pivot + (hi - pivot) * scale, pivot + (org - pivot) * scale
        shift = np.where(hi > 32, 32 - hi, 0) + np.where(lo < -16, -16 - lo, 0)
        if np.any(np.abs(shift) > 1.0):
            raise SystemExit(f"{c.name} is {shift} out of bounds")
        c.frm, c.to, c.origin = list(lo + shift), list(hi + shift), list(org + shift)


# ==== textures ==============================================================================================================

def faces_of(cubes, scale):
    keys = {}
    for i, c in enumerate(cubes):
        for f in FACES:
            d = [c.to[j] - c.frm[j] for j in range(3)]
            w, h = (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))
            if w < 1e-6 or h < 1e-6 or b4.hidden(c, f):
                continue
            if f11_tree_head.is_skin(c):                         # skin faces: their own texture sizes (f11)
                keys[(i, f)] = (i, f) + f11_tree_head.texels(c, w / scale, h / scale)
                continue
            keys[(i, f)] = (i, f, max(1, round(w / scale)), max(1, round(h / scale)))
    return keys


def pack_square(keys):
    for size in (32, 64, 128, 256, 512):
        b4.SIZE = size
        try:
            positions, used, height = b4.pack({k: (k[2], k[3]) for k in keys.values()})
        except Exception:
            continue
        if used <= size:
            return size, positions
    raise SystemExit("too big for a 512 texture")


def paint_texture(cubes, keys, positions, size):
    img = np.zeros((size, size, 4), np.uint8)
    filled = np.zeros((size, size), bool)
    for (ci, f), key in keys.items():
        x, y, w, h = positions[key]
        cube = cubes[ci]
        point, n = l5.face_frame(cube, f)
        if f11_tree_head.is_skin(cube):
            patch = f11_tree_head.patch(cube, f, w, h)
        else:
            patch = np.zeros((h, w, 4), np.uint8)
            for ty in range(h):
                for tx in range(w):
                    patch[ty, tx] = f1.paint(cube, f, point((tx + 0.5) / w, (ty + 0.5) / h), n)
        y0, y1, x0, x1 = max(0, y - 1), min(size, y + h + 1), max(0, x - 1), min(size, x + w + 1)
        padded = np.pad(patch, ((1, 1), (1, 1), (0, 0)), mode="edge")
        img[y0:y1, x0:x1] = padded[y0 - (y - 1):y1 - (y - 1), x0 - (x - 1):x1 - (x - 1)]
        filled[y0:y1, x0:x1] = True
    return l5.bleed(img, filled)


def unscaled_copy(cubes):
    """Painting samples model-space points, so paint on the cubes as built (before the half-size scale)."""
    return cubes


# ==== export ================================================================================================================

SEPARATE = 0.04            # how far a face moves off another face it shares a plane with (units; 1/400 block)


def inside(small, big, tol=0.011):
    """`small`'s box lies within `big`'s (same turn), allowing for faces that coincide."""
    if small.get("rotation") != big.get("rotation"):
        return False
    return all(big["from"][k] - tol <= small["from"][k] and small["to"][k] <= big["to"][k] + tol for k in range(3))


def separate_faces(elements):
    """Z-fighting fix: wherever two elements have faces in one plane facing the same way and overlapping, the smaller
    face moves SEPARATE units: into its element when that element sits inside the other (a leaf core, a stripe), out
    of it otherwise (a doily on a table top, trim on a side). Repeats until f9_zfight finds none."""
    axis = {"east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1), "south": (2, 1), "north": (2, -1)}
    for _ in range(8):
        found = f9_zfight.fights({"elements": elements})
        if not found:
            return
        moved = set()
        for ea, fa, eb, fb, _area in found:
            a, b = elements[ea], elements[eb]
            size = lambda el, f: np.prod([el["to"][k] - el["from"][k] for k in range(3) if k != axis[f][0]])  # noqa: E731
            small, big, f, si = (a, b, fa, ea) if (size(a, fa), -ea) < (size(b, fb), -eb) else (b, a, fb, eb)
            if (si, f) in moved:
                continue
            moved.add((si, f))
            k, sign = axis[f]
            step = -SEPARATE if inside(small, big) else SEPARATE
            key = "to" if sign > 0 else "from"
            new = small[key][k] + sign * step
            if not -16 <= new <= 32:                            # at the model's size limit: move it in instead
                new = small[key][k] - sign * step
            small[key][k] = round(new, 4)
    left = f9_zfight.fights({"elements": elements})
    if left:
        raise SystemExit(f"z-fighting left after separating: {left[:5]}")


def export(spec):
    m = Model(spec["id"])
    spec["build"](m)
    cubes = group_cubes(m)
    axes = [normalise(c) for c in cubes]
    frames = []
    nframes = f3.FRAMES if spec["lit"] else 1
    keys = faces_of(cubes, 1.0)
    size, positions = pack_square(keys)
    for k in range(nframes):
        f3.FRAME = k
        f1.BULBS = [f3.dim(col) if (i + k) % f3.FRAMES == 0 else col for i, col in enumerate(f3.F1_BULBS)]
        frames.append(paint_texture(cubes, keys, positions, size))
    f3.FRAME = 0
    f1.BULBS = list(f3.F1_BULBS)
    place(cubes, spec["offset"], spec["scale"])
    elements = []
    for i, c in enumerate(cubes):
        axis, ang = axes[i]
        faces = {}
        for f in FACES:
            key = keys.get((i, f))
            if key is None:
                continue
            x, y, w, h = positions[key]
            s = 16.0 / size
            faces[f] = {"uv": [round(x * s, 4), round(y * s, 4), round((x + w) * s, 4), round((y + h) * s, 4)],
                        "texture": "#0"}
        if not faces:
            continue
        el = {"from": [round(v, 4) for v in c.frm], "to": [round(v, 4) for v in c.to], "faces": faces}
        if axis is not None:
            el["rotation"] = {"origin": [round(v, 4) for v in c.origin], "axis": "xyz"[axis], "angle": ang}
        if c.mat in GLOW:
            el["light_emission"] = 15
        elements.append(el)
    tex = f"{NS}:item/{spec['id']}"
    separate_faces(elements)
    model = {"textures": {"0": tex, "particle": tex}, "elements": elements, "display": held_display(elements)}
    mdir = NEXO / "pack/assets" / NS / "models/item"
    tdir = NEXO / "pack/assets" / NS / "textures/item"
    mdir.mkdir(parents=True, exist_ok=True)
    tdir.mkdir(parents=True, exist_ok=True)
    (mdir / f"{spec['id']}.json").write_text(json.dumps(model, separators=(",", ":")) + "\n", encoding="utf-8")
    if nframes > 1:
        strip = np.concatenate(frames, axis=0)
        Image.fromarray(strip, "RGBA").save(tdir / f"{spec['id']}.png")
        (tdir / f"{spec['id']}.png.mcmeta").write_text(json.dumps({"animation": {"frametime": 8}}) + "\n",
                                                       encoding="utf-8")
    else:
        Image.fromarray(frames[0], "RGBA").save(tdir / f"{spec['id']}.png")
    lo = np.min([el["from"] for el in elements], axis=0)
    hi = np.max([el["to"] for el in elements], axis=0)
    return {"id": spec["id"], "elements": len(elements), "texture": size, "frames": nframes,
            "bounds": [lo.round(2).tolist(), hi.round(2).tolist()]}


HELD = {                      # context: (rotation, size in units the model's longest side is fitted to, lift)
    "gui": ([30, 225, 0], 15, 0), "fixed": ([0, 180, 0], 12, 0), "ground": ([0, 0, 0], 5, 1.5),
    "head": ([0, 180, 0], 12, 0),
    "firstperson_righthand": ([0, 45, 0], 7, 1), "firstperson_lefthand": ([0, 225, 0], 7, 1),
    "thirdperson_righthand": ([75, 45, 0], 6, 2.5), "thirdperson_lefthand": ([75, 225, 0], 6, 2.5),
}


def held_display(elements):
    """Item display transforms so the item reads at a normal size in the hand, the inventory and on the ground; the
    placed furniture uses display_transform NONE, which none of these touch."""
    lo = np.min([el["from"] for el in elements], axis=0)
    hi = np.max([el["to"] for el in elements], axis=0)
    centre, span = (lo + hi) / 2, float((hi - lo).max())
    out = {}
    for ctx, (rot, size, lift) in HELD.items():
        k = min(size / span, 4.0)
        r = np.radians(rot)
        mx = np.array([[1, 0, 0], [0, np.cos(r[0]), -np.sin(r[0])], [0, np.sin(r[0]), np.cos(r[0])]])
        my = np.array([[np.cos(r[1]), 0, np.sin(r[1])], [0, 1, 0], [-np.sin(r[1]), 0, np.cos(r[1])]])
        t = -(mx @ my @ (centre - 8)) * k + np.array([0, lift, 0])      # recentre the model on the slot or hand
        out[ctx] = {"rotation": rot, "translation": [round(float(np.clip(v, -80, 80)), 3) for v in t],
                    "scale": [round(k, 4)] * 3}
    return out


def yaml_item(spec):
    lines = [f"{spec['id']}:",
             f"  itemname: \"<white>{spec['name']}\"",
             "  material: PAPER",
             "  Pack:",
             f"    model: {NS}:item/{spec['id']}",
             "  Mechanics:",
             "    furniture:",
             "      properties:",
             "        display_transform: NONE"]
    if spec["scale"] != 1.0:
        k = round(1 / spec["scale"], 3)
        lines.append(f"        scale: {k},{k},{k}")
    lines += ["      rotatable:", "        rotatable: true", "        on_sneak: true"]   # a plain right-click sits or toggles
    lines.append("      restricted_rotation: VERY_STRICT")
    lines.append("      limited_placing:")
    for k, v in spec["placing"].items():
        lines.append(f"        {k}: {str(v).lower()}")
    boxes = {"barriers": [], "interactions": []}            # Nexo: hitbox.barriers ("x,y,z"), hitbox.interactions
    kind = None                                               # ("x,y,z width,height")
    for h in spec["hitbox"]:
        if h.startswith("  - "):
            boxes[kind].append(h[4:])
        elif h.endswith(":"):
            kind = h[:-1]
        else:
            k, v = h.split(": ", 1)
            boxes[k + "s"].append(v)
    lines.append("      hitbox:")
    for k, v in boxes.items():
        if v:
            lines.append(f"        {k}:")
            lines += [f"          - \"{s}\"" for s in v]
    if spec["seats"]:
        lines.append("      seats:")
        lines += [f"        - \"{s}\"" for s in spec["seats"]]
    if spec["lights"]:                                        # Nexo: lights.toggleable + lights.lights ("x,y,z level")
        lines.append("      lights:")
        chain = spec["id"].startswith(("xmas_garland", "xmas_string_lights"))
        lines.append(f"        toggleable: {str(not chain).lower()}")   # see HANG: a switch would block chaining
        lines.append("        lights:")
        lines += [f"          - \"{s}\"" for s in spec["lights"]]
    if spec["storage"]:                                       # presents: SHULKER keeps the contents in the item
        lines += ["      storage:", "        type: SHULKER", f"        rows: {spec['storage']}",
                  f"        title: \"{f10_present_gui.title(spec['storage'])}\"",
                  "        open_sound: minecraft:item.bundle.drop_contents", "        close_sound: minecraft:item.bundle.insert"]
    return "\n".join(lines)


def preview(reports):
    tiles = []
    for r in reports:
        img = Image.open(NEXO / "pack/assets" / NS / "textures/item" / f"{r['id']}.png").convert("RGBA")
        img = img.crop((0, 0, img.width, img.width))
        tiles.append(img.resize((128, 128), Image.NEAREST))
    cols = 10
    sheet = Image.new("RGBA", (cols * 132, ((len(tiles) + cols - 1) // cols) * 132), (40, 40, 48, 255))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, ((i % cols) * 132 + 2, (i // cols) * 132 + 2))
    sheet.save(OUT / "textures_sheet.png")


def main():
    if NEXO.exists():
        shutil.rmtree(NEXO)
    NEXO.mkdir(parents=True)
    reports = [export(spec) for spec in ITEMS]
    (NEXO / "items").mkdir(parents=True, exist_ok=True)
    head = ("# Christmas furniture (docs/art/furniture/christmas). Generated by tools/art/xmas/f7_nexo.py.\n"
            "# Tested in game on Canvas + Nexo 1.29.1 (F7). Right-click sits or switches lights; sneak + right-click "
            "turns a piece.\n")
    (NEXO / "items/christmas_furniture.yml").write_text(head + "\n\n".join(yaml_item(s) for s in ITEMS) + "\n",
                                                   encoding="utf-8")
    for rel, text in f8_recipes.files().items():                 # crafting recipes (f8_recipes.py)
        (NEXO / rel).parent.mkdir(parents=True, exist_ok=True)
        (NEXO / rel).write_text(text, encoding="utf-8")
    for rel, data in f10_present_gui.files().items():           # present storage screens (f10_present_gui.py)
        (NEXO / rel).parent.mkdir(parents=True, exist_ok=True)
        (NEXO / rel).write_bytes(data)
    uncraftable = {s["id"] for s in ITEMS} - f8_recipes.craftable()
    if uncraftable:
        raise SystemExit(f"no recipe for {sorted(uncraftable)}")
    preview(reports)
    (OUT / "export_report.json").write_text(json.dumps(reports, indent=1) + "\n", encoding="utf-8")
    bad = [r for r in reports if min(r["bounds"][0]) < -16 or max(r["bounds"][1]) > 32]
    print(len(reports), "items;", "out of bounds:", [r["id"] for r in bad])
    for r in reports[:12]:
        print(r)


if __name__ == "__main__":
    main()
