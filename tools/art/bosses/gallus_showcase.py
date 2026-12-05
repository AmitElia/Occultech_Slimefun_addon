"""Gallus: the showcase GIFs, in the review studio's dim set, relit for a showcase.

Every shot is posed by the effect sessions' own scene code (E1 transformations, E2-E5 fights) or plays one clip for a
character beat, then rendered through bosskit/blender_texture_render.py with `look: studio`: the same dark set and
orthographic cameras, with the key, fill and rim placed round each shot's camera and sized to the bird. No text and
no scale figure in the frame.

Reels:
- phases: the four forms in character, each transformation leading into the next, the catch and the golden egg.
- one reel per form (ancestor, missing_link, broiler, last_cluck): its attacks with their warnings and effects.

Run from the repository root: python tools/art/bosses/gallus_showcase.py [reel ...] [--test] [--fps=N]
  --test renders one still per form into _look_test.png in the release folder (the look check).
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import gallus_fx_e1 as e1, gallus_fx_e2 as e2, gallus_fx_e3 as e3  # noqa: E402
from bosses import gallus_fx_e4 as e4, gallus_fx_e5 as e5  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses.heartwood_showcase import palette  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ship/s8f_release"
TMP = OUT / "_render"
FPS = 12
RES = (720, 540)
SIZE = (600, 450)        # the GIF's size
WORKERS = 6
LOOK = {"look": "studio"}


# ==== the camera =======================================================================================================

def framed(view, tighten=1.0, lift=0.0, **_):
    """An effect scene's own orthographic view, its width times `tighten`, its target raised by `lift` blocks."""
    loc, tgt = np.array(view["location"], float), np.array(view["target"], float)
    up = np.array([0, 0, lift])
    return {"location": tuple(loc + up), "target": tuple(tgt + up), "scale": view["scale"] * tighten}


# per rig: where a character beat is shot from (blender coordinates, blocks, z up)
BEAT_VIEW = {
    "ancestor": {"location": (40, 42, 22), "target": (0, 0.5, 5.2), "scale": 22.0},
    "missing_link": {"location": (40, 42, 22), "target": (0, 0.5, 4.2), "scale": 22.0},
    "broiler": {"location": (40, 42, 22), "target": (0, 0.5, 4.6), "scale": 24.0},
    "cluck": {"location": (8, 7, 4), "target": (0, 0, 0.95), "scale": 3.6},
    "chick": {"location": (8, 7, 4), "target": (0, 0, 0.5), "scale": 2.8},
}


# ==== the shots ========================================================================================================

class Ctx:
    """The rigs and the scene tables, built once."""

    def __init__(self):
        e1.VOX = e1.feather_voxels()
        e2.DIRT = e2.block_colours("block/coarse_dirt.png", 6, 1)
        e2.SHELL = [c for c in e2.block_colours("item/egg.png", 24, 2) if max(c) > 0.4][:6]
        self.forms = {k: e1.Rig(p) for k, p in e1.MODELS.items()}
        self.lc = {k: e1.Rig(p) for k, p in e5.RIGS.items()}
        self.beat_rigs = dict(self.forms, cluck=self.lc["cluck"], chick=self.lc["chick"])
        self.e1 = e1.scenes(self.forms)
        self.e2 = e2.scenes(self.forms["ancestor"])
        self.e3 = e3.scenes(self.forms["missing_link"])
        self.e4 = e4.scenes(self.forms["broiler"])
        self.e5 = e5.scenes(self.lc)


class Shot:
    """One shot: its length, a texture, and the boxes of frame t."""

    def __init__(self, ctx, kind, name, view_args=None, length=None, start=0.0, **beat):
        self.kind, self.name, self.start = kind, name, start
        va = view_args or {}
        if kind == "beat":
            rn = beat["rig"]
            rig = ctx.beat_rigs[rn]
            clen = rig.clips[name][0]
            loop = clen if beat.get("loop") else None
            shown = tuple(beat.get("show", ()))
            self.length = length or clen
            self.rigs = {rn: rig}
            self.sc = {"rigs": [rn], "clips": [(rn, name, 0.0, 99, loop, np.eye(4), lambda ct: shown)],
                       "fx": [], "things": [], "view": framed(BEAT_VIEW[rn], **va)}
            self.img, self.offs = e1.atlas(self.rigs, [rn])
            self.job = lambda t: e5.frame_job(self.rigs, self.sc, t, self.offs)
            return
        table = getattr(ctx, kind)
        self.sc = dict(table[name])
        self.sc["view"] = framed(table[name]["view"], **va)
        self.length = length or self.sc["length"]
        if kind == "e1":
            self.img, self.offs = e1.atlas(ctx.forms, list(ctx.forms))
            self.job = lambda t: e1.frame_job(ctx.forms, self.sc, t, self.offs)
        elif kind == "e2":
            rig = ctx.forms["ancestor"]
            self.img = rig.texture
            self.job = lambda t: e2.frame_job(rig, self.sc, t)
        elif kind in ("e3", "e4"):
            rig = ctx.forms["missing_link" if kind == "e3" else "broiler"]
            shown = e3.SHOWN if kind == "e3" else e4.SHOWN
            self.img = rig.texture
            # e3's frame_job reads its SHOWN table; the Broiler's scenes keep theirs in e4
            self.job = lambda t: e3.frame_job(rig, name, self.sc, t) if e3.SHOWN is shown else \
                (setattr(e3, "SHOWN", shown), e3.frame_job(rig, name, self.sc, t))[1]
        else:
            self.img, self.offs = e1.atlas(ctx.lc, self.sc["rigs"])
            self.job = lambda t: e5.frame_job(ctx.lc, self.sc, t, self.offs)


def reels(ctx):
    S = lambda *a, **k: Shot(ctx, *a, **k)   # noqa: E731
    return {
        "phases": [
            S("beat", "spawn", rig="ancestor", view_args={"tighten": 1.1}),
            S("beat", "idle", rig="ancestor", length=1.6),
            S("beat", "roar", rig="ancestor", view_args={"tighten": 1.1, "lift": 1.0}),
            S("beat", "peck_seeds", rig="ancestor", length=2.0, loop=True, view_args={"tighten": 0.9}),
            S("e1", "t1_ancestor_to_missing_link", view_args={"tighten": 0.8, "lower": 0.55}),
            S("beat", "bank_left", rig="missing_link", view_args={"tighten": 1.1, "lift": 2.5}),
            S("beat", "screech", rig="missing_link", view_args={"tighten": 1.0, "lift": 2.5}),
            S("e1", "t2_missing_link_to_broiler", view_args={"tighten": 0.8, "lower": 0.55}),
            S("beat", "flex", rig="broiler", view_args={"tighten": 1.1, "lift": 1.0}),
            S("beat", "waddle", rig="broiler", length=2.4, loop=True),
            S("e1", "t3_broiler_to_last_cluck", view_args={"tighten": 0.6, "lower": 0.55}),
            S("beat", "idle", rig="cluck", length=1.4),
            S("beat", "run", rig="cluck", length=1.9, loop=True),
            S("beat", "double_back", rig="cluck"),
            S("beat", "peck", rig="cluck", length=2.4, loop=True),
            S("beat", "chicken_out", rig="cluck"),
            S("beat", "caught", rig="cluck"),
            S("e5", "golden", view_args={"tighten": 0.9}),
            S("beat", "sulk", rig="cluck"),
        ],
        "ancestor": [S("e2", n, view_args={"tighten": 0.85})
                     for n in ("stomp", "roar", "peck", "tail_whip", "rider", "hat", "dazed")],
        "missing_link": [S("e3", n, view_args={"tighten": 0.85})
                         for n in ("takeoff", "bomb_run", "swoop", "screech", "crash")],
        "broiler": [S("e4", n, view_args={"tighten": 0.85})
                    for n in ("belly_flop", "slap", "charge", "lay_egg", "hits", "winded")],
        "last_cluck": [S("e5", "flutter"), S("e5", "seeds"), S("e5", "splat"), S("e5", "hatch"), S("e5", "smash"),
                       S("beat", "bite", rig="chick", length=2.2, loop=True), S("e5", "golden")],
    }


# ==== rendering ========================================================================================================

def render_frames(shot, key, times):
    """Renders a shot at the given times (kept between runs); returns the PNG paths."""
    tmp = TMP / key
    tmp.mkdir(parents=True, exist_ok=True)
    tex = tmp / "atlas.png"
    shot.img.save(tex)
    jobs = []
    for i, t in enumerate(times):           # the boxes are worked out here, one thread: the scene code isn't shared-safe
        png = tmp / f"f{i:03d}" / "frame.png"
        if png.exists():
            jobs.append((png, None))
            continue
        boxes, fx = shot.job(t)
        png.parent.mkdir(parents=True, exist_ok=True)
        job = png.parent / "job.json"
        light_scale = max(0.35, shot.sc["view"]["scale"] / 14.0)     # the lights sized to the shot
        job.write_text(json.dumps(dict(LOOK, light_scale=light_scale, texture=str(tex), out=png.parent.as_posix(), boxes=boxes, fx=fx,
                                       views=[dict(shot.sc["view"], name="frame", player=False, res=RES)],
                                       player_at=shot.sc.get("player_at", (40, 40)))), encoding="utf-8")
        jobs.append((png, job))

    def run(item):
        png, job = item
        if job is None:
            return png
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return png

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(run, jobs))


def build(name, shots):
    frames = []
    for k, shot in enumerate(shots):
        times = [shot.start + float(t) for t in np.arange(0, shot.length - 1e-6, 1 / FPS)]
        paths = render_frames(shot, f"{name}/{k:02d}_{shot.name}", times)
        frames += [Image.open(p).convert("RGB").resize(SIZE, Image.Resampling.LANCZOS) for p in paths]
        print(f"  {name}: shot {k + 1}/{len(shots)} {shot.name}", flush=True)
    pimg = Image.new("P", (1, 1))
    pimg.putpalette(palette(frames))
    out = [f.quantize(palette=pimg, dither=Image.Dither.NONE) for f in frames]
    durations = [round(1000 / FPS)] * len(out)
    durations[-1] = 1500
    path = OUT / f"gallus_{'phases' if name == 'phases' else 'attacks_' + name}.gif"
    out[0].save(path, save_all=True, append_images=out[1:], duration=durations, loop=0, disposal=1)
    print(f"{path.relative_to(ROOT)}: {len(out)} frames, {sum(durations) / 1000:.1f} s, "
          f"{path.stat().st_size / 1e6:.1f} MB", flush=True)


def test(ctx):
    """One still per form, mid-action: the look check."""
    picks = [(Shot(ctx, "beat", "roar", rig="ancestor", view_args={"tighten": 1.1, "lift": 1.0}), 1.3),
             (Shot(ctx, "e3", "screech", view_args={"tighten": 0.85}), 1.1),
             (Shot(ctx, "beat", "flex", rig="broiler", view_args={"tighten": 1.1, "lift": 1.0}), 1.4),
             (Shot(ctx, "e4", "belly_flop", view_args={"tighten": 0.85}), 1.75),
             (Shot(ctx, "beat", "sulk", rig="cluck"), 1.5),
             (Shot(ctx, "e5", "golden", view_args={"tighten": 0.9}), 5.0)]
    stills = []
    for k, (shot, t) in enumerate(picks):
        key = f"_test/{k}_{shot.name}"
        for p in (TMP / key).rglob("frame.png"):
            p.unlink()
        stills += render_frames(shot, key, [t])
    ims = [Image.open(p).convert("RGB").resize((480, 360)) for p in stills]
    sheet = Image.new("RGB", (480 * 3, 360 * 2))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % 3) * 480, (k // 3) * 360))
    sheet.save(OUT / "_look_test.png")
    print("look test:", OUT / "_look_test.png")


def main(argv):
    global FPS
    for a in argv:
        if a.startswith("--fps="):
            FPS = int(a[6:])
    ctx = Ctx()
    if "--test" in argv:
        test(ctx)
        return
    all_reels = reels(ctx)
    wanted = [a for a in argv if not a.startswith("--")] or list(all_reels)
    for name in wanted:
        build(name, all_reels[name])


if __name__ == "__main__":
    main(sys.argv[1:])
