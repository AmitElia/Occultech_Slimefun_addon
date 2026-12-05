"""Gallus, the Ancestor (model 1 of 4), session 6: variants and readability (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 5 painted rig, three things Mythic switches with BetterModel's part visibility (no texture swaps):
- the Rider's sign pictures: `rider_sign` (the stick) holds five picture boards, one bone each, all hidden. A tell shows
  the stick and one board: `sign_stomp` (a foot over a cracked ground), `sign_roar` (an open beak, sound waves),
  `sign_peck` (a beak striking down at a target), `sign_whip` (a tail sweeping round), `sign_dazed` (a dizzy bird: hit
  it now). Each is painted like a caveman's warning: charcoal lines and a red accent on the plank, readable both ways;
- the cracked hat: `hat` now only carries two children. `hat_whole` is the session 5 shell; `hat_cracked` (hidden) is
  the same shell with a big zigzag crack and two teeth knocked out. It's swapped in at the first warning hit, before
  the hat flies off;
- ruffled feathers: `ruffle` (on the body) and `ruffle_neck`, hidden. At low health they show stray feathers sticking out
  of the sides, the rump, the breast and the neck: the bird has been through it.

Readability is checked at night (block light about 4; the sign drawn full-bright so a tell reads in the dark) and under
BetterModel's red hit tint.

Run from tools/art: python bosses/ancestor_s6.py [--server]
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import Group  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s5 as b5  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as s2, ancestor_s3 as s3, ancestor_s4 as s4, ancestor_s5 as s5  # noqa: E402
from bosses.dread_s4 import island_keys  # noqa: E402
from bosses.dread_s5 import Face, bevel, form  # noqa: E402
import bosses.dread_s5 as d5  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/ancestor/s6_variants"
NAME = s4.NAME
TELLS = ("stomp", "roar", "peck", "whip", "dazed")
HIDDEN_BONES = ("rider_sign", "hat_cracked", "ruffle", "ruffle_neck", "crest_bare") + tuple(f"sign_{k}" for k in TELLS)
HEAD_TOP = 147.5         # the crown of the 6x chicken head (texels), where the bare crest is rooted
KNOCKED = ("hat_tooth4", "hat_tooth7")   # knocked out of the cracked hat

s5.RAMP.update({
    "ink": s5.mk((20, 12, 12), (52, 34, 28), (110, 84, 64), 9),       # charcoal on the plank
    "paint": s5.mk((84, 10, 14), (192, 40, 34), (255, 132, 96), 9),   # the red accent
    "ochre": s5.mk((120, 60, 20), (236, 168, 52), (255, 232, 150), 9),  # beaks, feet, stars
})
d5.MID = {k: (len(v) - 1) // 2 for k, v in s5.RAMP.items()}

# The pictures, 20 x 16 inside the board's 2-texel margin: k charcoal, r red, o ochre, . the plank.
ICONS = {
    "stomp": [
        "..kk.....kk.....kk..",
        "..kk.....kk.....kk..",
        "...kk....kk....kk...",
        "...kk....kk....kk...",
        "....kk...kk...kk....",
        ".....kk..kk..kk.....",
        "......kkkkkkkk......",
        ".......kkkkkk.......",
        "........kkkk........",
        ".........kk.........",
        ".........kk.........",
        "....................",
        "...r..r........r..r.",
        "....r..r......r..r..",
        "....................",
        "kkkkkkkkr..rkkkkkkkk",
    ],
    "roar": [
        "..rr.r..............",
        ".rrrrrr.............",
        "kkkkkkkk............",
        "k......kk.......r...",
        "k..kk...kooooo...r..",
        "k..kk....oooooo...r.",
        "k.........ooooo...r.",
        "k..........ooo....r.",
        "k.......k.........r.",
        "k........ooo......r.",
        "k.......ooooo.....r.",
        "k.......oooooo...r..",
        "kk.....koooooo..r...",
        ".kk....k............",
        "..kkkkkk............",
        "....................",
    ],
    "peck": [
        "..k...kkkkkk...k....",
        "..k..kk....kk..k....",
        "..k..k..kk..k..k....",
        ".....k..kk..k.......",
        ".....k......k.......",
        ".....kkoooookk......",
        "......oooooo........",
        ".......oooo.........",
        "........oo..........",
        "........oo..........",
        "....................",
        "......r.....r.......",
        ".......r...r........",
        "........r.r.........",
        ".......r...r........",
        "......r.....r.......",
    ],
    "whip": [
        "....................",
        "......rrrrrr........",
        "....rr......rr......",
        "...r..........r.....",
        "..r............rr...",
        "..r............rrr..",
        "................r...",
        "..kk................",
        "..kkk...............",
        "...kkk..............",
        "....kkkk.......k....",
        ".....kkkkk....kkk...",
        "......kkkkkkkkkk....",
        "........kkkkkkk.....",
        "....................",
        "kkkkkkkkkkkkkkkkkkkk",
    ],
    "dazed": [
        ".o.......o.......o..",
        "ooo.....ooo.....ooo.",
        ".o.......o.......o..",
        "....................",
        ".....kkkkkkkk.......",
        "....k........k......",
        "...k.r.r..r.r.k.....",
        "...k..r....r..k.....",
        "...k.r.r..r.r.k.....",
        "...k..........kooo..",
        "...k..........koooo.",
        "...k.....kk...kooo..",
        "....k........k......",
        ".....kkkkkkkk.......",
        "....................",
        "....................",
    ],
}
for _k, _rows in ICONS.items():
    assert len(_rows) == 16 and all(len(r) == 20 for r in _rows), _k
# The tell pose holds the sign up beside his head, face on to the players (session 2 had it lying flat in the
# Ancestor's head).
s2.POSES["stomp_tell"]["rot"]["rider_arm_left"] = (-10, 0, 20)
ICON_ZONE = {"k": ("ink", 4), "r": ("paint", 4), "o": ("ochre", 5)}


# ==== the variant bones ================================================================================================

def _move(cube, group):
    cube.group.children.remove(cube)
    group.children.append(cube)
    cube.group = group


def build():
    """Session 3's rig plus the variant bones that need resolving against their neighbours: the stomp picture (the
    session 5 board, moved), `hat_whole` and the ruffled feathers. The other pictures and the cracked hat are exact
    twins of resolved cubes, so they're added after (clone_twins)."""
    m = _build()
    B = s2.bones_of(m)
    board = next(c for c in m.cubes if c.group.name == "rider_sign" and c.name == "board")
    centre = ((np.array(board.frm) + np.array(board.to)) / 2).tolist()
    g = B["rider_sign"].group("sign_stomp", centre)
    g.visible = False
    _move(board, g)
    board.name = "board_stomp"
    hat = B["hat"]
    whole = hat.group("hat_whole", tuple(hat.origin))
    for c in [c for c in hat.children if not isinstance(c, Group)]:
        _move(c, whole)
    ruffles(B)
    # the crest pokes out of the hole in the hat, so it stands 14 texels over the head: it goes with the hat. Once the
    # hat is off Mythic shows `crest_bare`, the same tuft rooted on the head (added in clone_twins).
    crest = B["hi_head"].group("crest_hat", tuple(B["hi_head"].origin))
    for c in [c for c in B["hi_head"].children if not isinstance(c, Group) and c.name.startswith("crest")]:
        _move(c, crest)
    return m


_build = s3.build


def ruffles(B):
    """Stray feathers sticking out: free angles only (one turn of 45 or 22.5 degrees), so each bone is one display."""
    body = B["body"].group("ruffle", tuple(s2.HIP))
    body.visible = False
    for sd in (-1, 1):
        for k, (y, z) in enumerate(((104, -10), (112, 14), (96, 28))):
            body.box(f"ruf_side{k}{'lr'[sd > 0]}", (sd * 36, y, z), (1, 16, 7), "feather_tip",
                     rotation=(0, 0, -sd * 45))
        body.box(f"ruf_rump{'lr'[sd > 0]}", (sd * 9, 130, 48), (7, 16, 1), "feather_tip", rotation=(45, 0, 0))
        body.box(f"ruf_breast{'lr'[sd > 0]}", (sd * 12, 92, -52), (7, 1, 14), "feather_tip", rotation=(22.5, 0, 0))
        body.box(f"ruf_belly{'lr'[sd > 0]}", (sd * 14, 68, -8), (7, 14, 1), "feather_tip", rotation=(-22.5, 0, 0))
    neck = B["neck"].group("ruffle_neck", tuple(s2.NECK))
    neck.visible = False
    for sd in (-1, 1):
        neck.box(f"ruf_neck{'lr'[sd > 0]}", (sd * 22, 146, -40), (1, 13, 6), "feather_tip", rotation=(0, 0, -sd * 45))
    neck.box("ruf_nape", (0, 152, -26), (6, 13, 1), "feather_tip", rotation=(45, 0, 0))


def _clone(c, group, name):
    n = group.cube(name, c.frm, c.to, c.mat, c.rotation, c.origin, c.inflate)
    if hasattr(c, "perm"):
        n.perm = c.perm
    return n


def corners_of(c):
    """A cube's 8 corners at rest, turned about its own pivot."""
    from bosskit.bbmodel import pivot_matrix
    lo, hi = np.array(c.frm, float), np.array(c.to, float)
    pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
    return (pivot_matrix(c.origin, c.rotation) @ pts)[:3].T


def clone_twins(m):
    B = s2.bones_of(m)
    board = next(c for c in m.cubes if c.name == "board_stomp")
    for k in TELLS[1:]:
        g = B["rider_sign"].group(f"sign_{k}", tuple(B["sign_stomp"].origin))
        g.visible = False
        _clone(board, g, f"board_{k}")
    bare = B["hi_head"].group("crest_bare", tuple(B["hi_head"].origin))
    bare.visible = False
    tufts = [c for c in m.cubes if c.group.name == "crest_hat"]
    low = min(corners_of(c)[:, 1].min() for c in tufts)
    dy = round(low - (HEAD_TOP - 2.0))           # the tuft's root sunk 2 texels into the crown
    for c in tufts:
        n = _clone(c, bare, c.name.replace("crest", "crest_bare"))
        n.frm = [c.frm[0], c.frm[1] - dy, c.frm[2]]
        n.to = [c.to[0], c.to[1] - dy, c.to[2]]
        n.origin = [c.origin[0], c.origin[1] - dy, c.origin[2]]
    cracked = B["hat"].group("hat_cracked", tuple(B["hat"].origin))
    cracked.visible = False
    for c in [c for c in m.cubes if c.group.name == "hat_whole"]:
        if c.name not in KNOCKED:
            _clone(c, cracked, c.name + "_cr")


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


def paint_picture(f):
    """A picture board: the plank, and on its two big faces the picture, laid out as the viewer sees that face (so it
    reads the right way round from in front and from behind)."""
    for y in range(f.h):                 # a calm plank under the picture: seams only
        if y % 5 == 4:
            f.lv[y, :] -= 1
    bevel(f, 1, 0)
    if abs(f.n[2]) < 0.7:
        return
    u = -f.p[..., 0] if f.n[2] < 0 else f.p[..., 0]
    v = -f.p[..., 1]
    ix = np.rint(u - u.min()).astype(int) - 2
    iy = np.rint(v - v.min()).astype(int) - 2
    icon = ICONS[f.cube.name.split("_", 1)[1]]
    for y in range(f.h):
        for x in range(f.w):
            r, c = iy[y, x], ix[y, x]
            if 0 <= r < len(icon) and 0 <= c < 20:
                ch = icon[r][c] if c < len(icon[r]) else "."
                if ch in ICON_ZONE:
                    zone, lv = ICON_ZONE[ch]
                    f.zone[y, x] = zone
                    f.lv[y, x] = lv + (1 if r == 0 or icon[r - 1][c] != ch else 0)


def paint_cracked(f, x0=4.0):
    """The cracked shell: session 5's gloss, then one big zigzag crack laid out in world space, so it runs on unbroken
    over the front, the top and the back of the dome: dark, with a lit lip on its right side."""
    s5.paint_shell(f)
    if f.n[1] < -0.6 or abs(f.n[0]) > 0.7:
        return
    t = f.p[..., 2] if f.n[1] > 0.7 else f.p[..., 1]
    zig = np.abs(((t / 2.0) % 2.0) - 1.0) * 3.0 - 1.5      # a 3-texel zigzag every 4 texels
    d = f.p[..., 0] - (x0 + zig)
    f.lv[np.abs(d) < 1.0] = 0
    f.lv[(d >= 1.0) & (d < 2.0)] += 2


def paint(model, i, face, w, h, solids):
    cube = model.cubes[i]
    if cube.name.startswith("board_"):
        f = Face(cube, face, w, h)
        paint_picture(f)
        return _out(f)
    if cube.group.name == "hat_cracked":
        f = Face(cube, face, w, h)
        paint_cracked(f)
        ao = b5.occlusion(model, i, face, w, h, solids)
        f.lv = f.lv - (ao >= 0.3) - (ao >= 0.55)
        return _out(f)
    return s5_paint(model, i, face, w, h, solids)


s5_paint = s5.paint


def _out(f):
    out = np.zeros((f.h, f.w, 4), np.uint8)
    for y in range(f.h):
        for x in range(f.w):
            r = s5.RAMP[f.zone[y, x]]
            out[y, x, :3] = r[int(np.clip(f.lv[y, x], 0, len(r) - 1))]
            out[y, x, 3] = 255
    return out


def solids_for(model):
    """Ambient occlusion only from parts that are drawn together: a hidden variant shades nothing but its own bone,
    and the cracked hat is shaded as if the whole hat weren't there."""
    every = b5.solids_of(model)
    var = [variant_of(c) for c in model.cubes]
    cache = {}

    def get(i):
        v = var[i]
        if v not in cache:
            twin = "hat_whole" if v == "hat_cracked" else None
            cache[v] = [s for s in every
                        if (var[s[0]] is None or var[s[0]] == v) and model.cubes[s[0]].group.name != twin]
        return cache[v]
    return get


def painted_atlas(model, keys):
    s4.b4.SIZE = s4.SIZE
    positions, used, _ = s4.b4.pack({k: (k[2], k[3]) for k in keys.values()})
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


# ==== lighting stand-ins ===============================================================================================

def mask_of(model, keys, positions, rule, shape):
    mask = np.zeros(shape, bool)
    for k, key in keys.items():
        if rule(model.cubes[k[0]]):
            x, y, w, h = positions[key]
            mask[y - 1:y + h + 1, x - 1:x + w + 1] = True
    return mask


def lit(atlas, scale, tint, keep=None):
    a = np.asarray(atlas).astype(float)
    sel = np.ones(a.shape[:2], bool) if keep is None else ~keep
    a[sel, :3] *= np.array(tint) * scale
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


# ==== review ===========================================================================================================

def show(m, pose="idle", on=(), off=()):
    s2.apply(m, s2.POSES[pose])
    B = s2.bones_of(m)
    for n in on:
        B[n].shown = True
    for n in off:
        B[n].shown = False


def shot(m, bb, atlas_path, out, views):
    s4.render(m, bb, atlas_path, out, views)
    s2.reset(m)


def sign_cards(atlas, keys, positions, m):
    """Each picture flat, both faces, 10x: what the player reads off the board."""
    out = OUT / "signs"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for k in TELLS:
        i = next(j for j, c in enumerate(m.cubes) if c.name == f"board_{k}")
        tiles = []
        for face in ("north", "south"):
            x, y, w, h = positions[keys[(i, face)]]
            tiles.append(atlas.crop((x, y, x + w, y + h)).resize((w * 10, h * 10), Image.NEAREST))
        card = Image.new("RGB", (tiles[0].width * 2 + 20, tiles[0].height), sheet.BG)
        card.paste(tiles[0], (0, 0))
        card.paste(tiles[1], (tiles[0].width + 20, 0))
        p = out / f"{k}.png"
        card.save(p)
        paths.append(p)
    return paths


def main(argv):
    with zipfile.ZipFile(s4.VANILLA) as jar:
        s4.TEX["chicken"] = np.array(Image.open(jar.open(
            "assets/minecraft/textures/entity/chicken/chicken_temperate.png")).convert("RGBA"))
        s4.TEX["baby"] = np.array(Image.open(jar.open("assets/minecraft/textures/entity/zombie/zombie_baby.png"))
                                  .convert("RGBA"))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s2.PALETTE.update(s4.ZONES)
    s2.PALETTE.update({k: v[4] for k, v in s5.RAMP.items() if k not in s2.PALETTE})
    a2.PALETTE = dict(s2.PALETTE)
    a4.GLOWING = ()
    s5.OUT = OUT
    m, _, _ = rig()
    poses = s3.pose_table(m)
    keys = island_keys(m)
    atlas, positions, height = painted_atlas(m, keys)
    path = OUT / f"{NAME}.png"
    atlas.save(path)
    m.name = NAME
    bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s2.hitbox_bounds(),
                                [(k, (r, p)) for k, (r, p, _) in poses.items()])
    s4.add_scale(bb, NAME, poses)
    p = OUT / f"{NAME}.bbmodel"
    p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    # a review copy with the low-health look shown: cracked hat, ruffled feathers, the dazed picture up
    B = s2.bones_of(m)
    for n, v in (("hat_whole", False), ("hat_cracked", True), ("ruffle", True), ("ruffle_neck", True),
                 ("rider_sign", True), ("sign_dazed", True)):
        B[n].visible = v
    m.name = NAME + "_hurt"
    bb_h, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s2.hitbox_bounds(),
                                  [(k, (r, q)) for k, (r, q, _) in poses.items()])
    s4.add_scale(bb_h, m.name, poses)
    ph = OUT / f"{m.name}.bbmodel"
    ph.write_text(json.dumps(bb_h, indent=1) + "\n", encoding="utf-8")
    for n, v in (("hat_whole", True), ("hat_cracked", False), ("ruffle", False), ("ruffle_neck", False),
                 ("rider_sign", False), ("sign_dazed", False)):
        B[n].visible = v
    m.name = NAME
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                shutil.copyfile(p, folder / p.name)
                shutil.copyfile(ph, folder / ph.name)

    # the lighting stand-ins
    shape = (height, s4.SIZE)
    signs = mask_of(m, keys, positions, lambda c: variant_of(c) and variant_of(c).startswith(("sign_", "rider_sign")),
                    shape)
    night = lit(atlas, 0.3, (0.85, 0.9, 1.0))
    night_sign = lit(atlas, 0.3, (0.85, 0.9, 1.0), keep=signs)
    hurt = lit(atlas, 1.0, (1.0, 0.5, 0.5))
    atl = {}
    for key, img in (("night", night), ("night_sign", night_sign), ("hurt", hurt)):
        atl[key] = OUT / "atlases" / f"{key}.png"
        atl[key].parent.mkdir(parents=True, exist_ok=True)
        img.save(atl[key])

    views = {v["name"]: v for v in s4.views(m)}
    hero, face, rider = views["hero"], views["face"], views["rider"]
    show(m, "stomp_tell", ("rider_sign", "sign_stomp"))
    bc = s4.to_blender(next(c for c in m.cubes if c.name == "board_stomp").corners().mean(0))
    s2.reset(m)
    sign_view = {"name": "sign", "location": (bc[0] + 1.6, bc[1] + 6, bc[2] + 0.4), "target": (bc[0] + 0.9, bc[1], bc[2] - 0.6),
                 "scale": 5.0, "player": False}
    cells = []

    def cell(key, label, atlas_path, pose, on=(), off=(), view=hero):
        show(m, pose, on, off)
        out = OUT / "renders" / key
        shot(m, bb, atlas_path, out, [dict(view, name=key)])
        cells.append((out / f"{key}.png", label))

    cell("base", "as it spawns", path, "idle")
    cell("tell", "a tell: the stomp picture held up", path, "stomp_tell", on=("rider_sign", "sign_stomp"),
         view=sign_view)
    cell("cracked", "first warning hit: the hat cracks", path, "idle", on=("hat_cracked",), off=("hat_whole",),
         view=face)
    cell("ruffled", "low health: ruffled, the hat gone", path, "idle", on=("ruffle", "ruffle_neck"), off=("hat",))
    cell("dazed", "dazed: the dizzy-bird picture", path, "dazed", on=("ruffle", "ruffle_neck", "rider_sign",
                                                                        "sign_dazed"), off=("hat",))
    cell("night", "night (light about 4)", atl["night"], "idle")
    cell("night_tell", "night, a tell: the sign full-bright", atl["night_sign"], "stomp_tell",
         on=("rider_sign", "sign_stomp"), view=dict(hero, location=(-12, 15, 10)))
    cell("hurt", "the red hit tint", atl["hurt"], "idle")
    cell("hurt_ruffled", "hit tint at low health", atl["hurt"], "idle", on=("ruffle", "ruffle_neck"), off=("hat",))

    cards = sign_cards(atlas, keys, positions, m)
    a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / "sheet.png",
            "Gallus, the Ancestor: variants and readability (session 6)", cols=3, tw=470, th=352)
    a5.grid(cards, [f"{k}: front and back" for k in TELLS], OUT / "signs.png",
            "The Rider's sign pictures (10x)", cols=3, tw=520, th=220)
    n, _ = v3.display_count(m)
    print(json.dumps({"displays": n, "cubes": len(m.cubes), "atlas": list(atlas.size)}))


if __name__ == "__main__":
    main(sys.argv[1:])
