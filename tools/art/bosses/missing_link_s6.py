"""Gallus, the Missing Link (model 2 of 4), session 6: variants and readability (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 5 painted rig, with model 1's method (ancestor_s6.py): every variant is a bone Mythic shows or
hides through BetterModel's part visibility, no texture swaps.
- the Rider's sign pictures: `rider_sign` (the stick) holds four picture boards, one bone each, all hidden. A tell shows
  the stick and one board: `sign_swoop` (an arrow diving down at the ground: get out of its line), `sign_bomb` (an egg
  falling onto a red splash: move off the marked spot), `sign_screech` (an open beak, shaking sound lines) and
  `sign_dazed` (model 1's dizzy bird: it's crashed, hit it now). Charcoal and a red accent on the plank, readable from
  in front and from behind;
- loose flight feathers: `loose_<side>` holds two of each forearm's four secondaries. It's shown from the start and
  hidden at low health, so the wing shows two gaps against the sky, where the players look from;
- ruffled feathers: `ruffle` (the body: sides and belly) and `ruffle_neck`, hidden. At low health they show stray white
  feathers sticking out: the bird has been through it.

Readability is checked at night (light about 4, the sign drawn full-bright), under BetterModel's red hit tint, and from
below against a bright day sky and a dark night sky (the bird flies over the players).

Run from tools/art: python bosses/missing_link_s6.py [--server]
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import Group, pivot_matrix  # noqa: E402
from bosses import ancestor_s6 as as6  # noqa: E402  (first: it tunes model 1's ramps, which this file then overrides)
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4, brood_s5 as b5  # noqa
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4, ancestor_s5 as as5  # noqa: E402
from bosses import missing_link_s2 as s2, missing_link_s3 as s3, missing_link_s4 as s4, missing_link_s5 as s5  # noqa
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s5 import Face  # noqa: E402
from bosses.ancestor_gameview import render_game  # noqa: E402
import bosses.dread_s5 as d5  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/missing_link/s6_variants"
NAME = s4.NAME
TELLS = ("swoop", "bomb", "screech", "dazed")
LOOSE = (1, 3)                       # the forearm's secondaries that fall out at low health (flight1<n>)
SIDES = ("left", "right")
HIDDEN_BONES = ("rider_sign", "ruffle", "ruffle_neck") + tuple(f"sign_{k}" for k in TELLS)
LOW_HEALTH = {"ruffle": True, "ruffle_neck": True, "loose_left": False, "loose_right": False}
DAY_SKY, NIGHT_SKY = (124, 168, 236), (12, 14, 28)
Y = s2.Y

for _z in ("ink", "paint", "ochre"):
    s5.RAMP[_z] = as5.RAMP[_z]
d5.MID = {k: (len(v) - 1) // 2 for k, v in s5.RAMP.items()}

# The pictures, 20 x 16 inside the board's 2-texel margin: k charcoal, r red, o ochre, . the plank.
_ARCS = ["........", ".....r..", "..r...r.", "...r...r", "r...r..r", ".r..r..r", ".r..r..r", ".r..r..r",
         ".r..r..r", "r...r..r", "...r...r", "..r...r.", ".....r..", "........", "........", "........"]
ICONS = {
    "swoop": [
        "rr..................",
        ".rr.................",
        "....................",
        "....kk..............",
        ".....kk.............",
        "......kk............",
        ".......kk.....k.....",
        "........kk...kk.....",
        ".........kk.kkk.....",
        "..........kkkkk.....",
        "..........kkkkk.....",
        ".........kkkkkk.....",
        "........kkkkkkk.....",
        ".......kkkkkkkk.....",
        "....................",
        "kkkkkkkkkkkkrrrrkkkk",
    ],
    "bomb": [
        ".......r.rr.r.......",
        ".......r.rr.r.......",
        "....................",
        "........kkkk........",
        ".......k....k.......",
        "......k......k......",
        "......k..o...k......",
        "......k......k......",
        ".......k....k.......",
        "........kkkk........",
        "....................",
        ".....r...rr...r.....",
        "......r..rr..r......",
        "....................",
        "....................",
        "kkkkkkkrrrrrrkkkkkkk",
    ],
    "screech": [p + s for p, s in zip(
        ["............", "..kkkk......", ".k....k.....", "k..kk.oooooo", "k......oooo.", "k........o..",
         "k...........", "k...........", "k........o..", "k......oooo.", ".k....oooooo", "..kkkk......",
         "............", "............", "............", "............"],
        _ARCS)],
    "dazed": as6.ICONS["dazed"],
}
for _k, _rows in ICONS.items():
    assert len(_rows) == 16 and all(len(r) == 20 for r in _rows), _k
as6.ICONS = ICONS                     # model 1's picture painter reads its pictures from here


# ==== the variant bones ================================================================================================

def _move(cube, group):
    cube.group.children.remove(cube)
    group.children.append(cube)
    cube.group = group


_build = s3.build


def build():
    """Session 3's rig plus the variant bones that need resolving against their neighbours: the swoop picture (the
    session 5 board, moved), the loose feathers and the ruffles. The other pictures are exact twins of a resolved cube,
    so they're added after (clone_twins)."""
    m = _build()
    B = as2.bones_of(m)
    board = next(c for c in m.cubes if c.group.name == "rider_sign" and c.name == "board")
    centre = ((np.array(board.frm) + np.array(board.to)) / 2).tolist()
    g = B["rider_sign"].group("sign_swoop", centre)
    g.visible = False
    _move(board, g)
    board.name = "board_swoop"
    # one texel forward: session 2 sank the board 0.2 into the stick, which then shows through the picture
    d = np.array([0, 0, -1.0])
    board.frm, board.to = (np.array(board.frm) + d).tolist(), (np.array(board.to) + d).tolist()
    board.origin = (np.array(board.origin) + d).tolist()
    for side in SIDES:
        fa = B[f"forearm_{side}"]
        lg = fa.group(f"loose_{side}", tuple(fa.origin))
        for n in LOOSE:
            _move(next(c for c in fa.children if not isinstance(c, Group) and c.name == f"flight1{n}_{side}"), lg)
    ruffles(B)
    return m


def ruffles(B):
    """Stray white feathers sticking out, each on one free turn (45 degrees about z), so each bone is one display."""
    body = B["body"].group("ruffle", tuple(s2.HIP))
    body.visible = False
    for sd in (-1, 1):
        lr = "lr"[sd > 0]
        for k, (x, y, z) in enumerate(((18, Y + 10, -14), (19, Y + 6, 4), (15, Y + 8, 24))):
            body.box(f"ruf_side{k}{lr}", (sd * x, y, z), (1, 14, 8), "feather", rotation=(0, 0, -sd * 45))
        for k, (x, y, z) in enumerate(((11, Y - 18, -12), (9, Y - 17, 6))):
            body.box(f"ruf_belly{k}{lr}", (sd * x, y, z), (1, 14, 8), "feather", rotation=(0, 0, sd * 45))
        body.box(f"ruf_back{lr}", (sd * 6, Y + 17, 22), (1, 12, 7), "feather", rotation=(0, 0, -sd * 45))
    neck = B["neck"].group("ruffle_neck", tuple(s2.NECK))
    neck.visible = False
    for sd in (-1, 1):
        lr = "lr"[sd > 0]
        neck.box(f"ruf_neck{lr}", (sd * 9.5, Y + 14, -31), (1, 11, 6), "feather", rotation=(0, 0, -sd * 45))
        neck.box(f"ruf_nape{lr}", (sd * 8.5, Y + 22, -41), (1, 11, 6), "feather", rotation=(0, 0, -sd * 45))


def clone_twins(m):
    B = as2.bones_of(m)
    board = next(c for c in m.cubes if c.name == "board_swoop")
    for k in TELLS[1:]:
        g = B["rider_sign"].group(f"sign_{k}", tuple(B["sign_swoop"].origin))
        g.visible = False
        as6._clone(board, g, f"board_{k}")


def rig():
    s3.build = build
    try:
        m, nudges, split = s4.rig()
    finally:
        s3.build = _build
    clone_twins(m)
    return m, nudges, split


# ==== painting =========================================================================================================

def variant_of(cube):
    g = cube.group
    while g is not None and hasattr(g, "name"):
        if g.name in HIDDEN_BONES:
            return g.name
        g = g.parent
    return None


def _out(f):
    out = np.zeros((f.h, f.w, 4), np.uint8)
    for y in range(f.h):
        for x in range(f.w):
            r = s5.RAMP[f.zone[y, x]]
            out[y, x, :3] = r[int(np.clip(f.lv[y, x], 0, len(r) - 1))]
            out[y, x, 3] = 255
    return out


def paint(model, i, face, w, h, solids):
    cube = model.cubes[i]
    if cube.name.startswith("board_"):
        f = Face(cube, face, w, h)
        as6.paint_picture(f)
        return _out(f)
    return s5.paint(model, i, face, w, h, solids)


def solids_for(model):
    """Ambient occlusion only from parts drawn together: a hidden variant shades nothing but its own bone."""
    every = b5.solids_of(model)
    var = [variant_of(c) for c in model.cubes]
    cache = {}

    def get(i):
        v = var[i]
        if v not in cache:
            cache[v] = [s for s in every if var[s[0]] is None or var[s[0]] == v]
        return cache[v]
    return get


def painted_atlas(model, keys):
    b4.SIZE = s4.SIZE
    positions, used, _ = b4.pack({k: (k[2], k[3]) for k in keys.values()})
    height = 16
    while height < used:
        height *= 2
    solids = solids_for(model)
    atlas = Image.new("RGBA", (s4.SIZE, height), (0, 0, 0, 0))
    for key, (x, y, w, h) in positions.items():
        _, face, _, _, _, i = key
        arr = s4.vanilla_patch(model.cubes[i], face)
        if arr is None or arr.shape[:2] != (h, w):
            arr = paint(model, i, face, w, h, solids(i))
        patch = Image.fromarray(arr.astype(np.uint8), "RGBA")
        atlas.paste(patch.resize((w + 2, h + 2), Image.NEAREST), (x - 1, y - 1))
        atlas.paste(patch, (x, y))
    a = np.array(atlas)[..., 3]
    assert not ((a > 0) & (a < 255)).any(), "half-clear texels"
    return atlas, positions, height


# ==== review ===========================================================================================================

def show(m, pose, on=(), off=()):
    as2.apply(m, s2.POSES[pose])
    B = as2.bones_of(m)
    for n in on:
        B[n].shown = True
    for n in off:
        B[n].shown = False


def placed_mats(m, pose):
    """Bone matrices as the pose stands: position keys applied, the flight poses LIFT up, the floor poses set down."""
    mats = {}
    for g in m.groups:                    # position keys move the subtree in world space, as the session 2 renders do
        T = np.eye(4)
        x = g
        while x is not None and hasattr(x, "name"):
            T[:3, 3] += getattr(x, "offset", np.zeros(3))
            x = x.parent
        mats[g.name] = T @ g.world_matrix()
    if pose in s2.GROUND:
        lo = min(_world_corners(mats, c)[:, 1].min() for c in m.cubes if not as2.hidden(c.group))
        dy = -lo
    else:
        dy = s2.LIFT
    T = np.eye(4)
    T[1, 3] = dy
    return {k: T @ v for k, v in mats.items()}


def _world_corners(mats, c):
    lo, hi = np.array(c.frm), np.array(c.to)
    pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
    return ((mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)) @ pts)[:3].T


def on_sky(png, sky):
    img = Image.open(png).convert("RGBA")
    bg = Image.new("RGBA", img.size, sky + (255,))
    bg.alpha_composite(img)
    bg.convert("RGB").save(png)


def sign_cards(atlas, keys, positions, m):
    out = OUT / "signs"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for k in TELLS:
        i = next(j for j, c in enumerate(m.cubes) if c.name == f"board_{k}")
        tiles = []
        for face in ("north", "south"):
            x, y, w, h = positions[keys[(i, face)]]
            tiles.append(atlas.crop((x, y, x + w, y + h)).resize((w * 10, h * 10), Image.NEAREST))
        card = Image.new("RGB", (tiles[0].width * 2 + 20, tiles[0].height), (238, 236, 230))
        card.paste(tiles[0], (0, 0))
        card.paste(tiles[1], (tiles[0].width + 20, 0))
        p = out / f"{k}.png"
        card.save(p)
        paths.append(p)
    return paths


def export(m, keys, positions, path, height, poses, name):
    m.name = name
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s2.hitbox_bounds(),
                                [(k, (r, p)) for k, (r, p, _) in poses.items()])
    p = OUT / f"{name}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    m.name = NAME
    return bb, p


def main(argv):
    with zipfile.ZipFile(as4.VANILLA) as jar:
        s4.TEX["chicken"] = np.array(Image.open(jar.open(
            "assets/minecraft/textures/entity/chicken/chicken_temperate.png")).convert("RGBA"))
        s4.TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                                  .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    as2.PALETTE.update(s2.PALETTE)
    as2.PALETTE.update(s4.ZONES)
    as2.PALETTE.update({k: v[4] for k, v in s5.RAMP.items() if k not in as2.PALETTE})
    a2.PALETTE = dict(as2.PALETTE)
    a4.GLOWING = ()
    m, nudges, split = rig()
    dup = [c.name for c in m.cubes]
    assert len(dup) == len(set(dup)), "duplicate cube names"
    poses = s3.pose_table(m)
    keys = island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    bb, p = export(m, keys, positions, path, height, poses, NAME)
    # a review copy with the low-health look shown: ruffled, two feathers out of each wing, the dazed picture up
    B = as2.bones_of(m)
    low = dict(LOW_HEALTH, rider_sign=True, sign_dazed=True)
    for n, v in low.items():
        B[n].visible = v
    _, ph = export(m, keys, positions, path, height, poses, NAME + "_hurt")
    for n, v in low.items():
        B[n].visible = not v
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
                shutil.copyfile(ph, folder / ph.name)

    # the lighting stand-ins
    shape = (height, s4.SIZE)
    signs = as6.mask_of(m, keys, positions, lambda c: (variant_of(c) or "").startswith(("sign_", "rider_sign")), shape)
    atl = {"day": path}
    for key, img in (("night", as6.lit(atlas, 0.3, (0.85, 0.9, 1.0))),
                     ("night_sign", as6.lit(atlas, 0.3, (0.85, 0.9, 1.0), keep=signs)),
                     ("hurt", as6.lit(atlas, 1.0, (1.0, 0.5, 0.5)))):
        atl[key] = OUT / "atlases" / f"{key}.png"
        atl[key].parent.mkdir(parents=True, exist_ok=True)
        img.save(atl[key])

    vs = {v["name"]: v for v in s4.views(m)}
    hero = dict(vs["hero"], player=False)
    z = (s2.LIFT + 28) / 16
    below = {"location": (-5, 7, 1.62), "target": (0, 0.6, z), "scale": 15.5, "player": False}
    under = {"location": (0.0, 0.4, 0.3), "target": (0, 0, z), "scale": 17.0, "player": False}
    low_on = [k for k, v in LOW_HEALTH.items() if v]
    low_off = [k for k, v in LOW_HEALTH.items() if not v]
    cells = []

    def cell(key, label, atlas_key, pose, on=(), off=(), view=hero, sky=None):
        show(m, pose, on, off)
        out = OUT / "renders" / key
        extra = {"transparent": True} if sky else None
        render_game(m, bb, atl[atlas_key], out, [dict(view, name=key)], mats=placed_mats(m, pose), extra=extra)
        if sky:
            on_sky(out / f"{key}.png", sky)
        as2.reset(m)
        cells.append((out / f"{key}.png", label))

    show(m, "swoop_tell", ("rider_sign", "sign_swoop"))
    mats = placed_mats(m, "swoop_tell")
    bd = next(c for c in m.cubes if c.name == "board_swoop")
    bc = np.array(as4.to_blender(_world_corners(mats, bd).mean(0)))
    front = (mats[bd.group.name] @ pivot_matrix(bd.origin, bd.rotation))[:3, :3] @ np.array([0, 0, -1.0])
    fb = np.array(as4.to_blender(front * 16)) + np.array([0.15, 0, 0.12])     # square on, a touch from the side and below
    as2.reset(m)
    sign_view = {"location": tuple(bc + 6 * fb / np.linalg.norm(fb)), "target": tuple(bc), "scale": 4.2,
                 "player": False}

    cell("base", "as it spawns", "day", "glide")
    cell("tell", "a tell: the swoop picture held up", "day", "swoop_tell", on=("rider_sign", "sign_swoop"),
         view=sign_view)
    near = {"location": (9, 11, z + 2.5), "target": (0, 0.4, z), "scale": 10.0, "player": False}
    cell("low", "low health: ruffled, two feathers out of each wing", "day", "glide", on=low_on, off=low_off,
         view=near)
    cell("dazed", "crashed: the dizzy-bird picture", "day", "crash", on=low_on + ["rider_sign", "sign_dazed"],
         off=low_off)
    cell("under_day", "from below, day sky", "day", "glide", view=under, sky=DAY_SKY)
    cell("under_day_low", "from below, day sky, low health", "day", "glide", on=low_on, off=low_off, view=under,
         sky=DAY_SKY)
    cell("below_day", "a player's view, day sky", "day", "flap_up", view=below, sky=DAY_SKY)
    cell("under_night", "from below, night sky (light about 4)", "night", "glide", view=under, sky=NIGHT_SKY)
    cell("night", "night (light about 4)", "night", "glide")
    cell("night_tell", "night, a tell: the sign full-bright", "night_sign", "swoop_tell",
         on=("rider_sign", "sign_swoop"), view=dict(hero, location=(-12, 15, z + 6)))
    cell("hurt", "the red hit tint", "hurt", "glide")
    cell("hurt_under_low", "hit tint from below, low health", "hurt", "glide", on=low_on, off=low_off, view=under,
         sky=DAY_SKY)

    cards = sign_cards(atlas, keys, positions, m)
    a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / "sheet.png",
            "Gallus, the Missing Link: variants and readability (session 6, game shading)", cols=4, tw=470, th=352)
    a5.grid(cards, [f"{k}: front and back" for k in TELLS], OUT / "signs.png",
            "The Rider's sign pictures (10x)", cols=2, tw=520, th=220)
    n, per = v3.display_count(m)
    print(json.dumps({"displays": n, "cubes": len(m.cubes), "atlas": list(atlas.size), "nudges": nudges,
                      "split": len(split)}))
    print(json.dumps(per))


if __name__ == "__main__":
    main(sys.argv[1:])
