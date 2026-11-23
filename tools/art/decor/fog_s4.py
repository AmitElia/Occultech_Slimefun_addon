"""Fog machine, session 4: rig, UV and material zones (plan: docs/art/decor/fog_machine/plan.md).

The stage fogger locked in session 3, rigged and mapped:
- bones: `body`, `fan` (pivot on its axis, behind the back grille), `glow_heater` (the ring round the nozzle),
  `glow_led` (the status light and the screen). A review clip `spin` turns the fan once a second;
- every visible face at 3 texels a model unit (48 a block, like the lamp and the strobe) on one atlas, as the flat
  colour of its material zone. Session 5 paints over the zones:
  - `casing`: the box (near-black), `casing_hi`: the lid, the front panel, the socket;
  - `trim`: feet, handle, grille bars, the window's frame, the nozzle's base; `chrome`: nozzle, dial, fan blades, hub;
  - `slot`: the vents, the grille's recess, the nozzle's mouth, the cable (darkest);
  - `glass`: the fluid window (half-clear, amber: the fog fluid);
  - `heater`, `led`, `screen`: full-bright.

Checks: no two touching zones closer than 12 in value (CIE L*); the only half-clear texels are the window's.

Writes docs/art/decor/fog_machine/s4_uv/. Run from the repository root: python tools/art/decor/fog_s4.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import FACES, Model, _uuid  # noqa: E402
from bosses import archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import fog_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s4_uv"
NAME = "fog_machine_rig"
K = 3
ATLAS_W = 256
ZONES = {
    "casing": (40, 40, 46), "casing_hi": (70, 70, 80), "trim": (118, 118, 130), "chrome": (200, 204, 212),
    "slot": (10, 10, 12), "glass": (232, 196, 110, 140),
    "heater": (255, 130, 40), "led": (70, 255, 110), "screen": (60, 200, 255),
}
GLOWING = ("heater", "led", "screen")
SEE_THROUGH = ("glass",)
NEIGHBOURS = [("casing", "casing_hi"), ("casing", "slot"), ("casing", "trim"), ("casing", "chrome"), ("casing", "glass"),
              ("casing_hi", "led"), ("casing_hi", "screen"), ("casing_hi", "chrome"), ("trim", "glass"), ("trim", "slot"),
              ("trim", "chrome"), ("chrome", "heater"), ("trim", "heater"), ("chrome", "slot"), ("casing_hi", "slot")]


def zone(c):
    n = c.name
    for prefix, z in (("nozzle_mouth", "slot"), ("nozzle_base", "trim"), ("tank_frame", "trim"), ("nozzle", "chrome"),
                      ("heater", "heater"), ("led", "led"), ("screen", "screen"), ("tank", "glass"), ("grille", "slot"),
                      ("vent", "slot"), ("cable", "slot"), ("blade", "chrome"), ("hub", "chrome"), ("knob", "chrome"),
                      ("bar", "trim"), ("foot", "trim"), ("post", "trim"), ("handle", "trim"), ("lid", "casing_hi"),
                      ("panel", "casing_hi"), ("socket", "casing_hi"), ("box", "casing")):
        if n.startswith(prefix):
            return z
    raise SystemExit(f"no zone for {n}")


def rig(name=NAME):
    m = Model(name)
    s3.build(m)
    for c in m.cubes:
        c.mat = zone(c)
    return m


def face_dims(c, f):
    d = [c.to[j] - c.frm[j] for j in range(3)]
    return (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))


def island_keys(m):
    keys, worst = {}, (0.0, "")
    for i, c in enumerate(m.cubes):
        for f in FACES:
            w, h = face_dims(c, f)
            if w < 1e-6 or h < 1e-6 or b4.hidden(c, f):
                continue
            tw, th = max(1, round(w * K)), max(1, round(h * K))
            for real, got in ((w * K, tw), (h * K, th)):
                s = abs(got / real - 1)
                if real >= 2 and s > worst[0]:
                    worst = (s, f"{c.name} {f}")
            keys[(i, f)] = (c.name, f, tw, th, c.mat)
    return keys, worst


def build_atlas(keys):
    b4.SIZE = ATLAS_W
    positions, used, height = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    atlas = Image.new("RGBA", (ATLAS_W, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        col = ZONES[key[4]]
        patch = Image.new("RGBA", (w, h), col[:3] + ((col[3],) if len(col) > 3 else (255,)))
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height


def spin_clip(model):
    """The review clip: the fan once a second (about its own axis, z)."""
    frames = [{"channel": "rotation", "data_points": [{"x": "0", "y": "0", "z": str(round(-360 * t, 3))}], "time": t,
               "color": -1, "interpolation": "linear", "uuid": _uuid(f"{model}/spin/{t}")}
              for t in [round(i * 0.1, 2) for i in range(11)]]
    return {"uuid": _uuid(f"{model}/anim/spin"), "name": "spin", "loop": "loop", "override": False, "length": 1.0,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": {_uuid(f"{model}/group/fan"): {"name": "fan", "type": "bone", "keyframes": frames}}}


# Blender coordinates (blocks, z up); the fogger stands at the origin, its nozzle towards +y (Blockbench -z).
VIEWS = [
    {"name": "hero", "location": (2.0, 2.6, 1.6), "target": (0, 0, 0.3), "scale": 1.35, "player": False},
    {"name": "front", "location": (0, 9, 0.32), "target": (0, 0, 0.32), "scale": 1.0, "player": False},
    {"name": "side", "location": (-9, 0, 0.32), "target": (0, 0, 0.32), "scale": 1.15, "player": False},
    {"name": "back", "location": (-1.8, -2.6, 1.4), "target": (0, 0, 0.3), "scale": 1.35, "player": False},
    {"name": "above", "location": (1.4, 1.1, 6.5), "target": (0, 0, 0.3), "scale": 1.15, "player": False},
    {"name": "nozzle", "location": (0.4, 2.2, 0.5), "target": (-0.14, 0.4, 0.15), "scale": 0.55, "player": False},
]


def render(m, bb, atlas_path, out):
    out.mkdir(parents=True, exist_ok=True)
    boxes = [{"corners": c.corners().tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING,
              "uv": bb["elements"][i]["faces"]} for i, c in enumerate(m.cubes)]
    job_file = out / "render_job.json"
    job_file.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes, "views": VIEWS,
                                    "player_at": (-1.2, 1.5), "translucent": True}), encoding="utf-8")
    result = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                             str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job_file)],
                            capture_output=True, text=True)
    if result.returncode or "TEXTURED_RENDER_DONE" not in result.stdout:
        raise SystemExit(result.stdout[-3000:] + result.stderr[-3000:])
    job_file.unlink()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = rig()
    keys, worst = island_keys(m)
    atlas, positions, used, height = build_atlas(keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)
    a4.GLOWING = GLOWING
    lo, hi = m.bounds()
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, ATLAS_W, height,
                                     ((float(lo[0]), float(lo[1]), float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2]))))
    bb["name"] = bb["model_identifier"] = NAME
    bb["animations"] = [spin_clip(NAME)]
    (OUT / f"{NAME}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    render(m, bb, path, OUT / "colour")
    render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Fog machine: rig, UV and material zones (session 4)", VIEWS, name="sheet.png")

    lum = {z: v4.luminance(c[:3]) for z, c in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    alpha = np.array(atlas)[..., 3]
    glass = sum((w + 2) * (h + 2) for k, (_, _, w, h) in positions.items() if k[4] in SEE_THROUGH)
    texels = sum(w * h for (_, _, w, h) in positions.values())
    turns = {g.name: len({tuple(round(r, 2) for r in c.rotation) for c in g.children if hasattr(c, "rotation")})
             for g in m.groups}
    report = {"cubes": len(m.cubes), "bones": [g.name for g in m.groups], "displays": len(m.groups),
              "turns_per_bone": turns, "texels_per_block": 16 * K, "atlas": [ATLAS_W, height], "rows_used": used,
              "islands": len(positions), "faces_buried_and_left_out": culled,
              "fill": round(texels / (ATLAS_W * used), 2), "worst_stretch": f"{worst[0] * 100:.0f}% ({worst[1]})",
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()), "of_which_window_at_most": glass,
              "neighbours_too_close_in_value": close,
              "zones": {z: [list(v), round(lum[z]), sum(1 for c in m.cubes if c.mat == z)] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}))
    for z, v in report["zones"].items():
        print(" ", z, v)


if __name__ == "__main__":
    main()
