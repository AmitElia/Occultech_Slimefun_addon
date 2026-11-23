"""Doppelganger: one showcase GIF of the fight, wearing a real player's skin.

The reel:
1. The arrival: the blank porcelain mannequin floats down on its strings; at touchdown they snap and the player's skin
   develops over it from the head down.
2. Idle, and a step or two of its walk.
3. A blade's strike: a string drops onto its wrist and yanks the arm up (the tell), then the slash.
4. The echo: an ink copy claws up out of the floor, runs past leaving afterimages that fade and sink, swipes, and sinks.
5. Reflection: it opens its arms and holds still, glowing.
6. Half health: flung open.
7. Death: the skin drains to porcelain and the strings haul it up.

Every frame is the shipped rigs posed from session 7's clips, in the given skin (both layers: the player-limb bones
draw the hat and jacket layers too), tinted the way the fight tints them.

Run from the repository root, after doppel_s7.py:
python tools/art/bosses/doppel_showcase.py <skin.png> <name>
"""
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import FACES, pivot_matrix  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
from bosses import doppel_s2 as s2, doppel_s3 as s3, doppel_s4 as s4, doppel_s6 as s6, doppel_s7 as s7  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402
from bosses.dread_s7 import as_tracks  # noqa: E402
from bosses.heartwood_showcase import palette  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s8_ship"
FPS = 12
WIDE = {"location": (8.5, 11.5, 5.2), "target": (0, 0.4, 2.3), "scale": 8.6, "player": False}
SKY = {"location": (9.0, 12.5, 6.4), "target": (0, 0.4, 3.4), "scale": 9.8, "player": False}
NEAR = {"location": (4.2, 6.6, 2.4), "target": (0, 0.2, 1.05), "scale": 3.5, "player": False}
# (boss clip, seconds shown, camera, echo on)
REEL = [("spawn", 5.9, SKY, False), ("idle", 1.6, NEAR, False), ("walk", 1.0, NEAR, False),
        ("strike", 1.0, NEAR, False), ("idle", 3.2, WIDE, True), ("reflection", 2.2, NEAR, False),
        ("shatter", 1.2, NEAR, False), ("death", 3.6, SKY, False)]
HOLD = 12
ECHO_FROM, ECHO_TO = np.array([62.0, 0, -26]), np.array([-62.0, 0, -26])   # it runs across in front of the boss
RISE, RUN, SINK = 0.6, 2.0, 0.6
STATE = {"spawn": "calm", "strike": "tell", "death": "dying"}


def hat_boxes():
    """The template's outer-layer cubes (hat, jacket, sleeves, trousers) per limb bone: (bone, from, to, inflate, uvs)."""
    bb = json.loads(s4.TEMPLATE.read_text(encoding="utf-8"))
    els = {e["uuid"]: e for e in bb["elements"]}
    groups = {g["uuid"]: g for g in bb.get("groups", [])}
    out = []

    def walk(node):
        name = node.get("name") or groups[node["uuid"]]["name"]
        for ch in node.get("children", []):
            if isinstance(ch, dict):
                walk(ch)
            elif els.get(ch, {}).get("name") == "hat":
                e = els[ch]
                out.append((name, e["from"], e["to"], e.get("inflate") or 0, e["origin"],
                            {f: list(e["faces"][f]["uv"]) for f in FACES}))
    for n in bb["outliner"]:
        if isinstance(n, dict):
            walk(n)
    return out


def rig(builder, kind, source, clips, uvs):
    m, B = builder()
    s3.strip_preview(m)
    for g in m.groups:
        g.visible = True
    split_long(m)
    for c in m.cubes:
        if c.mat == "drip":
            c.frm = [float(np.floor(v)) for v in c.frm]
            c.to = [float(np.ceil(v)) for v in c.to]
    _, faces_uv, _ = s4.build(m, kind, uvs, None)
    bb = s4.to_bbmodel(m, source, s6.OUT / f"{source}.png", faces_uv, None, {})
    tracks = {}
    for clip, spec in clips.items():
        tracks[clip] = s7.sample(m, B, spec[0], spec[1], spec[2], spec[3] if len(spec) > 3 else None,
                                 spec[4] if len(spec) > 4 else None, hide_in_tracks=True)
    masks = {}
    for i, c in enumerate(m.cubes):
        for f in FACES:
            uv = faces_uv.get((i, f))
            if uv and c.mat in ("strand", "ink_eye"):
                rect = tuple(int(round(x)) for x in uv)
                if rect not in masks.setdefault(c.mat, []):     # faces share patches: tint each patch once
                    masks[c.mat].append(rect)
    return m, bb, tracks, masks


def boxes_of(m, bb, tr, t, slot, place=None, hats=None):
    """The posed cubes of one model, its UVs moved to its atlas slot (128 rows each); place: a world transform."""
    mats = matrices(m, as_tracks(tr), t)
    out = []
    for i, c in enumerate(m.cubes):
        M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
        if place is not None:
            M = place @ M
        lo, hi = np.array(c.frm), np.array(c.to)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        corners = (M @ pts)[:3].T
        if corners[:, 1].max() < -100:            # hidden below the floor
            continue
        uv = {f: ({"uv": [fc["uv"][0], fc["uv"][1] + 128 * slot, fc["uv"][2], fc["uv"][3] + 128 * slot], "texture": 0}
                  if fc.get("texture") is not None else fc) for f, fc in bb["elements"][i]["faces"].items()}
        out.append({"corners": corners.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in s4.GLOWING, "uv": uv})
    if hats:
        groups = {g.name for g in m.groups}
        for bone, frm, to, inf, origin, uvs in hats:
            if bone not in groups:
                continue
            # the outer layer hides with its limb's shell: it is the skin, and the porcelain covers it
            M = mats[bone] @ pivot_matrix(origin, (0, 0, 0))
            if place is not None:
                M = place @ M
            lo, hi = np.array(frm) - inf, np.array(to) + inf
            pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
            corners = (M @ pts)[:3].T
            out.append({"corners": corners.tolist(), "from": list(lo), "to": list(hi), "glow": False,
                        "uv": {f: {"uv": [u[0], u[1] + 64 + 128 * slot, u[2], u[3] + 64 + 128 * slot], "texture": 0}
                               for f, u in uvs.items()}})
    return out


def place(at, yaw):
    a = math.radians(yaw)
    M = np.eye(4)
    M[:3, :3] = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    M[:3, 3] = at
    return M


def tinted(path, rects_tints, skin=None):
    img = np.array(Image.open(path).convert("RGBA")).astype(float)
    if skin is not None:
        img[64:128, 0:64] = skin
    for rects, rgb in rects_tints:
        for u0, v0, u1, v1 in rects:
            img[min(v0, v1):max(v0, v1), min(u0, u1):max(u0, u1), :3] *= np.array(rgb) / 255
    return img


def main(argv):
    skin = np.array(Image.open(argv[0]).convert("RGBA")).astype(float)[:64, :64]
    who = argv[1] if len(argv) > 1 else "player"
    tmp = OUT / "_showcase"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    uvs = s4.template_uvs()
    m, bb, btr, bmask = rig(s2.build_boss, "blank", "occultech_doppelganger_rig", s7.BOSS_CLIPS, uvs)
    e, ebb, etr, emask = rig(s2.build_echo, "ink", "occultech_doppelganger_echo_rig", s7.ECHO_CLIPS, uvs)
    g, gbb, gtr, gmask = rig(s2.build_echo, "ink", "occultech_doppelganger_echo_ghost_rig",
                             {k: (s7.GHOST_LEN, "hold", s7.ghost_pose(v)) for k, v in s7.GHOST_FROM.items()}, uvs)
    hats = hat_boxes()
    # one atlas strip: the boss in each string state, the echo, the ghost in its three fades
    eye = s6.STATES["ink_eye"]["hunting"]
    strips = {}
    for state, rgb in s6.STATES["strand"].items():
        strips[state] = tinted(s6.OUT / "occultech_doppelganger_rig.png", [(bmask["strand"], rgb)], skin)
    echo_img = tinted(s6.OUT / "occultech_doppelganger_echo_rig.png", [(emask["ink_eye"], eye)])
    ghosts = []
    for k in ("fresh", "fading", "faint"):
        img = tinted(s6.OUT / "occultech_doppelganger_echo_ghost_rig.png", [(gmask["ink_eye"], eye)])
        img[..., :3] *= np.array(s6.STATES["ghost"][k]) / 255
        ghosts.append(img)
    textures = {}
    for state, img in strips.items():
        textures[state] = s6.save(np.concatenate([img, echo_img] + ghosts, axis=0), tmp / f"atlas_{state}.png")

    frames = []
    for seg, (clip, dur, view, echo_on) in enumerate(REEL):
        n = int(round(dur * FPS))
        for j in range(n + (HOLD if seg == len(REEL) - 1 else 0)):
            frames.append((clip, min(j / FPS, dur), view, echo_on))

    def echo_boxes(t):
        """The echo's run across the front, and the afterimages it leaves (one every 0.3 s of its run)."""
        if t > RISE + RUN + SINK:
            return []
        d = ECHO_TO - ECHO_FROM
        yaw = math.degrees(math.atan2(-d[0], -d[2]))
        out = []
        if t < RISE:
            pos, clip, ct = ECHO_FROM, "rise", t
        elif t < RISE + RUN:
            w = (t - RISE) / RUN
            pos = ECHO_FROM + d * w
            striking = 0.9 <= t - RISE < 1.4
            clip, ct = ("strike", t - RISE - 0.9) if striking else ("run", (t - RISE) % 0.5)
        else:
            pos, clip, ct = ECHO_TO, "sink", t - RISE - RUN
        out += boxes_of(e, ebb, etr[clip], ct, 1, place(pos, yaw))
        k = 0
        while RISE + k * 0.3 < min(t, RISE + RUN):
            born = RISE + k * 0.3
            age = t - born
            if age <= s7.GHOST_LEN and k > 0:
                fade = 0 if age < 0.3 else 1 if age < 0.6 else 2
                gclip = "fade_run" if k % 2 else "fade_run2"
                out += boxes_of(g, gbb, gtr[gclip], age, 2 + fade, place(ECHO_FROM + d * ((born - RISE) / RUN), yaw))
            k += 1
        return out

    def frame(it):
        i, (clip, t, view, echo_on) = it
        boxes = boxes_of(m, bb, btr[clip], t, 0, None, hats)
        if echo_on:
            boxes += echo_boxes(t)
        tex = textures[STATE.get(clip, "calm")]
        d = tmp / f"f{i:04d}"
        d.mkdir(parents=True, exist_ok=True)
        job = d / "job.json"
        job.write_text(json.dumps({"texture": str(tex), "out": d.as_posix(), "boxes": boxes,
                                   "views": [dict(view, name="frame", res=(760, 560))], "player_at": (40, 40)}),
                       encoding="utf-8")
        r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                            str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                           capture_output=True, text=True)
        if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        return d / "frame.png"

    if "--preview" in argv:
        picks = list(enumerate(frames))[::20]
        with ThreadPoolExecutor(max_workers=6) as pool:
            paths = list(pool.map(frame, picks))
        sheet = Image.new("RGB", (380 * 6, 280 * ((len(paths) + 5) // 6)))
        for k, p in enumerate(paths):
            sheet.paste(Image.open(p).convert("RGB").resize((380, 280)), (380 * (k % 6), 280 * (k // 6)))
        sheet.save(OUT / "showcase_preview.png")
        shutil.rmtree(tmp)
        return
    with ThreadPoolExecutor(max_workers=6) as pool:
        paths = list(pool.map(frame, enumerate(frames)))
    imgs = [Image.open(p).convert("RGB").resize((640, 472), Image.LANCZOS) for p in paths]
    pal = palette(imgs)
    pimg = Image.new("P", (1, 1))
    pimg.putpalette(pal)
    q = [f.quantize(palette=pimg, dither=Image.Dither.NONE) for f in imgs]
    out = OUT / f"doppelganger_showcase_{who.lower()}.gif"
    q[0].save(out, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=False)
    shutil.rmtree(tmp)
    print("showcase:", out, len(q), "frames", round(out.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main(sys.argv[1:])
