"""Strobe, session 4: UV and material zones (plan: docs/art/decor/strobe/plan.md).

The session 3 rig (the moving head, with the one-axis octagons), every visible casing face mapped at 3 texels a model
unit (48 a block, like the lava lamp) onto one atlas, as the flat colour of its material zone. Session 5 paints over
these zones, so they're split by what it will need:
- `casing`: the big dark masses: the base box and the head's drum (the colourway's casing, session 6);
- `casing_hi`: the second tone: the base's bevel, the yoke (crossbar, arms, hubs), the drum's ribs and back plate;
- `trim`: small parts in mid-grey metal: feet, buttons, grips, the bezel round the lens, the tilt motors;
- `chrome`: polished bits: the pan bearing, the arm knobs, the plugs at the back;
- `screen`: the cyan display on the base, full-bright;
- `lens`: the lens, full-bright, tinted with the beam in game;
- the beam: not islands but its own wedge strips, packed with the islands (one with its length down the rows for the
  flat plate's up/down faces, one along the columns for the upright plate's sides), white, half-clear, tinted in game.

Checks:
- no two touching zones closer than 12 in value (CIE L*);
- no half-clear texel outside the beam strips;
- the beam against the room: for each tint and a dark, mid and lit room, how far along the beam it stays at least
  15 L* apart from the room behind it (the game blends the half-clear beam over what's behind it).

Writes docs/art/decor/strobe/s4_uv/. With `install`, copies the review model into run-mythic-b's BetterModel.
Run from the repository root: python tools/art/decor/strobe_s4.py [install]
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import FACES  # noqa: E402
from bosses import archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses.dread_s4 import grey  # noqa: E402
import strobe_s3 as s3  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s4_uv"
SERVER_MODELS = ROOT / "run-mythic-b/plugins/BetterModel/models"
NAME = "strobe_rig"
K = 3                                   # texels a model unit: 48 a block
ATLAS_W = 256
ZONES = {
    "casing": (34, 34, 40), "casing_hi": (72, 72, 82), "trim": (124, 124, 136), "chrome": (204, 208, 216),
    "screen": (80, 220, 255), "lens": (240, 248, 255),
}
GLOWING = ("screen", "lens", "beam")
NEIGHBOURS = [("casing", "casing_hi"), ("casing", "trim"), ("casing", "screen"), ("casing_hi", "trim"),
              ("casing_hi", "chrome"), ("trim", "chrome"), ("trim", "lens"), ("casing", "lens"), ("casing", "chrome"),
              ("casing_hi", "screen")]
TINTS = {"white": (255, 255, 255), "red": (255, 48, 48), "green": (48, 255, 96), "blue": (48, 96, 255),
         "magenta": (255, 64, 255), "amber": (255, 176, 48)}
ROOMS = {"night (L* 5)": 5, "dark room (L* 20)": 20, "mid (L* 45)": 45, "daylight (L* 70)": 70}
READABLE = 15                          # L* apart from the room, for the beam to read


def zone(c):
    n = c.name.split("_")[0]
    if c.mat.startswith("beam"):
        return c.mat
    if n in ("body", "drum"):
        return "casing"
    if n in ("bevel", "bar", "arm1", "arm-1", "hub1", "hub-1", "rib0", "rib1", "back"):
        return "casing_hi"
    if n.startswith(("foot", "button", "handle", "bezel", "motor")):
        return "trim"
    if n.startswith(("turret", "knob", "plug")):
        return "chrome"
    if n == "screen":
        return "screen"
    if n == "lens":
        return "lens"
    raise SystemExit(f"no zone for {c.name}")


def rig():
    m = s3.build(NAME)
    for c in m.cubes:
        c.mat = zone(c)
    return m


def face_dims(c, f):
    d = [c.to[j] - c.frm[j] for j in range(3)]
    return (d[0], d[1]) if f in ("north", "south") else ((d[2], d[1]) if f in ("east", "west") else (d[0], d[2]))


def island_keys(m):
    """(cube, face) -> (name, face, w, h, zone) in whole texels, for the casing (the beam has its strips); buried
    faces left out. Also the worst stretch."""
    keys, worst = {}, (0.0, "")
    for i, c in enumerate(m.cubes):
        if c.mat.startswith("beam"):
            continue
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
    """The casing islands and the beam's two wedge strips (plus a clear swatch for the plates' thin sides), packed
    together."""
    b4.SIZE = ATLAS_W
    strips = {"VL": (s3.BEAM_W, s3.BEAM_L), "HL": (s3.BEAM_L, s3.BEAM_W), "CLEAR": (4, 4)}
    sizes = {k: (k[2], k[3]) for k in keys.values()}
    sizes.update({("strip", name): wh for name, wh in strips.items()})
    positions, used, height = b4.pack(sizes)
    atlas = Image.new("RGBA", (ATLAS_W, height), (0, 0, 0, 0))
    wedge = s3.wedge(False)
    art = {"VL": wedge, "HL": np.ascontiguousarray(np.transpose(wedge, (1, 0, 2)))}
    where = {}
    for key, (x, y, w, h) in list(positions.items()):
        if key[0] == "strip":
            where[key[1]] = (x, y)
            if key[1] in art:
                atlas.paste(Image.fromarray(art[key[1]], "RGBA"), (x, y))       # no border: its edge is clear
            del positions[key]
            continue
        col = ZONES[key[4]]
        patch = Image.new("RGBA", (w, h), col + (255,))
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))      # a border against bleeding
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height, where


def beam_faces(bb, m, strips):
    """The beam plates' faces: the wedge strips, laid as in session 3 (the lens end at the lens on every face)."""
    s3.VL, s3.HL, s3.CLEAR = strips["VL"], strips["HL"], strips["CLEAR"]
    for i, c in enumerate(m.cubes):
        if c.mat.startswith("beam"):
            bb["elements"][i]["faces"] = {f: {"uv": s3.beam_uv(f, c.mat), "texture": 0} for f in FACES}
            bb["elements"][i]["light_emission"] = 15


# Blender coordinates (blocks, z up); the strobe stands at the origin, its lens towards +y (Blockbench -z).
VIEWS = [
    {"name": "hero", "location": (2.0, 2.6, 1.5), "target": (0, 0, 0.45), "scale": 1.5, "player": False},
    {"name": "front", "location": (0, 9, 0.45), "target": (0, 0, 0.45), "scale": 1.15, "player": False},
    {"name": "side", "location": (8, 0, 0.45), "target": (0, 0, 0.45), "scale": 1.15, "player": False},
    {"name": "back", "location": (-2.2, -2.6, 1.6), "target": (0, 0, 0.45), "scale": 1.5, "player": False},
    {"name": "above", "location": (1.6, 1.2, 6.5), "target": (0, 0, 0.4), "scale": 1.15, "player": False},
    {"name": "beam", "location": (6.5, 3.2, 2.2), "target": (0, 3.0, 0.66), "scale": 8.0, "player": True},
]


def render(m, bb, atlas_path, out):
    out.mkdir(parents=True, exist_ok=True)
    boxes = [{"corners": c.corners().tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING or
              c.mat.startswith("beam"), "uv": bb["elements"][i]["faces"]} for i, c in enumerate(m.cubes)]
    job_file = out / "render_job.json"
    job_file.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes,
                                    "views": VIEWS, "player_at": (-1.2, 1.5), "translucent": True}),
                        encoding="utf-8")
    result = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                             str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job_file)],
                            capture_output=True, text=True)
    if result.returncode or "TEXTURED_RENDER_DONE" not in result.stdout:
        raise SystemExit(result.stdout[-3000:] + result.stderr[-3000:])
    job_file.unlink()


def srgb_of(lstar):
    """A grey of value L*, as sRGB 0..255."""
    y = ((lstar + 16) / 116) ** 3 if lstar > 8 else lstar / 903.3
    return 255 * (1.055 * y ** (1 / 2.4) - 0.055 if y > 0.0031308 else 12.92 * y)


def beam_check():
    """For each tint and room: the beam's value along its length (the core of one plate, over the room), and how far
    out it stays READABLE apart from the room. Also the core's value right at the lens."""
    wedge = s3.wedge(False)
    core = wedge[:, s3.BEAM_W // 2, 3].astype(float) / 255          # alpha down the middle, lens first
    rows = {}
    for tname, tint in TINTS.items():
        for rname, room_l in ROOMS.items():
            room = np.full(3, srgb_of(room_l))
            seen = core[:, None] * np.array(tint, float) + (1 - core[:, None]) * room
            apart = np.array([abs(v4.luminance(c) - room_l) for c in seen])
            ok = np.nonzero(apart >= READABLE)[0]
            reach = (ok.max() + 1) / len(core) if len(ok) else 0.0
            rows.setdefault(tname, {})[rname] = {
                "at_lens_apart": round(float(apart[0])), "readable_blocks": round(reach * s3.s2.BEAM_LEN / 16, 1)}
    return rows


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = rig()
    keys, worst = island_keys(m)
    atlas, positions, used, height, strips = build_atlas(keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    gpath = OUT / f"{NAME}_grey.png"
    grey(atlas).save(gpath)

    a4.GLOWING = GLOWING
    body = [c for c in m.cubes if not c.mat.startswith("beam")]
    pts = np.vstack([c.corners() for c in body])
    lo, hi = pts.min(0), pts.max(0)
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, ATLAS_W, height,
                                     ((float(lo[0]), float(lo[1]), float(lo[2])), (float(hi[0]), float(hi[1]),
                                                                                    float(hi[2]))))
    beam_faces(bb, m, strips)
    bb["name"] = bb["model_identifier"] = NAME
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    if "install" in argv and SERVER_MODELS.is_dir():
        shutil.copyfile(p, SERVER_MODELS / p.name)

    render(m, bb, path, OUT / "colour")
    render(m, bb, gpath, OUT / "grey")
    a4.review_sheet(OUT, "Strobe: UV and material zones (session 4)", VIEWS, name="sheet.png")

    lum = {z: v4.luminance(c) for z, c in ZONES.items()}
    close = [f"{a}/{b}: {abs(lum[a] - lum[b]):.0f}" for a, b in NEIGHBOURS if abs(lum[a] - lum[b]) < 12]
    alpha = np.array(atlas)[..., 3]
    half = (alpha > 0) & (alpha < 255)
    inside = np.zeros_like(half)
    for name in ("VL", "HL"):
        x, y = strips[name]
        w, h = (s3.BEAM_W, s3.BEAM_L) if name == "VL" else (s3.BEAM_L, s3.BEAM_W)
        inside[y:y + h, x:x + w] = True
    outside = int((half & ~inside).sum())
    texels = sum(w * h for (_, _, w, h) in positions.values())
    report = {"cubes": len(m.cubes), "bones": len(m.groups), "displays": len(m.groups) - (1 if any(
              g.name == "mount" for g in m.groups) else 0), "texels_per_block": 16 * K, "atlas": [ATLAS_W, height],
              "rows_used": used, "islands": len(positions), "faces_buried_and_left_out": culled,
              "casing_fill": round(texels / (ATLAS_W * used), 2), "worst_stretch": f"{worst[0] * 100:.0f}% ({worst[1]})",
              "half_clear_texels_outside_the_beam": outside, "neighbours_too_close_in_value": close,
              "beam_against_the_room": beam_check(),
              "zones": {z: [list(v), round(lum[z]), sum(1 for c in m.cubes if c.mat == z)] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "beam_against_the_room"}, indent=1))
    for t, rows in report["beam_against_the_room"].items():
        print(t, {r: (v["at_lens_apart"], v["readable_blocks"]) for r, v in rows.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
