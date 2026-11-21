"""Corrupted Colossus, session 4: UV and material blocking (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

Every visible face of the session 3 rig is mapped at one texel per model unit onto one atlas. Most faces are the flat
colour of their material zone. The vanilla golem's head pixels go where the design keeps vanilla's head, at exactly 2
pixels per skin texel (the head is vanilla's at 2x, so this is still one texel per unit), recoloured:
- the cranium and the nose take vanilla's head and nose boxes as they are (2026-11-21: the body went back to vanilla's
  iron, so the face needs no recolouring).

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/colossus_s4.py <client folder> [--server]
"""
import json
import shutil
import zlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, brood_s4 as b4, volley_crone_s4 as v4  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3  # noqa: E402
from bosses.dread_s4 import box_rect, crop2, grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s4_uv"
NAME = "occultech_corrupted_colossus_rig"
SIZE = 512
GOLEM = {}
# 2026-11-21 recolour (the user: iron, not netherite and copper; redstone cracks, not purple sculk): vanilla golem iron
# for the body, a cooler cast iron for the engine, redstone red for every glow
ZONES = {
    "iron": (210, 188, 170), "iron_dark": (149, 121, 101), "iron_deep": (84, 78, 80),
    "redstone": (226, 34, 26), "eye": (255, 72, 56), "redblock": (176, 26, 22), "stone": (128, 128, 126),
    "wood": (152, 118, 76), "slime": (128, 196, 88), "lamp": (255, 210, 120), "board": (10, 8, 12),
    "stick": (110, 80, 50),
    # decals: their zone colour is only the main tone; the pattern is painted (paint_decal)
    "dust_decal": (226, 34, 26), "crack_decal": (240, 60, 36), "tear_decal": (226, 34, 26),
}
GLOWING = s3.GLOWING
NEIGHBOURS = [("iron", "iron_dark"), ("iron_dark", "iron_deep"), ("iron", "iron_deep"), ("iron", "stone"),
              ("wood", "iron_deep"), ("wood", "slime"), ("board", "iron_deep"), ("iron", "wood")]
# the glows (eye, redstone, redblock, lamp, bulb, corrupt) are judged by hue and full-bright emission, not value

HEAD = ((0, 0), (8, 10, 8))
NOSE = ((24, 0), (2, 4, 2))
RAMPS = {"netherite": [(18, 14, 20), (44, 38, 44), (72, 64, 70), (98, 88, 94)],
         "copper": [(120, 54, 32), (172, 86, 50), (222, 118, 70), (244, 164, 112)]}


def recolour(arr, ramp):
    """Vanilla pixels' values laid onto a ramp of four: vanilla's main tone takes the zone colour (the ramp's third
    step), its highlights the fourth, its shading and the eye sockets the darker two. Steps, so the pixel art stays
    crisp."""
    v = arr[..., :3].astype(float).mean(axis=2)
    main = float(np.median(v))
    idx = np.where(v >= main + 18, 3, np.where(v >= main - 22, 2, np.where(v >= main - 70, 1, 0)))
    out = np.zeros(arr.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.array(ramp, np.uint8)[idx]
    out[..., 3] = 255
    return out


DECAL_COLOURS = {
    "dust_decal": {"core": (232, 40, 30), "node": (255, 104, 80), "edge": (140, 14, 10)},
    "tear_decal": {"core": (232, 40, 30), "node": (255, 104, 80), "edge": (140, 14, 10)},
    "circuit_decal": {"core": (214, 30, 24), "node": (255, 96, 72), "edge": (110, 12, 10)},
    "crack_decal": {"core": (255, 70, 40), "node": (255, 206, 150), "edge": (96, 30, 22)},
    "vein_decal": {"core": (54, 22, 76), "node": (128, 60, 180), "edge": (26, 8, 38)},
}


def paint_decal(mat, name, w, h):
    """A decal's cut-out pattern on a w x h face; clear texels are fully clear (never half)."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    col = DECAL_COLOURS[mat]
    img = np.zeros((h, w, 4), np.uint8)
    along_x = w >= h
    L, S = (w, h) if along_x else (h, w)

    def put(a, c, key):
        if 0 <= a < L and 0 <= c < S:
            y, x = (c, a) if along_x else (a, c)
            img[y, x, :3] = col[key]
            img[y, x, 3] = 255

    def empty(a, c):
        y, x = (c, a) if along_x else (a, c)
        return 0 <= a < L and 0 <= c < S and img[y, x, 3] == 0

    if mat in ("dust_decal", "crack_decal", "tear_decal"):
        c = S // 2
        path = []
        for a in range(L):
            if mat == "tear_decal":
                if a > 0 and rng.random() < 0.25:
                    c = int(np.clip(c + rng.choice((-1, 1)), 0, S - 1))
            elif rng.random() < (0.45 if mat == "crack_decal" else 0.3):
                c = int(np.clip(c + rng.choice((-1, 1)), 1, S - 2))
            path.append((a, c))
            put(a, c, "core")
        if mat == "tear_decal":                  # wider where it leaves the eye, a drop at the end
            for a, c in path[:max(2, L // 2)]:
                put(a, c + (1 if c + 1 < S else -1), "core")
            a, c = path[-1]
            put(a, c, "node")
            put(a - 1, c, "node")
        elif mat == "dust_decal":                # nodes, a dark edge on one side, short spurs
            for i, (a, c) in enumerate(path):
                if empty(a, c + 1):
                    put(a, c + 1, "edge")
                if i % int(rng.integers(4, 7)) == 0:
                    put(a, c, "node")
                    if rng.random() < 0.5:
                        d = rng.choice((-1, 1))
                        put(a, c + d, "core")
                        put(a, c + 2 * d, "node")
        else:                                    # the crack: a bright middle, forks at 45 degrees, a dark rim
            for i, (a, c) in enumerate(path):
                if L // 4 <= i <= 3 * L // 4:
                    put(a, c, "node")
                if rng.random() < 0.35 and empty(a, c - 1):
                    put(a, c - 1, "edge")
            for _ in range(int(rng.integers(2, 4))):
                a, c = path[int(rng.integers(2, max(3, L - 2)))]
                d = rng.choice((-1, 1))
                for k in range(int(rng.integers(2, max(3, S // 2 + 2)))):
                    a += 1 if rng.random() < 0.6 else 0
                    c += d
                    put(a, c, "core")
    elif mat == "circuit_decal":                 # right-angled traces between pads
        for _ in range(9):
            a0, c0 = int(rng.integers(1, L - 1)), int(rng.integers(1, S - 1))
            a1, c1 = int(rng.integers(1, L - 1)), int(rng.integers(1, S - 1))
            for a in range(min(a0, a1), max(a0, a1) + 1):
                put(a, c0, "core")
            for c in range(min(c0, c1), max(c0, c1) + 1):
                put(a1, c, "core")
            for a, c in ((a0, c0), (a1, c1)):
                for da in (0, 1):
                    for dc in (0, 1):
                        put(a + da, c + dc, "node")
    else:                                        # sculk veins radiating from the middle, branching, lighter specks
        ca, cc = L // 2, S // 2
        for k in range(7):
            ang = 2 * np.pi * k / 7 + rng.uniform(-0.3, 0.3)
            a, c = float(ca), float(cc)
            for step in range(int(max(L, S) * 0.55)):
                ang += rng.uniform(-0.35, 0.35)
                a += np.cos(ang)
                c += np.sin(ang) * S / L if along_x else np.sin(ang)
                put(int(round(a)), int(round(c)), "core" if step < 6 or rng.random() < 0.7 else "edge")
                if rng.random() < 0.06:
                    put(int(round(a)), int(round(c)), "node")
        for a in range(ca - L // 6, ca + L // 6 + 1):        # the root under the mound
            for c in range(cc - S // 6, cc + S // 6 + 1):
                put(a, c, "core")
    return img


def vanilla_patch(c, face, w, h):
    """The head and nose are vanilla's iron golem, pixel for pixel, at 2 pixels per vanilla texel."""
    if c.name == "cranium":
        img = crop2(GOLEM["skin"], box_rect(HEAD, face))
    elif c.name == "nose":
        img = crop2(GOLEM["skin"], box_rect(NOSE, face))
    else:
        return None
    img = img.copy()
    img[..., 3] = 255
    return img


def build_atlas(model, keys):
    b4.SIZE = SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    atlas = Image.new("RGBA", (SIZE, height), (0, 0, 0, 0))
    vanilla = 0
    for key, (x, y, w, h) in positions.items():
        name, face, _, _, mat, i = key
        cube = model.cubes[i]
        if cube.mat in DECAL_COLOURS:
            atlas.paste(Image.fromarray(paint_decal(cube.mat, cube.name, w, h), "RGBA"), (x, y))
            continue
        arr = vanilla_patch(cube, face, w, h)
        if arr is None or arr.shape[:2] != (h, w):
            arr = np.zeros((h, w, 4), np.uint8)
            arr[..., :3] = ZONES[mat]
        else:
            vanilla += 1
        arr = arr.astype(np.uint8).copy()
        arr[..., 3] = 255
        patch = Image.fromarray(arr, "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    return atlas, positions, used, height, vanilla


def to_blender(p):
    return [float(p[0]) / 16, -float(p[2]) / 16, float(p[1]) / 16]


def views(m):
    head = next(c for c in m.cubes if c.name == "cranium")
    hc = to_blender(head.corners().mean(0))
    fist = [c for c in m.cubes if c.group.name == "fist_right"]
    fc = to_blender(np.vstack([c.corners() for c in fist]).mean(0))
    return [
        {"name": "hero", "location": (9, 12, 7), "target": (0, 0, 2.6), "scale": 9.5, "player": True},
        {"name": "front", "location": (0, 16, 2.8), "target": (0, 0, 2.8), "scale": 8.2, "player": False},
        {"name": "side", "location": (16, 0, 2.8), "target": (0, 0, 2.8), "scale": 8.4, "player": False},
        {"name": "player_eye", "location": (-6, 12, 2.2), "target": (0, 0.8, 2.2), "scale": 9.0, "player": False},
        {"name": "back", "location": (-4, -10, 10), "target": (0, -0.4, 3.2), "scale": 6.6, "player": False},
        {"name": "face", "location": (hc[0] + 1.6, hc[1] + 6, hc[2] + 0.5), "target": tuple(hc), "scale": 2.4,
         "player": False},
        {"name": "fist", "location": (fc[0] + 4, fc[1] + 5, fc[2] + 1.5), "target": tuple(fc), "scale": 2.6,
         "player": False},
    ]


def main(argv):
    GOLEM["skin"] = np.array(Image.open(Path(argv[0]) / "assets/minecraft/textures/entity/iron_golem/iron_golem.png")
                             .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):                         # generated files only: the README stays
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(ZONES)
    a2.PALETTE = dict(s2.PALETTE)
    a4.ZONES, a4.GLOWING = ZONES, GLOWING
    m, info = s2.build_rig()
    s3.add_glow_bones(m)
    nudges, split = s3.finish(m)
    hitbox = s2.hitbox_bounds(m)
    poses = s3.pose_table(m, info)
    missing = sorted({c.mat for c in m.cubes} - set(ZONES))
    assert not missing, missing
    off = v4.check_density(m)
    if off:
        raise SystemExit("faces off the texel grid: " + ", ".join(off[:10]))
    keys = island_keys(m)
    atlas, positions, used, height, vanilla = build_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    g = grey(atlas)
    gpath = OUT / f"{NAME}_grey.png"
    g.save(gpath)
    m.name = NAME
    bb, culled = a4.textured_bbmodel(m, keys, positions, path, SIZE, height, hitbox, list(poses.items()))
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    vs = views(m)
    a4.render(m, bb, path, OUT / "colour", vs)
    a4.render(m, bb, gpath, OUT / "grey", vs)
    a4.review_sheet(OUT, "Corrupted Colossus: UV and material zones (session 4)", vs, name="sheet.png")
    texels = sum(w * h for (_, _, w, h) in positions.values())
    alpha = np.array(atlas)[..., 3]
    close = [f"{a}/{b}: {abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])):.0f}" for a, b in NEIGHBOURS
             if abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])) < 12]
    from bosses import volley_crone_s3 as v3
    report = {"displays": v3.display_count(m)[0], "cubes": len(m.cubes), "atlas": [SIZE, height], "rows_used": used, "islands": len(positions), "vanilla_islands": vanilla,
              "faces_buried_and_left_out": culled, "fill": round(texels / (SIZE * used), 2),
              "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
              "neighbours_too_close_in_value": close,
              "zones": {z: [list(v), round(v4.luminance(v))] for z, v in ZONES.items()}}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
