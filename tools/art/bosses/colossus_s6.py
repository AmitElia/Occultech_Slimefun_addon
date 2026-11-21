"""Corrupted Colossus, session 6: variants and readability (plan: docs/art/bosses/corrupted_colossus/overhaul/plan.md).

The redstone glows are painted neutral (near-white, their pattern and shading kept) and coloured per state with
BetterModel's per-bone tint, so one model serves every moment of the fight. The red glow bones:
- `glow_cracks` (the body's cracks) and `glow_engine` (the V8's manifold, spark plugs, flywheel hub and stack tips);
- `glow_eyes` (the pupils, the tears, the head's cracks);
- the limbs' `glow_arm_*`, `glow_fore_*`, `glow_thigh_*`, `glow_shin_*` (the dust, cracks and bracer torches).

The redstone lamps keep vanilla's warm lamp colours in bones of their own (`glow_lamp_left`, `glow_lamp_right`,
`glow_lamp_chest`); the tint only dims them.

| State | Red glows | Lamps | When |
|---|---|---|---|
| calm | redstone red | as painted | walking, the smash |
| tell | hot yellow | as painted | the slam's 1.2 s wind-up (the rear-up) |
| overload | orange-hot | as painted | below 30%: the faster slams |
| dead | a dying ember | dark | death |

No part swaps: the Colossus's moments are poses (session 2) and clips (session 7). Readability is checked at night
(light ~4: everything but the glows at 30%) and under BetterModel's red hit flash.

Run from the repository root, with the folder holding assets/ from the 26.2 client as the argument:
python tools/art/bosses/colossus_s6.py <client folder> [--server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, archevoker_s6 as a6  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3, colossus_s4 as s4, colossus_s5 as s5  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/corrupted_colossus/overhaul/s6_variants"
NAME = s4.NAME
RED_MATS = ("eye", "redstone", "redblock", "dust_decal", "crack_decal", "tear_decal")
# (red glows, lamps)
STATES = {"calm": ((255, 64, 44), (255, 255, 255)), "tell": ((255, 214, 64), (255, 255, 255)),
          "overload": ((255, 112, 28), (255, 255, 255)), "dead": ((70, 22, 18), (56, 46, 40))}


def masks(model, keys, positions, shape):
    """The atlas texels of the red glows and of the lamps (each tinted on its own bones in game)."""
    red, lamp = np.zeros(shape, bool), np.zeros(shape, bool)
    for (i, f), key in keys.items():
        mat = model.cubes[i].mat
        if key in positions and mat in RED_MATS + ("lamp",):
            x, y, w, h = positions[key]
            (lamp if mat == "lamp" else red)[y:y + h, x:x + w] = True
    return red, lamp


def neutralise(atlas, red):
    """The red glows' colour taken out, their pattern and shading kept: brightness from the channel mean, lifted so a
    redstone core lands near-white and its rim darker; the tint colours it in game."""
    a = np.array(atlas).astype(float)
    sel = red & (a[..., 3] == 255)
    v = np.clip(a[..., :3].mean(axis=2) * 1.6 + 40, 0, 255)
    for c, k in enumerate((1.0, 0.98, 0.95)):
        a[..., c] = np.where(sel, v * k, a[..., c])
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def tint(atlas, red, lamp, state, whole=None):
    img = np.array(atlas).astype(float)
    rc, lc = STATES[state]
    img[red, :3] *= np.array(rc) / 255
    img[lamp, :3] *= np.array(lc) / 255
    if whole is not None:
        img[..., :3] *= np.array(whole) / 255
    return img


def main(argv):
    for mat, name in (("lamp", "redstone_lamp_on"), ("redblock", "redstone_block")):
        s5.BLOCKS[mat] = np.array(Image.open(Path(argv[0]) / f"assets/minecraft/textures/block/{name}.png").convert("RGBA"))
    s4.GOLEM["skin"] = np.array(Image.open(Path(argv[0]) / "assets/minecraft/textures/entity/iron_golem/iron_golem.png")
                                .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(s4.ZONES)
    a2.PALETTE = dict(s2.PALETTE)
    a4.ZONES, a4.GLOWING = s4.ZONES, s4.GLOWING
    m, info = s2.build_rig()
    glows = s3.add_glow_bones(m)
    s3.finish(m)
    hitbox = s2.hitbox_bounds(m)
    poses = s3.pose_table(m, info)
    keys = island_keys(m)
    atlas, positions, height = s5.painted_atlas(m, keys)
    red, lamp = masks(m, keys, positions, (height, s4.SIZE))
    atlas = neutralise(atlas, red)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    m.name = NAME
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, hitbox, list(poses.items()))
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
    base = np.array(atlas).astype(float)
    views = {v["name"]: v for v in s4.views(m)}
    show = [views["hero"], dict(views["back"], name="back"), views["face"]]
    low = [dict(views["player_eye"], name="low")]
    for state in STATES:
        tex = a6.save(tint(base, red, lamp, state), OUT / state / "texture.png")
        a4.render(m, bb, tex, OUT / state, show)
    glow = red | lamp
    tex = a6.save(a6.night(tint(base, red, lamp, "calm"), glow), OUT / "night" / "texture.png")
    a4.render(m, bb, tex, OUT / "night", low)
    tex = a6.save(a6.night(tint(base, red, lamp, "overload"), glow), OUT / "night_overload" / "texture.png")
    a4.render(m, bb, tex, OUT / "night_overload", low)
    tex = a6.save(tint(base, red, lamp, "calm", whole=a6.DAMAGE_TINT), OUT / "hit" / "texture.png")
    a4.render(m, bb, tex, OUT / "hit", low)
    paths, labels = [], []
    for state in STATES:
        for v in show:
            paths.append(OUT / state / f"{v['name']}.png")
            labels.append(f"{state}: {v['name']}")
    a5.grid(paths, labels, OUT / "states.png", "Corrupted Colossus: the glow states (session 6)", cols=3, tw=470, th=352)
    a5.grid([OUT / f / "low.png" for f in ("night", "night_overload", "hit")],
            ["night (light ~4), calm", "night, overload", "the red hit flash"], OUT / "readability.png",
            "Corrupted Colossus at night and under the hit flash", cols=3, tw=470, th=352)
    (OUT / "glow_bones.json").write_text(json.dumps(sorted(glows), indent=1) + "\n", encoding="utf-8")
    print("variants", sorted(glows))


if __name__ == "__main__":
    main(sys.argv[1:])
