"""A game-accurate review render: Minecraft draws a model unlit, only darkening each face by the way it points (up 1.0,
north/south 0.8, east/west 0.6, down 0.5). The Blender review lights aim at the floor, so tall parts (the Ancestor's hat,
9 blocks up) come out lit from below. This bakes the game's face shading into a copy of the atlas, per island, and
renders every cube full-bright, so a close-up shows what a player sees in daylight.

Use: from bosses.ancestor_gameview import render_game; render_game(model, bb, atlas_path, out, views)
"""
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from bosskit.bbmodel import pivot_matrix
from bosses import volley_crone_s4 as v4
from bosses import ancestor_s2 as s2

ROOT = Path(__file__).resolve().parents[3]
NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "down": (0, -1, 0),
           "up": (0, 1, 0)}


def shade(n):
    """Vanilla's directional shade for a face normal (blended for turned faces)."""
    x, y, z = np.abs(n)
    up = 1.0 if n[1] > 0 else 0.5
    return (x * 0.6 + z * 0.8 + y * up) / max(1e-6, x + y + z)


def render_game(m, bb, atlas_path, out, views, mats=None, extra=None):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    img = np.array(Image.open(atlas_path).convert("RGBA")).astype(float)
    shaded = img.copy()
    boxes = []
    for i, c in enumerate(m.cubes):
        if s2.hidden(c.group):
            continue
        M = (mats[c.group.name] if mats is not None else c.group.world_matrix()) @ pivot_matrix(c.origin, c.rotation)
        faces = bb["elements"][i]["faces"]
        for f, n in NORMALS.items():
            uv = faces.get(f, {}).get("uv")
            if not uv:
                continue
            x0, y0, x1, y1 = [int(round(v)) for v in uv]
            x0, x1 = sorted((x0, x1))
            y0, y1 = sorted((y0, y1))
            k = shade(M[:3, :3] @ np.array(n, float))
            shaded[y0:y1, x0:x1, :3] = img[y0:y1, x0:x1, :3] * k
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        boxes.append({"corners": (M @ pts)[:3].T.tolist(), "from": c.frm, "to": c.to, "glow": True, "uv": faces})
    tex = out / "_game_atlas.png"
    Image.fromarray(np.clip(shaded, 0, 255).astype(np.uint8), "RGBA").save(tex)
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "views": views, **(extra or {})}),
                   encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    job.unlink()
