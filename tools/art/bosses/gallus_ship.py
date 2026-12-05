"""Gallus, session 8a: ship the models (plan: docs/art/bosses/gallus/ship/plan.md).

Turns the four forms' session 7 rigs, the dino chick and the eggs into the shipped models, writes their Mythic mobs and
cosmetic skills, and the table of where the model's parts are that the fight reads.

- src/main/models/occultech_gallus_<part>.bbmodel: ANCESTOR, MISSING_LINK, BROILER, LAST_CLUCK (the four forms, each a
  boss part: `fight.spawnBoss("ANCESTOR", ...)` wears `occultech_gallus_ancestor`), plus `occultech_gallus_chick` and
  `occultech_gallus_egg` (fight objects and adds) and `occultech_gallus_fossil_egg` (the arrival).
- src/main/mythic/Mobs/Gallus.yml and Skills/Gallus.yml: look and sound only. A skill per clip,
  GALLUS_<PART>_<CLIP>, plays the clip, shows and hides the variant bones on session 7's timing (the Rider's signs,
  the hat, the laid egg) and plays session E6's sounds (docs/art/bosses/gallus/effects/e6_shared/sounds.yml) at their
  times. Gallus.java decides when each runs, deals every hit and plays the sounds tied to events (landings, footfalls).
- src/main/java/.../boss/tier3/GallusRig.java (generated): where the parts are at each effect's moment, in blocks
  from the carrier's feet (ahead, up, right).

Checks: no half-clear texels, no scale key below 0.3, no glow bone that would clash once BetterModel drops its tag,
every bone a skill shows or hides exists, every sound event in the 26.2 jar's list (sounds.yml was checked in E6).

Run from the repository root after the s7 scripts: python tools/art/bosses/gallus_ship.py
"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
from bosses import ancestor_s7, broiler_s7, last_cluck_s7, missing_link_s7  # noqa: E402
from bosses.gallus_fx_e1 import Rig  # noqa: E402

G = ROOT / "docs/art/bosses/gallus"
OUT = G / "ship/s8a_models"
MODELS = ROOT / "src/main/models"
SKILLS = ROOT / "src/main/mythic/Skills/Gallus.yml"
MOBS = ROOT / "src/main/mythic/Mobs/Gallus.yml"
RIG_JAVA = ROOT / "src/main/java/io/github/amitelia/occultech/boss/tier3/GallusRig.java"
SOUNDS = yaml.safe_load((G / "effects/e6_shared/sounds.yml").read_text(encoding="utf-8"))
TICK = 0.05
PECK_CONTACTS = (0.73, 0.97, 1.21, 1.45, 1.69)               # E2: where each peck hits the floor

# part -> source rig, its session 7 clips, sounds.yml form, the walk clip BetterModel plays by itself, carrier notes
FORMS = {
    "ANCESTOR": dict(src=G / "ancestor/s7_animation/occultech_gallus_ancestor_rig.bbmodel", clips=ancestor_s7.clips(),
                     voice="ancestor", walk="walk", health=175, display="&6Gallus&7, the Ancestor",
                     look="a towering feathered rex with a chicken's face, the caveman Rider, the eggshell hat"),
    "MISSING_LINK": dict(src=G / "missing_link/s7_animation/occultech_gallus_missing_link_rig.bbmodel",
                         clips=missing_link_s7.clips(), voice="missing_link", walk="fly", health=150,
                         display="&6Gallus&7, the Missing Link",
                         look="a lean archaeopteryx with clawed wings, the aviator Rider and his egg basket"),
    "BROILER": dict(src=G / "broiler/s7_animation/occultech_gallus_broiler_rig.bbmodel", clips=broiler_s7.clips(),
                    voice="broiler", walk="waddle", health=115, display="&6Gallus&7, the Broiler",
                    look="a giant strongman broiler, too fat to fly, the rodeo cowboy Rider"),
    "LAST_CLUCK": dict(src=G / "last_cluck/s7_animation/occultech_gallus_last_cluck.bbmodel",
                       clips=last_cluck_s7.clips("cluck"), voice="last_cluck", walk="run", health=60,
                       display="&6Gallus&7, the Last Cluck",
                       look="a real-size runner hen ridden by a crowned baby zombie"),
}
PROPS = {   # no Mythic mob: the fight puts them on its own objects (an egg) or adds (a chick)
    "CHICK": dict(src=G / "last_cluck/s7_animation/occultech_gallus_chick.bbmodel", clips=last_cluck_s7.clips("chick")),
    "EGG": dict(src=G / "last_cluck/s7_animation/occultech_gallus_egg.bbmodel", clips=last_cluck_s7.clips("egg")),
    # the arrival's fossil egg (the Ancestor's session 5 paint; no clips: the fight splits it by its two shell bones)
    "FOSSIL_EGG": dict(src=G / "ancestor/s5_paint/occultech_gallus_fossil_egg_rig.bbmodel", clips={}),
}
# sounds.yml section -> clip, with an offset from the scene's times to the clip's (None: played by the fight)
SOUND_CLIPS = {
    ("broiler", "charge"): ("charge", -0.6),
    ("last_cluck", "seeds"): ("chicken_out", -3.0),
    ("last_cluck", "golden"): ("lay_golden", 0.0),
    ("last_cluck", "hatch"): None, ("last_cluck", "splat"): None, ("last_cluck", "smash"): None,
    ("missing_link", "wings"): None,
}
SPAWN_BURST = ("MISSING_LINK", "BROILER", "LAST_CLUCK")      # forms that come out of E1's feather ball
TRANSIENT = ("rider_sign", "sign_")                          # put away when a once clip ends
END_HIDE = {("ANCESTOR", "hat_off"): ("hat",)}               # gone for good as the clip ends (E2: the hat crumbles)
# looks the fight sets without a clip (a resumed fight puts the hat back as it was): name -> (shown, hidden)
LOOKS = {"ANCESTOR": {"CRACKED": (("hat_cracked",), ()), "HATLESS": (("crest_bare",), ("hat",))}}


def name_of(part):
    return f"occultech_gallus_{part.lower()}"


# ---- the models -----------------------------------------------------------------------------------------------------

def ship_model(part, spec):
    bb = json.loads(spec["src"].read_text(encoding="utf-8"))
    name = name_of(part)
    for tex in bb["textures"]:
        a = np.array(Image.open(io.BytesIO(base64.b64decode(tex["source"].split(",", 1)[1]))).convert("RGBA"))[..., 3]
        if ((a > 0) & (a < 255)).any():
            raise SystemExit(f"{name}: half-clear texels")
        tex["name"] = f"{name}.png"
    bb["name"] = name
    names = {g["name"] for g in bb["groups"]}
    clash = [n for n in names if n.startswith("glow_") and n[5:] in names]
    if clash:
        raise SystemExit(f"{name}: glow bones that would clash in BetterModel: {clash}")
    low = []
    for a in bb["animations"]:
        for an in a["animators"].values():
            for k in an["keyframes"]:
                if k["channel"] == "scale":
                    v = [abs(float(x)) for x in k["data_points"][0].values()]
                    if min(v) < 0.3:
                        low.append((a["name"], an.get("name"), round(min(v), 3)))
    if low:
        raise SystemExit(f"{name}: scale keys below 0.3 (hide parts, don't shrink them): {low[:6]}")
    have = sorted(a["name"] for a in bb["animations"])
    want = sorted(spec["clips"])
    if have != want:
        raise SystemExit(f"{name}: clips {have} differ from session 7's {want}")
    (MODELS / f"{name}.bbmodel").write_text(json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
    hidden = sorted(g["name"] for g in bb["groups"] if not g.get("visibility", True))
    return {"bones": len(bb["groups"]), "elements": len(bb["elements"]), "clips": have, "starts_hidden": hidden,
            "_names": names}


# ---- Mythic ---------------------------------------------------------------------------------------------------------

def visibility_events(fn, length, loop):
    """(tick, bone, shown) as the clip's variant function changes, from its start (only the bones it names)."""
    state, out = {}, []
    ticks = int(round(length / TICK))
    for k in range(ticks + 1):
        t = min(k * TICK, length - 1e-6)
        now = {}
        for s in fn(t):
            now[s.lstrip("-")] = not s.startswith("-")
        for bone, shown in now.items():
            if state.get(bone) != shown:
                out.append((k, bone, shown))
                state[bone] = shown
        for bone in [b for b in state if b not in now and state[b] is not None]:
            if bone.startswith(TRANSIENT):      # a sign the clip no longer names goes back down
                out.append((k, bone, False))
                state[bone] = None
    if loop == "once":
        for bone, shown in state.items():
            if shown and bone.startswith(TRANSIENT):
                out.append((ticks, bone, False))
    return out


def pitch_of(p, base):
    if p is None:
        p = "x1.0"
    v = base * float(p[1:]) if isinstance(p, str) and p.startswith("x") else float(p)
    return round(min(2.0, max(0.5, v)), 2)


def sound_events(form, entries, offset, length):
    base = SOUNDS["forms"][form]
    voice = base["chicken"]
    out = []
    for e in entries or []:
        if "at" not in e:
            continue
        ats = e["at"] if isinstance(e["at"], list) else [e["at"]]
        s = e["sound"].replace("<chicken>", voice)
        if "<" in s:
            continue
        for at in ats:
            t = float(at) + offset
            if t < 0 or t > length:
                continue
            out.append((int(round(t / TICK)), s, round(float(e.get("volume", base["volume"])), 2),
                        pitch_of(e.get("pitch"), base["pitch"])))
    return out


def sounds_for(part, clip, length):
    form = FORMS[part]["voice"]
    ev = []
    section = SOUNDS.get(form, {})
    for key, entries in section.items():
        target = SOUND_CLIPS.get((form, key), (key, 0.0))
        if target is None or target[0] != clip:
            continue
        ev += sound_events(form, entries, target[1], length)
    if clip == "flinch":
        ev += sound_events(form, SOUNDS["shared"]["hit"], 0.0, length)
    if clip in ("feathers_lost", "ruffled"):
        ev += sound_events(form, SOUNDS["shared"]["low_health_shed"], 0.0, length)
    if clip == "dazed":
        ev += sound_events(form, SOUNDS["shared"]["dazed"], 0.0, length)
    if clip in ("spawn", "pop") and part in SPAWN_BURST:
        burst = [dict(e, at=e.get("at", 0.0)) for e in SOUNDS["transformations"]["burst"]
                 if "<" not in e["sound"]]
        ev += sound_events(form, burst, 0.0, length)
        ev += sound_events(form, [{"sound": "<chicken>.ambient", "at": 0.3, "pitch": "x1.0"}], 0.0, length)
        if part == "LAST_CLUCK":
            ev += sound_events(form, [dict(e, at=e.get("at", 0.0)) for e in SOUNDS["transformations"]["poof"]],
                               0.0, length)
    return ev


def timeline(events):
    """Mythic lines from (tick, line) pairs: sorted, with delays between."""
    lines, now = [], 0
    for tick, line in sorted(events, key=lambda e: e[0]):
        if tick > now:
            lines.append(f"  - delay {tick - now}")
            now = tick
        lines.append(line)
    return lines


def skills(report):
    out = ["# Look and sound only. Gallus.java decides when each of these runs and deals every hit.",
           "# Generated by tools/art/bosses/gallus_ship.py. Skills are GALLUS_<PART>_<CLIP>, the parts ANCESTOR,",
           "# MISSING_LINK, BROILER and LAST_CLUCK (the four forms). Each plays its clip, shows and hides the variant",
           "# bones on session 7's timing, and plays the sounds of docs/art/bosses/gallus/effects/e6_shared/sounds.yml",
           "# that fall at fixed times in it (the rest are tied to events and played by Gallus.java).", ""]
    for part, spec in FORMS.items():
        m = name_of(part)
        names = report[part]["_names"]
        for clip, (length, loop, _fn, show) in spec["clips"].items():
            ev = [(0, f"  - state{{m={m};s={clip}}} @self")]
            for tick, bone, shown in visibility_events(show, length, loop):
                if bone not in names:
                    raise SystemExit(f"{m}: {clip} shows a bone it doesn't have: {bone}")
                ev.append((tick, f"  - partvisibility{{m={m};p={bone};v={str(shown).lower()}}} @self"))
            for bone in END_HIDE.get((part, clip), ()):
                ev.append((int(round(length / TICK)), f"  - partvisibility{{m={m};p={bone};v=false}} @self"))
            for tick, s, v, p in sounds_for(part, clip, length):
                ev.append((tick, f"  - sound{{s={s};v={v};p={p}}} @self"))
            out += [f"GALLUS_{part}_{clip.upper()}:", "  Skills:"] + timeline(ev) + [""]
        # the looks the fight sets for good: back to the start (every variant down), and the low-health ruffles
        start = [f"  - partvisibility{{m={m};p={b};v=false}} @self" for b in report[part]["starts_hidden"]]
        shown_parts = sorted({s for _, _, _, fn in spec["clips"].values() for t in np.arange(0, 3, 0.25)
                              for s in fn(t) if s.startswith("-")})
        start += [f"  - partvisibility{{m={m};p={s[1:]};v=true}} @self" for s in shown_parts]
        out += [f"GALLUS_{part}_LOOK_RESET:", "  Skills:"] + start + [""]
        low = [b for b in ("ruffle", "ruffle_neck") if b in names]
        lines = [f"  - partvisibility{{m={m};p={b};v=true}} @self" for b in low]
        lines += [f"  - partvisibility{{m={m};p={b};v=false}} @self" for b in ("loose_tail", "loose_left", "loose_right")
                  if b in names]
        out += [f"GALLUS_{part}_LOOK_LOW:", "  Skills:"] + lines + [""]
        for look, (shown, hidden) in LOOKS.get(part, {}).items():
            out += [f"GALLUS_{part}_LOOK_{look}:", "  Skills:"]
            out += [f"  - partvisibility{{m={m};p={b};v=true}} @self" for b in shown]
            out += [f"  - partvisibility{{m={m};p={b};v=false}} @self" for b in hidden] + [""]
        # the transformation: the feather ball swallows this form (E1); the next form's SPAWN/POP plays the burst
        sw = SOUNDS["transformations"]["swallow"]
        out += [f"GALLUS_{part}_SWALLOWED:", "  Skills:"] + timeline(
            [(t, f"  - sound{{s={s};v={v};p={p}}} @self") for t, s, v, p in sound_events(spec["voice"], sw, 0.0, 2.0)]) + [""]
    out += ["GALLUS_LAST_CLUCK_DEATH:", "  Skills:",
            "  - sound{s=entity.chicken.death;v=1.2;p=1.0} @self", ""]
    return "\n".join(out)


def mobs():
    out = ["# Gallus's four forms. Each is a boss part: Occultech spawns the next form as the last one is swallowed by",
           "# the feather ball, steers it, decides every attack, deals all damage (Gallus.java) and hands out loot.",
           "# Health is the solo value (the four add up to the fight's pool); Occultech scales it for the group.",
           "# The carrier is an invisible chicken, which draws nothing (the 26.2 chicken renderer has no layers); the",
           "# model's ob_hitbox bone takes the hits. Silent: every sound comes from Skills/Gallus.yml and Gallus.java.",
           "# Generated by tools/art/bosses/gallus_ship.py.", ""]
    for part, spec in FORMS.items():
        m = name_of(part)
        out += [f"# {spec['look']}.", f"OCCULTECH_GALLUS_{part}:", "  Type: CHICKEN", f"  Display: '{spec['display']}'",
                f"  Health: {spec['health']}", "  Damage: 0", "  Armor: 0", "  Options:",
                "    # Occultech rebuilds the fight from its saved state; Mythic never restores it",
                "    Despawn: true", "    PreventOtherDrops: true", "    PreventMobKillDrops: true",
                "    PreventItemPickup: true", "    KnockbackResistance: 1", "    FollowRange: 48", "    Silent: true",
                "    AlwaysShowName: true", "  Drops: []", "  Skills:",
                f"  - model{{m={m}}} @self ~onSpawn",
                f"  - defaultstate{{m={m};t=walk;s={spec['walk']}}} @self ~onSpawn",
                "  - bodyrotation{mh=35;mnh=-35;rde=0;rdu=3} @self ~onSpawn"]
        if part == "ANCESTOR":
            # its arrival: curled up in the fossil egg, it pops out (the fight breaks the egg 0.5 s in). Started here,
            # not by the fight, because on Folia Mythic puts the model on a tick or two after the spawn
            out += [f"  - state{{m={m};s=spawn}} @self ~onSpawn"]
        if part == "LAST_CLUCK":
            out += ["  - skill{s=GALLUS_LAST_CLUCK_DEATH} @self ~onDeath"]
        out += [""]
    return "\n".join(out)


# ---- where the parts are --------------------------------------------------------------------------------------------

def blocks(p):
    """Model units -> (ahead, up, right) in blocks from the carrier's feet: the model faces -z, its right is +x."""
    return [round(-float(p[2]) / 16, 3), round(float(p[1]) / 16, 3), round(float(p[0]) / 16, 3)]


def part_points(rig, clip, t, group, show=()):
    return np.concatenate([p for c, p in rig.posed(clip, t, show=show) if c.group.name == group])


def centre(rig, clip, t, group, show=()):
    return part_points(rig, clip, t, group, show).mean(0)


def lowest(rig, clip, t, group):
    p = part_points(rig, clip, t, group)
    return p[np.argmin(p[:, 1])]


def farthest(rig, clip, t, group, frm):
    p = part_points(rig, clip, t, group)
    return p[np.argmax(np.linalg.norm(p - np.asarray(frm), axis=1))]


def table():
    """name -> (comment, point or list of points)."""
    rigs = {k: Rig(v["src"]) for k, v in FORMS.items()}
    a, ml, br, lc = rigs["ANCESTOR"], rigs["MISSING_LINK"], rigs["BROILER"], rigs["LAST_CLUCK"]
    egg = Rig(PROPS["EGG"]["src"])
    T = {}
    T["ANCESTOR_STOMP"] = ("the right foot's sole as it lands (stomp, 1.2 s)", lowest(a, "stomp", 1.2, "foot_right"))
    T["ANCESTOR_ROAR"] = ("the beak tip at the bawk (roar, 1.27 s)", farthest(a, "roar", 1.27, "jaw", (0, 130, 0)))
    T["ANCESTOR_PECKS"] = ("the beak tip at each of the five pecks' contacts (peck, "
                           + ", ".join(f"{t:.2f}" for t in PECK_CONTACTS) + " s)",
                           [lowest(a, "peck", t, "jaw") for t in PECK_CONTACTS])
    T["ANCESTOR_WHIP"] = ("the tail fan's tip every tick of the sweep (tail_whip, 0.80-1.00 s)",
                          [farthest(a, "tail_whip", t, "tail_fan", (0, 100, 8)) for t in np.arange(0.8, 1.0001, TICK)])
    T["ANCESTOR_BONK"] = ("the club head (bonk, 0.42 s)", farthest(a, "bonk", 0.42, "rider_arm_right", (9, 142, -18)))
    T["ANCESTOR_THROW"] = ("the Rider's hand as the pebble leaves it (throw, 0.45 s)",
                           farthest(a, "throw", 0.45, "rider_arm_right", (9, 142, -18)))
    T["ANCESTOR_HAT"] = ("the hat as it leaves the head (hat_off, 0.08 s)",
                         centre(a, "hat_off", 0.08, "hat_cracked", ("hat_cracked",)))
    T["ANCESTOR_HAT_LANDS"] = ("the hat where it lands (hat_off, 1.12 s)",
                               centre(a, "hat_off", 1.12, "hat_cracked", ("hat_cracked",)))
    T["ANCESTOR_HEAD_DAZED"] = ("the lolling head once it's down (dazed, 2.8 s)", centre(a, "dazed", 2.79, "hi_head"))
    T["ANCESTOR_CHEST"] = ("the front of the chest, where hit feathers come off (idle)",
                           front(part_points(a, "idle", 0.0, "body")))
    T["MISSING_LINK_EGG"] = ("the Rider's egg at the release (bomb_run, 1.95 s)",
                             centre(ml, "bomb_run", 1.91, "rider_egg", ("rider_egg",)))
    T["MISSING_LINK_SCREECH"] = ("the head at the screech (screech, 1.0 s)", centre(ml, "screech", 1.0, "hi_head"))
    T["MISSING_LINK_HIC"] = ("the beak at the hiccup (screech, 1.68 s)", centre(ml, "screech", 1.68, "jaw"))
    T["MISSING_LINK_WINGTIPS"] = ("both wingtips through the dive (swoop, 1.10-1.80 s, every tick: left, right)",
                                  [centre(ml, "swoop", t, f"hand_{s}") for t in np.arange(1.1, 1.8001, TICK)
                                   for s in ("left", "right")])
    T["MISSING_LINK_CRASH"] = ("the body where it hits the floor (crash, 1.2 s)", centre(ml, "crash", 1.2, "body"))
    T["MISSING_LINK_HEAD_DAZED"] = ("the head in the dazed loop (dazed, 0 s)", centre(ml, "dazed", 0.0, "hi_head"))
    T["MISSING_LINK_CHEST"] = ("the front of the chest in flight (fly, 0 s)", front(part_points(ml, "fly", 0.0, "body")))
    T["BROILER_FLOP"] = ("the belly at the splat (belly_flop, 1.5 s)", centre(br, "belly_flop", 1.5, "belly"))
    T["BROILER_SLAP"] = ("the right wing through the swat (slap, 0.95-1.15 s, every tick)",
                         [centre(br, "slap", t, "forearm_right") for t in np.arange(0.95, 1.1501, TICK)])
    T["BROILER_EGG"] = ("the laid egg as it lands (lay_egg, 2.0 s)", centre(br, "lay_egg", 2.0, "laid_egg", ("laid_egg",)))
    T["BROILER_WINDED"] = ("the body as it drops onto its hocks (winded, 1.0 s)", centre(br, "winded", 1.0, "body"))
    T["BROILER_HEAD_DAZED"] = ("the head in the dazed loop (dazed, 0 s)", centre(br, "dazed", 0.0, "br_head"))
    T["BROILER_CHEST"] = ("the chest, where hit feathers come off (idle)", centre(br, "idle", 0.0, "chest"))
    T["LAST_CLUCK_BODY"] = ("the body, where the flutter's feathers burst (flutter, 0.1 s)", centre(lc, "flutter", 0.1, "body"))
    T["LAST_CLUCK_GOLDEN_EGG"] = ("the golden egg as it drops (lay_golden, 2.0 s)",
                                  centre(lc, "lay_golden", 2.0, "golden_egg", ("golden_egg",)))
    T["EGG_CENTRE"] = ("an egg's middle (land, 0.6 s)", centre(egg, "land", 0.59, "splat"))
    return {k: (c, [blocks(p) for p in v] if isinstance(v, list) else blocks(v)) for k, (c, v) in T.items()}


def front(p, share=0.25):
    z = np.quantile(p[:, 2], share)
    return p[p[:, 2] <= z].mean(0)


def java(t):
    def vec(v):
        return "{" + ", ".join(f"{x}" for x in v) + "}"
    lines = []
    for k, (comment, v) in t.items():
        if v and isinstance(v[0], list):
            body = "{\n        " + ",\n        ".join(vec(p) for p in v) + "}"
            lines.append(f"    /** {comment[0].upper() + comment[1:]}. */\n    static final double[][] {k} = {body};")
        else:
            lines.append(f"    /** {comment[0].upper() + comment[1:]}. */\n    static final double[] {k} = {vec(v)};")
    return ("package io.github.amitelia.occultech.boss.tier3;\n\n/**\n"
            " * Where Gallus's model parts are at each effect's moment, in blocks from the carrier's feet, as\n"
            " * {ahead, up, right} for the carrier facing its body yaw. Generated by tools/art/bosses/gallus_ship.py from\n"
            " * the session 7 clips; do not edit by hand.\n */\nfinal class GallusRig {\n"
            "    private GallusRig() {}\n\n" + "\n".join(lines) + "\n}\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for part, spec in {**FORMS, **PROPS}.items():
        report[part] = ship_model(part, spec)
        print(name_of(part), report[part]["bones"], "bones", report[part]["elements"], "elements", flush=True)
    SKILLS.write_text(skills(report), encoding="utf-8")
    MOBS.write_text(mobs(), encoding="utf-8")
    t = table()
    RIG_JAVA.write_text(java(t), encoding="utf-8")
    for r in report.values():
        r.pop("_names")
    report["rig"] = t
    (OUT / "ship_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("skills", SKILLS.read_text(encoding="utf-8").count(":\n  Skills:"), "mobs", len(FORMS), "rig points", len(t))


if __name__ == "__main__":
    main()
