"""Decals for the F1 racer's liveries: a 3x5 pixel font, the server's beer-mug logo, an Occultech emblem, and the
projection that lays a decal onto the car.

A decal is a small paletted image (rows of characters; '.' is clear) laid on the car by projection, like a sticker on
a curved body: `side` decals are seen from the side (each side reads left to right, so the right side reads toward the
nose and the left toward the tail), `top` decals from above, `front` from the front. A decal is tilted to the panel it
sits on (theta, degrees, rising to the reader's right), so its rows land on the panel's own texel rows and stay crisp.
"""
import math

import numpy as np

FONT = {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011", "D": "110 101 101 101 110",
    "E": "111 100 110 100 111", "F": "111 100 110 100 100", "G": "011 100 101 101 011", "H": "101 101 111 101 101",
    "I": "111 010 010 010 111", "J": "001 001 001 101 010", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "101 111 111 101 101", "N": "110 101 101 101 101", "O": "010 101 101 101 010", "P": "110 101 110 100 100",
    "Q": "010 101 101 110 011", "R": "110 101 110 101 101", "S": "011 100 010 001 110", "T": "111 010 010 010 010",
    "U": "101 101 101 101 111", "V": "101 101 101 101 010", "W": "101 101 111 111 101", "X": "101 101 010 101 101",
    "Y": "101 101 010 010 010", "Z": "111 001 010 100 111",
    "0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "111 001 111 100 111", "3": "111 001 011 001 111",
    "4": "101 101 111 001 001", "5": "111 100 111 001 111", "6": "111 100 111 101 111", "7": "111 001 010 010 010",
    "8": "111 101 111 101 111", "9": "111 101 111 001 111", " ": "000 000 000 000 000",
}

# the server's logo: a foaming beer mug (after the user's own pixel art), 12 x 12
MUG = [
    ".KKKKKKK....",
    "KFFFFFFFK...",
    "KFFfFFFfFK..",
    "KfFFfFFfFK..",
    "KKYOYYOYDKKK",
    "KgYOYYOBDKgK",
    "KgYOYYOBDKgK",
    "KgYYOYOBDKgK",
    "KgYYOYOBDKKK",
    "KgYYOYBBDK..",
    "KGDDDDDDDK..",
    ".KKKKKKKKK..",
]
MUG_ZONES = {"K": "k", "F": "foam", "f": "foam_dark", "Y": "beer", "O": "beer_mid", "B": "beer_dark",
             "D": "beer_deep", "g": "glass", "G": "glass_dark"}

# Occultech: a summoning circle with a triangle, 7 x 7
EMBLEM = [
    "..aaa..",
    ".a...a.",
    "a..a..a",
    "a.a.a.a",
    "a.aaa.a",
    ".a...a.",
    "..aaa..",
]


def text(s, ch="a", outline=None, gap=1):
    """A word in the 3x5 font as decal rows; `outline` draws a 1-texel border round the letters."""
    rows = ["" for _ in range(5)]
    for i, c in enumerate(s.upper()):
        g = FONT[c].split()
        for r in range(5):
            rows[r] += "".join(ch if b == "1" else "." for b in g[r]) + ("." * gap if i < len(s) - 1 else "")
    if outline:
        w = len(rows[0]) + 2
        grid = [["."] * w for _ in range(7)]
        for r in range(5):
            for c, v in enumerate(rows[r]):
                if v != ".":
                    grid[r + 1][c + 1] = v
        out = [row[:] for row in grid]
        for r in range(7):
            for c in range(w):
                if grid[r][c] == "." and any(0 <= r + dr < 7 and 0 <= c + dc < w and grid[r + dr][c + dc] != "."
                                             and grid[r + dr][c + dc] != outline
                                             for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
                    out[r][c] = outline
        rows = ["".join(r) for r in out]
    return rows


def plate(rows, ch, margin=1, margin_y=None):
    """The decal on a solid plate of `ch`, `margin` texels to each side (and `margin_y` above and below)."""
    my = margin if margin_y is None else margin_y
    w = len(rows[0]) + 2 * margin
    out = [ch * w for _ in range(my)]
    out += [ch * margin + r.replace(".", ch) + ch * margin for r in rows]
    out += [ch * w for _ in range(my)]
    return out


def project(f, decal):
    """Paints one decal onto a Face (f.zone, f.lv), if the face is one the decal lands on."""
    rows, kind = decal["rows"], decal["kind"]
    if decal.get("cubes") and not f.cube.name.startswith(decal["cubes"]):
        return
    H, W = len(rows), len(rows[0])
    x, y, z = f.p[..., 0], f.p[..., 1], f.p[..., 2]
    th = math.radians(decal.get("theta", 0.0))
    if kind == "side":
        sx = 1 if f.n[0] > 0 else -1
        if abs(f.n[0]) < decal.get("min_n", 0.3):
            return
        zc, yc = decal["at"]
        a = sx * (zc - z)
        b = yc - y
        th = th if sx > 0 else -th
        ok = x * sx > 0.5
    elif kind == "top":
        if f.n[1] < 0.3:
            return
        xc, zc = decal["at"]
        a, b = x - xc, z - zc
        ok = np.ones(x.shape, bool)
    elif kind == "front":
        if f.n[1] < 0.3:
            return
        xc, zc = decal["at"]
        a, b = xc - x, zc - z                              # read standing in front of the car (their right is -x)
        ok = np.ones(x.shape, bool)
    else:
        raise ValueError(kind)
    if decal.get("half"):                                  # a top decal repeated on each half (x>0, x<0)
        side = decal["half"]
        ok &= x * side > 0
    px = decal.get("px", 1.0)                              # model units per decal pixel
    u = (a * math.cos(th) - b * math.sin(th)) / px
    v = (a * math.sin(th) + b * math.cos(th)) / px
    col = np.floor(u + W / 2).astype(int)
    row = np.floor(v + H / 2).astype(int)
    inside = ok & (col >= 0) & (col < W) & (row >= 0) & (row < H)
    zones = decal.get("zones", {})
    for yy, xx in zip(*np.nonzero(inside)):
        c = rows[row[yy, xx]][col[yy, xx]]
        if c == ".":
            continue
        f.zone[yy, xx] = zones.get(c, c)
        f.lv[yy, xx] = int(np.clip(f.lv[yy, xx], -1, 1))
        f.decal[yy, xx] = True


def slope(model, prefix):
    """A side decal's tilt on the cube `prefix`: the angle of its long axis, rising toward the nose (degrees)."""
    from bosses import volley_crone_s5 as v5
    c = next(c for c in model.cubes if c.name.startswith(prefix))
    m = v5.cube_matrix(c)[:3, :3]
    size = np.array(c.to) - np.array(c.frm)
    d = m[:, int(np.argmax(size))]
    if d[2] > 0:
        d = -d
    return math.degrees(math.atan2(d[1], -d[2]))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def dither(t, a, b, cell=1):
    """True where a 0..1 blend `t` passes the ordered-dither threshold at world coordinates (a, b)."""
    ia = (np.floor(a / cell).astype(int)) % 4
    ib = (np.floor(b / cell).astype(int)) % 4
    return t > BAYER[ib, ia]


# ==== at 3 texels a model unit (session 5, round 3: the user asked for a higher texture resolution) ====================

FONT57 = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "000 000 000 000 000 000 000", ".": "0 0 0 0 0 0 1",
}


def _glyph(c, bold):
    g = [[b == "1" for b in r] for r in FONT57[c].split()]
    if bold:                                               # thickened one column to the right
        g = [[row[i] or (i > 0 and row[i - 1]) for i in range(len(row))] + [row[-1]] for row in g]
    return g


def text57(s, ch="a", bold=False, scale=1, gap=1, outline=None, lower=None, split=0.6):
    """A word in the 5x7 font (bold: 6x7), `scale` texels a font pixel. `lower`: the letters' lower part in another
    colour (from `split` of the height down), like the server's wordmark; `outline` a 1-texel border."""
    glyphs = [_glyph(c, bold) for c in s.upper()]
    W = sum(len(g[0]) for g in glyphs) + gap * (len(glyphs) - 1)
    grid = [["."] * W for _ in range(7)]
    x = 0
    for g in glyphs:
        for r in range(7):
            for c, on in enumerate(g[r]):
                if on:
                    grid[r][x + c] = ch if (lower is None or r < round(7 * split)) else lower
        x += len(g[0]) + gap
    rows = ["".join(r) for r in grid]
    if scale > 1:
        rows = [("".join(c * scale for c in r)) for r in rows for _ in range(scale)]
    if outline:
        rows = _outline(rows, outline)
    return rows


def _outline(rows, ch):
    H, W = len(rows) + 2, len(rows[0]) + 2
    grid = [["."] * W for _ in range(H)]
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v != ".":
                grid[r + 1][c + 1] = v
    out = [row[:] for row in grid]
    for r in range(H):
        for c in range(W):
            if grid[r][c] == "." and any(0 <= r + dr < H and 0 <= c + dc < W and grid[r + dr][c + dc] not in (".", ch)
                                         for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
                out[r][c] = ch
    return ["".join(r) for r in out]


def emblem(n=19):
    """Occultech's summoning circle: a ring, a triangle inside it, an eye at the centre; n x n."""
    c = (n - 1) / 2
    R = c
    rows = []
    corners = [(c + (R - 2.2) * math.cos(math.radians(a)), c - (R - 2.2) * math.sin(math.radians(a)))
               for a in (90, 210, 330)]

    def near_seg(x, y, a, b):
        ax, ay = a
        bx, by = b
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        return math.hypot(x - (ax + t * (bx - ax)), y - (ay + t * (by - ay))) < 0.62

    for y in range(n):
        row = ""
        for x in range(n):
            r = math.hypot(x - c, y - c)
            on = R - 1.1 <= r <= R + 0.1
            on |= any(near_seg(x, y, corners[i], corners[(i + 1) % 3]) for i in range(3))
            on |= r <= 1.2
            row += "a" if on else "."
        rows.append(row)
    return rows


def mug_art(path):
    """The user's beer-mug pixel art (36 x 36 cells of ~41.7 px), cropped to the mug, one character per cell."""
    from PIL import Image
    im = np.array(Image.open(path).convert("RGBA"))
    n = 36
    cell = im.shape[0] / n
    grid = np.array([[im[int((r + 0.5) * cell), int((q + 0.5) * cell)] for q in range(n)] for r in range(n)])
    keep = grid[..., 3] >= 128
    ys, xs = np.nonzero(keep)
    grid, keep = grid[ys.min():ys.max() + 1, xs.min():xs.max() + 1], keep[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    palette, rows = {}, []
    for r in range(grid.shape[0]):
        row = ""
        for q in range(grid.shape[1]):
            if not keep[r, q]:
                row += "."
                continue
            key = tuple(int(v) for v in grid[r, q, :3])
            if key not in palette:
                palette[key] = "mug%d" % len(palette)
            row += chr(ord("A") + list(palette).index(key))
        rows.append(row)
    zones = {chr(ord("A") + i): name for i, name in enumerate(palette.values())}
    colours = {name: rgb for rgb, name in palette.items()}
    return rows, zones, colours
