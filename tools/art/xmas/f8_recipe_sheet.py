"""Christmas set: one image of the crafting recipes, each grid next to the piece it makes.

Every piece is rendered as an icon from its exported item model (the shipped JSON and texture, one Blender run each),
the ingredients are the vanilla item / block textures from the 26.2 client. Families that repeat one pattern (left /
right flips, lighting, re-dyed presents) are shown once with a caption saying what else they cover.

Writes docs/art/furniture/christmas/f8_ship/recipes.png. Run from the repository root after f7_nexo.py:
python tools/art/xmas/f8_recipe_sheet.py
"""
import io
import json
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
import f1_style as f1  # noqa: E402
import f8_recipes as r  # noqa: E402
import showcase as sc  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f8_ship"
WORK = OUT / "_icons"
ICON = 160                                                   # icon render size (px)


# ==== icons of the pieces ==========================================================================================

def render_icon(name):
    sc.BOXES.clear()
    atlas = sc.Atlas()
    sc.item(atlas, name, (0, 0, 0), scale=2.0 if name == "xmas_tree" else 1.0)
    pts = np.vstack([np.array(b["corners"]) for b in sc.BOXES])
    lo, hi = pts.min(0), pts.max(0)
    mid = (lo + hi) / 2
    mid[1] = lo[1]                                              # stand it on the renderer's floor (height 0)
    for b in sc.BOXES:
        b["corners"] = (np.array(b["corners"]) - mid).tolist()
    target = (0.0, 0.0, float(hi[1] - lo[1]) / 32)             # Blender (x, -z, y): aim at its middle
    span = float(np.linalg.norm(hi - lo)) / 16
    d = np.array([0.75, 1.5, 1.0]) / np.linalg.norm([0.75, 1.5, 1.0])
    work = WORK / name
    work.mkdir(parents=True, exist_ok=True)
    tex = work / "atlas.png"
    atlas.image().save(tex)
    view = {"name": "icon", "location": tuple(d * (span * 3 + 4) + np.array(target)), "target": target, "scale": span * 1.02,
            "player": False, "res": (ICON, ICON)}
    job = work / "job.json"
    job.write_text(json.dumps({"texture": str(tex), "out": work.as_posix(), "boxes": sc.BOXES, "views": [view],
                               "player_at": (99, 99)}), encoding="utf-8")
    return job


def render_all(names):
    jobs = [render_icon(n) for n in names]                       # built one by one (shared module state)

    def run(job):
        res = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                              str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                             capture_output=True, text=True)
        if "TEXTURED_RENDER_DONE" not in res.stdout:
            raise SystemExit(res.stdout[-2000:] + res.stderr[-2000:])

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run, jobs))
    return {n: Image.open(WORK / n / "icon.png").convert("RGBA") for n in names}


def cropped(icon):
    """The icon trimmed to the piece (pixels that differ from the studio background), squared."""
    a = np.asarray(icon.convert("RGB")).astype(int)
    bg = a[2, 2]
    mask = np.abs(a - bg).sum(2) > 40
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return icon
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = max(x1 - x0, y1 - y0) + 6
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    return icon.crop((cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side))


# ==== vanilla ingredient textures ====================================================================================

BLOCK_TEX = {"RED_CARPET": "red_wool", "GREEN_CARPET": "green_wool", "SPRUCE_SLAB": "spruce_planks", "SNOW": "snow",
             "SNOW_BLOCK": "snow", "SPRUCE_LEAVES": "spruce_leaves"}
LEAF_TINT = (97, 153, 97)
CACHE = {}


def vanilla_icon(mat):
    if mat in CACHE:
        return CACHE[mat]
    name = mat.lower()
    with zipfile.ZipFile(f1.CLIENT) as z:
        names = set(z.namelist())
        path = f"assets/minecraft/textures/item/{name}.png"
        if mat in BLOCK_TEX or path not in names:
            path = f"assets/minecraft/textures/block/{BLOCK_TEX.get(mat, name)}.png"
        img = Image.open(io.BytesIO(z.read(path))).convert("RGBA").crop((0, 0, 16, 16))
    a = np.array(img).astype(float)
    if mat == "SPRUCE_LEAVES":
        a[..., :3] *= np.array(LEAF_TINT) / 255
    if mat == "SPRUCE_SLAB":
        a[:8, :, 3] = 0                                         # a slab: the bottom half of the planks
    if mat.endswith("_CARPET"):
        a[:15, :, 3] = 0
        a[13:, :, 3] = 255
    CACHE[mat] = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    return CACHE[mat]


# ==== the cards ======================================================================================================

def cards():
    """(title, grid of 9 ingredient ids or None, result id, amount, shapeless, caption)."""
    out = []
    for res, (rows, keys, amount) in r.SHAPED.items():
        g = [None] * 9
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != " ":
                    g[y * 3 + x] = keys[ch]
        out.append((res, g, res, amount, False, ""))

    def sl(key, caption=""):
        res, parts, amount = r.SHAPELESS[key]
        g = [x for x, n in parts for _ in range(n)] + [None] * 9
        return (res, g[:9], res, amount, True, caption)

    out.append(sl("xmas_snow_cubes"))
    out.append(sl("xmas_garland_end_left"))
    out.append(sl("xmas_garland_corner_right"))
    out.append(sl("xmas_garland_end_right_from_end_left", "flips left / right: ends, corners, plain or lit"))
    out.append(sl("xmas_garland_lit", "lights any garland piece"))
    out.append(sl("xmas_present_stacked_red", "cube + flat, any one colour"))
    for scheme in ("green", "blue", "white", "gold", "purple"):
        out.append(sl(f"xmas_present_cube_{scheme}_dyed", "any shape: red present + its two colours"))
    return out


BG, CARD, SLOT, SLOT_D, SLOT_L = (24, 22, 30), (40, 37, 50), (139, 139, 139), (55, 55, 55), (255, 255, 255)
S = 42                                                        # slot size


def slot(img, x, y, icon):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + S - 1, y + S - 1], fill=SLOT)
    d.line([x, y, x + S - 1, y], fill=SLOT_D, width=2)
    d.line([x, y, x, y + S - 1], fill=SLOT_D, width=2)
    d.line([x, y + S - 1, x + S - 1, y + S - 1], fill=SLOT_L, width=2)
    d.line([x + S - 1, y, x + S - 1, y + S - 1], fill=SLOT_L, width=2)
    if icon is not None:
        ic = icon.resize((S - 8, S - 8), Image.NEAREST if icon.width <= 16 else Image.LANCZOS)
        img.alpha_composite(ic, (x + 4, y + 4))


def label(id_):
    return id_.replace("xmas_", "").replace("_", " ")


def main():
    data = cards()
    names = sorted({c[2] for c in data} | {x for c in data for x in c[1] if x and x.startswith("xmas_")})
    icons = render_all(names)
    cw, ch, cols, pad, top = 3 * S + 60 + 150 + 30, 3 * S + 74, 5, 14, 70
    rows = (len(data) + cols - 1) // cols
    img = Image.new("RGBA", (pad + cols * (cw + pad), top + rows * (ch + pad)), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((pad, 18), "Christmas furniture: crafting recipes (crafting table)", font=sheet._font(30), fill=(240, 232, 214))
    for i, (title, grid, res, amount, shapeless, caption) in enumerate(data):
        x0, y0 = pad + (i % cols) * (cw + pad), top + (i // cols) * (ch + pad)
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=10, fill=CARD)
        gx, gy = x0 + 12, y0 + 12
        for k in range(9):
            ing = grid[k]
            icon = None if ing is None else (cropped(icons[ing]) if ing.startswith("xmas_") else vanilla_icon(ing))
            slot(img, gx + (k % 3) * S, gy + (k // 3) * S, icon)
        ax = gx + 3 * S + 10
        ay = gy + int(1.5 * S)
        d.polygon([(ax, ay - 8), (ax + 26, ay - 8), (ax + 26, ay - 16), (ax + 42, ay), (ax + 26, ay + 16),
                   (ax + 26, ay + 8), (ax, ay + 8)], fill=(200, 190, 170))
        big = icons[res].resize((150, 150), Image.LANCZOS)
        img.alpha_composite(big, (ax + 50, gy - 6))
        if amount > 1:
            d.text((ax + 50 + 150 - 34, gy + 108), f"x{amount}", font=sheet._font(24), fill=(255, 255, 255))
        d.text((gx, gy + 3 * S + 8), label(res), font=sheet._font(17), fill=(240, 232, 214))
        sub = ("shapeless" + (": " + caption if caption else "")) if shapeless else caption
        if sub:
            d.text((gx, gy + 3 * S + 30), sub, font=sheet._font(13), fill=(170, 162, 150))
    img.convert("RGB").save(OUT / "recipes.png")
    shutil.rmtree(WORK)
    print(OUT / "recipes.png", img.size, len(data), "cards")


if __name__ == "__main__":
    main()
