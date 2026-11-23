"""F1 racer mount, session 6: variants and readability (plan: docs/art/mounts/racer/plan.md).

On session 5's three paint jobs (Eclipse, Sunset, Arcane), the parts that change while driving get bones of their own,
so BetterModel's per-bone tint can set them at runtime (one model per paint job serves every moment):
- `tyre_<wheel>`: a plane just off each tyre's outer sidewall carrying the compound ring (painted white). Tinted per
  compound: soft red, medium yellow, hard white. A child of the wheel bone, so it rolls with the tyre.
- `glow_brake_<wheel>`: a plane just off each rim, the windows between its five spokes painted glowing orange and the
  spokes clear. Full-bright; tinted dark when cold, warm under braking, white-hot under heavy braking. It rolls with
  the wheel, so the glowing windows turn like the spokes.
- `glow_rain`: the rain light (session 3's bone), tinted dim or bright for its blink.
- Arcane only, `glow_halo`: the cyan halo moves into a full-bright bone, so it glows at night.

Readability is checked at night (light ~4: everything but the full-bright parts at 30%) and at 20 blocks (a player's
view at fov 70: about 37 pixels a block).

Run from the repository root: python tools/art/mounts/racer_s6.py [--no-server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, archevoker_s6 as a6  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
import racer_s2 as s2  # noqa: E402
import racer_s3 as s3  # noqa: E402
import racer_s4 as s4  # noqa: E402
import racer_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/mounts/racer/s6_variants"
WHEELS = ("fl", "fr", "rl", "rr")
# tints (BetterModel multiplies the texture by them)
COMPOUND = {"soft": (232, 44, 44), "medium": (244, 206, 44), "hard": (246, 246, 246)}
BRAKE = {"cold": (46, 40, 44), "warm": (190, 120, 90), "hot": (255, 255, 255)}
RAIN = {"dim": (80, 80, 80), "on": (255, 255, 255)}
STATES = {
    "parked": {"compound": "medium", "brake": "cold", "rain": "dim"},
    "racing": {"compound": "soft", "brake": "cold", "rain": "on"},
    "braking": {"compound": "soft", "brake": "hot", "rain": "on"},
    "cooling": {"compound": "soft", "brake": "warm", "rain": "on"},
    "hard tyres": {"compound": "hard", "brake": "cold", "rain": "dim"},
}


def add_variant_parts(m, glow_halo=False):
    """The wheel planes (zero thickness, a quarter texel apart from the faces they sit over) and the halo's bone."""
    bones = {g.name: g for g in m.groups}
    for key in WHEELS:
        w = bones[f"wheel_{key}"]
        c = np.array(w.origin)
        sd = -1 if key.endswith("l") else 1
        cubes = [cu for cu in m.cubes if cu.group is w]
        outer = lambda part: max(abs(cu.corners()[:, 0]).max() for cu in cubes if part in cu.name)
        tyre, rim, hub = outer("_tyre"), outer("_rim"), outer("_hub")
        ring_x, brake_x = sd * (tyre + rim) / 2, sd * (rim + hub) / 2
        t = w.group(f"tyre_{key}", tuple(c))
        t.cube(f"ring_{key}", (ring_x, c[1] - 8, c[2] - 8), (ring_x, c[1] + 8, c[2] + 8), "ring")
        b = w.group(f"glow_brake_{key}", tuple(c))
        b.cube(f"brake_{key}", (brake_x, c[1] - 5, c[2] - 5), (brake_x, c[1] + 5, c[2] + 5), "brake")
    if glow_halo:
        chassis = bones["chassis"]
        g = chassis.group("glow_halo", tuple(chassis.origin))
        for cu in [cu for cu in m.cubes if cu.mat == "halo"]:
            cu.group.children.remove(cu)
            g.children.append(cu)
            cu.group = g


def masks(m, positions, shape):
    """Atlas pixels per tinted part: compound rings, brake planes, the rain light, the full-bright parts."""
    out = {k: np.zeros(shape, bool) for k in ("ring", "brake", "rain", "glow")}
    for k, (x, y, w, h) in positions.items():
        cube = m.cubes[k[5]]
        g = cube.group.name
        sl = (slice(y, y + h), slice(x, x + w))
        if cube.mat == "ring":
            out["ring"][sl] = True
        if cube.mat == "brake":
            out["brake"][sl] = True
        if g == "glow_rain":
            out["rain"][sl] = True
        if g.startswith("glow_"):
            out["glow"][sl] = True
    return out


def tinted(atlas, mk, state):
    a = np.array(atlas).astype(float)
    spec = STATES[state]
    for part, table in (("ring", COMPOUND[spec["compound"]]), ("brake", BRAKE[spec["brake"]]),
                        ("rain", RAIN[spec["rain"]])):
        a[mk[part], :3] *= np.array(table) / 255.0
    return a


def to_blender(p):
    return (float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16)


VIEWS = [
    {"name": "hero", "location": (6.5, 8.0, 3.6), "target": (0, 0.2, 0.5), "scale": 8.4, "player": True},
    {"name": "wheel", "location": (5.0, 3.2, 1.2), "target": to_blender((17, 8, -38)), "scale": 1.9,
     "player": False},
    {"name": "rear", "location": (-1.5, -6.5, 1.8), "target": to_blender((0, 9, 52)), "scale": 3.0,
     "player": False},
]
EYE = [{"name": "eye", "location": (-6.0, 6.0, 1.62), "target": (0, 0.3, 0.5), "scale": 8.0, "player": False}]
FAR = [{"name": "far", "location": (-12.0, 16.0, 1.62), "target": (0, 0.3, 0.5), "scale": 32.0, "player": False}]


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    a4.GLOWING = ("light", "brake")
    a2.PALETTE = dict(s2.PALETTE, **s4.ZONES, ring=(240, 240, 240), brake=(240, 120, 40))
    report = {}
    sheet_cells, night_cells = [], []
    for key in s5.LIVERIES:
        m = s4.build_rig()
        add_variant_parts(m, glow_halo=key == "arcane")
        name = f"racer_mount_rig_{key}"
        m.name = name
        keys = island_keys(m)
        atlas, positions, height = s5.painted_atlas(m, keys, key)
        a = np.array(atlas)[..., 3]
        assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
        d = OUT / key
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{name}.png"
        atlas.save(path)
        if key == "arcane":
            a4.GLOWING = ("light", "brake", "halo")
        bb, _ = a4.textured_bbmodel(m, keys, positions, path, s5.ATLAS_W, height, s2.HITBOX, s3.pose_animations(m))
        bb["animations"].append(s3.roll_clip(m))
        a4.GLOWING = ("light", "brake")
        p = OUT / f"{name}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--no-server" not in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(p, folder / p.name)
        mk = masks(m, positions, (height, s5.ATLAS_W))
        for state in STATES:
            sd = d / state.replace(" ", "_")
            tex = a6.save(tinted(atlas, mk, state), sd / "texture.png")
            a4.render(m, bb, tex, sd, VIEWS)
            for v in VIEWS:
                sheet_cells.append((sd / f"{v['name']}.png", f"{s5.LIVERIES[key]['title']}, {state}: {v['name']}"))
        nd = d / "night"
        tex = a6.save(a6.night(tinted(atlas, mk, "braking"), mk["glow"]), nd / "texture.png")
        a4.render(m, bb, tex, nd, EYE)
        fd = d / "far"
        a4.render(m, bb, a6.save(tinted(atlas, mk, "racing"), fd / "texture.png"), fd, FAR)
        night_cells += [(nd / "eye.png", f"{s5.LIVERIES[key]['title']}: night (light ~4), braking"),
                        (fd / "far.png", f"{s5.LIVERIES[key]['title']}: 20 blocks away")]
        total, per_bone = v3.display_count(m)
        report[key] = {"displays": total, "atlas": [s5.ATLAS_W, height],
                       "tint_bones": sorted(g.name for g in m.groups
                                            if g.name.startswith(("tyre_", "glow_")))}
    titles = list(s5.LIVERIES)
    for key in titles:
        cells = [c for c in sheet_cells if c[1].startswith(s5.LIVERIES[key]["title"])]
        a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / f"states_{key}.png",
                f"F1 racer, session 6: {s5.LIVERIES[key]['title']}, the tint states", cols=3, tw=420, th=315)
    a5.grid([c[0] for c in night_cells], [c[1] for c in night_cells], OUT / "readability.png",
            "F1 racer, session 6: at night and from 20 blocks", cols=2, tw=520, th=390)
    report["tints"] = {"compound": COMPOUND, "brake": BRAKE, "rain": RAIN, "states": STATES}
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "tints"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
