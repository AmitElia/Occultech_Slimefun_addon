"""Doppelganger, session 4: UV and material blocking (plan: docs/art/bosses/doppelganger/overhaul/plan.md).

Each of the three rigs gets one 128 x 128 atlas:
- **(0, 0)-(64, 64), the skin layout.** The blank shells (boss), the ink body (echo) and the glass shells
  (reflection) are painted in vanilla's 64 x 64 player-skin layout. Every face takes the UV of the matching face in
  BetterModel's player template (`players/steve.bbmodel`), so their pixels are exactly the copied skin's size: 16
  pixels per 15 units, the way vanilla's hat layer sits on a player. This is the one deliberate exception to one
  texel per unit; the props below keep one texel per unit.
- **(0, 64)-(64, 128), left clear** in the shipped atlas: the player-limb bones' own cubes map there. In game those
  bones draw the copied player's skin instead. The renders put vanilla's Steve there (render-only, from the client jar
  given as `--steve <png>`), standing in for whoever is copied.
- **(64, 0)-(128, 128), the props** at one texel per unit: the strings (solid below, dashing out to nothing above),
  the shards (irregular glass, dithered), the echo's eyes, tatters and drips.

Every texel is fully clear or fully opaque (no half-clear texels: they flicker in game).

2026-11-21: no glass or mirror anywhere. The boss's shell of shards and the reflections' mirror fragments were removed
at the user's request; a reflection is just the owner's skin.

Run from the repository root: python tools/art/bosses/doppel_s4.py [--server]
"""
import base64
import json
import math
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import FACES, _uuid, add_hitbox, pivot_matrix  # noqa: E402
from bosses import archevoker_s3 as a3, volley_crone_s4 as v4  # noqa: E402
from bosses import doppel_s2 as s2, doppel_s3 as s3  # noqa: E402
from bosses.dread_s3 import split_long  # noqa: E402

OUT = ROOT / "docs/art/bosses/doppelganger/overhaul/s4_uv"
TEMPLATE = ROOT / "run-mythic-b/plugins/BetterModel/players/steve.bbmodel"
BM_JAR = ROOT / "run-mythic-b/plugins/bettermodel-3.5.0-paper.jar"
SIZE = 128
PROPS_X = 64
ZONES = {
    "blank": (150, 146, 162), "blank_face": (196, 192, 204), "blank_seam": (98, 92, 112),
    "ink": (30, 24, 40), "ink_hi": (52, 40, 70), "ink_eye": (204, 120, 255), "ink_tatter": (44, 32, 62),
    "drip": (14, 10, 20),
    "glass": (206, 236, 246), "glass_rim": (240, 252, 255),
    "strand": (236, 220, 255), "shard": (184, 202, 218),
}
GLOWING = ("strand", "ink_eye")
NEIGHBOURS = [("blank", "blank_face"), ("blank", "blank_seam"), ("ink", "ink_tatter"), ("ink", "ink_hi"),
              ("ink", "drip")]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


# ==== the player template's UVs ========================================================================================

def template_uvs():
    """Bone (template name) -> {face: [u0, v0, u1, v1]} of its skin cube, in the 64 x 64 skin layout."""
    bb = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    els = {e["uuid"]: e for e in bb["elements"]}
    groups = {g["uuid"]: g for g in bb.get("groups", [])}
    out = {}

    def walk(node):
        name = node.get("name") or groups[node["uuid"]]["name"]
        for ch in node.get("children", []):
            if isinstance(ch, dict):
                walk(ch)
            elif els.get(ch, {}).get("name") == "skin":
                out[name] = {f: list(els[ch]["faces"][f]["uv"]) for f in FACES}
    for n in bb["outliner"]:
        if isinstance(n, dict):
            walk(n)
    return out


def limb_of(cube):
    """The template bone a cube's skin-layout UVs come from (its own limb bone, or the limb its shell wraps)."""
    g = cube.group
    while g is not None:
        if g.name in s2.SHORT:
            return g.name
        for full, short in s2.SHORT.items():
            if g.name in (short, f"blank_{short}", f"glass_{short}") or (short == "head" and g.name == "hi_head"):
                return full
        g = g.parent
    return None


# ==== painting =========================================================================================================

def fill(a, rect, rgb, alpha=255):
    u0, v0, u1, v1 = (int(round(x)) for x in rect)
    a[min(v0, v1):max(v0, v1), min(u0, u1):max(u0, u1)] = (*rgb, alpha)


def dither(a, rect, rgb, density, rim=None):
    """Glass: opaque texels on a Bayer threshold (density of them), clear between; an opaque rim round the face."""
    u0, v0, u1, v1 = (int(round(x)) for x in rect)
    u0, u1, v0, v1 = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
    for v in range(v0, v1):
        for u in range(u0, u1):
            edge = rim and (u in (u0, u1 - 1) or v in (v0, v1 - 1))
            if edge:
                a[v, u] = (*rim, 255)
            elif BAYER[v % 4, u % 4] < density:
                a[v, u] = (*rgb, 255)


def paint_layout(kind, uvs):
    """The 64 x 64 skin-layout region for one rig."""
    a = np.zeros((64, 64, 4), np.uint8)
    for bone, faces in uvs.items():
        for f, rect in faces.items():
            if kind == "blank":
                fill(a, rect, ZONES["blank"])
                if bone == "h_ph_head" and f == "north":     # the smooth, lighter face of an artist's mannequin
                    u0, v0, u1, v1 = (int(round(x)) for x in rect)
                    fill(a, (u0 + 1, v0 + 1, u1 - 1, v1 - 1), ZONES["blank_face"])
                if bone in ("prfa_right_forearm", "plfa_left_forearm", "prfl_right_foreleg", "plfl_left_foreleg") \
                        and f not in ("up", "down"):            # the joint: a seam at the top of each lower limb
                    u0, v0, u1, v1 = (int(round(x)) for x in rect)
                    fill(a, (u0, v0, u1, v0 + 1), ZONES["blank_seam"])
            elif kind == "ink":
                fill(a, rect, ZONES["ink"])
                if f == "up" or (bone == "h_ph_head" and f != "down"):
                    u0, v0, u1, v1 = (int(round(x)) for x in rect)
                    fill(a, (u0, v0, u1, v0 + 1), ZONES["ink_hi"])   # a faint top light, so the form reads
            elif kind == "glass":
                pass                                # a reflection has no shell now: its mirror shards are props
    return a


def strand_texture(w, h, upper):
    """A string face, 1 texel wide: solid in the lower piece; the upper piece dashes out toward its top."""
    a = np.zeros((h, w, 4), np.uint8)
    for v in range(h):
        t = 1 - v / max(h - 1, 1)               # 0 at the bottom of the face, 1 at its top
        on = True
        if upper:
            period = 3 + int(round(t * 9))      # dashes 2 long, gaps growing from 1 to 10
            on = (v % period) < 2 and t < 0.94
        if on:
            a[v, :] = (*ZONES["strand"], 255)
    return a


def shard_outline(w, h, seed):
    """A fragment cut from a mirror, drawn by pixel-art rules so it stays crisp at one texel per unit: the plate with
    two or three corners broken off along clean 45-degree or 1:2 steps. Returns 1 inside, 0 outside (clear)."""
    rng = np.random.default_rng(seed)
    mask = np.ones((h, w), np.uint8)
    corners = [(0, 0), (1, 0), (0, 1), (1, 1)]
    rng.shuffle(corners)
    for cx, cy in corners[:2 + seed % 2]:
        size = int(rng.integers(3, max(4, min(w, h) - 2)))
        steep = rng.random() < 0.5                 # 1:2 steps (two rows per column) or 45 degrees
        for v in range(h):
            for u in range(w):
                du = u if cx == 0 else w - 1 - u
                dv = v if cy == 0 else h - 1 - v
                if (du * 2 + dv if steep else du + dv) < size:
                    mask[v, u] = 0
    return mask


def mirror_texture(w, h, seed, back, flip=None):
    """A mirror fragment. The front: two tones of reflected sky split on a 45-degree line by one bright texel line, a
    dark outline and a light bevel just inside its top and left. The back: the mirror's dark backing. The back is the
    front flipped, so both faces of the one plane line up."""
    mask = shard_outline(w, h, seed)
    inside = lambda u, v: 0 <= u < w and 0 <= v < h and mask[v, u]  # noqa: E731
    split = int((w + h) * (0.4 + (seed % 3) * 0.08))
    a = np.zeros((h, w, 4), np.uint8)
    for v in range(h):
        for u in range(w):
            if not mask[v, u]:
                continue
            edge = not all(inside(u + du, v + dv) for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if back:
                col = (38, 36, 44) if edge else (64, 60, 70)
            elif edge:
                col = (46, 52, 68)
            elif not inside(u, v - 2) or not inside(u - 2, v):
                col = (230, 240, 250)             # the bevel catching the light
            elif u + v == split:
                col = (238, 246, 252)
            elif u + v < split:
                col = (178, 196, 214)
            else:
                col = (116, 132, 158)
            a[v, u] = (*col, 255)
    return a[:, ::-1].copy() if (back if flip is None else flip) else a


LOWER_PIECES = ("pw_waist", "phip_hip", "prfa_right_forearm", "plfa_left_forearm", "prfl_right_foreleg",
                "plfl_left_foreleg")


def glass_face(a, rect, bone, face):
    """The reflection's glass skin over the owner's own skin: clear, except a light bevel along each limb's top and
    left edges (only the upper piece of a split limb gets the top line, so the joints stay clean) and a short glint
    on the face and the chest. It reads as a glass statue of you, not as splatter."""
    u0, v0, u1, v1 = (int(round(x)) for x in rect)
    u0, u1, v0, v1 = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
    w, h = u1 - u0, v1 - v0
    if w < 1 or h < 1:
        return
    lit = (*ZONES["glass_rim"], 255)
    if face in ("up", "down"):
        return
    if bone not in LOWER_PIECES:
        a[v0, u0:u1] = lit
    a[v0:v1, u0] = lit
    if face == "north" and bone in ("h_ph_head", "pc_chest"):
        for k in range(3):
            if 1 + k < w and 2 + k < h:
                a[v0 + 3 - k if bone == "h_ph_head" else v0 + 2 + k, u0 + 1 + k] = lit


def prop_texture(cube, face, w, h):
    if cube.mat == "strand":
        return strand_texture(w, h, upper=cube.name.endswith("_p1"))
    if cube.mat == "shard":
        # the boss's shell shows its dark backing inward; a reflection's fragments are silver on both sides
        shell = cube.group.parent is not None and cube.group.parent.name == "doppelganger"
        return mirror_texture(w, h, int(cube.group.name.split("_")[1]) * 31 + 7, back=(face == "north" and shell),
                              flip=(face == "north"))
    a = np.zeros((h, w, 4), np.uint8)
    a[...] = (*ZONES[cube.mat], 255)
    if cube.mat == "ink_tatter":                # ragged: the lower texels thin out
        for v in range(h):
            for u in range(w):
                if v > h * 0.55 and (u + v) % 3 == 0:
                    a[v, u] = 0
    return a


# ==== the atlas and UVs ================================================================================================

def layout_kind(model_name):
    return "ink" if model_name.endswith("_echo") else "glass" if model_name.endswith("_reflection") else "blank"


def build(m, kind, uvs, stand_in):
    """The atlas and every cube face's UV."""
    atlas = np.zeros((SIZE, SIZE, 4), np.uint8)
    atlas[0:64, 0:64] = paint_layout(kind, uvs)
    if stand_in is not None and kind != "ink":
        atlas[64:128, 0:64] = stand_in
    faces_uv, wanted = {}, {}
    for i, c in enumerate(m.cubes):
        limb = limb_of(c)
        layout = (c.name == "skin" or c.mat in ("blank", "glass")) and limb in uvs
        for f in FACES:
            w, h = v4.face_size(c, f)
            if not w or not h:
                faces_uv[(i, f)] = None
                continue
            if layout:
                u0, v0, u1, v1 = uvs[limb][f]
                if c.name == "skin" and kind != "ink":
                    v0, v1 = v0 + 64, v1 + 64          # the stand-in skin under the limb bones
                faces_uv[(i, f)] = [u0, v0, u1, v1]
                continue
            w, h = int(round(w)), int(round(h))
            # faces that look the same share one patch: a string piece's faces, a shard's side, every rim
            if c.mat == "strand":
                share = ("strand", c.name.endswith("_p1"), w, h)
            elif c.mat == "shard":
                share = ("shard", c.group.name, f, w, h)
            else:
                share = (c.mat, w, h, c.name if c.mat == "ink_tatter" else "")
            wanted.setdefault(share, (c, f, w, h, []))[4].append((i, f))
    shelf_x, shelf_y, shelf_h = PROPS_X, 0, 0
    for share, (c, f, w, h, users) in sorted(wanted.items(), key=lambda kv: (-kv[1][3], -kv[1][2])):
        if shelf_x + w > SIZE:
            shelf_x, shelf_y, shelf_h = PROPS_X, shelf_y + shelf_h + 1, 0
        assert shelf_y + h <= SIZE, "props overflow the atlas"
        atlas[shelf_y:shelf_y + h, shelf_x:shelf_x + w] = prop_texture(c, f, w, h)
        for key in users:
            faces_uv[key] = [shelf_x, shelf_y, shelf_x + w, shelf_y + h]
        shelf_x += w + 1
        shelf_h = max(shelf_h, h)
    return Image.fromarray(atlas, "RGBA"), faces_uv, shelf_y + shelf_h


def to_bbmodel(m, name, atlas_path, faces_uv, hitbox, table):
    texture = {"name": atlas_path.name, "path": "", "folder": "", "namespace": "", "id": "0", "group": "",
               "width": SIZE, "height": SIZE, "uv_width": SIZE, "uv_height": SIZE, "particle": False,
               "use_as_default": True, "layers_enabled": False, "render_mode": "default", "render_sides": "auto",
               "frame_time": 1, "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False,
               "visible": True, "internal": True, "saved": False, "uuid": _uuid(name + "/atlas"),
               "source": "data:image/png;base64," + base64.b64encode(atlas_path.read_bytes()).decode()}
    m.name = name
    bb = m.to_bbmodel(texture_size=(SIZE, SIZE), textures=(texture,))
    for i, el in enumerate(bb["elements"]):
        for f in FACES:
            uv = faces_uv[(i, f)]
            el["faces"][f] = {"uv": uv, "texture": 0} if uv else {"uv": [0, 0, 0, 0], "texture": None}
        if m.cubes[i].mat in GLOWING:
            el["light_emission"] = 15
    if hitbox:
        add_hitbox(bb, *hitbox)
    bb["animations"] = [{"uuid": _uuid(f"{name}/anim/{k}"), "name": k, "loop": "hold", "override": False,
                         "length": 0.5, "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "",
                         "start_delay": "", "loop_delay": "", "animators": a3.keyframes(m, rot, pos)}
                        for k, (rot, pos) in table.items()]
    return bb


# ==== renders ==========================================================================================================

def posed_boxes(m, bb):
    out = []
    for i, c in enumerate(m.cubes):
        g = c.group
        if not all(getattr(x, "shown", True) for x in [g] + s2._ancestors(g)):
            continue
        M = s2.world(g) @ pivot_matrix(c.origin, c.rotation)
        lo, hi = np.array(c.frm, float), np.array(c.to, float)
        pts = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        out.append({"corners": (M @ pts)[:3].T.tolist(), "from": c.frm, "to": c.to, "glow": c.mat in GLOWING,
                    "uv": bb["elements"][i]["faces"]})
    return out


def render(boxes, atlas_path, out, views):
    out.mkdir(parents=True, exist_ok=True)
    job = out / "render_job.json"
    job.write_text(json.dumps({"texture": str(atlas_path), "out": out.as_posix(), "boxes": boxes, "views": views,
                               "player_at": (40, 40)}), encoding="utf-8")
    r = subprocess.run([str(v4.BLENDER), "-b", "--factory-startup", "--python",
                        str(ROOT / "tools/art/bosskit/blender_texture_render.py"), "--", str(job)],
                       capture_output=True, text=True)
    if r.returncode or "TEXTURED_RENDER_DONE" not in r.stdout:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    job.unlink()


def view(name, at_blocks, yaw, dist=4.0, scale=2.6, up=0.25):
    tx, ty, tz = at_blocks
    a = math.radians(yaw)
    return {"name": name, "location": (tx + math.sin(a) * dist, ty + math.cos(a) * dist, tz + up),
            "target": (tx, ty, tz), "scale": scale, "player": False, "res": (800, 800)}


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    uvs = template_uvs()
    steve = Path(argv[argv.index("--steve") + 1]) if "--steve" in argv else None
    stand_in = np.array(Image.open(steve).convert("RGBA"))[:64, :64] if steve else None
    tmp = OUT / "_render"
    rigs = [("occultech_doppelganger_rig", s2.build_boss, s2.POSES, ((-5, 0, -5), (5, 30, 5))),
            ("occultech_doppelganger_echo_rig", s2.build_echo, s2.ECHO_POSES, None),
            ("occultech_doppelganger_reflection_rig", s2.build_reflection, {"idle": {}}, None)]
    report, renders = {}, []
    for name, builder, poses, hitbox in rigs:
        m, B = builder()
        s3.strip_preview(m)
        for g in m.groups:
            g.visible = True
        split_long(m)
        for c in m.cubes:                      # whole texels for the props (the drips' odd lengths)
            if c.mat == "drip":
                c.frm = [float(np.floor(v)) for v in c.frm]
                c.to = [float(np.ceil(v)) for v in c.to]
        kind = layout_kind(m.name)
        atlas, faces_uv, used = build(m, kind, uvs, None)
        apath = OUT / f"{name}.png"
        atlas.save(apath)
        # the render atlas: the stand-in skin under the limb bones (never shipped)
        tmp.mkdir(exist_ok=True)
        ra = np.array(atlas)
        if stand_in is not None and kind != "ink":
            ra[64:128, 0:64] = stand_in
        rpath = tmp / f"{name}.png"
        Image.fromarray(ra, "RGBA").save(rpath)
        gpath = tmp / f"{name}_grey.png"
        g = ra.copy()
        lum = (g[..., :3] @ (0.2126, 0.7152, 0.0722)).astype(np.uint8)
        g[..., 0] = g[..., 1] = g[..., 2] = lum
        Image.fromarray(g, "RGBA").save(gpath)
        table = s3.pose_table(m, B, poses)
        bb = to_bbmodel(m, name, apath, faces_uv, hitbox, table)
        bpath = OUT / f"{name}.bbmodel"
        bpath.write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
        if "--server" in argv:
            for folder in s3.SERVERS:
                if folder.is_dir():
                    shutil.copyfile(bpath, folder / bpath.name)
        alpha = np.array(atlas)[..., 3]
        report[name] = {"cubes": len(m.cubes), "atlas": [SIZE, SIZE], "prop_rows_used": used,
                        "half_clear_texels": int(((alpha > 0) & (alpha < 255)).sum()),
                        "layout": kind}
        # renders: the moments that show each material
        keys = {"occultech_doppelganger_rig": ["descent", "touchdown", "idle", "reflection", "death"],
                "occultech_doppelganger_echo_rig": ["run", "strike"],
                "occultech_doppelganger_reflection_rig": ["idle"]}[name]
        for key in keys:
            s2.pose(m, B, poses[key])
            h = {"descent": 4.4, "death": 2.6}.get(key, 1.0)
            sc = {"descent": 5.6, "touchdown": 3.4, "death": 4.4, "reflection": 3.2}.get(key, 2.6)
            vs = [view(vname, (0, 0, h), yaw, scale=sc) for vname, yaw in (("hero", 35), ("front", 0))]
            renders.append((posed_boxes(m, bb), rpath, OUT / "colour" / f"{name}_{key}", vs))
            renders.append((posed_boxes(m, bb), gpath, OUT / "grey" / f"{name}_{key}", vs))
        s2.reset(m)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda j: render(*j), renders))
    close = [f"{a}/{b}: {abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])):.0f}" for a, b in NEIGHBOURS
             if abs(v4.luminance(ZONES[a]) - v4.luminance(ZONES[b])) < 12]
    report["neighbours_too_close_in_value"] = close
    report["zones"] = {z: [list(v), round(v4.luminance(v))] for z, v in ZONES.items()}
    (OUT / "uv_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sheets()
    shutil.rmtree(tmp)
    print(json.dumps({k: v for k, v in report.items() if k != "zones"}, indent=1))


TILES = [("occultech_doppelganger_rig_descent", "descent: the blank figure on its strings"),
         ("occultech_doppelganger_rig_touchdown", "touchdown: the skin develops (stand-in skin)"),
         ("occultech_doppelganger_rig_idle", "idle: the copied skin (stand-in)"),
         ("occultech_doppelganger_rig_reflection", "reflection: no shell now"),
         ("occultech_doppelganger_rig_death", "death: blank again, strings back"),
         ("occultech_doppelganger_echo_rig_run", "the echo: ink, violet eyes"),
         ("occultech_doppelganger_echo_rig_strike", "the echo striking"),
         ("occultech_doppelganger_reflection_rig_idle", "a reflection: your skin")]


def sheets():
    tw, th, pad, top = 300, 300, 10, 56
    for folder, label in (("colour", "colour"), ("grey", "value (grey)")):
        img = Image.new("RGB", (pad + 4 * (tw + pad), top + 4 * (th + 28 + pad)), sheet.BG)
        dr = ImageDraw.Draw(img)
        dr.text((pad, 12), f"Doppelganger, session 4: UV and material zones, {label}", font=sheet._font(24),
                fill=sheet.INK)
        for i, (key, cap) in enumerate(TILES):
            for r, vname in enumerate(("hero", "front")):
                col, row = i % 4, (i // 4) * 2 + r
                x, y = pad + col * (tw + pad), top + row * (th + 28 + pad)
                img.paste(sheet._tile(OUT / folder / key / f"{vname}.png", tw, th), (x, y))
                dr.text((x, y + th + 4), cap[:40] if r == 0 else "front", font=sheet._font(14), fill=sheet.DIM)
        img.save(OUT / f"sheet_{folder}.png")
    # the atlases, enlarged
    names = [n for n, _ in (("occultech_doppelganger_rig", 0), ("occultech_doppelganger_echo_rig", 0),
                            ("occultech_doppelganger_reflection_rig", 0))]
    img = Image.new("RGB", (pad + 3 * (512 + pad), top + 512 + 40), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Doppelganger, session 4: the three atlases (128 x 128, shown 4x)", font=sheet._font(24),
            fill=sheet.INK)
    for i, n in enumerate(names):
        a = Image.open(OUT / f"{n}.png")
        bg = Image.new("RGBA", a.size, (60, 64, 72, 255))
        bg.alpha_composite(a)
        img.paste(bg.convert("RGB").resize((512, 512), Image.NEAREST), (pad + i * (512 + pad), top))
        dr.text((pad + i * (512 + pad), top + 518), n.replace("occultech_", ""), font=sheet._font(16), fill=sheet.DIM)
    img.save(OUT / "atlases.png")


if __name__ == "__main__":
    main(sys.argv[1:])
