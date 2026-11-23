"""Doppelganger, session 5: texture painting (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Paints over session 4's material zones, in the same atlas layout and UVs (doppel_s4.py does the packing and export):

- **The blank mannequin** (the descent and the death): a matte porcelain figure, unpainted and unfinished.
  - A hue-shifted ramp: warm lilac in the light, cool blue-violet in the shade.
  - Each face is lit from above: the tops are light, the undersides deep.
  - Mould seams run down the middle of the torso and the back of the head.
  - Thin dark joint seams sit at the elbows, knees and waist.
  - A rare hairline in the glaze.
  - The face is a smooth lighter oval with a soft brow shadow and the hint of a nose bridge: no eyes, no mouth.
- **The ink echo:** wet black ink.
  - Lit from above in deep violet-black.
  - Ink runs down every side face in thin drips.
  - A violet rim light on the outer edges, so it reads against a dark night.
  - Dark sockets round the eye slits, with ink tears running from them.
  - The eyes themselves have a hot core and a violet edge.
- **The strings:** a bright core that cools to violet as the dashes thin out toward the top.
- **The tatters:** ragged, with the violet rim down one edge.

Every texel stays fully clear or fully opaque.

Run from the repository root: python tools/art/bosses/doppel_s5.py --steve <steve.png> [--server]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import doppel_s4 as s4  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s5_paint"
S4_PROP = s4.prop_texture                    # kept before main() swaps in this session's painter

# hue-shifted ramps: light warm, shade cool
PORCELAIN = [(226, 220, 230), (196, 190, 206), (164, 158, 180), (132, 126, 152), (98, 92, 122), (70, 64, 94)]
INK = [(10, 7, 16), (20, 15, 30), (32, 24, 48), (48, 36, 72)]
RIM = [(86, 58, 140), (132, 84, 208)]
EYE = [(246, 206, 255), (196, 112, 255)]
LOWER = ("pw_waist", "prfa_right_forearm", "plfa_left_forearm", "prfl_right_foreleg", "plfl_left_foreleg")
CENTRED = ("pc_chest", "pw_waist", "phip_hip")


def norm(rect):
    u0, v0, u1, v1 = (int(round(x)) for x in rect)
    return min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1)


def noise(u, v, seed=0):
    return ((u * 73856093) ^ (v * 19349663) ^ (seed * 83492791)) % 1000 / 1000


def paint_blank(a, bone, face, rect):
    u0, v0, u1, v1 = norm(rect)
    w, h = u1 - u0, v1 - v0
    for v in range(h):
        for u in range(w):
            if face == "up":
                k = 1
            elif face == "down":
                k = 4
            else:
                # lit from above, gently: two steps per piece, the lower pieces a step darker
                t = v / max(h - 1, 1)
                k = (2 if t < 0.6 else 3) + (1 if bone in LOWER and t >= 0.6 else 0)
                if face in ("east", "west") and u in (0, w - 1):
                    k = min(5, k + 1)             # the turn of the form
            col = PORCELAIN[k]
            if face not in ("up", "down") and noise(u0 + u, v0 + v, 7) < 0.012:
                col = PORCELAIN[min(5, k + 1)]    # a rare hairline in the glaze
            a[v0 + v, u0 + u] = (*col, 255)
    if face in ("up", "down"):
        return
    # joint seams: a dark line at the top of each lower piece, a lit lip just under it
    if bone in LOWER:
        a[v0, u0:u1] = (*PORCELAIN[4], 255)
    # mould seams down the middle of the torso (front and back) and the back of the head
    if (bone in CENTRED and face in ("north", "south")) or (bone == "h_ph_head" and face == "south"):
        c = u0 + w // 2
        for v in range(v0, v1):
            if (v - v0) % 3 != 2:
                a[v, c] = (*PORCELAIN[4], 255)
    if bone == "h_ph_head" and face == "north":
        # the mannequin's face: a smooth lighter oval, a soft brow, the hint of a nose bridge; no eyes, no mouth
        for v in range(h):
            for u in range(w):
                du, dv = (u - (w - 1) / 2) / (w / 2), (v - (h - 0.5) / 2) / (h / 2)
                if du * du + dv * dv * 0.8 < 0.62:
                    a[v0 + v, u0 + u] = (*PORCELAIN[1], 255)
        a[v0 + 3, u0 + 1:u1 - 1] = (*PORCELAIN[3], 255)          # the brow's shadow
        a[v0 + 2, u0 + 2:u1 - 2] = (*PORCELAIN[0], 255)          # the brow's light
        a[v0 + 4, u0 + w // 2 - 1:u0 + w // 2 + 1] = (*PORCELAIN[0], 255)   # the bridge of the nose
        a[v0 + 5, u0 + w // 2 - 1:u0 + w // 2 + 1] = (*PORCELAIN[2], 255)


def paint_ink(a, bone, face, rect):
    u0, v0, u1, v1 = norm(rect)
    w, h = u1 - u0, v1 - v0
    for v in range(h):
        for u in range(w):
            if face == "up":
                k = 2
            elif face == "down":
                k = 0
            else:
                t = v / max(h - 1, 1)
                k = 2 if (t < 0.2 and bone not in LOWER) else 1 if t < 0.75 else 0
            a[v0 + v, u0 + u] = (*INK[k], 255)
    if face in ("up", "down"):
        return
    # ink running down: thin darker drips from the top, each with a wet glint where it starts
    for u in range(w):
        if noise(u0 + u, v0, 11) < 0.35:
            length = 2 + int(noise(u0 + u, v0, 12) * (h - 1))
            a[v0, u0 + u] = (*INK[3], 255)
            for v in range(1, min(h, length)):
                a[v0 + v, u0 + u] = (*INK[0], 255)
    # the violet rim on the outer edges of the side faces (and the outer column of the front and back)
    if face in ("east", "west"):
        col = u0 if face == "east" else u1 - 1
        for v in range(v0, v1):
            a[v, col] = (*RIM[0], 255)
    if bone == "h_ph_head" and face == "north":
        # sockets round the eye slits (eyes sit 4.5 units up the 7.5-unit head: rows 3 and 4 of 8) and ink tears
        for s in (1, 4):
            a[v0 + 3:v0 + 5, u0 + s:u0 + s + 3] = (*INK[0], 255)
            a[v0 + 5:v0 + 8, u0 + s + 1] = (*INK[0], 255)
            a[v0 + 5, u0 + s + 1] = (*RIM[0], 255)


def paint_layout(kind, uvs):
    a = np.zeros((64, 64, 4), np.uint8)
    for bone, faces in uvs.items():
        for f, rect in faces.items():
            if kind == "blank":
                paint_blank(a, bone, f, rect)
            elif kind == "ink":
                paint_ink(a, bone, f, rect)
    return a


def strand_texture(w, h, upper):
    a = np.zeros((h, w, 4), np.uint8)
    for v in range(h):
        t = 1 - v / max(h - 1, 1)
        if upper:
            period = 3 + int(round(t * 9))
            if not ((v % period) < 2 and t < 0.94):
                continue
            col = (236, 220, 255) if t < 0.35 else (204, 176, 255) if t < 0.7 else (168, 128, 246)
        else:
            col = (250, 242, 255) if v % 9 else (226, 206, 255)    # a bright core, a faint twist every 9 texels
        a[v, :] = (*col, 255)
    return a


def prop_texture(cube, face, w, h):
    if cube.mat == "strand":
        return strand_texture(w, h, upper=cube.name.endswith("_p1"))
    a = np.zeros((h, w, 4), np.uint8)
    if cube.mat == "ink_eye":
        a[...] = (*EYE[1], 255)
        a[:, : max(1, w - 1)] = (*EYE[0], 255)
        return a
    if cube.mat == "ink_tatter":
        for v in range(h):
            for u in range(w):
                ragged = v > h * 0.5 and noise(u, v, len(cube.name)) < (v / h - 0.5) * 1.6
                if not ragged:
                    a[v, u] = (*(RIM[0] if u == 0 else INK[1] if v < h * 0.3 else INK[0]), 255)
        return a
    if cube.mat == "drip":
        a[...] = (*INK[0], 255)
        a[0, :] = (*INK[2], 255)
        a[-1, :] = (*RIM[0], 255)                 # a bead of light at the drip's end
        return a
    return S4_PROP(cube, face, w, h)


TILES = [("occultech_doppelganger_rig_descent", "descent: the blank porcelain figure"),
         ("occultech_doppelganger_rig_touchdown", "touchdown: the skin develops (stand-in)"),
         ("occultech_doppelganger_rig_idle", "idle: the copied skin (stand-in)"),
         ("occultech_doppelganger_rig_reflection", "reflection: arms open, still"),
         ("occultech_doppelganger_rig_death", "death: blank again, strings back"),
         ("occultech_doppelganger_echo_rig_run", "the echo: wet ink, violet rim"),
         ("occultech_doppelganger_echo_rig_strike", "the echo striking"),
         ("occultech_doppelganger_reflection_rig_idle", "a reflection: your skin")]


def sheets():
    tw, th, pad, top = 300, 300, 10, 56
    for folder, label in (("colour", "colour"), ("grey", "value (grey)")):
        img = Image.new("RGB", (pad + 4 * (tw + pad), top + 4 * (th + 28 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Doppelganger, session 5: texture painting, {label}", font=sheet._font(24), fill=sheet.INK)
        for i, (key, cap) in enumerate(TILES):
            for r, vname in enumerate(("hero", "front")):
                col, row = i % 4, (i // 4) * 2 + r
                x, y = pad + col * (tw + pad), top + row * (th + 28 + pad)
                img.paste(sheet._tile(OUT / folder / key / f"{vname}.png", tw, th), (x, y))
                dr.text((x, y + th + 4), cap[:40] if r == 0 else "front", font=sheet._font(14), fill=sheet.DIM)
        img.save(OUT / f"sheet_{folder}.png")
    # close up vs at 10 blocks (a 1.9-block figure fills about 60 px of a 1080p screen at 10 blocks)
    keys = ["occultech_doppelganger_rig_descent", "occultech_doppelganger_echo_rig_run",
            "occultech_doppelganger_echo_rig_strike"]
    img = Image.new("RGB", (pad + 3 * (tw + pad), top + 2 * (th + 28 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 5: close up, and as small as at 10 blocks", font=sheet._font(24),
            fill=sheet.INK)
    for i, key in enumerate(keys):
        src = Image.open(OUT / "colour" / key / "front.png").convert("RGB")
        x = pad + i * (tw + pad)
        img.paste(sheet._tile(OUT / "colour" / key / "front.png", tw, th), (x, top))
        small = src.resize((90, 90), Image.BILINEAR).resize((tw, th), Image.NEAREST)
        img.paste(small, (x, top + th + 28 + pad))
        dr.text((x, top + th + 4), key.replace("occultech_doppelganger_", ""), font=sheet._font(14), fill=sheet.DIM)
        dr.text((x, top + 2 * th + 32 + pad), "at 10 blocks", font=sheet._font(14), fill=sheet.DIM)
    img.save(OUT / "distance.png")


def main(argv):
    s4.OUT = OUT
    s4.paint_layout = paint_layout
    s4.prop_texture = prop_texture
    s4.sheets = sheets
    s4.main(argv)


if __name__ == "__main__":
    main(sys.argv[1:])
