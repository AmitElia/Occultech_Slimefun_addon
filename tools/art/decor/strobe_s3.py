"""Strobe, session 3: rig and in-game spike (plan: docs/art/decor/strobe/plan.md).

The moving head locked in session 2, rigged for BetterModel and loaded on test server b, to answer what the renders
can't:
- the beam: a soft half-clear wedge (t1) or a dithered one (t2)? Half-clear texels write depth (the boss ship
  checklist), so a crossing beam or a player behind a beam may vanish in some frames; the lamp's glass got away
  with it, a beam may not;
- does a 6-block beam stay drawn when the fixture itself is off-screen?
- do pan (yoke, about y) and tilt (head, about x) turn about the right pivots, with the beam riding along?
- the ceiling model: the same bones under a `mount` bone turned half a turn;
- colour by tint (one white beam, recoloured) and flashing by part visibility, from Mythic skills;
- how many displays one strobe costs.

Findings (2026-11-23, real client on server b; docs/art/decor/strobe/s3_rig/README.md): 6 displays a strobe; the
soft beam (t1) reads as a glowing shaft and nothing behind it was cut out, the dithered one (t2) reads as dots; tint
recolours the beam, part visibility flashes it; BetterModel turns bones about x the other way to Blockbench
(TILT_SIGN); bones under the hung model's turned `mount` follow it correctly; octagons must be one-axis turns (see
prism(): the general frame put the lens behind the beam); damaging a Mythic carrier disconnects the 26.2 client, so
the test carriers are invincible.

Bones: base, glow_screen, [mount ->] yoke -> head -> glow_lens, glow_beam. The model's origin is the block's floor
centre. The test clip `idle` (12 s) pans a full turn and swings the head over the top between 20 and 160 degrees above
the base: the beam always faces away from the surface the strobe is mounted on (the user's rule, 2026-11-23).

Writes docs/art/decor/strobe/s3_rig/ (models, atlases, a Mythic test pack) and, with `install`, copies them into
run-mythic-b. Run from the repository root: python tools/art/decor/strobe_s3.py [install]
"""
import base64
import io
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit.bbmodel import Model, _uuid, add_hitbox, FACE_UV  # noqa: E402
from bosses.dread_concepts import fbox  # noqa: E402
import strobe_s2 as s2  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s3_rig"
SERVER = ROOT / "run-mythic-b/plugins"
TEX = 256
LOOP, STEP = 12.0, 0.1
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

COLOURS = {
    "body": (34, 34, 40), "body_hi": (62, 62, 72), "trim": (96, 96, 108), "chrome": (196, 200, 208),
    "screen": (80, 220, 255), "lens": (236, 248, 255),
}
SHADE = {"up": 1.0, "down": 0.6, "north": 0.85, "south": 0.85, "east": 0.72, "west": 0.72}

FRONT = s2.DRUM_OFF + s2.DRUM_L / 2          # the drum's front, ahead of the tilt axis
LENS_Z = -(FRONT + 0.9)                       # the lens face (the beam's start), z at rest
R0 = s2.LENS_A                                # the beam's half-width at the lens
R1 = R0 + s2.BEAM_LEN * math.tan(math.radians(s2.BEAM_SPREAD))
BEAM_T = 0.02                                 # plate thickness


def prism(g, name, center, d, p, length, a, mat):
    """An octagonal bar along a world axis (d is +-X, Y or Z at rest): four boxes laid along that axis, each turned
    about it alone in 45 degree steps. One-axis turns only: the general frame (fbox) lands in gimbal lock for a bar
    along z (all four bars came out with the same turn, so the head was drawn as slabs), and BetterModel placed those
    90-degree-yaw pieces on the wrong side of the head (found in game, 2026-11-23). p is unused (kept for the calls)."""
    axis = int(np.argmax(np.abs(np.asarray(d, float))))
    s = 2 * a * math.tan(math.radians(22.5))
    for k in range(4):
        size = [0.0, 0.0, 0.0]
        size[axis] = length
        size[(axis + 1) % 3], size[(axis + 2) % 3] = 2 * a, s
        rot = [0.0, 0.0, 0.0]
        rot[axis] = 45.0 * k
        g.box(f"{name}_{k}", tuple(np.asarray(center, float)), tuple(size), mat, rotation=tuple(rot))


def build(name, ceiling=False, beam_len=s2.BEAM_LEN):
    m = Model(name)
    top = m.group("mount", (0, 8, 0), (0, 0, 180)) if ceiling else m.root
    X, Y, Z = np.eye(3)
    base = top.group("base", (0, 0, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            base.box(f"foot{sx}{sz}", (sx * 4.0, 0.2, sz * 4.0), (1.6, 0.4, 1.6), "trim")
    base.box("body", (0, 1.9, 0), (s2.BASE_W, 3.0, s2.BASE_W), "body")
    base.box("bevel", (0, 3.6, 0), (s2.BASE_W - 0.8, 0.4, s2.BASE_W - 0.8), "body_hi")
    for i in range(4):
        base.box(f"button{i}", (-1.65 + i * 1.1, 1.0, -5.05), (0.6, 0.5, 0.2), "trim")
    for sx in (-1, 1):
        base.box(f"handle{sx}", (sx * 5.05, 2.3, 0), (0.2, 0.8, 4.4), "trim")
        base.box(f"plug{sx}", (sx * 2.0, 1.6, 5.1), (1.2, 1.0, 0.3), "chrome")
    top.group("glow_screen", (0, 2.2, -5.05)).box("screen", (0, 2.2, -5.05), (3.4, 1.3, 0.2), "screen")

    yoke = top.group("yoke", (0, s2.TURRET[0], 0))
    t0, t1, ta = s2.TURRET
    prism(yoke, "turret", (0, (t0 + t1) / 2, 0), Y, X, t1 - t0, ta, "chrome")
    yoke.box("bar", (0, sum(s2.BAR) / 2, 0), (2 * s2.ARM_X + s2.ARM_W, s2.BAR[1] - s2.BAR[0], s2.ARM_D), "body_hi")
    for sx in (-1, 1):
        lo, hi = s2.BAR[0], s2.PIVOT_Y
        yoke.box(f"arm{sx}", (sx * s2.ARM_X, (lo + hi) / 2, 0), (s2.ARM_W, hi - lo, s2.ARM_D), "body_hi")
        hub = np.array([sx * s2.ARM_X, s2.PIVOT_Y, 0])
        prism(yoke, f"hub{sx}", hub, X, Z, s2.ARM_W, s2.ARM_D / 2, "body_hi")
        prism(yoke, f"knob{sx}", hub + X * sx * (s2.ARM_W / 2 + 0.3), X, Z, 0.6, 1.1, "chrome")

    pivot = np.array([0.0, s2.PIVOT_Y, 0.0])
    fwd = -Z
    head = yoke.group("head", tuple(pivot))
    prism(head, "drum", pivot + fwd * s2.DRUM_OFF, fwd, X, s2.DRUM_L, s2.DRUM_A, "body")
    for i, at in enumerate((-1.9, -1.0)):
        prism(head, f"rib{i}", pivot + fwd * at, fwd, X, 0.35, s2.DRUM_A + 0.2, "body_hi")
    back = s2.DRUM_OFF - s2.DRUM_L / 2
    prism(head, "back", pivot + fwd * (back - 0.4), fwd, X, 0.8, s2.DRUM_A - 0.6, "body_hi")
    prism(head, "bezel", pivot + fwd * (FRONT + 0.3), fwd, X, 0.7, s2.DRUM_A + 0.2, "trim")
    for sx in (-1, 1):
        g0, g1 = s2.DRUM_A, s2.ARM_X - s2.ARM_W / 2
        prism(head, f"motor{sx}", pivot + X * sx * (g0 + g1) / 2, X, Y, g1 - g0, 1.6, "trim")
    prism(head.group("glow_lens", tuple(pivot)), "lens", pivot + fwd * (FRONT + 0.75), fwd, X, 0.3, s2.LENS_A, "lens")

    beam = head.group("glow_beam", tuple(pivot))
    mid = pivot + fwd * (FRONT + 0.9 + beam_len / 2)
    beam.box("plate_h", tuple(mid), (2 * R1, BEAM_T, beam_len), "beam_h")      # flat: faces up and down
    beam.box("plate_v", tuple(mid), (BEAM_T, 2 * R1, beam_len), "beam_v")      # upright: faces east and west
    return m


# ---- the atlas ---------------------------------------------------------------------------------------------------------

SW = 4                                      # swatch size, texels
BEAM_W, BEAM_L = 32, 128                    # the wedge, texels across and along
VL = (TEX - BEAM_W, 0)                      # the wedge with its length down the rows (for up/down faces), row 0 = lens
HL = (0, TEX - BEAM_W)                      # the wedge with its length along the columns (east/west), col 0 = lens
CLEAR = (TEX - SW, TEX - SW)                # a fully clear swatch (the plates' thin sides)


def wedge(dither):
    """The beam: half-width grows from R0 to R1 along the plate; alpha falls off across (soft edge) and along (fades
    out towards the end). Rows: 0 = the lens."""
    v = (np.arange(BEAM_L) + 0.5) / BEAM_L                   # along, 0 at the lens
    u = (np.arange(BEAM_W) + 0.5) / BEAM_W * 2 - 1           # across, -1..1 of the plate's width (2 * R1)
    half = (R0 + (R1 - R0) * v) / R1
    x = np.abs(u)[None, :] / half[:, None]
    across = np.clip(1 - x * x, 0, 1) ** 1.6
    along = (1 - v) ** 1.3 * 0.75 + 0.25 * (1 - v) ** 4
    a = (across * along[:, None] * 170)                        # at most 170: the core near the lens
    img = np.zeros((BEAM_L, BEAM_W, 4), np.uint8)
    img[..., :3] = 255
    if dither:
        yy, xx = np.mgrid[0:BEAM_L, 0:BEAM_W]
        img[..., 3] = np.where(BAYER[yy % 4, xx % 4] < a / 255 * 1.3, 255, 0)
    else:
        img[..., 3] = a.astype(np.uint8)
    return img


def atlas(dither):
    img = np.zeros((TEX, TEX, 4), np.uint8)
    swatches = {}
    for i, (mat, col) in enumerate(COLOURS.items()):
        for j, f in enumerate(SHADE):
            x, y = j * SW, i * SW
            img[y:y + SW, x:x + SW, :3] = (np.array(col) * SHADE[f]).astype(np.uint8)
            img[y:y + SW, x:x + SW, 3] = 255
            swatches[(mat, f)] = (x, y, x + SW, y + SW)
    w = wedge(dither)
    img[VL[1]:VL[1] + BEAM_L, VL[0]:VL[0] + BEAM_W] = w
    img[HL[1]:HL[1] + BEAM_W, HL[0]:HL[0] + BEAM_L] = np.transpose(w, (1, 0, 2))
    return Image.fromarray(img, "RGBA"), swatches


def beam_uv(face, mat):
    """The wedge, laid so the lens end sits at the lens on every face (bosskit FACE_UV: which way u and v run)."""
    clear = [CLEAR[0], CLEAR[1], CLEAR[0] + SW, CLEAR[1] + SW]
    axis_u, sign_u, axis_v, sign_v = FACE_UV[face]
    if mat == "beam_h" and face in ("up", "down"):           # length along z = the face's v; lens at max z
        x0, y0 = VL
        lens_first = sign_v < 0                              # v grows towards -z: v0 is at max z, the lens
        return [x0, y0, x0 + BEAM_W, y0 + BEAM_L] if lens_first else [x0, y0 + BEAM_L, x0 + BEAM_W, y0]
    if mat == "beam_v" and face in ("east", "west"):         # length along z = the face's u
        x0, y0 = HL
        lens_first = sign_u < 0
        return [x0, y0, x0 + BEAM_L, y0 + BEAM_W] if lens_first else [x0 + BEAM_L, y0, x0, y0 + BEAM_W]
    return clear


def to_bb(m, name, img, swatches):
    bb = m.to_bbmodel(texture_size=(TEX, TEX))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    bb["textures"] = [{
        "name": f"{name}.png", "relative_path": f"{name}.png", "folder": "", "namespace": "", "id": "0",
        "group": "", "scope": 0, "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
        "use_as_default": False, "layers_enabled": False, "sync_to_project": "", "file_format": "png",
        "render_mode": "default", "render_sides": "auto", "wrap_mode": "limited", "pbr_channel": "color", "fps": 7,
        "force_translucent": False, "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
        "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": _uuid(f"{name}/texture"),
        "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}]
    for ci, el in enumerate(bb["elements"]):
        mat = m.cubes[ci].mat
        el["faces"] = {f: {"uv": beam_uv(f, mat) if mat.startswith("beam") else list(swatches[(mat, f)]),
                           "texture": 0} for f in FACE_UV}
    body = [c for c in m.cubes if not c.mat.startswith("beam")]
    pts = np.vstack([c.corners() for c in body])
    lo, hi = pts.min(0), pts.max(0)
    add_hitbox(bb, (float(lo[0]), float(lo[1]), float(lo[2])), (float(hi[0]), float(hi[1]), float(hi[2])))
    bb["name"] = bb["model_identifier"] = name
    bb["animations"] = [held(name) if name.startswith("strobe_diag") else clip(name)]
    return bb


TILT_MIN, TILT_MAX = 20.0, 160.0             # degrees above the base plane: the beam always faces away from the
                                              # surface it's mounted on (up from a floor, down from a ceiling)


def pose(t):
    """The test sweep: a full pan in LOOP; the tilt swings over the top, from 20 degrees above the base on the front
    to 20 degrees above it at the back, never towards the floor (or, hung, the ceiling) it's mounted on."""
    pan = 360 * t / LOOP
    mid, amp = (TILT_MIN + TILT_MAX) / 2, (TILT_MAX - TILT_MIN) / 2
    tilt = mid - amp * math.cos(2 * math.pi * t / 6)
    return pan, tilt


TILT_SIGN = -1                                # BetterModel turns a bone about x the other way to Blockbench: a
                                              # positive key tilts the lens DOWN (checked in game with a held +45 key,
                                              # lens and beam agreeing, 2026-11-23). Bones under the hung model's
                                              # turned `mount` follow it correctly; no special case there.


def held(name):
    """Diagnostic: the head held at a raw +45 degree key about x (no TILT_SIGN), the yoke still."""
    animators = {_uuid(f"{name}/group/head"): {"name": "head", "type": "bone", "keyframes": [
        {"channel": "rotation", "data_points": [{"x": "45", "y": "0", "z": "0"}], "time": t, "color": -1,
         "interpolation": "linear", "uuid": _uuid(f"{name}/held/{t}")} for t in (0.0, 1.0)]}}
    return {"uuid": _uuid(f"{name}/anim/idle"), "name": "idle", "loop": "loop", "override": False, "length": 1.0,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": animators}


def clip(name):
    """The idle clip: the same keys for the floor and the hung model."""
    frames = {"yoke": [], "head": []}
    for i in range(int(round(LOOP / STEP)) + 1):
        t = round(i * STEP, 4)
        pan, tilt = pose(t)                                  # pan ends at 360 and the nod's period divides LOOP
        frames["yoke"].append((t, (0, -pan, 0)))
        frames["head"].append((t, (TILT_SIGN * tilt, 0, 0)))
    animators = {}
    for bone, ks in frames.items():
        animators[_uuid(f"{name}/group/{bone}")] = {"name": bone, "type": "bone", "keyframes": [
            {"channel": "rotation", "data_points": [{"x": str(round(v[0], 3)), "y": str(round(v[1], 3)),
                                                     "z": str(round(v[2], 3))}],
             "time": t, "color": -1, "interpolation": "linear", "uuid": _uuid(f"{name}/idle/{bone}/{t}")}
            for t, v in ks]}
    return {"uuid": _uuid(f"{name}/anim/idle"), "name": "idle", "loop": "loop", "override": False, "length": LOOP,
            "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "", "start_delay": "",
            "loop_delay": "", "animators": animators}


# ---- the Mythic test pack ------------------------------------------------------------------------------------------------

def mythic(names):
    mobs, skills = [], []
    for n in names:
        M = n.upper()
        # hung carriers are chickens (0.7 tall): a cow's head sits inside the ceiling and suffocates; any damage to a
        # carrier sends a health update the 26.2 client applies to one of BetterModel's displays and disconnects. Not
        # invincible: Invincible stops the right-click AND /kill reaching it (old test mobs piled up, 2026-11-23)
        mobs.append(f"""{M}:
  Type: {'CHICKEN' if n.endswith('_ceiling') else 'COW'}
  Display: '&bStrobe ({n})'
  Health: 20
  Options:
    NoAI: true
    Invincible: false
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
    KnockbackResistance: 1
  Skills:
  - skill{{s={M}_PLACE}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad
  - skill{{s={M}_DEMO}} @self ~onInteract
  - skill{{s={M}_HURT}} @trigger ~onDamaged
""")
        flashes = "\n".join(f"  - partvisibility{{m={n};p=glow_beam;visible={'false' if i % 2 == 0 else 'true'}}} @self\n"
                            f"  - partvisibility{{m={n};p=glow_lens;visible={'false' if i % 2 == 0 else 'true'}}} @self\n"
                            f"  - delay {3 if i % 2 == 0 else 4}" for i in range(12))
        tints = "\n".join(f"  - tint{{m={n};p=glow_beam;color={c}}} @self\n  - tint{{m={n};p=glow_lens;color={c}}} @self\n"
                          f"  - delay 40" for c in ("FF3030", "30FF60", "3060FF", "FF40FF", "FFB030"))
        skills.append(f"""{M}_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s={M}_SETUP}}
{M}_SETUP:
  Skills:
  - model{{m={n};st=false}} @self
{M}_DEMO:
  Cooldown: 12
  Skills:
  - cancelevent
{tints}
  - tint{{m={n};p=glow_beam;color=FFFFFF}} @self
  - tint{{m={n};p=glow_lens;color=FFFFFF}} @self
{flashes}
  - partvisibility{{m={n};p=glow_beam;visible=true}} @self
  - partvisibility{{m={n};p=glow_lens;visible=true}} @self
{M}_HURT:
  Skills:
  - cancelevent
  - remove @self
""")
    # a flasher: strobe_t1 with its beam and lens blinking for good (4 ticks dark, 3 lit: 2.9 flashes a second)
    mobs.append("""STROBE_FLASHER:
  Type: COW
  Display: '&bStrobe (flasher)'
  Health: 20
  Options:
    NoAI: true
    Invincible: false
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
  Skills:
  - skill{s=STROBE_T1_PLACE} @self ~onSpawn
  - skill{s=STROBE_T1_SETUP} @self ~onLoad
  - skill{s=STROBE_FLASH} @self ~onTimer:7
""")
    skills.append("""STROBE_FLASH:
  Skills:
  - partvisibility{m=strobe_t1;p=glow_beam;visible=false} @self
  - partvisibility{m=strobe_t1;p=glow_lens;visible=false} @self
  - delay 4
  - partvisibility{m=strobe_t1;p=glow_beam;visible=true} @self
  - partvisibility{m=strobe_t1;p=glow_lens;visible=true} @self
""")
    return "\n".join(mobs), "\n".join(skills)


def main(args):
    for sub in ("models", "MythicMobs"):                 # only this script's outputs: the in-game shots stay
        if (OUT / sub).exists():
            shutil.rmtree(OUT / sub)
    (OUT / "models").mkdir(parents=True)
    names = []
    for tag, dither in (("t1", False), ("t2", True)):
        img, swatches = atlas(dither)
        img.save(OUT / f"strobe_{tag}_atlas.png")
        for ceiling in (False, True):
            name = f"strobe_{tag}" + ("_ceiling" if ceiling else "")
            m = build(name, ceiling)
            bb = to_bb(m, name, img, swatches)
            (OUT / "models" / f"{name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n",
                                                            encoding="utf-8")
            names.append(name)
        if tag == "t1":                                  # diagnostics: the full beam and a short one (inside the
            for diag, length in (("strobe_diag_long", s2.BEAM_LEN), ("strobe_diag_short", 12.0)):  # item-model limit)
                bb = to_bb(build(diag, False, length), diag, img, swatches)
                (OUT / "models" / f"{diag}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n",
                                                                encoding="utf-8")
                names.append(diag)
    alpha = np.array(atlas(False)[0])[..., 3]
    print("cubes", len(build("x").cubes), "bones", [g.name for g in build("x", True).groups],
          "half-clear texels in t1", int(((alpha > 0) & (alpha < 255)).sum()),
          "in t2", int(((np.array(atlas(True)[0])[..., 3] > 0) & (np.array(atlas(True)[0])[..., 3] < 255)).sum()))
    mobs, skills = mythic(names)
    pack = OUT / "MythicMobs/Packs/StrobeTest"
    (pack / "Mobs").mkdir(parents=True)
    (pack / "Skills").mkdir(parents=True)
    (pack / "packinfo.yml").write_text("Name: StrobeTest\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
    (pack / "Mobs/StrobeTest.yml").write_text(mobs, encoding="utf-8")
    (pack / "Skills/StrobeTest.yml").write_text(skills, encoding="utf-8")
    if "install" in args:
        for f in (OUT / "models").iterdir():
            shutil.copy(f, SERVER / "BetterModel/models" / f.name)
        dst = SERVER / "MythicMobs/Packs/StrobeTest"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(pack, dst)
        print("installed into", SERVER)


if __name__ == "__main__":
    main(sys.argv[1:])
