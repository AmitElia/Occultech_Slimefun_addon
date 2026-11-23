"""Doppelganger, session 6: variants and readability (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

The glows are painted neutral (session 5's shading, hue taken out) and coloured per state with BetterModel's per-bone
tint, so one model serves every moment:

| Bones | State | Tint | When |
|---|---|---|---|
| `glow_strand_*` | calm | violet-white | the descent, the death's haul |
| | tell | warm white, hotter | the wrist's yank before a blow |
| | dying | deep violet | the death, as the strings take it up |
| echo `glow_eyes` | hunting | violet | the run |
| | strike | pink-white flare | the blow as it passes you |

**The afterimages need a model of their own.** A tint only darkens, so it cannot fade black ink into the air.
`occultech_doppelganger_echo_ghost` is the echo's rig painted in pale violet "ghost ink". Each afterimage is a ghost,
frozen in a pose, whose tint steps down (fresh, fading, faint) until it sinks into the floor and is removed.

**Night.** At night the echo's painted rim goes as dark as the rest of it, and only its eyes and the strings glow. So
the echo (and its afterimages) are drawn full-bright (BetterModel's brightness, block light 15): the ink stays black,
the violet rim and drips stay legible in the dark. The descent is held at block light 12, lit by its own strings.

**The hit flash.** BetterModel's red damage tint reaches our own cubes. Whether it reaches the skin-limb bones is
checked in session 8.

Run from the repository root: python tools/art/bosses/doppel_s6.py --steve <steve.png> [--server]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import archevoker_s5 as a5  # noqa: E402
from bosses import doppel_s2 as s2, doppel_s3 as s3, doppel_s4 as s4, doppel_s5 as s5  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s6_variants"
GLOW_MATS = ("strand", "ink_eye")
STATES = {
    "strand": {"calm": (232, 214, 255), "tell": (255, 246, 224), "dying": (176, 140, 255)},
    "ink_eye": {"hunting": (204, 120, 255), "strike": (255, 186, 246)},
    "ghost": {"fresh": (255, 255, 255), "fading": (176, 168, 206), "faint": (104, 98, 132)},
}
DAMAGE_TINT = (255, 128, 128)
NIGHT, BRIGHT = 0.3, 1.0           # unlit share at night; the echo drawn full-bright
GHOST_INK = [(70, 56, 104), (96, 78, 138), (122, 100, 170), (150, 126, 204)]
GHOST_RIM = [(186, 156, 246), (220, 196, 255)]


def neutral(rgb):
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    v = int(min(255, lum * 1.08))
    return (v, v, v)


def neutral_painters():
    """Session 5's painters with the glows' hue taken out."""
    orig_strand = s5.strand_texture
    s5.EYE = [neutral(c) for c in s5.EYE]

    def strand(w, h, upper):
        a = orig_strand(w, h, upper)
        for v in range(h):
            for u in range(w):
                if a[v, u, 3]:
                    a[v, u, :3] = neutral(tuple(int(x) for x in a[v, u, :3]))
        return a
    s5.strand_texture = strand


def ghost_painters():
    s5.INK, s5.RIM = GHOST_INK, GHOST_RIM


def rig(name, builder, kind, uvs, stand_in, poses, hitbox):
    m, B = builder()
    s3.strip_preview(m)
    for g in m.groups:
        g.visible = True
    split_long(m)
    for c in m.cubes:
        if c.mat == "drip":
            c.frm = [float(np.floor(v)) for v in c.frm]
            c.to = [float(np.ceil(v)) for v in c.to]
    atlas, faces_uv, _ = s4.build(m, kind, uvs, None)
    path = OUT / f"{name}.png"
    atlas.save(path)
    bb = s4.to_bbmodel(m, name, path, faces_uv, hitbox, s3.pose_table(m, B, poses))
    (OUT / f"{name}.bbmodel").write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    ra = np.array(atlas).astype(float)
    if stand_in is not None and kind != "ink":
        ra[64:128, 0:64] = stand_in
    masks = {}
    for i, c in enumerate(m.cubes):
        for f in s4.FACES:
            uv = faces_uv.get((i, f))
            if uv and c.mat in GLOW_MATS:
                u0, v0, u1, v1 = (int(round(x)) for x in uv)
                masks.setdefault(c.mat, np.zeros(ra.shape[:2], bool))[min(v0, v1):max(v0, v1), min(u0, u1):max(u0, u1)] = True
    return m, B, bb, ra, masks


def tinted(base, masks, tints, whole=None, night=None, glow_mats=GLOW_MATS):
    img = base.copy()
    for mat, rgb in tints.items():
        if mat in masks:
            img[masks[mat], :3] *= np.array(rgb) / 255
    if whole is not None:
        img[..., :3] *= np.array(whole) / 255
    if night is not None:
        glow = np.zeros(img.shape[:2], bool)
        for mat in glow_mats:
            if mat in masks:
                glow |= masks[mat]
        img[~glow, :3] *= np.array((0.85, 0.9, 1.0)) * night
    return img


def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(path)
    return path


def shot(m, B, bb, spec, img, out, at=(0, 0, 1.0), yaw=35, scale=2.8):
    s2.pose(m, B, spec)
    tex = save(img, out / "texture.png")
    s4.render(s4.posed_boxes(m, bb), tex, out, [s4.view("hero", at, yaw, scale=scale)])
    s2.reset(m)
    return out / "hero.png"


def lineup(e, EB, ebb, ink_img, g, GB, gbb, ghost_imgs, out):
    """The echo striking with three afterimages behind it on one atlas strip (each copy's UVs moved down 128)."""
    boxes = []
    strips = [ink_img] + ghost_imgs
    poses = ["strike", "run", "run2", "run"]
    for k, (model, bones, bb) in enumerate([(e, EB, ebb)] + [(g, GB, gbb)] * 3):
        s2.pose(model, bones, s2.ECHO_POSES[poses[k]])
        for b in s4.posed_boxes(model, bb):
            b = dict(b)
            b["corners"] = [[p[0], p[1], p[2] + k * 18] for p in b["corners"]]
            b["uv"] = {f: ({"uv": [fc["uv"][0], fc["uv"][1] + 128 * k, fc["uv"][2], fc["uv"][3] + 128 * k],
                            "texture": 0} if fc.get("texture") is not None else fc) for f, fc in b["uv"].items()}
            boxes.append(b)
        s2.reset(model)
    tex = save(np.concatenate(strips, axis=0), out / "texture.png")
    s4.render(boxes, tex, out, [s4.view("hero", (0, -1.7, 1.0), 62, dist=6, scale=5.2)])
    return out / "hero.png"


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    s4.OUT = OUT
    s4.paint_layout, s4.prop_texture = s5.paint_layout, s5.prop_texture
    neutral_painters()
    uvs = s4.template_uvs()
    steve = Path(argv[argv.index("--steve") + 1]) if "--steve" in argv else None
    stand_in = np.array(Image.open(steve).convert("RGBA"))[:64, :64].astype(float) if steve else None
    m, B, bb, base, masks = rig("occultech_doppelganger_rig", s2.build_boss, "blank", uvs, stand_in, s2.POSES,
                                ((-5, 0, -5), (5, 30, 5)))
    e, EB, ebb, ebase, emasks = rig("occultech_doppelganger_echo_rig", s2.build_echo, "ink", uvs, None,
                                    s2.ECHO_POSES, None)
    ghost_painters()
    g, GB, gbb, gbase, gmasks = rig("occultech_doppelganger_echo_ghost_rig", s2.build_echo, "ink", uvs, None,
                                    s2.ECHO_POSES, None)
    if "--server" in argv:
        for folder in s3.SERVERS:
            if folder.is_dir():
                for n in ("occultech_doppelganger_rig", "occultech_doppelganger_echo_rig",
                          "occultech_doppelganger_echo_ghost_rig"):
                    shutil.copyfile(OUT / f"{n}.bbmodel", folder / f"{n}.bbmodel")
    S, E = STATES["strand"], STATES["ink_eye"]
    cells = [
        (shot(m, B, bb, s2.POSES["descent"], tinted(base, masks, {"strand": S["calm"]}), OUT / "strand_calm",
              (0, 0, 4.4), scale=5.6), "strings: calm (the descent)"),
        (shot(m, B, bb, s2.POSES["tell"], tinted(base, masks, {"strand": S["tell"]}), OUT / "strand_tell",
              (0, 0, 1.4), scale=3.2), "strings: tell (the wrist's yank)"),
        (shot(m, B, bb, s2.POSES["death"], tinted(base, masks, {"strand": S["dying"]}), OUT / "strand_dying",
              (0, 0, 2.6), scale=4.4), "strings: dying (the haul)"),
        (shot(e, EB, ebb, s2.ECHO_POSES["run"], tinted(ebase, emasks, {"ink_eye": E["hunting"]}), OUT / "eyes_hunting"),
         "echo eyes: hunting"),
        (shot(e, EB, ebb, s2.ECHO_POSES["strike"], tinted(ebase, emasks, {"ink_eye": E["strike"]}), OUT / "eyes_strike"),
         "echo eyes: strike flare"),
    ]
    ghosts = [tinted(gbase, gmasks, {"ink_eye": E["hunting"]}, whole=STATES["ghost"][k]) for k in ("fresh", "fading", "faint")]
    cells.append((lineup(e, EB, ebb, tinted(ebase, emasks, {"ink_eye": E["hunting"]}), g, GB, gbb, ghosts,
                         OUT / "afterimages"), "the echo and its afterimages (fresh, fading, faint)"))
    a5.grid([p for p, _ in cells], [label for _, label in cells], OUT / "states.png",
            "Doppelganger, session 6: glow states and the afterimages", cols=3, tw=470, th=470)
    # readability: night (light ~4), the echo held bright, and the red hit flash
    ink_hunt = tinted(ebase, emasks, {"ink_eye": E["hunting"]})
    read = [
        (shot(e, EB, ebb, s2.ECHO_POSES["run"], tinted(ink_hunt, emasks, {}, night=NIGHT), OUT / "night_echo"),
         "echo at night, unlit"),
        (shot(e, EB, ebb, s2.ECHO_POSES["run"], tinted(ink_hunt, emasks, {}, night=BRIGHT), OUT / "night_echo_bright"),
         "echo at night, drawn full-bright"),
        (shot(m, B, bb, s2.POSES["descent"], tinted(base, masks, {"strand": S["calm"]}, night=NIGHT),
              OUT / "night_descent", (0, 0, 4.4), scale=5.6), "the descent at night"),
        (shot(m, B, bb, s2.POSES["descent"], tinted(base, masks, {"strand": S["calm"]}, night=0.8),
              OUT / "night_descent_bright", (0, 0, 4.4), scale=5.6), "the descent at night, held at light 12"),
        (shot(m, B, bb, s2.POSES["idle"], tinted(base, masks, {}, whole=DAMAGE_TINT), OUT / "hit_boss"),
         "the hit flash on the copy (if limbs take tint)"),
        (shot(m, B, bb, s2.POSES["death"], tinted(base, masks, {"strand": S["dying"]}, whole=DAMAGE_TINT),
              OUT / "hit_blank", (0, 0, 2.6), scale=4.4), "the hit flash on the porcelain"),
        (shot(g, GB, gbb, s2.ECHO_POSES["run"], tinted(gbase, gmasks, {"ink_eye": E["hunting"]}, night=BRIGHT),
              OUT / "night_ghost"), "an afterimage at night, full-bright"),
    ]
    a5.grid([p for p, _ in read], [label for _, label in read], OUT / "readability.png",
            "Doppelganger, session 6: at night and under the hit flash", cols=4, tw=400, th=400)
    for d in OUT.iterdir():
        if d.is_dir():
            tex = d / "texture.png"
            if tex.exists():
                tex.unlink()
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1:])
