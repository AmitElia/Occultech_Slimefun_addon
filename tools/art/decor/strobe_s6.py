"""Strobe, session 6: variants (plan: docs/art/decor/strobe/plan.md).

The user's direction (2026-11-23): the variants are different coloured LIGHTS, one casing. Session 5 painted the
light parts (lens, beam, glare) white and grey, so every variant is the same two models (floor, hung) with the light
tinted:
- the colours: session 5's lighter set (a tint can only darken the white beam), all readable at night;
- `party`: one more variant that changes colour as it plays (its timing is session 7's);
- off: no second model (the lava lamp needed one because its wax glowed by its bones). The beam bone (beam + glare)
  is hidden, and the lens is tinted to dark glass.

In the block code (session 8) that's Prop.tint(rgb, "lens", "beam") and Prop.hide/show("beam"), which BetterModelVisuals
already has (TrackerUpdateAction.tint / togglePart).

Writes docs/art/decor/strobe/s6_variants/ (the lineup renders). With `install`, writes a Mythic pack into run-mythic-b
with one test mob per variant on the session 5 model `strobe_paint`.
Run from the repository root: python tools/art/decor/strobe_s6.py [install]
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit import sheet  # noqa: E402
from bosses import volley_crone_s4 as v4  # noqa: E402
import strobe_s3 as s3  # noqa: E402
import strobe_s4 as s4  # noqa: E402
import strobe_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/decor/strobe/s6_variants"
SERVER = ROOT / "run-mythic-b/plugins"

COLOURS = {          # name: the tint on the lens and the beam (beam + glare)
    "white": (255, 255, 255), "red": (255, 92, 92), "orange": (255, 150, 60), "amber": (255, 200, 80),
    "green": (90, 255, 120), "cyan": (70, 230, 255), "blue": (110, 150, 255), "violet": (190, 120, 255),
    "pink": (255, 110, 220),
}
PARTY = ["red", "orange", "amber", "green", "cyan", "blue", "violet", "pink"]   # the party variant's colours
OFF_LENS = (60, 60, 66)                                                        # the lens switched off: dark glass

VIEWS = [
    {"name": "hero", "location": (2.0, 2.6, 1.5), "target": (0, 0, 0.45), "scale": 1.5, "player": False},
    {"name": "beam", "location": (6.5, 3.2, 2.2), "target": (0, 3.0, 0.66), "scale": 8.0, "player": False},
]


def tinted(atlas, positions, keys, where, tint, beam=True):
    """The atlas as the game shows a variant: the lens islands and the light strips multiplied by the tint; the off
    look clears the beam and the glare and darkens the lens."""
    a = np.array(atlas).astype(float)
    t = np.array(tint, float) / 255
    for key, (x, y, w, h) in positions.items():
        if key[4] == "lens":
            a[y:y + h, x:x + w, :3] *= t
    for name, (w, h) in {"VL": (s3.BEAM_W, s3.BEAM_L), "HL": (s3.BEAM_L, s3.BEAM_W),
                         "GLARE": (s5.GLARE_W, s5.GLARE_W)}.items():
        x, y = where[name]
        if beam:
            a[y:y + h, x:x + w, :3] *= t
        else:
            a[y:y + h, x:x + w, 3] = 0
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def lineup(names):
    tw, th, pad, top = 300, 230, 10, 56
    img = Image.new("RGB", (pad + len(names) * (tw + pad), top + 2 * (th + 30 + pad)), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 12), "Strobe, session 6: the light colours (one casing; the light is tinted)", font=sheet._font(26),
            fill=sheet.INK)
    for c, n in enumerate(names):
        for r, v in enumerate(("hero", "beam")):
            x, y = pad + c * (tw + pad), top + r * (th + 30 + pad)
            img.paste(sheet._tile(OUT / n / f"{v}.png", tw, th), (x, y))
            if r == 0:
                dr.text((x, y + th + 5), n, font=sheet._font(17), fill=sheet.DIM)
    img.save(OUT / "lineup.png")


def mythic():
    """One floor test mob per variant (and a hung red and off pair) on the session 5 model."""
    mobs, skills = [], []
    variants = list(COLOURS) + ["party", "off"]
    for v in variants + ["red_ceiling", "off_ceiling"]:
        hung = v.endswith("_ceiling")
        base = v.replace("_ceiling", "")
        model = "strobe_paint_ceiling" if hung else "strobe_paint"
        M = f"STROBE_V_{v.upper()}"
        timer = f"\n  - skill{{s=STROBE_V_PARTY_STEP}} @self ~onTimer:30" if base == "party" else ""
        mobs.append(f"""{M}:
  Type: {'CHICKEN' if hung else 'COW'}
  Display: '&bStrobe ({v})'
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
  - skill{{s={M}_PLACE}} @self ~onSpawn
  - skill{{s={M}_SETUP}} @self ~onLoad{timer}
""")
        if base == "off":
            look = (f"  - partvisibility{{m={model};p=glow_beam;visible=false}} @self\n"
                    f"  - tint{{m={model};p=glow_lens;color={'%02X%02X%02X' % OFF_LENS}}} @self")
        else:
            col = "%02X%02X%02X" % COLOURS["red" if base == "party" else base]
            look = (f"  - tint{{m={model};p=glow_beam;color={col}}} @self\n"
                    f"  - tint{{m={model};p=glow_lens;color={col}}} @self")
        skills.append(f"""{M}_PLACE:
  Skills:
  - teleport @selflocation{{centered=true}}
  - delay 1
  - skill{{s={M}_SETUP}}
{M}_SETUP:
  Skills:
  - model{{m={model};st=false}} @self
  - delay 2
{look}
""")
    steps = ",".join(f"STROBE_V_PARTY_{c.upper()}" for c in PARTY)
    skills.append(f"""STROBE_V_PARTY_STEP:
  Skills:
  - randomskill{{skills={steps}}} @self
""")
    for c in PARTY:
        col = "%02X%02X%02X" % COLOURS[c]
        skills.append(f"""STROBE_V_PARTY_{c.upper()}:
  Skills:
  - tint{{m=strobe_paint;p=glow_beam;color={col}}} @self
  - tint{{m=strobe_paint;p=glow_lens;color={col}}} @self
""")
    return "\n".join(mobs), "\n".join(skills), variants


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file() and old.name != "README.md":
            old.unlink()
    m = s5.rig()
    keys = s5.casing_keys(m)
    atlas, positions, used, height, where = s5.build_atlas(m, keys)
    names = list(COLOURS) + ["off"]
    s4.VIEWS = VIEWS
    report = {}
    for n in names:
        tint = COLOURS.get(n, OFF_LENS)
        img = tinted(atlas, positions, keys, where, tint, beam=n != "off")
        path = OUT / n / "atlas.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        bb = s5.to_bb(m, "strobe_" + n, keys, positions, path, height, where, clip=False)
        s4.render(m, bb, path, OUT / n)
        path.unlink()
        lens = np.array(COLOURS.get(n, OFF_LENS), float)
        report[n] = {"tint": list(COLOURS.get(n, OFF_LENS)), "lens_value": round(v4.luminance(lens)),
                     "lens_against_bezel": round(abs(v4.luminance(lens) - v4.luminance((150, 150, 162))))}
    lineup(names)
    report["party"] = {"cycles": PARTY}
    (OUT / "variants_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report))

    if "install" in argv:
        mobs, skills, variants = mythic()
        pack = SERVER / "MythicMobs/Packs/StrobeVariants"
        if pack.exists():
            shutil.rmtree(pack)
        (pack / "Mobs").mkdir(parents=True)
        (pack / "Skills").mkdir(parents=True)
        (pack / "packinfo.yml").write_text("Name: StrobeVariants\nVersion: 0.1.0\nAuthor: AmitElia\n", encoding="utf-8")
        (pack / "Mobs/StrobeVariants.yml").write_text(mobs, encoding="utf-8")
        (pack / "Skills/StrobeVariants.yml").write_text(skills, encoding="utf-8")
        print("installed", variants)


if __name__ == "__main__":
    main(sys.argv[1:])
