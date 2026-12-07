"""Brood Mother bug-fix session: lit, fully textured review GIFs of the new clips (brood_s9.py) and of the egg sac
(brood_egg.py), rendered in Blender with the textured renderer (as drowned_gif.py), 10 frames a second.

Every frame is the real painted model (the shipped atlas) posed from the clip's tracks. The walk is shown in place.

Run from the repository root after brood_s9.py and brood_egg.py:
  python tools/art/bosses/brood_gif.py [clip ...] [egg]
Output: docs/art/bosses/brood_mother/fixes/lit/
"""
import base64
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import brood_s4 as s4, volley_crone_s4 as v4  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402

OUT = ROOT / "docs/art/bosses/brood_mother/fixes/lit"
SHIPPED = ROOT / "src/main/models/occultech_brood_mother.bbmodel"
FPS = 10
RES = (720, 540)
# Blender coordinates (blocks, z up); her front faces +y
VIEWS = {
    "three_quarter": {"location": (9, 11, 6.5), "target": (0, 0.5, 1.1), "scale": 10.5},
    "side": {"location": (14, 0.5, 2.5), "target": (0, 0.5, 1.4), "scale": 11.0},
    "egg": {"location": (3.0, 4.0, 2.4), "target": (0, 0, 1.0), "scale": 3.0},
}
CLIP_VIEW = {"slam": "side", "pounce": "side", "death": "three_quarter"}


def atlas_from(bb, path):
    src = bb["textures"][0]["source"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(src.split(",", 1)[1]))
    return path


def frame_job(tag, i, model, tracks, t, bb, atlas, glow, view, extra=None):
    mats = matrices(model, tracks, t)
    boxes = []
    for j, c in enumerate(model.cubes):
        if c.mat == "hitbox":
            continue
        m = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        world = (m @ pts)[:3]
        if world[1].max() < -1 or (extra and extra(c, world)):
            continue
        boxes.append({"corners": world.T.tolist(), "from": c.frm, "to": c.to, "glow": glow(c),
                      "uv": bb["elements"][j]["faces"]})
    out = OUT / "_tmp" / tag / f"f{i:03d}"
    out.mkdir(parents=True, exist_ok=True)
    job = out / "job.json"
    job.write_text(json.dumps({"texture": str(atlas), "out": out.as_posix(), "boxes": boxes,
                               "views": [dict(view, name="frame", player=False, res=RES)]}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    return out / "frame.png"


def gif(tag, paths, hold=2, fps=FPS):
    frames = [Image.open(p).convert("RGB") for p in paths]
    seq = frames + [frames[-1]] * hold
    pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in seq]
    path = OUT / f"{tag}.gif"
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / fps), loop=0, disposal=2)
    for f in (OUT / "_tmp" / tag).rglob("*"):
        if f.is_file():
            f.unlink()
    print("gif:", path, len(seq), "frames", flush=True)
    return path


def render_clip(tag, model, tracks, length, bb, atlas, glow, view, loop=False, fps=FPS, laps=1):
    times = [t % length if loop else t for t in np.arange(0, laps * length + (0 if loop else 1e-6) - 1e-9, 1 / fps)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        paths = list(pool.map(lambda it: frame_job(tag, it[0], model, tracks, float(it[1]), bb, atlas, glow, view),
                              enumerate(times)))
    return gif(tag, paths, hold=0 if loop else 4, fps=fps)


def boss(names):
    from bosses import brood_s9 as s9
    rig = s9.Rig()
    bb = json.loads((s9.OUT / f"{s9.s7.s3.MODEL_ID}.bbmodel").read_text(encoding="utf-8"))
    atlas = atlas_from(json.loads(SHIPPED.read_text(encoding="utf-8")), OUT / "_tmp" / "brood_atlas.png")
    glow = lambda c: c.mat in s4.GLOW_ZONES
    for clip in s9.clip_set(rig):
        if names and clip.name not in names:
            continue
        tracks, _ = clip.sample(rig)
        view = VIEWS[CLIP_VIEW.get(clip.name, "three_quarter")]
        # walk and override clips are shown as they play: an override clip over the idle loop
        fast = clip.name == "walk"            # a 0.45 s stride needs every game frame
        render_clip(f"brood_{clip.name}", rig.model, tracks, clip.length, bb, atlas, glow, view, clip.loop == "loop",
                    fps=20 if fast else FPS, laps=4 if fast else 1)


def egg():
    from bosses import brood_egg as e
    model, bb, atlas, clip_set, _ = e.build_bbmodel()
    glow = lambda c: c.mat in e.GLOW
    for name, (length, loop, tracks) in clip_set.items():
        render_clip(f"egg_{name}", model, tracks, length, bb, atlas, glow, VIEWS["egg"], loop == "loop")
    # the hit states: after 0, 1 and 2 hits
    stills = []
    for hits in range(3):
        gone = {f"shard_{i}" for i in range(hits)}

        def hidden(c, world, gone=gone):
            g = c.group
            while g is not None:
                if g.name in gone:
                    return True
                g = g.parent
            return False
        stills.append(frame_job(f"egg_hits{hits}", 0, model, clip_set["idle"][2], 0.0, bb, atlas, glow, VIEWS["egg"],
                                extra=hidden))
    row = Image.new("RGB", (RES[0] * 3, RES[1]))
    for k, p in enumerate(stills):
        row.paste(Image.open(p).convert("RGB"), (k * RES[0], 0))
    row.save(OUT / "egg_hit_states.png")


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    want_egg = "egg" in argv or not argv
    names = [a for a in argv if a != "egg"]
    if names or not argv:
        boss(names)
    if want_egg:
        egg()


if __name__ == "__main__":
    main(sys.argv[1:])
