"""Corrupted Colossus, session 8: ship the model, write its Mythic mob and cosmetic skills, and the rig table the fight
reads.

- src/main/models/occultech_corrupted_colossus.bbmodel: the final rig (session 7: the painted model with its hitbox,
  glow bones and the eight clips, the V8's pistons pumping in every one), carrying the **neutral** red glows of session
  6: the fight tints them per state.
- src/main/mythic/Mobs/CorruptedColossus.yml and Skills/CorruptedColossus.yml: look and sound only.
  CorruptedColossus.java decides when each runs and deals every hit.
- src/main/java/.../boss/tier3/CorruptedColossusRig.java (generated): where the model's parts are, in blocks from the
  carrier's feet (ahead, up, right): both fists at the slam's contact, the right fist at the haymaker's contact, the
  engine in the idle (the pylons' streams feed it, the overload's sparks fly from it).
- Refuses to ship with faces that would flicker, or with half-clear texels.

Run from the repository root after colossus_s7.py: python tools/art/bosses/colossus_ship.py
"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosskit.bbmodel import pivot_matrix  # noqa: E402
from bosskit.checks import flicker_pairs  # noqa: E402
from bosses import colossus_s2 as s2, colossus_s3 as s3, colossus_s6 as s6, colossus_s7 as s7  # noqa: E402
from bosses.volley_crone_s7 import matrices  # noqa: E402
from bosses.dread_s7 import as_tracks  # noqa: E402

S7 = s7.OUT
MODELS = ROOT / "src/main/models"
SKILLS = ROOT / "src/main/mythic/Skills/CorruptedColossus.yml"
MOBS = ROOT / "src/main/mythic/Mobs/CorruptedColossus.yml"
RIG_JAVA = ROOT / "src/main/java/io/github/amitelia/occultech/boss/tier3/CorruptedColossusRig.java"
NAME = "occultech_corrupted_colossus"
P = "CORRUPTED_COLOSSUS"
RED = ["glow_cracks", "glow_engine", "glow_eyes", "glow_wire_arm_left", "glow_wire_arm_right", "glow_wire_fore_left",
       "glow_wire_fore_right", "glow_wire_thigh_left", "glow_wire_thigh_right", "glow_wire_shin_left"]
LAMPS = ["glow_lamp_left", "glow_lamp_right", "glow_lamp_chest"]
CONTACT = {"slam": 1.25, "smash": 0.5}


def hexc(rgb):
    return "".join(f"{v:02X}" for v in rgb)


STATE = {k: hexc(v[0]) for k, v in s6.STATES.items()}          # calm, tell, overload, dead (the red glows)
LAMP_DEAD = hexc(s6.STATES["dead"][1])


def rig():
    m, info = s2.build_rig()
    s3.add_glow_bones(m)
    s3.finish(m)
    return m, info


def check(m):
    clash = flicker_pairs(m.cubes)
    if clash:
        raise SystemExit(f"faces that would flicker in game: {clash[:5]}")
    names = {g.name for g in m.groups}
    for g in m.groups:                  # BetterModel drops the glow_ tag: a glow bone must not share a name with a bone
        if g.name.startswith("glow_") and g.name[5:] in names:
            raise SystemExit(f"{g.name} would collide with the bone {g.name[5:]} in BetterModel")
    missing = [b for b in RED + LAMPS if b not in names]
    if missing:
        raise SystemExit(f"glow bones the skills tint are missing: {missing}")


def ship():
    rig_json = json.loads((S7 / f"{s7.NAME}.bbmodel").read_text(encoding="utf-8"))
    for tex in rig_json["textures"]:
        a = np.array(Image.open(io.BytesIO(base64.b64decode(tex["source"].split(",", 1)[1]))).convert("RGBA"))[..., 3]
        if ((a > 0) & (a < 255)).any():
            raise SystemExit("half-clear texels")
        tex["name"] = f"{NAME}.png"
    rig_json["name"] = NAME
    (MODELS / f"{NAME}.bbmodel").write_text(json.dumps(rig_json, separators=(",", ":")) + "\n", encoding="utf-8")
    return {"animations": sorted(a["name"] for a in rig_json["animations"]), "elements": len(rig_json["elements"])}


# ---- where the parts are --------------------------------------------------------------------------------------------------

def blocks(p):
    """Model units -> (ahead, up, right) in blocks from the carrier's feet: the model faces -z, its right is +x."""
    return (round(-float(p[2]) / 16, 3), round(float(p[1]) / 16, 3), round(float(p[0]) / 16, 3))


def centre_at(m, tr, t, test):
    mats = matrices(m, as_tracks(tr), t)
    pts = []
    for c in m.cubes:
        if test(c):
            M = mats[c.group.name] @ pivot_matrix(c.origin, c.rotation)
            lo, hi = np.array(c.frm), np.array(c.to)
            pts.append((M @ np.array([*(lo + hi) / 2, 1.0]))[:3])
    return np.mean(pts, axis=0)


def table(m, info):
    clips, _ = s7.clips(m, info)
    slam = s7.tracks(m, info, clips["slam"])
    smash = s7.tracks(m, info, clips["smash"])
    idle = s7.tracks(m, info, clips["idle"])
    return {
        "slam": blocks(centre_at(m, slam, CONTACT["slam"], lambda c: c.group.name.startswith("fist_"))),
        "smash": blocks(centre_at(m, smash, CONTACT["smash"], lambda c: c.group.name == "fist_right")),
        "engine": blocks(centre_at(m, idle, 0.0, lambda c: c.name.startswith("manifold"))),
    }


def java(t):
    def vec(v):
        return "{" + ", ".join(f"{x}" for x in v) + "}"

    return f"""package io.github.amitelia.occultech.boss.tier3;

/**
 * Where the Corrupted Colossus model's parts are, in blocks from the carrier's feet, as {{ahead, up, right}} for the
 * carrier facing its body yaw. Generated by tools/art/bosses/colossus_ship.py from the session 7 clips; do not edit by hand.
 */
final class CorruptedColossusRig {{
    private CorruptedColossusRig() {{}}

    /** Both fists as they drive into the ground (slam clip, {CONTACT["slam"]} s). */
    static final double[] SLAM = {vec(t["slam"])};
    /** The right fist at the haymaker's contact (smash clip, {CONTACT["smash"]} s). */
    static final double[] SMASH = {vec(t["smash"])};
    /** The V8's glowing manifold on its back, in the idle (the pylons feed it; the overload's sparks fly from it). */
    static final double[] ENGINE = {vec(t["engine"])};
}}
"""


# ---- Mythic -----------------------------------------------------------------------------------------------------------------

def tint(bone, colour):
    return f"  - tint{{m={NAME};p={bone};c={colour}}} @self"


def red(colour):
    return [tint(b, colour) for b in RED]


def twice(lines):
    """Applied, then again after BetterModel's hit flash would have restored the old tint."""
    return lines + ["  - delay 12"] + lines


def skill(name, lines):
    return [f"{P}_{name}:", "  Skills:"] + lines + [""]


def skills():
    out = ["# Look and sound only. CorruptedColossus.java decides when each of these runs and deals every hit.",
           "# Generated by tools/art/bosses/colossus_ship.py. The redstone glows (cracks, engine, eyes, wires) are painted",
           f"# neutral and tinted: calm {STATE['calm']}, the slam's tell {STATE['tell']}, overload {STATE['overload']},",
           f"# dead {STATE['dead']}. The redstone lamps keep vanilla's colours and only go dark ({LAMP_DEAD}) at death.", ""]
    for state in ("calm", "tell", "overload"):
        out += skill(f"STATE_{state.upper()}", twice(red(STATE[state])))
    out += skill("SLAM", [f"  - state{{m={NAME};s=slam}} @self"] + red(STATE["tell"]) +
                 ["  - sound{s=entity.iron_golem.attack;v=2;p=0.5} @self", "  - delay 6",
                  "  - sound{s=block.piston.extend;v=1.6;p=0.6} @self", "  - delay 6",
                  "  - sound{s=block.piston.contract;v=1.6;p=0.7} @self", "  - delay 4",
                  "  - sound{s=block.piston.extend;v=1.6;p=0.8} @self"] + ["  - delay 2"] + red(STATE["tell"]))
    out += skill("SMASH", [f"  - state{{m={NAME};s=smash}} @self", "  - sound{s=entity.iron_golem.step;v=1.6;p=0.6} @self",
                           "  - delay 8", "  - sound{s=entity.player.attack.sweep;v=2;p=0.5} @self",
                           "  - sound{s=entity.iron_golem.attack;v=2;p=0.6} @self"])
    out += skill("OVERLOAD", [f"  - state{{m={NAME};s=overload}} @self",
                              "  - sound{s=entity.iron_golem.damage;v=2;p=0.5} @self", "  - delay 16",
                              "  - sound{s=entity.ravager.roar;v=2;p=0.6} @self"]
                 + twice(red(STATE["overload"])) +
                 ["  - delay 6", "  - sound{s=block.anvil.land;v=1;p=0.6} @self", "  - delay 5",
                  "  - sound{s=block.anvil.land;v=1;p=0.6} @self", "  - delay 5",
                  "  - sound{s=block.anvil.land;v=1;p=0.6} @self", "  - delay 5",
                  "  - sound{s=block.anvil.land;v=1;p=0.6} @self", "  - delay 6",
                  "  - sound{s=entity.ravager.roar;v=2;p=0.5} @self"])
    out += skill("FLINCH", [f"  - state{{m={NAME};s=flinch}} @self"])
    out += skill("DEATH", ["  - sound{s=entity.iron_golem.death;v=2;p=0.5} @self"] + red(STATE["dead"])
                 + [tint(b, LAMP_DEAD) for b in LAMPS])
    return "\n".join(out)


def mobs():
    return "\n".join([
        "# The Corrupted Colossus's body: the Wired Brute (a knuckle-walking iron golem, the vanilla golem's face, its back",
        "# torn open on a running V8, an iron mane, glowing redstone cracks) on an invisible iron golem carrier, which draws",
        "# nothing when invisible (the 26.2 client skips its crack layer then). Occultech steers it, decides every slam and",
        "# swing, deals all damage (CorruptedColossus.java) and hands out loot. Health is the solo value; Occultech scales it.", "",
        f"OCCULTECH_{P}:", "  Type: IRON_GOLEM", "  Display: '&dCorrupted Colossus'", "  Health: 400",
        "  Damage: 0", "  Armor: 0", "  Options:", "    # Occultech rebuilds the fight from its saved state; Mythic never restores it",
        "    Despawn: true", "    PreventOtherDrops: true", "    PreventMobKillDrops: true", "    PreventItemPickup: true",
        "    MovementSpeed: 0.32", "    KnockbackResistance: 1", "    FollowRange: 48", "    AlwaysShowName: true",
        "  Drops: []",
        "  # The carrier stays at normal size; the model is drawn as authored (about 5.6 blocks to the hump). Its ob_hitbox",
        "  # bone covers the body and arms and passes hits to the carrier. idle and walk play by themselves; the fight starts",
        "  # every other clip (Skills/CorruptedColossus.yml).",
        "  Skills:", f"  - model{{m={NAME}}} @self ~onSpawn", f"  - state{{m={NAME};s=spawn}} @self ~onSpawn",
        "  - bodyrotation{mh=35;mnh=-35;rde=0;rdu=3} @self ~onSpawn",
        f"  - skill{{s={P}_STATE_CALM}} @self ~onSpawn", f"  - skill{{s={P}_DEATH}} @self ~onDeath", ""])


def main():
    m, info = rig()
    check(m)
    print(json.dumps(ship(), indent=1))
    t = table(m, info)
    RIG_JAVA.write_text(java(t), encoding="utf-8")
    print(json.dumps(t, indent=1))
    SKILLS.write_text(skills(), encoding="utf-8")
    MOBS.write_text(mobs(), encoding="utf-8")


if __name__ == "__main__":
    main()
