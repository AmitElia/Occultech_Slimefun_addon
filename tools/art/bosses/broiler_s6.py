"""Gallus, the Broiler (model 3 of 4), session 6: variants and readability (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 5 painted rig (broiler_s5.py, continuous-tone paint), with models 1 and 2's method: every variant
is a bone Mythic shows or hides through BetterModel's part visibility, no texture swaps.
- the Rider's sign pictures: `rider_sign` (the stick) holds four picture boards, one bone each, all hidden. A tell shows
  the stick and one board: `sign_slap` (a wing swatting into a red burst: get out from beside it), `sign_flop` (the bird
  coming down with a red shockwave on the ground: jump the ring), `sign_egg` (a cracking egg: smash it before it
  hatches) and `sign_dazed` (models 1 and 2's dizzy bird: it's sat down, hit it now). Charcoal, red and ochre on the
  plank, readable from in front and from behind;
- ruffled feathers: `ruffle` (the shoulders, chest, thighs and rump) and `ruffle_neck`, hidden; at low health they show
  stray feathers sticking out of the coat;
- `loose_tail`: the tail's back slab, shown from the start and hidden at low health, so the proud tail is plucked.

Readability is checked at night (light about 4, the sign drawn full-bright) and under BetterModel's red hit tint, from
where the players stand.

Run from tools/art: python bosses/broiler_s6.py [--server]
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
from bosskit.bbmodel import Group, _uuid, pivot_matrix  # noqa: E402
from bosses import ancestor_s6 as as6  # noqa: E402  (first: it tunes model 1's tables, which this file never reads)
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import broiler_s2 as s2, broiler_s3 as s3, broiler_s4 as s4, broiler_s5 as s5  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.ancestor_gameview import render_game  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/broiler/s6_variants"
NAME = s4.NAME
TELLS = ("slap", "flop", "egg", "dazed")
HIDDEN_BONES = ("rider_sign", "ruffle", "ruffle_neck") + tuple(f"sign_{k}" for k in TELLS)
LOW_HEALTH = {"ruffle": True, "ruffle_neck": True, "loose_tail": False}

s5.RAMPS.update({
    "ink": ((10, 9, 12), (40, 36, 40), (96, 90, 92), 0.5),
    "paint": ((90, 8, 10), (204, 42, 32), (255, 128, 96), 0.5),
    "ochre": ((120, 78, 18), (222, 172, 70), (255, 232, 152), 0.5),
})


def _egg_icon():
    """An egg with a red zigzag crack across it and a shell chip flying off: 20 x 16."""
    rows = [["."] * 20 for _ in range(16)]
    for y in range(14):
        for x in range(20):
            ry = 6.5 if y < 8 else 5.6
            d = ((x - 9.5) / 5.4) ** 2 + ((y - 7.5) / ry) ** 2
            if d <= 1.0:
                rows[y][x] = "k" if d > 0.62 else "o"
    for x, y in ((5, 7), (6, 6), (7, 7), (8, 8), (9, 7), (10, 6), (11, 7), (12, 8), (13, 7), (14, 6)):
        rows[y][x] = "r"
    for x, y in ((16, 2), (17, 1), (17, 2)):
        rows[y][x] = "o"
    rows[15] = list("kkkkkkkkkkkkkkkkkkkk")
    return ["".join(r) for r in rows]


# 20 x 16 inside the board's 2-texel margin: k charcoal, r red, o ochre, . the plank
ICONS = {
    "slap": [
        "....................",
        "..kkk...............",
        ".kkkkk........r.....",
        "kkkkkkk.....r.r.r...",
        "kkkkkkkk.....rrr....",
        ".kkkkkkkk..rrrrrrr..",
        "..kkkkkkk....rrr....",
        "...kkkkkk...r.r.r...",
        "....kkkkk.....r.....",
        ".....kkkk...........",
        "......kkk...........",
        ".......kk...........",
        "...k.k.k............",
        "..k.k.k.............",
        "....................",
        "kkkkkkkkkkkkkkkkkkkk",
    ],
    "flop": [
        "......kkkkkk........",
        "....kkkkkkkkkk......",
        "...kkkkkkkkkkkk.....",
        "...kkkkkkkkkkkk.....",
        "....kkkkkkkkkk......",
        "......kkkkkk........",
        "....................",
        "...k.....k.....k....",
        "...k.....k.....k....",
        ".kkkkk.kkkkk.kkkkk..",
        "..kkk...kkk...kkk...",
        "...k.....k.....k....",
        "..rrrr........rrrr..",
        "rr................rr",
        "....................",
        "kkkkkkkkkkkkkkkkkkkk",
    ],
    "egg": _egg_icon(),
    "dazed": as6.ICONS["dazed"],
}
for _k, _rows in ICONS.items():
    assert len(_rows) == 16 and all(len(r) == 20 for r in _rows), _k
ICON_ZONE = {"k": "ink", "r": "paint", "o": "ochre"}
# The tell waves the sign out to the Rider's left, square on to the players and tilted like a cartoon placard: held
# straight up (session 2) it sat behind the chicken's head, and his arm is too short to lift it upright clear of it.
s2.POSES["slap_tell"]["rot"]["rider_arm_left"] = (84, 20, 40)
s2.POSES["slap_tell"]["rot"]["rider_sign"] = (-84, 0, 20)
_plank = s5.PAINTERS["sign"]


def paint_board(f):
    """The plank (session 5's grain, seams and nails), and on its two big faces the picture, laid out as the viewer
    sees that face, so it reads the right way round from in front and from behind."""
    _plank(f)
    if not f.cube.name.startswith("board_") or abs(f.n[2]) < 0.7:
        return
    u = -f.p[..., 0] if f.n[2] < 0 else f.p[..., 0]
    v = -f.p[..., 1]
    ix = np.rint(u - u.min()).astype(int) - 2
    iy = np.rint(v - v.min()).astype(int) - 2
    icon = ICONS[f.cube.name.split("_", 1)[1]]
    for y in range(f.h):
        for x in range(f.w):
            r, c = iy[y, x], ix[y, x]
            if 0 <= r < 16 and 0 <= c < 20 and icon[r][c] in ICON_ZONE:
                ch = icon[r][c]
                f.zone[y, x] = ICON_ZONE[ch]
                f.v[y, x] = 0.5 + (0.12 if r == 0 or icon[r - 1][c] != ch else 0)   # a lit top edge on each stroke


s5.PAINTERS["sign"] = paint_board
_tailplane = s5.paint_tailplane


def paint_ruffle(f):
    """A stray feather: session 5's flight-feather paint with a grey tip, so it reads against the white coat."""
    if variant_of(f.cube) in ("ruffle", "ruffle_neck") and f.w >= 3 and f.h >= 3:
        s5.flight(f, 10.0, 0.0)
        t = f.long_t()[0]                     # the outer (upper) end of the feather
        f.v -= 0.3 * np.clip((t - 0.45) / 0.55, 0, 1)
        return
    _tailplane(f)


s5.paint_tailplane = paint_ruffle


# ==== the variant bones ================================================================================================

def _move(cube, group):
    cube.group.children.remove(cube)
    group.children.append(cube)
    cube.group = group


_build = s3.build


def build():
    """Session 3's rig plus the variant bones that need resolving against their neighbours: the slap picture (session
    2's board, moved forward off the stick), the loose tail slab and the ruffles. The other pictures are exact twins of
    the resolved board, so they're added after (clone_twins)."""
    m = _build()
    B = s2.bones_of(m)
    board = next(c for c in m.cubes if c.group.name == "rider_sign" and c.name == "board")
    d = np.array([0, 0, -1.5])          # session 2 sank the board into the stick, which would show through the picture
    board.frm, board.to = (np.array(board.frm) + d).tolist(), (np.array(board.to) + d).tolist()
    board.origin = (np.array(board.origin) + d).tolist()
    centre = ((np.array(board.frm) + np.array(board.to)) / 2).tolist()
    g = B["rider_sign"].group("sign_slap", centre)
    g.visible = False
    _move(board, g)
    board.name = "board_slap"
    tail = B["tail"]
    lt = tail.group("loose_tail", tuple(tail.origin))
    for c in [c for c in tail.children if not isinstance(c, Group) and c.name.startswith("tail2_")]:
        _move(c, lt)
    ruffles(B)
    return m


def ruffles(B):
    """Stray feathers sticking out of the coat, splayed out at 45 degrees (one free turn each), so each bone is one
    display. They're painted with grey tips so they read against the white."""
    body = B["body"].group("ruffle", tuple(s2.HIP))
    body.visible = False
    r = s2.At(body)
    for sd in (-1, 1):
        lr = "lr"[sd > 0]
        for k, (x, y, z, L) in enumerate(((61, 130, -8, 20), (61, 122, 10, 18), (60, 136, 4, 16), (50, 102, -24, 18),
                                          (49, 92, -8, 16), (51, 66, 12, 16), (48, 58, -4, 14))):
            r.box(f"ruf_side{k}{lr}", (sd * x, y, z), (1, L, 10), "feather", (0, 0, -sd * 45))
        for k, (x, y, z) in enumerate(((16, 106, -59), (6, 96, -60), (24, 90, -55))):
            r.box(f"ruf_fr{k}{lr}", (sd * x, y, z), (10, 16, 1), "feather", (45, 0, 0))
        for k, (x, y, z) in enumerate(((12, 94, 61), (22, 82, 57))):
            r.box(f"ruf_ru{k}{lr}", (sd * x, y, z), (10, 16, 1), "feather", (-45, 0, 0))
        r.box(f"ruf_top{lr}", (sd * 30, 147, -2), (10, 1, 16), "feather", (0, 0, -sd * 45))
    neck = B["neck"].group("ruffle_neck", tuple(s2.NECK))
    neck.visible = False
    n = s2.At(neck)
    for sd in (-1, 1):
        n.box(f"ruf_neck{'lr'[sd > 0]}", (sd * 20, 140, -34), (1, 14, 8), "feather", (0, 0, -sd * 45))
        n.box(f"ruf_neck2{'lr'[sd > 0]}", (sd * 20, 130, -26), (1, 12, 7), "feather", (0, 0, -sd * 45))
    n.box("ruf_nape", (0, 154, -16), (8, 14, 1), "feather", (-45, 0, 0))


def clone_twins(m):
    B = s2.bones_of(m)
    board = next(c for c in m.cubes if c.name == "board_slap")
    for k in TELLS[1:]:
        g = B["rider_sign"].group(f"sign_{k}", tuple(B["sign_slap"].origin))
        g.visible = False
        as6._clone(board, g, f"board_{k}")


def rig():
    s3.build = build
    try:
        m = s5.rig()
    finally:
        s3.build = _build
    clone_twins(m)
    for g in m.groups:                  # the variant bones sit at rest with no turn of their own
        if not hasattr(g, "rest"):
            g.rest = [float(v) for v in g.rotation]
    return m


def variant_of(cube):
    g = cube.group
    while g is not None and hasattr(g, "name"):
        if g.name in HIDDEN_BONES:
            return g.name
        g = g.parent
    return None


# ==== review ===========================================================================================================

def show(m, pose, on=(), off=()):
    s2.apply(m, s2.POSES[pose])
    B = s2.bones_of(m)
    for n in on:
        B[n].shown = True
    for n in off:
        B[n].shown = False


def _corners(M, c):
    lo, hi = np.array(c.frm), np.array(c.to)
    pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
    return ((M @ pivot_matrix(c.origin, c.rotation)) @ pts)[:3].T


def placed_mats(m, pose):
    """Bone matrices as the pose stands, as session 2's renders place it: position keys move a subtree in world space,
    the floor poses rest on the floor, the hop is LIFT up, a thrown Rider sits on the floor at `rider_at`."""
    mats = {}
    for g in m.groups:
        T = np.eye(4)
        x = g
        while x is not None and hasattr(x, "name"):
            T[:3, 3] += getattr(x, "offset", np.zeros(3))
            x = x.parent
        mats[g.name] = T @ g.world_matrix()
    shown = [c for c in m.cubes if not as2.hidden(c.group)]
    rider = {g.name for g in m.groups if any(x.name.startswith("rider") for x in a2.subtree_up(g))}
    at = s2.POSES[pose].get("rider_at")
    if at:
        pts = np.vstack([_corners(mats[c.group.name], c) for c in shown if c.group.name in rider])
        T = np.eye(4)
        T[:3, 3] = (at[0] - (pts[:, 0].min() + pts[:, 0].max()) / 2, -pts[:, 1].min(),
                    at[1] - (pts[:, 2].min() + pts[:, 2].max()) / 2)
        mats.update({k: T @ v for k, v in mats.items() if k in rider})
    lo = min(_corners(mats[c.group.name], c)[:, 1].min() for c in shown if c.group.name not in rider or not at)
    T = np.eye(4)
    T[1, 3] = -lo + (s2.LIFT if pose in s2.AIR else 0)
    return {k: T @ v for k, v in mats.items()}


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
    for anim, (key, (_, _, scale)) in zip(bb["animations"], poses.items()):   # the squash and swell keys
        for bone, (x, y, z) in scale.items():
            uid = _uuid(f"{m.name}/group/{bone}")
            frames = [{"channel": "scale", "data_points": [{"x": x, "y": y, "z": z}], "time": t, "color": -1,
                       "uuid": _uuid(f"{m.name}/kfs/{key}/{bone}/{t}"), "interpolation": "linear"} for t in (0, 0.5)]
            anim["animators"].setdefault(uid, {"name": bone, "type": "bone", "keyframes": []})["keyframes"] += frames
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
    a2.PALETTE = dict(as2.PALETTE)
    a4.GLOWING = ()
    m = rig()
    names = [c.name for c in m.cubes]
    assert len(names) == len(set(names)), "duplicate cube names"
    poses = s3.pose_table(m)
    s2.reset(m)
    b4_hidden = s4.buried_in_union(m)
    from bosses import brood_s4 as b4
    b4.hidden = b4_hidden
    keys = island_keys(m)
    B = s2.bones_of(m)
    B["loose_tail"].visible = False          # it shades nothing: hiding it must not leave a shadow on its neighbour
    atlas, positions, height = s5.painted_atlas(m, keys)
    B["loose_tail"].visible = True
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    bb, p = export(m, keys, positions, path, height, poses, NAME)
    # a review copy with the low-health look shown: ruffled, the tail plucked, the dazed picture up
    B = s2.bones_of(m)
    low = dict(LOW_HEALTH, rider_sign=True, sign_dazed=True)
    for n, v in low.items():
        B[n].visible = v
    _, ph = export(m, keys, positions, path, height, poses, NAME + "_hurt")
    for n, v in low.items():
        B[n].visible = not v
    s2.reset(m)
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
    eye = {"location": (-2, 16, 3.5), "target": (0, 0, 6.6), "scale": 19.0, "player": False}
    low_on = [k for k, v in LOW_HEALTH.items() if v]
    low_off = [k for k, v in LOW_HEALTH.items() if not v]
    cells = []

    def cell(key, label, atlas_key, pose, on=(), off=(), view=hero):
        show(m, pose, on, off)
        out = OUT / "renders" / key
        render_game(m, bb, atl[atlas_key], out, [dict(view, name=key)], mats=placed_mats(m, pose))
        s2.reset(m)
        cells.append((out / f"{key}.png", label))

    show(m, "slap_tell", ("rider_sign", "sign_slap"))
    mats = placed_mats(m, "slap_tell")
    bd = next(c for c in m.cubes if c.name == "board_slap")
    bc = np.array(as4.to_blender(_corners(mats[bd.group.name], bd).mean(0)))
    front = (mats[bd.group.name] @ pivot_matrix(bd.origin, bd.rotation))[:3, :3] @ np.array([0, 0, -1.0])
    fb = np.array(as4.to_blender(front * 16)) + np.array([0.1, 0, 0.05])
    s2.reset(m)
    sign_view = {"location": tuple(bc + 7 * fb / np.linalg.norm(fb)), "target": tuple(bc), "scale": 4.6,
                 "player": False}

    cell("base", "as it spawns", "day", "idle")
    cell("tell", "a tell: the slap picture held up", "day", "slap_tell", on=("rider_sign", "sign_slap"),
         view=sign_view)
    cell("tell_wide", "the slap tell from where the players stand", "day", "slap_tell", on=("rider_sign", "sign_slap"),
         view=eye)
    near = {"location": (-10, 13, 7.5), "target": (0, 0, 5.2), "scale": 13.0, "player": False}
    cell("low", "low health: ruffled, the tail plucked", "day", "idle", on=low_on, off=low_off, view=near)
    cell("low_back", "low health from behind", "day", "idle", on=low_on, off=low_off,
         view={"location": (-9, -15, 9), "target": (0, 0.6, 5.2), "scale": 15.0, "player": False})
    cell("dazed", "sat down: the dizzy-bird picture", "day", "winded", on=low_on + ["rider_sign", "sign_dazed"],
         off=low_off)
    cell("night", "night (light about 4)", "night", "idle", view=eye)
    cell("night_tell", "night, a tell: the sign full-bright", "night_sign", "slap_tell",
         on=("rider_sign", "sign_slap"), view=eye)
    cell("hurt", "the red hit tint", "hurt", "idle")
    cell("hurt_low", "hit tint, low health, sat down", "hurt", "winded", on=low_on, off=low_off)

    cards = sign_cards(atlas, keys, positions, m)
    a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / "sheet.png",
            "Gallus, the Broiler: variants and readability (session 6, game shading)", cols=4, tw=470, th=352)
    a5.grid(cards, [f"{k}: front and back" for k in TELLS], OUT / "signs.png",
            "The Rider's sign pictures (10x)", cols=2, tw=520, th=220)
    n, per = v3.display_count(m)
    print(json.dumps({"displays": n, "cubes": len(m.cubes), "atlas": list(atlas.size)}))
    print(json.dumps(per))


if __name__ == "__main__":
    main(sys.argv[1:])
