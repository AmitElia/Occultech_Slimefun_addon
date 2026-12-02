"""Christmas set, F7: renders exported Nexo item models straight from their JSON (elements, rotations, UVs) to check
the export, independent of the generators. Run from the repository root: python tools/art/xmas/f7_check.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402

OUT = ROOT / "docs/art/furniture/christmas/f7_nexo"
ASSETS = OUT / "Nexo/pack/assets/christmas_furniture"
CHECK = ["xmas_armchair_red", "xmas_dining_table_green", "xmas_tree", "xmas_garland_lit", "xmas_garland_corner_right_lit", "xmas_garland_end_left_lit", "xmas_garland_end_right",
         "xmas_wreath", "xmas_snowman", "xmas_candy_cane", "xmas_sleigh", "xmas_present_stacked_purple"]


def rot(axis, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def boxes(model, size, frame_h):
    out = []
    for el in model["elements"]:
        lo, hi = np.array(el["from"]), np.array(el["to"])
        corners = np.array([[(lo, hi)[xi][0], (lo, hi)[yi][1], (lo, hi)[zi][2]] for xi in (0, 1) for yi in (0, 1)
                            for zi in (0, 1)], float)
        if "rotation" in el:
            r = el["rotation"]
            o = np.array(r["origin"])
            corners = (corners - o) @ rot(r["axis"], r["angle"]).T + o
        uv = {f: {"uv": [v * size / 16 for v in fd["uv"]], "texture": 0} for f, fd in el["faces"].items()}
        for f in ("north", "south", "east", "west", "up", "down"):
            uv.setdefault(f, {"uv": [0, 0, 0, 0], "texture": None})
        out.append({"corners": corners.tolist(), "from": el["from"], "to": el["to"],
                    "glow": el.get("light_emission", 0) > 0, "uv": uv})
    return out


def main():
    tiles = []
    for name in CHECK:
        model = json.loads((ASSETS / "models/item" / f"{name}.json").read_text(encoding="utf-8"))
        tex = Image.open(ASSETS / "textures/item" / f"{name}.png").convert("RGBA")
        size = tex.width
        frame = tex.crop((0, 0, size, size))
        tpath = OUT / f"_check_{name}.png"
        frame.save(tpath)
        out = OUT / "_check" / name
        out.mkdir(parents=True, exist_ok=True)
        bx = boxes(model, size, size)
        pts = np.vstack([b["corners"] for b in bx])
        c = (pts.min(0) + pts.max(0)) / 2
        span = float((pts.max(0) - pts.min(0)).max()) / 16
        target = (c[0] / 16, -c[2] / 16, c[1] / 16)
        view = {"name": "v", "location": (target[0] + 1.4 * span + 0.6, target[1] + 1.8 * span + 0.8,
                                         target[2] + 1.1 * span + 0.4), "target": target, "scale": span * 1.6 + 0.3,
                "player": False}
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(tpath), "out": out.as_posix(), "boxes": bx, "views": [view],
                                   "player_at": (9, 9)}), encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        tiles.append((out / "v.png", name))
        tpath.unlink()
    tw, th, pad, top = 300, 240, 10, 50
    cols = 5
    img = Image.new("RGB", (pad + cols * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Christmas set, F7: exported Nexo models, rendered from their JSON", font=sheet._font(24),
            fill=sheet.INK)
    for i, (p, name) in enumerate(tiles):
        x, y = pad + (i % cols) * (tw + pad), top + (i // cols) * (th + 30 + pad)
        img.paste(sheet._tile(p, tw, th), (x, y))
        dr.text((x, y + th + 4), name[5:], font=sheet._font(15), fill=sheet.DIM)
    img.save(OUT / "export_check.png")
    import shutil
    shutil.rmtree(OUT / "_check")


if __name__ == "__main__":
    main()
