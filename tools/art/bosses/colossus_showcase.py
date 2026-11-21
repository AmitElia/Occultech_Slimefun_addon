"""Corrupted Colossus: one showcase GIF of the whole fight, in colour, from one fixed three-quarter camera.

The reel:
1. The ritual arrival: slumped and dark, the engine catches, it rears and roars.
2. It idles with the V8 ticking over, then knuckle-walks in.
3. The haymaker.
4. The slam: it rears up with its fists locked overhead, the cracks going hot yellow, and hammers the ground.
5. It overloads: a roar, the chest beats, the cracks turning orange; it walks on overloaded.
6. Death: it staggers and collapses as the engine coughs to a stop.

Every frame is the shipped model posed from the session 7 clips and tinted the way the fight tints it. One 255-colour
palette serves the whole reel (the glows sampled on their own).

Run from the repository root, after colossus_s7.py: python tools/art/bosses/colossus_showcase.py [--preview]
"""
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import archevoker_s6 as a6, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3, colossus_s4 as s4, colossus_s6 as s6, colossus_s7 as s7  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s7 import as_tracks  # noqa: E402
from bosses.heartwood_showcase import palette  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s8_ship/colossus_showcase.gif"
TMP = OUT.parent / "_showcase"
FPS = 12
# (clip, seconds of it to show, the tint's base: "calm" or "overload")
REEL = [("spawn", 3.4, "calm"), ("idle", 1.6, "calm"), ("walk", 3.2, "calm"), ("smash", 1.2, "calm"),
        ("idle", 0.8, "calm"), ("slam", 2.6, "calm"), ("overload", 3.2, "calm"), ("walk", 1.6, "overload"),
        ("death", 3.4, "overload")]
HOLD = 12
VIEW = {"name": "frame", "location": (10, 12, 5.8), "target": (0, 0, 3.5), "scale": 14.5, "player": True,
        "res": (760, 560)}


def tint(clip, t, base):
    """The fight's tint at time t of a clip: the clip's own (session 7), the overload's orange once it has overloaded."""
    S = {k: np.array(v[0], float) for k, v in s6.STATES.items()}
    L = {k: np.array(v[1], float) for k, v in s6.STATES.items()}
    if base == "overload" and clip == "death":
        w = s7.smooth(s7.span(t, 1.2, 3.0))
        return S["overload"] + (S["dead"] - S["overload"]) * w, L["calm"] + (L["dead"] - L["calm"]) * w
    if base == "overload":
        return S["overload"], L["calm"]
    return s7.tint_at(clip, t)


def main():
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    m, info = s2.build_rig()
    s3.add_glow_bones(m)
    s3.finish(m)
    clips, _ = s7.clips(m, info)
    tracks = {name: s7.tracks(m, info, clips[name]) for name in {c for c, _, _ in REEL}}
    bb = json.loads((s7.OUT / f"{s7.NAME}.bbmodel").read_text(encoding="utf-8"))
    keys = island_keys(m)
    b4.SIZE = s4.SIZE
    positions, _, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    base = np.array(Image.open(s6.OUT / f"{s6.NAME}.png")).astype(float)
    red, lamp = s6.masks(m, keys, positions, base.shape[:2])

    frames = []
    for seg, (clip, dur, tb) in enumerate(REEL):
        n = int(round(dur * FPS))
        for j in range(n + (HOLD if seg == len(REEL) - 1 else 0)):
            frames.append((clip, min(j / FPS, dur), tb))

    def frame(it):
        i, (clip, t, tb) = it
        mats = matrices(m, as_tracks(tracks[clip]), t)
        boxes = []
        for j, c in enumerate(m.cubes):
            M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
            lo, hi = np.array(c.frm), np.array(c.to)
            pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
            boxes.append({"corners": (M @ pts)[:3].T.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in s4.GLOWING,
                          "uv": bb["elements"][j]["faces"]})
        rc, lc = tint(clip, t, tb)
        img = base.copy()
        img[red, :3] *= rc / 255
        img[lamp, :3] *= lc / 255
        tex = a6.save(img, TMP / f"atlas_{i:04d}.png")
        out = TMP / f"f{i:04d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "views": [VIEW],
                                   "player_at": (6.2, 0.2)}), encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return out / "frame.png"

    if "--preview" in sys.argv:
        picks = list(enumerate(frames))[::24]
        with ThreadPoolExecutor(max_workers=6) as pool:
            paths = list(pool.map(frame, picks))
        sheet = Image.new("RGB", (380 * 6, 280 * ((len(paths) + 5) // 6)))
        for k, p in enumerate(paths):
            sheet.paste(Image.open(p).convert("RGB").resize((380, 280)), (380 * (k % 6), 280 * (k // 6)))
        sheet.save(OUT.parent / "showcase_preview.png")
        shutil.rmtree(TMP)
        return
    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(frame, enumerate(frames)))
    imgs = [Image.open(p).convert("RGB").resize((640, 472), Image.LANCZOS) for p in paths]
    pal = palette(imgs)
    pimg = Image.new("P", (1, 1))
    pimg.putpalette(pal)
    q = [f.quantize(palette=pimg, dither=Image.Dither.NONE) for f in imgs]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=False)
    shutil.rmtree(TMP)
    print("showcase:", OUT, len(q), "frames", round(OUT.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
