"""GT convertible, session 6: variants and readability (plan: docs/art/mounts/gt/plan.md).

On session 5's paint:
- three paint jobs of the same car, each its own model (`gt_mount_rig_<key>`), the same geometry and layout:
  - `green`: the user's colour (session 5), the main car;
  - `black`: matte black with red accent lines on the sills and the splitter's lip, the user's first reference (a
    concept render in matte black with red accents);
  - `grey`: a light metallic grey;
- the taillights' states: the `glow_tail` bone (the housings, the light bars and the wraps) is tinted by BetterModel at
  runtime: dimmer while driving, full when braking. The headlights' day-light brow stays full-bright (`glow_head`), so
  the car reads lit at night without a second bone;
- readability: each paint job at night (light about 4: everything but the full-bright parts at 30%) and from 20
  blocks (a player's view at fov 70).

Run from the repository root: python tools/art/mounts/gt_s6.py [--no-server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, archevoker_s6 as a6  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
import gt_s3 as s3  # noqa: E402
import gt_s4 as s4  # noqa: E402
import gt_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/mounts/gt/s6_variants"
PAINTS = {
    "green": {"title": "Green", "ramp": s5.RAMPS["green"], "flake": True, "accent": None},
    "black": {"title": "Matte black", "ramp": s5.ramp((30, 31, 35), dark=(8, 8, 12), light=(92, 94, 102)),
              "flake": False, "accent": s5.ramp((206, 30, 36), light=(255, 120, 110))},
    "grey": {"title": "Grey", "ramp": s5.ramp((150, 156, 162), dark=(60, 64, 74), light=(228, 232, 236)),
             "flake": True, "accent": None},
}
TAIL = {"running": (140, 140, 140), "braking": (255, 255, 255)}      # glow_tail's tint (multiplied over the paint)
STATES = ("running", "braking")
VIEWS = [
    dict(s4.VIEWS[0], name="hero"),
    {"name": "rear", "location": (-2.6, -8.0, 2.2), "target": (0, -3.1, 0.6), "scale": 3.4, "player": False},
]
EYE = [{"name": "eye", "location": (-6.5, 7.0, 1.62), "target": (0, 0.3, 0.55), "scale": 9.0, "player": False}]
EYE_REAR = [{"name": "eye_rear", "location": (5.5, -8.0, 1.62), "target": (0, -0.4, 0.6), "scale": 9.0,
             "player": False}]
FAR = [{"name": "far", "location": (-12.0, 16.0, 1.62), "target": (0, 0.3, 0.55), "scale": 32.0, "player": False}]


def masks(m, positions, shape):
    out = {k: np.zeros(shape, bool) for k in ("tail", "glow")}
    for k, (x, y, w, h) in positions.items():
        g = m.cubes[k[5]].group.name
        sl = (slice(y, y + h), slice(x, x + w))
        if g == "glow_tail":
            out["tail"][sl] = True
        if g.startswith("glow_") or m.cubes[k[5]].mat in s4.GLOWING:
            out["glow"][sl] = True
    return out


def tinted(atlas, mk, state):
    a = np.array(atlas).astype(float)
    a[mk["tail"], :3] *= np.array(TAIL[state]) / 255.0
    return a


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a4.GLOWING = s4.GLOWING
    a2.PALETTE = dict(s4.ZONES)
    m = s4.build_rig()
    keys = s4.island_keys(m)
    report, cells, night_cells = {}, [], []
    for key, spec in PAINTS.items():
        s5.RAMPS["green"], s5.FLAKE = spec["ramp"], spec["flake"]
        s5.ACCENT = spec["accent"]
        if spec["accent"] is not None:
            s5.RAMPS["accent"] = spec["accent"]
        name = f"gt_mount_rig_{key}"
        m.name = name
        atlas, positions, height = s5.painted_atlas(m, keys)
        d = OUT / key
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{name}.png"
        atlas.save(path)
        bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height, s3.HITBOX, s3.pose_animations())
        bb["animations"].append(s3.roll_clip(m))
        for a in bb["animations"]:
            a["override"] = True
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--no-server" not in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(p, folder / p.name)
        mk = masks(m, positions, (height, s4.ATLAS_W))
        for state in STATES:
            sd = d / state
            tex = a6.save(tinted(atlas, mk, state), sd / "texture.png")
            a4.render(m, bb, tex, sd, VIEWS)
            cells += [(sd / f"{v['name']}.png", f"{spec['title']}, {state}: {v['name']}") for v in VIEWS]
        nd = d / "night"
        a4.render(m, bb, a6.save(a6.night(tinted(atlas, mk, "running"), mk["glow"]), nd / "front.png"), nd, EYE)
        a4.render(m, bb, a6.save(a6.night(tinted(atlas, mk, "braking"), mk["glow"]), nd / "rear.png"), nd, EYE_REAR)
        fd = d / "far"
        a4.render(m, bb, a6.save(tinted(atlas, mk, "running"), fd / "texture.png"), fd, FAR)
        night_cells += [(nd / "eye.png", f"{spec['title']}: night, the front"),
                        (nd / "eye_rear.png", f"{spec['title']}: night, braking"),
                        (fd / "far.png", f"{spec['title']}: 20 blocks away")]
        report[key] = {"displays": v3.display_count(m)[0], "atlas": [s4.ATLAS_W, height],
                       "colours": len({tuple(c) for c in np.array(atlas)[..., :3].reshape(-1, 3)})}
    a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / "paints.png",
            "GT convertible, session 6: three paint jobs, taillights running and braking", cols=4, tw=420, th=315)
    a5.grid([c[0] for c in night_cells], [c[1] for c in night_cells], OUT / "readability.png",
            "GT convertible, session 6: at night and from 20 blocks", cols=3, tw=480, th=360)
    report["tail_tint"] = TAIL
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
