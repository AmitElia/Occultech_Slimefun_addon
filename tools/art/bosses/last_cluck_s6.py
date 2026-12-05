"""Gallus, the Last Cluck (model 4 of 4), session 6: variants and readability (plan: docs/art/bosses/gallus/ancestor/plan.md).

On top of the session 5 painted rigs (last_cluck_s5.py), with models 1-3's method: every variant is a bone Mythic shows
or hides through BetterModel's part visibility, no texture swaps.
- no sign: the chase has no attacks to warn of, so the Rider keeps only his crown (the one giveaway accessory);
- `puff` (hidden): a burst of loose feathers round the hen, shown for the flutter-off after every hit (session 7 swells
  it out from the body);
- `ruffle` (the body) and `ruffle_neck` (hidden): stray feathers sticking out of the coat at low health, grey-tipped
  so they read against the white;
- `loose_tail`: the tail's grey top slab, shown from the start and hidden at low health, so the tail is plucked;
- the eggs: `burst` (cream shell shards round the egg, for the moment a splat or hatch egg is smashed) and
  `gold_burst` (the same in gold, for the loot egg cracking open), both hidden.
Readability is checked at night (light about 4) and under BetterModel's red hit tint.

Run from tools/art: python bosses/last_cluck_s6.py [--server]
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
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosses import archevoker_s2 as a2, archevoker_s4 as a4, archevoker_s5 as a5, brood_s4 as b4  # noqa: E402
from bosses import volley_crone_s3 as v3  # noqa: E402
from bosses import ancestor_s2 as as2, ancestor_s4 as as4  # noqa: E402
from bosses import broiler_s4 as br4  # noqa: E402
from bosses import last_cluck_s2 as s2, last_cluck_s3 as s3, last_cluck_s4 as s4, last_cluck_s5 as s5  # noqa: E402
from bosses.broiler_s2 import At, bone  # noqa: E402
from bosses.dread_s4 import grey, island_keys  # noqa: E402

OUT = ROOT / "docs/art/bosses/gallus/last_cluck/s6_variants"
LOW_HEALTH = {"ruffle": True, "ruffle_neck": True, "loose_tail": False}
STRAYS = ("ruffle", "ruffle_neck", "puff")


# ==== the variant bones =================================================================================================

def _move(cube, group):
    cube.group.children.remove(cube)
    group.children.append(cube)
    cube.group = group


def cluck_variants(m):
    B = s2.bones_of(m)
    lt = bone(B["tail"], "loose_tail", s2.TAIL)                 # no turn of its own: the slab keeps its place
    _move(next(c for c in B["tail"].children if getattr(c, "name", "") == "tail2"), lt)

    ruf = bone(B["body"], "ruffle", s2.HIP)
    ruf.visible = False
    r = At(ruf)
    for sd, side in s2.SIDES.items():                          # splayed out of the flanks, the back and the breast
        r.box(f"ruf_flank_{side}", (sd * 4.2, 11.0, -0.5), (1, 4, 1), "feather", (0, 0, -sd * 45))
        r.box(f"ruf_hip_{side}", (sd * 4.2, 8.5, 2.5), (1, 4, 1), "feather", (0, 0, -sd * 45))
        r.box(f"ruf_side_{side}", (sd * 4.0, 10.0, 4.5), (1, 3, 1), "feather", (0, 0, -sd * 22.5))
        r.box(f"ruf_back_{side}", (sd * 1.5, 13.8, 4.0), (1, 1, 4), "feather", (-45, 0, 0))
        r.box(f"ruf_breast_{side}", (sd * 1.0, 7.8, -5.5), (1, 1, 3), "feather", (45, 0, 0))
    rn = bone(B["neck"], "ruffle_neck", s2.NECK)
    rn.visible = False
    n = At(rn)
    for sd, side in s2.SIDES.items():
        n.box(f"ruf_neck_{side}", (sd * 2.2, 12.8, -5.0), (1, 2, 1), "feather", (0, 0, -sd * 45))
    n.box("ruf_nape", (0, 14.2, -3.4), (1, 1, 2), "feather", (-45, 0, 0))

    puff = bone(B["cluck"], "puff", (0, 10, 1))                 # loose feathers round the body (no tilt: it's air)
    puff.visible = False
    p = At(puff)
    for k, (at, size, rot) in enumerate((((-7.5, 12, -1), (1, 1, 3), (0, 45, 0)),
                                         ((7.5, 11, 2), (1, 1, 3), (0, -45, 0)),
                                         ((-6.5, 6.5, 4.5), (3, 1, 1), (0, 0, 22.5)),
                                         ((6.5, 15.5, -3.5), (3, 1, 1), (0, 0, -22.5)),
                                         ((1.5, 18.5, 6.5), (1, 1, 3), (45, 0, 0)),
                                         ((-3, 5.5, -8.5), (1, 1, 3), (-22.5, 0, 0)),
                                         ((4.5, 7.5, -8), (1, 1, 3), (0, 22.5, 0)),
                                         ((-3.5, 17, -7), (3, 1, 1), (0, 0, 45)),
                                         ((-6, 15, 6), (1, 3, 1), (22.5, 0, 0)),
                                         ((6.5, 8, 7), (1, 3, 1), (0, 0, -45)))):
        p.box(f"puff{k}", at, size, "feather", rot)


def egg_variants(m):
    B = s2.bones_of(m)
    for name, mat in (("burst", "egg"), ("gold_burst", "goldegg")):
        g = bone(B["egg"], name, (0, 6, 0))
        g.visible = False
        a = At(g)
        for k in range(8):                                      # shards facing out round the egg, one free turn each
            ang = k * 45
            r = 5.0 + (k % 2)
            c = (r * np.sin(np.radians(ang)), 1 + (k * 3) % 8, r * np.cos(np.radians(ang)))
            size = ((2, 2, 1), (2, 1, 1), (1, 2, 1))[k % 3]
            turn = ((0, ((ang + 45) % 90) - 45, 0), (45, 0, 0), (0, 0, -45), (0, 0, 22.5))[k % 4]
            a.box(f"{name}{k}", c, size, mat, turn)               # tumbling: one free turn each


_build = s3.build


def build(kind):
    m = _build(kind)
    if kind == "cluck":
        cluck_variants(m)
    elif kind == "egg":
        egg_variants(m)
    for g in m.groups:
        if not hasattr(g, "rest"):
            g.rest = [float(v) for v in g.rotation]
    return m


# ==== paint: the session 5 brushes, plus grey tips on the stray feathers ===============================================

_painter = s5.painter


def stray(f):
    """A stray feather: flight-feather paint, its outer end (the end farthest from the bone's pivot) grey."""
    s5.flight(f, 0.0)
    piv = f.cube.group.world_matrix() @ np.array([*f.cube.group.origin, 1.0])
    d = np.linalg.norm(f.p - piv[:3], axis=-1)
    ends = np.linalg.norm(f.cube.corners() - piv[:3], axis=-1)
    tip = d > ends.max() - 1.2
    f.zone[tip] = "shade"
    f.v[tip] = 0.45


def painter(kind, c):
    if c.group.name in STRAYS:
        return stray
    return _painter(kind, c)


# ==== review ===========================================================================================================

def posed_mats(m, rot, pos):
    """Bone matrices for a pose: rotations on top of the rest, position keys in the parent's frame (as BetterModel
    plays them), then the whole thing set where the pose table put the root."""
    keep = {g.name: list(g.rotation) for g in m.groups}
    for g in m.groups:
        if g.name in rot:
            g.rotation = list(rot[g.name])
    base = {g.name: g.world_matrix() for g in m.groups}
    out = {}

    def walk(g, parent_new):
        T = np.eye(4)
        T[:3, 3] = pos.get(g.name, (0, 0, 0))
        if parent_new is None:
            out[g.name] = T @ base[g.name]
        else:
            out[g.name] = parent_new @ T @ np.linalg.inv(base[g.parent.name]) @ base[g.name]
        for ch in g.children:
            if hasattr(ch, "children"):
                walk(ch, out[g.name])

    walk(m.groups[0], None)
    for g in m.groups:
        g.rotation = keep[g.name]
    return out


def render(m, bb, atlas, out, view, mats=None, on=(), off=()):
    B = s2.bones_of(m)
    for n in on:
        B[n].shown = True
    for n in off:
        B[n].shown = False
    try:
        s5.gv.render_game(m, bb, atlas, out, [view], mats=mats)
    finally:
        for n in tuple(on) + tuple(off):
            del B[n].shown


def one(kind):
    s3.build = build
    s5.painter = painter
    try:
        m, _ = s4.rig(kind)
    finally:
        s3.build = _build
    names = [c.name for c in m.cubes]
    assert len(names) == len(set(names)), "duplicate cube names"
    poses = s3.pose_table(m, s3.POSES[kind])
    b4.hidden = br4.buried_in_union(m)
    keys = island_keys(m)
    s5.egg_frames(m)
    B = s2.bones_of(m)
    if "loose_tail" in B:
        B["loose_tail"].visible = False          # it shades nothing: plucked, it must not leave a shadow behind
    atlas, positions, height = s5.painted_atlas(kind, m, keys)
    if "loose_tail" in B:
        B["loose_tail"].visible = True
    s5.painter = _painter
    name = s3.RIGS[kind].replace("_rig", "")
    path = OUT / f"{name}.png"
    atlas.save(path)
    grey(atlas).save(OUT / f"{name}_grey.png")

    def export(suffix=""):
        m.name = name + suffix
        bb, _ = a4.textured_bbmodel(m, keys, positions, path, s4.SIZE, height, s3.HITBOX[kind], list(poses.items()))
        p = OUT / f"{name}{suffix}.bbmodel"
        p.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        return bb, p

    bb, p = export()
    made = [p]
    if kind == "cluck":                                          # a review copy with the low-health look shown
        for n, v in LOW_HEALTH.items():
            B[n].visible = v
        made.append(export("_hurt")[1])
        for n, v in LOW_HEALTH.items():
            B[n].visible = not v
        m.name = name
    atl = {"day": path}
    for key, scale, tint in (("night", 0.3, (0.85, 0.9, 1.0)), ("hurt", 1.0, (1.0, 0.5, 0.5))):
        atl[key] = OUT / "atlases" / f"{kind}_{key}.png"
        atl[key].parent.mkdir(parents=True, exist_ok=True)
        a = np.asarray(atlas).astype(float)
        a[..., :3] *= np.array(tint) * scale
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(atl[key])
    n, per = v3.display_count(m)
    return m, bb, atl, poses, made, {"displays": n, "cubes": len(m.cubes), "atlas": list(atlas.size),
                                     "per_bone": per}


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
    report, made, cells = {}, [], []
    low_on = [k for k, v in LOW_HEALTH.items() if v]
    low_off = [k for k, v in LOW_HEALTH.items() if not v]

    # ---- the jockey
    m, bb, atl, poses, files, report["cluck"] = one("cluck")
    made += files
    vs = {v["name"]: v for v in s4.views("cluck", m)}
    hero = vs["hero"]
    near = {"location": (2.6, 3.4, 1.5), "target": (0, 0, 0.75), "scale": 2.2, "player": False}
    behind = {"location": (-2.4, -3.0, 1.8), "target": (0, 0, 0.75), "scale": 2.4, "player": False}
    eye = {"location": (3.5, 5.5, 1.6), "target": (0, 0, 0.8), "scale": 3.6, "player": False}

    def cell(key, label, atlas_key, pose=None, view=hero, on=(), off=()):
        out = OUT / "renders" / key
        mats = posed_mats(m, *poses[pose]) if pose else None
        render(m, bb, atl[atlas_key], out, dict(view, name=key), mats, on, off)
        cells.append((out / f"{key}.png", label))

    cell("base", "as it pops out", "day")
    cell("flutter", "the flutter-off after a hit: the feather puff", "day", "flutter",
         {"location": (3.0, 3.8, 2.9), "target": (0, 0, 1.75), "scale": 3.3, "player": False}, on=("puff",))
    cell("low", "low health: ruffled, the tail plucked", "day", view=near, on=low_on, off=low_off)
    cell("low_back", "low health from behind", "day", view=behind, on=low_on, off=low_off)
    cell("caught", "caught: the golden egg and the last feather", "day", "lay_golden",
         {"location": (2.8, 3.6, 1.7), "target": (0, 0, 0.6), "scale": 2.8, "player": False},
         on=low_on + ["golden_egg", "last_feather"], off=low_off)
    cell("night", "night (light about 4), from 6 blocks", "night", view=eye)
    cell("hurt", "the red hit tint", "hurt")
    cell("hurt_low", "hit tint, low health, mid-flutter", "hurt", "flutter",
         {"location": (3.0, 3.8, 2.9), "target": (0, 0, 1.75), "scale": 3.3, "player": False},
         on=low_on + ["puff"], off=low_off)

    # ---- the chick (no new bones: readability only)
    mc, bbc, atlc, posesc, files, report["chick"] = one("chick")
    made += files
    cv = dict(s4.views("chick", mc)[0], scale=2.1)
    for key, label, a_key, pose in (("chick_night", "chick at night", "night", None),
                                    ("chick_hurt", "chick, the hit tint, biting", "hurt", "bite")):
        out = OUT / "renders" / key
        mats = posed_mats(mc, *posesc[pose]) if pose else None
        render(mc, bbc, atlc[a_key], out, dict(cv, name=key), mats)
        cells.append((out / f"{key}.png", label))

    # ---- the eggs
    me, bbe, atle, _, files, report["egg"] = one("egg")
    made += files
    ev = dict(s4.views("chick", me)[0], location=(1.9, 2.3, 1.2), target=(0, 0, 0.4), scale=2.0)
    for key, label, a_key, on in (("splat_burst", "a splat egg smashed: shards", "day", ("burst", "yolk")),
                                  ("hatch_burst", "a hatch egg smashed", "day", ("hatch", "burst")),
                                  ("golden_burst", "the golden egg cracking open", "day", ("golden", "gold_burst")),
                                  ("hatch_night", "a hatch egg at night", "night", ("hatch",))):
        out = OUT / "renders" / key
        off = ("splat",) if "splat" not in key else ()
        render(me, bbe, atle[a_key], out, dict(ev, name=key), None, on, off)
        cells.append((out / f"{key}.png", label))

    a5.grid([c[0] for c in cells], [c[1] for c in cells], OUT / "sheet.png",
            "Gallus, the Last Cluck: variants and readability (session 6, game shading)", cols=4, tw=470, th=352)
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for p in made:
                    shutil.copyfile(p, folder / p.name)
    (OUT / "variants_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "per_bone"} for k, v in report.items()}, indent=1))
    print(json.dumps(report["cluck"]["per_bone"]))


if __name__ == "__main__":
    main(sys.argv[1:])
