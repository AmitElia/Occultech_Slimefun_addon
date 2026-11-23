"""Lava lamp, session 6: variants (plan: docs/art/decor/lava_lamp/plan.md).

Session 5's paint with its colours swapped, in two sets:
- colourways: a wax, a liquid and a metal per lamp. Each wax is a four-band ramp from one base colour (a hot core,
  the base, a deeper outer band, a dark rim), so every colourway keeps the rim that carries the read in value. Every
  colourway is scored with session 4's see-through check (the wax against the room behind, both seen through the
  glass, against walls of value 30/50/70): the strongest band must stay 15 apart from the room on every wall. Dark
  wax in light liquid reads by its rim, light wax in dark liquid by its core;
- the states of one lamp (the classic): off (the wax a solid matte lump at the bottom, not lit, the liquid clear and
  pale), warming (a dome swelling out of the pool, the wax dimly lit) and on (session 5's paint, the wax rising).

Renders are lineups: every lamp in one scene, each from its own atlas (stacked into one texture for the render).
Writes docs/art/decor/lava_lamp/s6_variants/; with `install`, the review models and a Mythic test mob per colourway
on server b (pack LavaLampTest).
Run from the repository root: python tools/art/decor/lava_lamp_s6.py [install]
"""
import colorsys
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "decor"))
from bosskit import sheet  # noqa: E402
from bosses import archevoker_s4 as a4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import lava_lamp_s2 as s2  # noqa: E402
import lava_lamp_s4 as s4  # noqa: E402
import lava_lamp_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/decor/lava_lamp/s6_variants"
PACK = ROOT / "run-mythic-b/plugins/MythicMobs/Packs/LavaLampTest"
SPACING = 0.75 * 16                     # units between lamps in a lineup

METALS = {   # shell, ring, ring highlight, lid, lid highlight
    "copper": ((214, 150, 104), (124, 70, 42), (176, 112, 72), (96, 54, 32), (150, 92, 58)),
    "gold": ((226, 186, 96), (138, 102, 40), (196, 156, 72), (110, 80, 30), (176, 138, 62)),
    "chrome": ((206, 210, 218), (96, 100, 110), (160, 166, 176), (74, 76, 84), (136, 140, 150)),
    "black": ((70, 68, 76), (34, 32, 38), (84, 82, 92), (26, 24, 30), (74, 72, 82)),
    "iron": ((150, 146, 140), (70, 66, 64), (118, 112, 106), (52, 50, 50), (100, 96, 92)),
}


def ramp(base, core):
    """Core, the base, a deeper outer band, a dark rim (each a darker, richer step of the base's hue)."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in base))

    def shade(lf, sf):
        r, g, b = colorsys.hls_to_rgb(h, max(0.0, min(1.0, l * lf)), max(0.0, min(1.0, s * sf)))
        return tuple(int(round(v * 255)) for v in (r, g, b))
    return [(0.48, core), (0.74, base), (0.88, shade(0.72, 1.0)), (9.0, shade(0.42, 0.95))]


# name: (wax base, wax core, liquid low (near the bulb), metal); the liquid deepens 7% toward the cap
COLOURWAYS = {
    "classic": ((240, 82, 32), (255, 146, 56), (255, 234, 140), "copper"),
    "ember": ((255, 200, 50), (255, 240, 170), (226, 60, 40), "gold"),
    "midnight": ((255, 170, 60), (255, 226, 150), (60, 110, 220), "black"),
    "orchid": ((255, 110, 180), (255, 190, 225), (120, 60, 190), "chrome"),
    "lagoon": ((170, 240, 60), (230, 255, 160), (30, 150, 170), "chrome"),
    "frost": ((240, 244, 255), (255, 255, 255), (70, 140, 230), "chrome"),
    "soul": ((80, 230, 240), (200, 255, 255), (60, 30, 90), "iron"),
}

STATES = {   # wax ramp, liquid low, glowing, frame
    "off": ([(0.80, (190, 60, 34)), (9.0, (150, 42, 24))], (246, 236, 196), False, "off"),
    "warming": ([(0.48, (236, 104, 40)), (0.74, (214, 64, 30)), (0.88, (168, 40, 22)), (9.0, (116, 22, 14))],
                (252, 228, 150), True, "melting"),
    "on": (None, None, True, "rising"),
}
OFF_FRAME = [("pool", 0.31, 0.15, 0.025), ("neck", 0.345, 0.12, 0.035), ("rise", 0.385, 0.15, 0.045),
             ("high", 0.43, 0.15, 0.04), ("top", 0.465, 0.11, 0.025)]  # one matte lump up into the bulge


def set_colours(wax_ramp, liquid_low, metal):
    s5.WAX_RAMP = wax_ramp
    low = np.array(liquid_low, float)
    s5.LIQUID_LOW, s5.LIQUID_HIGH = low, low * 0.93
    s5.EDGE = tuple(int(v) for v in low + (255 - low) * 0.6)          # the thick edge: the liquid, paler
    shell, ring_, ring_hi, lid, lid_hi = METALS[metal]
    s5.COPPER = np.array(shell, float)
    s5.RING, s5.RING_HI, s5.LID, s5.LID_HI = ring_, ring_hi, lid, lid_hi


def model_for(frame):
    saved = s2.FRAMES["rising"]
    s2.FRAMES["rising"] = OFF_FRAME if frame == "off" else s2.FRAMES[frame]
    try:
        return s4.rig()
    finally:
        s2.FRAMES["rising"] = saved


def lamp(frame):
    m = model_for(frame)
    keys, _ = s4.island_keys(m)
    atlas, positions, _, height = s5.build_atlas(m, keys)
    return m, keys, atlas, positions, height


def score(wax_ramp, liquid_low):
    """Per band: the smallest gap (over the three walls) between the wax and the room, both seen through the glass."""
    s4.ZONES["glass"] = tuple(int(v) for v in np.array(liquid_low) * 0.965) + (s5.GLASS_A,)
    out = []
    for _, col in wax_ramp:
        s4.ZONES["wax"] = col
        out.append(min(v["apart"] for v in s4.see_through_check().values()))
    return out


# ---- lineup renders ----------------------------------------------------------------------------------------------

def lineup_job(lamps, atlas_path, out, views):
    """lamps: [(model, keys, positions, atlas height, glowing)]; their atlases stacked top to bottom in atlas_path."""
    boxes, y_off = [], 0
    n = len(lamps)
    for i, (m, keys, positions, height, glowing) in enumerate(lamps):
        dx = (i - (n - 1) / 2) * SPACING
        for ci, c in enumerate(m.cubes):
            uv = {}
            for f in s5.FACE_UV:
                key = keys.get((ci, f))
                if key is None:
                    uv[f] = {"uv": [0, 0, 0, 0]}
                else:
                    x, y, w, h = positions[key]
                    uv[f] = {"uv": [x, y + y_off, x + w, y + h + y_off]}
            corners = np.array(c.corners())
            corners[:, 0] -= dx                       # +x is the lineup's left in Blender (x -> x, z -> -y)
            boxes.append({"corners": corners.tolist(), "from": c.frm, "to": c.to,
                          "glow": glowing and c.mat in s4.GLOWING, "uv": uv})
        y_off += height
    out.mkdir(parents=True, exist_ok=True)
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes, "views": views,
                               "player_at": (-(n + 1) / 2 * SPACING / 16, 0.0), "translucent": True}),
                   encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()


def stack(atlases):
    w = atlases[0].width
    out = Image.new("RGBA", (w, sum(a.height for a in atlases)))
    y = 0
    for a in atlases:
        out.paste(a, (0, y))
        y += a.height
    return out


def views_for(n):
    width = n * SPACING / 16 + 0.6
    return [
        {"name": "front", "location": (0, 12, 0.62), "target": (0, 0, 0.62), "scale": width, "player": False,
         "res": (1800, 700)},
        {"name": "three_quarter", "location": (4.5, 9, 3.2), "target": (0, 0, 0.55), "scale": width + 0.8,
         "player": True, "res": (1800, 800)},
    ]


def labelled(img_path, labels, out_path, top=40):
    img = Image.open(img_path).convert("RGB")
    canvas = Image.new("RGB", (img.width, img.height + top), sheet.BG)
    canvas.paste(img, (0, top))
    d = ImageDraw.Draw(canvas)
    n = len(labels)
    for i, text in enumerate(labels):
        cx = img.width * (0.5 + (i - (n - 1) / 2) * SPACING / 16 / (n * SPACING / 16 + 0.6))
        d.text((cx - 9 * len(text) / 2, 8), text, font=sheet._font(20), fill=sheet.INK)
    canvas.save(out_path)


def lineup(name, entries, labels):
    """entries: [(model, keys, atlas, positions, height, glowing)]."""
    big = stack([e[2] for e in entries])
    path = OUT / f"{name}_atlas.png"
    big.save(path)
    gpath = OUT / f"{name}_atlas_grey.png"
    grey(big).save(gpath)
    lamps = [(m, k, p, h, g) for m, k, _, p, h, g in entries]
    views = views_for(len(entries))
    lineup_job(lamps, path, OUT / name / "colour", views)
    lineup_job(lamps, gpath, OUT / name / "grey", views)
    for v in views:
        for tone in ("colour", "grey"):
            labelled(OUT / name / tone / f"{v['name']}.png", labels, OUT / f"{name}_{v['name']}_{tone}.png")


# ---- review models on server b -----------------------------------------------------------------------------------

def review_model(model_name, m, keys, atlas, positions, height):
    path = OUT / "models" / f"{model_name}.png"
    atlas.save(path)
    a4.GLOWING = s4.GLOWING
    lo, hi = m.bounds()
    hitbox = ((float(lo[0]), 0.0, float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.ATLAS_W, height, hitbox)
    bb["name"] = bb["model_identifier"] = model_name
    (OUT / "models" / f"{model_name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n",
                                                           encoding="utf-8")


def install(names):
    for n in names:
        shutil.copyfile(OUT / "models" / f"{n}.bbmodel", s4.SERVER_MODELS / f"{n}.bbmodel")
    mobs, skills = [], []
    for n in names:
        M = n.upper()
        mobs.append(f"""{M}:
  Type: COW
  Display: '&6{n}'
  Health: 20
  Options:
    NoAI: true
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    Collidable: false
  Skills:
  - skill{{s={M}_SETUP}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad
  - skill{{s=LAVA_LAMP_T1_HURT}} @trigger ~onDamaged
""")
        bright = "" if n.endswith("_off") else f"\n  - brightness{{m={n};p=glass;b=15;s=15}} @self"
        skills.append(f"""{M}_SETUP:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - model{{m={n};st=false}} @self
  - delay 2{bright}
""")
    (PACK / "Mobs/LavaLampVariants.yml").write_text("\n".join(mobs), encoding="utf-8")
    (PACK / "Skills/LavaLampVariants.yml").write_text("\n".join(skills), encoding="utf-8")


def main(argv):
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "models").mkdir(parents=True)
    report = {"colourways": {}, "states": {}}
    names = []

    entries, labels = [], []
    for name, (base, core, liquid, metal) in COLOURWAYS.items():
        wr = ramp(base, core)
        set_colours(wr, liquid, metal)
        m, keys, atlas, positions, height = lamp("rising")
        entries.append((m, keys, atlas, positions, height, True))
        labels.append(name)
        bands = score(wr, liquid)
        report["colourways"][name] = {
            "wax": [c for _, c in wr], "liquid": list(liquid), "metal": metal,
            "value_L": [round(v4.luminance(c)) for _, c in wr],
            "apart_from_room_core_mid_outer_rim": bands,
            "reads_in_value": max(bands) >= 15}
        review_model(f"lava_lamp_{name}", m, keys, atlas, positions, height)
        names.append(f"lava_lamp_{name}")
    lineup("colourways", entries, labels)

    base, core, liquid, metal = COLOURWAYS["classic"]
    entries, labels = [], []
    for state, (wr, liq, glowing, frame) in STATES.items():
        wr = wr or ramp(base, core)
        set_colours(wr, liq or liquid, metal)
        m, keys, atlas, positions, height = lamp(frame)
        entries.append((m, keys, atlas, positions, height, glowing))
        labels.append(state)
        report["states"][state] = {"frame": frame, "glowing": glowing, "wax": [c for _, c in wr]}
        if state != "on":
            review_model(f"lava_lamp_classic_{state}", m, keys, atlas, positions, height)
            names.append(f"lava_lamp_classic_{state}")
    lineup("states", entries, labels)

    (OUT / "variants_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: (v["apart_from_room_core_mid_outer_rim"], v["reads_in_value"])
                      for k, v in report["colourways"].items()}))
    if "install" in argv:
        install(names)
        print("installed", names)


if __name__ == "__main__":
    main(sys.argv[1:])
