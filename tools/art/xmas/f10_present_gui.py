"""Christmas set: the present's storage screen. Presents are Nexo SHULKER storage (they keep what's inside when picked
up), with one row of 9 slots each. The screen is a font glyph in the title (Nexo `glyphs/`), drawn over the vanilla
chest screen of that size: red wrapping paper with a candy-cane border, snow and holly on top, a string of lights by
the title, a gold ribbon and bow over the cream inventory panel.

The glyph covers exactly the pixels the vanilla screen draws (its shape is rebuilt from generic_54.png), so nothing
of the grey screen shows. Vanilla layout for a chest of r rows: height 114 + 18r, slot boxes at x 7 + 18c,
y 17 + 18i (container), 30 + 18r + 18i (inventory), 88 + 18r (hotbar); the "Inventory" label at y 20 + 18r.

Imported by f7_nexo.py, which writes the files. Run on its own for a preview (f8_ship/present_gui.png):
python tools/art/xmas/f10_present_gui.py
"""
import io
import math
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import f1_style as f1  # noqa: E402  (CLIENT: the 26.2 client jar, for the vanilla screen shape and preview icons)

ROOT = Path(__file__).resolve().parents[3]
NS = "christmas_furniture"
ROWS = {"flat": 1, "long": 1, "cube": 1, "tall": 1, "stacked": 1}   # Nexo storage sizes in whole rows; the user chose 9 slots
TITLE = "Present"
TITLE_COLOUR = "#fff1d0"

OUTLINE = (42, 13, 16)
RED, WHITE = (200, 32, 46), (244, 239, 230)
RED_SH, WHITE_SH = (150, 20, 32), (205, 196, 186)
PAPER, PAPER_HI, PAPER_LO = (165, 31, 42), (190, 54, 64), (140, 24, 34)
GOLD_LO, GOLD, GOLD_HI = (138, 90, 18), (217, 165, 32), (246, 215, 107)
CREAM, CREAM_LO = (239, 228, 204), (222, 207, 178)
SNOW, SNOW_SH = (255, 255, 255), (206, 222, 236)
LEAF, LEAF_LO, LEAF_HI = (31, 107, 44), (18, 64, 25), (63, 154, 74)
BERRY, BERRY_HI = (216, 32, 44), (255, 150, 150)
C_SLOT = ((77, 10, 16), (229, 122, 128), (125, 24, 32))          # container slot: top-left, bottom-right, inside
P_SLOT = ((107, 97, 82), (255, 253, 246), (169, 159, 140))       # inventory slot


def height(rows):
    return 114 + 18 * rows


def vanilla_mask(rows):
    """Alpha of the vanilla chest screen with `rows` rows: generic_54's top (17 + 18r) and its bottom 96 rows."""
    with zipfile.ZipFile(f1.CLIENT) as z:
        src = Image.open(io.BytesIO(z.read("assets/minecraft/textures/gui/container/generic_54.png"))).convert("RGBA")
    top = 17 + 18 * rows
    img = Image.new("RGBA", (176, height(rows)))
    img.paste(src.crop((0, 0, 176, top)), (0, 0))
    img.paste(src.crop((0, 126, 176, 222)), (0, top))
    return [[img.getpixel((x, y))[3] > 0 for x in range(176)] for y in range(height(rows))]


def depth_map(mask):
    """Steps (8-neighbour) from each opaque pixel to the outside."""
    h, w = len(mask), len(mask[0])
    d = [[0 if mask[y][x] else -1 for x in range(w)] for y in range(h)]
    edge = [(x, y) for y in range(h) for x in range(w) if mask[y][x] and any(
        not (0 <= x + i < w and 0 <= y + j < h) or not mask[y + j][x + i]
        for i in (-1, 0, 1) for j in (-1, 0, 1))]
    big = 99
    for y in range(h):
        for x in range(w):
            if d[y][x] == 0:
                d[y][x] = big
    for x, y in edge:
        d[y][x] = 0
    frontier = edge
    while frontier:
        nxt = []
        for x, y in frontier:
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    u, v = x + i, y + j
                    if 0 <= u < w and 0 <= v < h and d[v][u] > d[y][x] + 1:
                        d[v][u] = d[y][x] + 1
                        nxt.append((u, v))
        frontier = nxt
    return d


def slot(px, x, y, colours):
    tl, br, inside = colours
    for i in range(18):
        for j in range(18):
            c = inside
            if i == 0 or j == 0:
                c = tl
            if i == 17 or j == 17:
                c = br
            if (i, j) in ((17, 0), (0, 17)):
                c = inside
            px[x + i, y + j] = c


def flake(px, x, y, c):
    for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        px[x + i, y + j] = c


def holly(px, x, y):
    """A sprig of two leaves and three berries; (x, y) is the top-left of a 24 x 13 box."""
    leaf = ["..XXX.........",
            ".XHHXX.X......",
            "XHHHHXXXX.....",
            ".XHHHHHHXX.X..",
            "..XXHHHHHHXXX.",
            "....XXXHHHHHX.",
            ".......XXXXX..",
            "..........X..."]
    for j, row in enumerate(leaf):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            c = LEAF_LO if ch == "X" else (LEAF_HI if (i + j) % 5 == 0 else LEAF)
            px[x + i, y + 4 + j] = c                       # left leaf, pointing down-left
            px[x + 23 - i, y + 4 + j] = c                  # right leaf, mirrored
    for bx, by in ((10, 2), (13, 2), (11, 5)):
        for i in range(3):
            for j in range(3):
                if (i, j) in ((0, 0), (2, 0), (0, 2), (2, 2)):
                    continue
                px[x + bx + i, y + by + j] = BERRY
        px[x + bx + 1, y + by + 2] = (150, 16, 26)
        px[x + bx + 1, y + by] = BERRY_HI


def lights(px, x0, x1, y):
    """A sagging wire from x0 to x1 at height y, with bulbs hanging from it."""
    colours = [((232, 46, 52), (255, 170, 160)), ((60, 190, 80), (190, 255, 190)), ((240, 190, 40), (255, 240, 170)),
               ((60, 120, 230), (180, 210, 255))]
    span = x1 - x0
    wire = {}
    for x in range(x0, x1 + 1):
        t = (x - x0) / span
        wire[x] = y + round(3 * math.sin(math.pi * t))
        px[x, wire[x]] = OUTLINE
    for k, x in enumerate(range(x0 + 5, x1 - 3, 9)):
        c, hi = colours[k % len(colours)]
        wy = wire[x] + 1
        px[x, wy] = (70, 60, 50)                            # cap
        px[x + 1, wy] = (70, 60, 50)
        for j in range(1, 4):
            px[x, wy + j] = c
            px[x + 1, wy + j] = c
        px[x, wy + 1] = hi


def bow(px, cx, y):
    """Ribbon bow tied under the ribbon band: loops either side of the knot, two notched tails. y = band top."""
    loop = ["...XXXXXXX..",
            ".XXHHHHGGGX.",
            "XHHGLLLLLGGX",
            "XHGL.....LGX",
            "XGGLLLLLLGGX",
            ".XGGGGGGGGX.",
            "..XXXXXXXX.."]
    for j, row in enumerate(loop):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            c = {"X": GOLD_LO, "G": GOLD, "H": GOLD_HI, "L": (178, 125, 24)}[ch]
            px[cx - 14 + i, y + j] = c
            px[cx + 14 - i, y + j] = c
    for side in (-1, 1):                                    # tails, hanging from the knot, notched ends
        for j in range(5, 13):
            for w in range(3):
                x = cx + side * (1 + (j - 5) // 2 + w)
                px[x, y + j] = GOLD_LO if w in (0, 2) else GOLD
        px[cx + side * 6, y + 12] = CREAM
    for i in range(-2, 3):                                  # knot
        for j in range(0, 7):
            edge = abs(i) == 2 or j in (0, 6)
            px[cx + i, y + j] = GOLD_LO if edge else (GOLD_HI if i == -1 else GOLD)


def screen(rows):
    """The 256 x 256 glyph texture for a present with `rows` rows (the screen in its top-left corner)."""
    mask = vanilla_mask(rows)
    depth = depth_map(mask)
    h = height(rows)
    split = 17 + 18 * rows                                  # ribbon band: split .. split + 2
    img = Image.new("RGBA", (256, 256))
    px = img.load()
    for y in range(h):
        for x in range(176):
            if not mask[y][x]:
                continue
            d = depth[y][x]
            if d == 0:
                c = OUTLINE
            elif d <= 3:                                    # candy-cane border, stripes running down to the right
                red = ((x + y) // 3) % 2 == 0
                c = (RED_SH if red else WHITE_SH) if d == 3 else (RED if red else WHITE)
            elif d == 4:
                c = OUTLINE
            elif y < split:
                c = PAPER
            else:
                c = CREAM
            px[x, y] = c + (255,)
    # paper: little snowflakes on a staggered grid, the inventory panel a faint check
    for y in range(7, split - 2, 8):
        for x in range(10 + (y // 8) % 2 * 8, 170, 16):
            if depth[y][x] > 6:
                flake(px, x, y, PAPER_HI)
    for y in range(split + 4, h - 6):
        for x in range(6, 170):
            if depth[y][x] > 4 and (x // 4 + y // 4) % 2 == 0 and (x + y) % 2 == 0:
                px[x, y] = CREAM_LO
    for c in range(9):
        for i in range(rows):
            slot(px, 7 + 18 * c, 17 + 18 * i, C_SLOT)
        for i in range(3):
            slot(px, 7 + 18 * c, 30 + 18 * rows + 18 * i, P_SLOT)
        slot(px, 7 + 18 * c, 88 + 18 * rows, P_SLOT)
    # ribbon band across the box, over the candy-cane border
    for x in range(176):
        for j, c in enumerate((GOLD_LO, GOLD_HI, GOLD, GOLD_LO)):
            y = split - 1 + j
            if mask[y][x] and depth[y][x] > 0:
                px[x, y] = c
    bow(px, 88, split - 1)
    # snow on the top edge: a wavy cap over the border, with a few drips
    def cap(x):                                             # snow depth: covers the top border, lumpy underneath
        lump = round(0.9 * math.sin(x * 0.31) + 0.6 * math.sin(x * 0.13 + 1))
        return 5 + (max(0, lump) if x >= 52 else 0)        # flat over the title, which starts at y 6
    for x in range(176):
        for y in range(1, cap(x) + 1):
            if mask[y][x] and depth[y][x] > 0:
                px[x, y] = SNOW if y < cap(x) else SNOW_SH
    for x, n in ((61, 2), (98, 3), (127, 2)):              # drips, two wide
        for j in range(n):
            px[x, cap(x) + j] = SNOW
            px[x + 1, cap(x + 1) + j] = SNOW
        px[x, cap(x) + n] = SNOW_SH
        px[x + 1, cap(x + 1) + n - 1] = SNOW_SH
    lights(px, 56, 144, 7)
    holly(px, 150, 2)
    return img


def glyph_id(rows):
    return f"xmas_present_gui_{rows}"


def title(rows):
    """The storage title: shift to the screen's left edge, the glyph (176 wide, advance 177), back to x 8, the text."""
    return f"<shift:-8><white><glyph:{glyph_id(rows)}></white><shift:-169><{TITLE_COLOUR}>{TITLE}"


def files():
    """{relative path under the Nexo folder: bytes}."""
    out = {}
    yml = ["# Christmas furniture: the present storage screens. Generated by tools/art/xmas/f10_present_gui.py."]
    for rows in sorted(set(ROWS.values())):
        buf = io.BytesIO()
        screen(rows).save(buf, "PNG")
        out[f"pack/assets/{NS}/textures/gui/present_{rows}.png"] = buf.getvalue()
        yml += [f"{glyph_id(rows)}:", f"  texture: {NS}:gui/present_{rows}", "  ascent: 13", "  height: 256"]
    out["glyphs/christmas_furniture.yml"] = ("\n".join(yml) + "\n").encode()
    return out


def preview():
    """All three screens side by side at 3x, a few items in the slots and the title text, for review."""
    icons = []
    with zipfile.ZipFile(f1.CLIENT) as z:
        for name in ("item/diamond", "item/cookie", "item/gold_ingot", "block/spruce_planks", "item/paper"):
            try:
                icons.append(Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{name}.png"))).convert("RGBA"))
            except KeyError:
                pass
    shots = []
    for rows in sorted(set(ROWS.values())):
        img = screen(rows).crop((0, 0, 176, height(rows)))
        d = ImageDraw.Draw(img)
        d.text((8, 4), TITLE, fill=TITLE_COLOUR)
        d.text((8, 18 + 18 * rows), "Inventory", fill=(64, 64, 64))
        for k, ic in enumerate(icons):
            img.alpha_composite(ic.resize((16, 16)), (8 + 18 * (k * 2 % 9), 18 + 18 * (k % rows)))
        shots.append(img.resize((img.width * 3, img.height * 3), Image.NEAREST))
    sheet = Image.new("RGBA", (sum(s.width for s in shots) + 40, max(s.height for s in shots) + 20), (30, 30, 36, 255))
    x = 10
    for s in shots:
        sheet.alpha_composite(s, (x, 10))
        x += s.width + 10
    out = ROOT / "docs/art/furniture/christmas/f8_ship/present_gui.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    preview()
