"""Christmas set: a custom tree topped with a star made of a player's head (first one: 500am's).

The tree is F1's tree as shipped with its star taken off. In its place: a star in the player's skin. It's cubes, as
vanilla item models must be: the head itself (5 x 5, its own skin faces, hat layer over them) with five points
growing out of it (at 0, +-67.5 and +-135 degrees, the nearest a five-point star gets to Minecraft's 22.5-degree
turns). Each point is two squares turned onto a corner, the outer one smaller, so it tapers to a tip; the points wear
the top of the head's hair, so they read as spikes of the same hair.

The first version put a small cube head (6 texels, hat layer at 9/8) on the tip: `head_on_top` still builds that.

The skin is baked into the item's texture: a later skin change doesn't show until the pack is rebuilt. Skins live in
references/skins/<name>.png (gitignored: a player's skin isn't kept in the public repo). Fetch one from Mojang with:
python tools/art/xmas/f11_tree_head.py fetch <name>
Review renders (after f7_nexo.py): python tools/art/xmas/f11_tree_head.py review <name>
"""
import base64
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import f1_style as f1  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SKINS = ROOT / "references/skins"
HEAD = 6.0                       # head size in tree units (texels at full size); the star was 4.6 across
HAT = HEAD * 9 / 8               # the hat layer, inflated like Minecraft's (0.5 px a side on an 8 px head)
HEADS = ["500am"]                # one custom tree per name: item xmas_tree_<name>


def skin(name):
    path = SKINS / f"{name}.png"
    if not path.exists():
        raise SystemExit(f"no skin for {name}: python tools/art/xmas/f11_tree_head.py fetch {name}")
    return Image.open(path).convert("RGBA").crop((0, 0, 64, 64))


def fetch(name):
    """Downloads a player's current skin from Mojang into references/skins."""
    with urllib.request.urlopen(f"https://api.mojang.com/users/profiles/minecraft/{name}") as r:
        uuid = json.load(r)["id"]
    with urllib.request.urlopen(f"https://sessionserver.mojang.com/session/minecraft/profile/{uuid}") as r:
        prop = json.load(r)["properties"][0]["value"]
    url = json.loads(base64.b64decode(prop))["textures"]["SKIN"]["url"].replace("http://", "https://")
    SKINS.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as r:
        (SKINS / f"{name}.png").write_bytes(r.read())
    print(SKINS / f"{name}.png")


def bare_tree(m):
    f1.tree(m, (0, 0))
    for c in [c for c in m.cubes if c.name.startswith("tree_star")]:
        m.cubes.remove(c)
        c.group.children.remove(c)


STAR_BODY = 4.0                  # the face: 8 skin pixels across 4 units (the old star was 4.6 across)
PX = 8 / STAR_BODY               # skin pixels a unit
CELL = 1 / PX                    # one skin pixel, in units: the star is drawn on this grid, so its pixels are the skin's
STAR_R = 12.0                    # outer points, in skin pixels from the centre
STAR_IN = 5.6                    # the notches between them: chunky enough that the eyes stay whole
STAR_CELLS = 9                   # depth, in skin pixels (4.5 units: more than the tip's 3.5, which never shows through)


def star_mask():
    """{row: [(col0, col1), ...]}: the five-point star (point up) on the skin-pixel grid, as runs of cells. Cell
    (col, row) spans [col, col+1) right and [row, row+1) down from the centre; the face is cols/rows -4..3."""
    pts = []
    for k in range(10):
        a = np.radians(36 * k)
        r = STAR_R if k % 2 == 0 else STAR_IN
        pts.append((r * np.sin(a), -r * np.cos(a)))               # x right, y down

    def inside(x, y):
        hit = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit
    n = int(np.ceil(STAR_R)) + 1
    rows = {}
    for row in range(-n, n):
        runs, start = [], None
        for col in range(-n, n + 1):
            on = col < n and inside(col + 0.5, row + 0.5)
            if on and start is None:
                start = col
            if not on and start is not None:
                runs.append((start, col)); start = None
        if runs:
            rows[row] = runs
    return rows


def star_geometry():
    """[(name, centre, size)] around the star's centre: one box per run of cells in a row."""
    parts = []
    for row, runs in sorted(star_mask().items()):
        for j, (c0, c1) in enumerate(runs):
            parts.append((f"r{row + 20:02d}_{j}", ((c0 + c1) / 2 * CELL, -(row + 0.5) * CELL, 0.0),
                          ((c1 - c0) * CELL, CELL, STAR_CELLS * CELL)))
    return parts


def tree(name):
    """The item builder: F1's tree, its star swapped for a star in `name`'s skin."""
    def build(m):
        bare_tree(m)
        parts = star_geometry()
        top = f1.TIERS[-1][2]                                     # the tree's tip
        cy = top + 2.0                                            # the star's centre: its notch sits on the tip
        g = m.group("tree_skinstar", (0, cy, 0))
        for nm, c, size in parts:
            g.box(f"tree_skinstar_{nm}", (c[0], cy + c[1], c[2]), size, f"skin_star@{name}")
    return build


def head_on_top(name):
    """The first version: a small cube head on the tip."""
    def build(m):
        bare_tree(m)
        top = f1.TIERS[-1][2]                                     # the tree's tip
        y = top - 0.5 + HEAD / 2                                  # the head sits on the tip, a little sunk in
        # own bones: the head would count as buried inside the hat and lose its faces
        m.group("tree_head", (0, y, 0)).box("tree_head", (0, y, 0), (HEAD, HEAD, HEAD), f"skin_head@{name}")
        m.group("tree_hat", (0, y, 0)).box("tree_hat", (0, y, 0), (HAT, HAT, HAT), f"skin_hat@{name}")
    return build


def is_skin(cube):
    return cube.mat.startswith("skin_")


def texels(cube, w, h):
    """Texture size of a face w x h units: a head face shows the skin's 8 x 8, a star face gets 2 texels a unit."""
    if cube.mat.startswith(("skin_head", "skin_hat")):
        return 8, 8
    return max(1, round(w * PX * 2)), max(1, round(h * PX * 2))   # two texels a skin pixel: crisp on turned points


# Minecraft's head layout: face -> [u0, v0, u1, v1] in the skin (u0 > u1: mirrored), for a head facing -z whose right
# side is +x (the same table showcase.py draws S4MURAI with). The hat layer is the same 32 px to the right.
HEAD_UV = {"up": [16, 8, 8, 0], "down": [16, 0, 24, 8], "east": [0, 8, 8, 16], "north": [8, 8, 16, 16],
           "west": [16, 8, 24, 16], "south": [24, 8, 32, 16]}


def head_face(name, face):
    """The skin's 8 x 8 image for one face of the head, the hat layer drawn over it, turned the way Minecraft maps it
    onto a cube face (as an RGBA array, [row, col])."""
    out = None
    for dx in (0, 32):
        u0, v0, u1, v1 = HEAD_UV[face]
        img = skin(name).crop((min(u0, u1) + dx, min(v0, v1), max(u0, u1) + dx, max(v0, v1)))
        if u0 > u1:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        if v0 > v1:
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
        a = np.asarray(img, np.uint8).copy()
        if out is None:
            out = a
            out[..., 3] = 255
        else:
            over = a[..., 3] > 127
            out[over] = a[over]
    return out


def star_front(name, back):
    """The face (or the back of the head) as seen from the front, [row down][col towards +x], the hat over it."""
    img = head_face(name, "south" if back else "north")
    return img if back else img[:, ::-1]                          # a north face's u runs from +x to -x


def star_pixel(img, hair, col, row):
    """Pixel (col, row) of the star, cols/rows -4..3 being the face: beyond it the nearest edge pixel (hair strands
    running out into the points), and below the chin the top of the head's hair tiled (not a stretched chin)."""
    c, r = col + 4, row + 4
    if r > 7:
        return hair[r % 8, c % 8]
    return img[min(max(r, 0), 7), min(max(c, 0), 7)]


def star_patch(cube, face, w, h):
    """A star face. Front and back show the face and the back of the head at the star's pixel grid, the points
    carrying on the nearest edge (hair strands; under the chin, the hair of the top of the head); the sides between them take the colour of the front or back pixel they edge,
    the way Minecraft extrudes a flat item."""
    import lava_lamp_s5 as l5
    name = cube.mat.split("@")[1]
    point, n = l5.face_frame(cube, face)
    cy = cube.group.origin[1]
    hair = head_face(name, "up")
    out = np.zeros((h, w, 4), np.uint8)
    for ty in range(h):
        for tx in range(w):
            q = np.asarray(point((tx + 0.5) / w, (ty + 0.5) / h), float) - np.asarray(n, float) * CELL * 0.5
            back = q[2] > 0 if abs(n[2]) < 0.5 else n[2] > 0
            col = int(np.floor(q[0] / CELL))
            row = int(np.floor((cy - q[1]) / CELL))
            out[ty, tx] = star_pixel(star_front(name, back), hair, col, row)
    out[..., 3] = 255
    return out


def patch(cube, face, w, h):
    """The texture for one face of a skin cube: a head face shows the skin's 8 x 8 face, turned the way Minecraft maps
    it; a star face is projected (star_patch)."""
    kind, name = cube.mat.split("@")
    if kind == "skin_star":
        return star_patch(cube, face, w, h)
    u0, v0, u1, v1 = HEAD_UV[face]
    dx = 32 if kind == "skin_hat" else 0
    img = skin(name).crop((min(u0, u1) + dx, min(v0, v1), max(u0, u1) + dx, max(v0, v1)))
    if u0 > u1:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if v0 > v1:
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
    out = np.asarray(img.resize((w, h), Image.NEAREST), np.uint8).copy()
    if kind == "skin_head":
        out[..., 3] = 255                                         # the inner head is always solid
    else:
        out[..., 3] = np.where(out[..., 3] > 127, 255, 0)        # the hat: cut out, no half-clear pixels
    return out




def review(name):
    """Renders the exported item (as players get it) beside the plain tree: docs/art/furniture/christmas/f11_tree_head/."""
    import subprocess
    import shutil
    import showcase as sc
    out = ROOT / "docs/art/furniture/christmas/f11_tree_head"
    out.mkdir(parents=True, exist_ok=True)
    sc.CENTRE = np.array([1.5 * 16, 0.0, 1.5 * 16])            # the custom tree's block centre goes to the origin
    atlas = sc.Atlas()
    for x in range(-2, 6):
        for z in range(-2, 5):
            sc.block(atlas, "dark_oak_planks", x, -1, z)
    for x in range(-2, 6):
        for y in range(0, 4):
            sc.block(atlas, "spruce_planks", x, y, 4)
    sc.item(atlas, f"xmas_tree_{name.lower()}", (1, 0, 1), scale=2.0)
    sc.item(atlas, "xmas_tree", (3, 0, 1), scale=2.0)
    work = out / "_work"
    work.mkdir(exist_ok=True)
    tex = work / "atlas.png"
    atlas.image().save(tex)
    head = 2.75                                                  # the head's centre, blocks above the floor
    views = [{"name": "tree", "location": (1.9, 5.2, 2.6), "target": (0.9, 0.0, 1.45), "scale": 1, "player": False,
              "lens": 30, "res": (1600, 1200)},
             {"name": "head_front", "location": (0.35, 1.25, head + 0.25), "target": (0.0, 0.0, head - 0.05),
              "scale": 1, "player": False, "lens": 40, "res": (1200, 1200)},
             {"name": "head_back", "location": (-0.55, -1.15, head + 0.35), "target": (0.0, 0.0, head - 0.05),
              "scale": 1, "player": False, "lens": 40, "res": (1200, 1200)}]
    job = work / "job.json"
    job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": sc.BOXES, "views": views,
                               "player_at": (99, 99)}), encoding="utf-8")
    r = subprocess.run([str(f1.v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    shutil.rmtree(work)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "review":
        review(sys.argv[2])
    else:
        print(__doc__)
