"""Dread Riders: one showcase GIF of both pairs together, in colour, from one fixed three-quarter camera.

The reel: both ride out of the circle; the Outrider reins in and looses its aimed shot while the Vanguard waits; the
Vanguard rears and charges as the Outrider gallops; the lance sweep against a volley; the Vanguard stunned under the
arrow rain; the Outrider falls and the Vanguard takes up its storm-cyan and hurls a spear; the Vanguard falls. Every
frame is the real painted models posed from the exported clips (dread_s7.py), tinted the way the fight tints them.

One 255-colour palette for the whole reel (the glows sampled on their own), and each frame stores only what changed.

Run from the repository root, after dread_s7.py: python tools/art/bosses/dread_showcase.py
"""
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import archevoker_s6 as a6, volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses import dread_s2 as s2, dread_s3 as s3, dread_s4 as s4, dread_s6 as s6, dread_s7 as s7  # noqa: E402
from bosses.heartwood_showcase import palette  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/art/bosses/dread_riders/overhaul/s8_ship/dread_riders_showcase.gif"
TMP = OUT.parent / "_showcase"
FPS = 10
# (vanguard clip, outrider clip, seconds, vanguard tint base, outrider alive)
REEL = [("spawn", "spawn", 2.6, "calm", True),
        ("idle", "draw", 2.4, "calm", True),
        ("rear", "gallop", 1.0, "calm", True),
        ("charge", "gallop", 1.25, "calm", True),
        ("sweep", "volley", 0.8, "calm", True),
        ("stunned", "rain", 2.0, "calm", True),
        ("idle", "death", 2.6, "calm", True),
        ("throw", None, 1.0, "enraged", False),
        ("death", None, 2.6, "enraged", False)]
HOLD = 10
# where each pair stands (model units) and how it is turned (degrees about the vertical, positive turns its face left)
PLACE = {"vanguard": (np.array([-48.0, 0, -30.0]), 28.0), "outrider": (np.array([44.0, 0, 34.0]), 28.0)}
VIEW = {"name": "frame", "location": (13.0, 17.0, 8.0), "target": (0.0, 0.0, 2.9), "scale": 17.5, "player": False,
        "res": (760, 560)}


def yaw_matrix(deg):
    r = math.radians(deg)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = math.cos(r), math.sin(r), -math.sin(r), math.cos(r)
    return m


def tint_for(kind, clip, t, base):
    st = s6.STATES[kind]
    if base == "enraged" and clip in ("throw", "idle"):
        return st["enraged"]
    if base == "enraged" and clip == "death":
        mix = lambda a, b, k: tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
        return mix(st["enraged"], st["dead"], s7.smooth(s7.span(t, 1.0, 2.2)))
    return s7.tint_at(kind, clip, t)


def main():
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    pairs = {}
    for kind in ("vanguard", "outrider"):
        P = s3.build_pair(kind)
        info = s7.seated_info(P["info"], np.array(P["seat"]))
        clips = s7.make_clips(kind, P["frame"])
        tracks = {name: s7.tracks(P, info, clip) for name, clip in clips.items()}
        s3.scale_model(P["mount"])
        s3.scale_model(P["rider"])
        seat = np.array(P["seat"]) * s3.SCALE
        models = []
        for part, mid in (("mount", f"occultech_dread_{kind}_mount_rig"), ("rider", f"occultech_dread_{kind}_rig")):
            bb = json.loads((s7.OUT / f"{mid}.bbmodel").read_text(encoding="utf-8"))
            atlas = np.array(Image.open(s6.OUT / f"{mid}.png")).astype(float)
            model = P[part]
            mask = s7.glow_mask_from_bb(json.loads((s6.OUT / f"{mid}.bbmodel").read_text(encoding="utf-8")), model,
                                        atlas.shape[:2])
            models.append((part, model, bb, atlas, mask))
        pairs[kind] = dict(models=models, tracks=tracks, seat=seat)
    # one texture: the four atlases side by side
    order = [(k, i) for k in ("vanguard", "outrider") for i in range(2)]
    xoff, x = {}, 0
    for k, i in order:
        xoff[(k, i)] = x
        x += pairs[k]["models"][i][3].shape[1]
    height = max(pairs[k]["models"][i][3].shape[0] for k, i in order)

    frames = []
    t0 = 0.0
    for seg, (vclip, oclip, dur, vbase, alive) in enumerate(REEL):
        n = int(round(dur * FPS))
        for j in range(n + (HOLD if seg == len(REEL) - 1 else 0)):
            t = min(j / FPS, dur)
            frames.append((seg, t, vclip, oclip, vbase, alive))

    def frame(it):
        i, (seg, t, vclip, oclip, vbase, alive) = it
        boxes = []
        combo = np.zeros((height, x, 4))
        for kind, clip in (("vanguard", vclip), ("outrider", oclip)):
            Pk = pairs[kind]
            colour = tint_for(kind, clip or "idle", t, vbase if kind == "vanguard" else "calm")
            for idx, (part, model, bb, atlas, mask) in enumerate(Pk["models"]):
                img = a6.tinted(atlas, mask, colour)
                combo[:img.shape[0], xoff[(kind, idx)]:xoff[(kind, idx)] + img.shape[1]] = img
            if clip is None:
                continue
            tr = Pk["tracks"][clip]
            length = s7.make_clips  # noqa: F841 (lengths come from the reel)
            spot, yaw = PLACE[kind]
            W = np.eye(4)
            W[:3, 3] = spot
            W = W @ yaw_matrix(yaw)
            for idx, (part, model, bb, atlas, mask) in enumerate(Pk["models"]):
                mats = matrices(model, s7.as_tracks(tr[part]), t)
                shift = np.zeros(3) if part == "mount" else Pk["seat"]
                for jc, c in enumerate(model.cubes):
                    hidden = any(not g.visible for g in s2.subtree_up(c.group))
                    if hidden and not (clip in ("draw", "volley", "rain") and c.group.name in ("arrow", "glow_arrow")):
                        continue
                    M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
                    lo, hi = np.array(c.frm), np.array(c.to)
                    pts = np.array([[a, b, d, 1] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for d in (lo[2], hi[2])]).T
                    local = (M @ pts)[:3].T + shift
                    world = (W @ np.c_[local, np.ones(len(local))].T)[:3].T
                    if world[:, 1].max() < -0.5:
                        continue
                    faces = {}
                    for fn, d in bb["elements"][jc]["faces"].items():
                        u = list(d["uv"])
                        if d.get("texture") is not None:
                            dx = xoff[(kind, idx)]
                            u = [u[0] + dx, u[1], u[2] + dx, u[3]]
                        faces[fn] = dict(d, uv=u)
                    boxes.append({"corners": world.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in s4.GLOWING,
                                  "uv": faces})
        tex = a6.save(combo, TMP / f"atlas_{i:04d}.png")
        out = TMP / f"f{i:04d}"
        out.mkdir(parents=True, exist_ok=True)
        job = out / "job.json"
        job.write_text(json.dumps({"texture": str(tex), "out": out.as_posix(), "boxes": boxes, "views": [VIEW]}),
                       encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return out / "frame.png"

    if "--preview" in sys.argv:                     # a few stills to check the composition
        picks = list(enumerate(frames))[::30]
        with ThreadPoolExecutor(max_workers=6) as pool:
            paths = list(pool.map(frame, picks))
        sheet = Image.new("RGB", (380 * len(paths), 280))
        for k, p in enumerate(paths):
            sheet.paste(Image.open(p).convert("RGB").resize((380, 280)), (380 * k, 0))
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
