"""The F1 racer mount, session 8: three rideable cars (MythicMobs + BetterModel, nothing else), made like the Subawu.

From session 7's three models (racer_s7.py: Eclipse, Sunset, Arcane), this writes mounts/racer/:
- BetterModel/models/racer_mount_<paint job>.bbmodel: each session 7 model with
  - a `car` root bone holding everything that is drawn (chassis, steering knuckles, rear wheels), so the `lift1` clip
    can raise the whole car by a block while its wheels and chassis keep their own clips;
  - sensor bones (empty, so nothing is drawn): `sense_<n|nl|nr|t|tl|tr><0|1>` ahead of the nose (with a lead for the
    driving speed) and behind the tail, at ground level (0) and a block up (1). BetterModel's @modelpart gives their
    place in the world, turned with the car;
  - every length divided by SCALE: the carrier is a pig at Scale SCALE (a box 1.6 blocks tall and wide: it can't
    drive under a one-block gap, so the driver's head never ends up inside a block), and BetterModel draws the model
    times the carrier's scale.
- MythicMobs/Packs/Racer/: the mobs RACER_ECLIPSE, RACER_SUNSET, RACER_ARCANE and their skills (generated below).
- README.txt, and the zip dist/racer-mount.zip (mounts/racer/ as it lands in plugins/).

Climbing: the pig steps up full blocks by itself, but only when its own box (in the middle of the car) meets the step,
when the nose would already be inside it. So every tick the skills look at the ground under the sensors: a solid block
at ground level with room above it (a step, not a wall) under any of them lifts the whole car a block (lift1) before
the nose gets there. The lift drops the tick the pig has stepped up (its height rose), and it also holds the car level
while the pig drops off a ledge, until the tail has left the ledge.

Run from the repository root: python tools/art/mounts/racer_ship.py
"""
import copy
import json
import math
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid  # noqa: E402
import racer_s7 as s7  # noqa: E402

PACK = ROOT / "mounts/racer"
MODELS = PACK / "BetterModel/models"
MYTHIC = PACK / "MythicMobs/Packs/Racer"
ZIP = ROOT / "dist/racer-mount.zip"
SCALE = 1.8                                    # the carrier pig's Scale: its box 0.9 x 1.8 = 1.62 blocks
SPEED = s7.SPEED                               # blocks a second the drive clip rolls the wheels for
# The speed ladder (the user: start slow, speed up while driving, cap out; back down when not driving forward).
# Ridden, the carrier covers 12 blocks a second per point of MovementSpeed (measured on the Subawu); the mob's own
# MovementSpeed is 1.0 and Mythic's setspeed{s=k} sets it to 1.0 x k. One rung up every RUNG_TICKS ticks of W; back
# to the bottom rung on S, or after IDLE_TICKS ticks without W. Each rung replays the drive clip at its own playback
# speed, so the wheels roll (not slide) at every speed.
RUNGS = [5.0, 6.6, 8.1, 9.7, 11.3, 12.9, 14.4, 16.0]  # blocks a second
RUNG_TICKS = 4                                 # 7 steps x 4 ticks: the top in 1.4 s
IDLE_TICKS = 10                                # half a second without W
MOVEMENT_SPEED = 1.0
CARS = {   # paint job: (mob, display, tyre compound tint)
    "eclipse": ("RACER_ECLIPSE", "&5&lEclipse &7#13", "E82C2C"),
    "sunset": ("RACER_SUNSET", "&d&lSunset &7#21", "F4CE2C"),
    "arcane": ("RACER_ARCANE", "&b&lArcane &7#66", "F6F6F6"),
}
DRAWN_ROOTS = ("chassis", "steer_fl", "steer_fr", "wheel_rl", "wheel_rr")
LEAD = 40.0                                    # units ahead of the nose: 3 ticks at the top speed (12.8 a tick)
SENSORS = {   # name: (x, z) in model units (the car faces -z; nose tip z -60, tail z +55, half width 21)
    "n": (0.0, -60.0 - LEAD), "nl": (-18.0, -60.0 - LEAD), "nr": (18.0, -60.0 - LEAD),
    "t": (0.0, 55.0 + 8.0), "tl": (-18.0, 55.0 + 8.0), "tr": (18.0, 55.0 + 8.0),
}
LEVELS = {0: 14.4, 1: 30.4}                   # sensor heights (units): 0.9 of a block up, the ground-level block; 1.9 up, the block above it. 0.9, not 0.5: on a snow layer, a slab or soul sand a sensor half a block up read the car's own floor as a step and the lift never came down
# units the seat is raised: in game the driver's first-person eye sat about 7 units lower than the riding pose
# predicts (below the dash); 8 puts it over the dash, with the halo (lowered to 0.70) under the line of sight
SEAT_RAISE = 8.0


# ==== the models ========================================================================================================

def ship_model(key):
    bb = json.loads((s7.OUT / f"racer_mount_rig_{key}.bbmodel").read_text(encoding="utf-8"))
    name = f"racer_mount_{key}"
    bb["name"] = name
    for t in bb["textures"]:
        t["name"] = f"{name}.png"
    # the car root: every drawn root bone inside it
    car = {"name": "car", "origin": [0, 0, 0], "rotation": [0, 0, 0], "color": 0, "uuid": _uuid(f"{name}/group/car"),
           "export": True, "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0}
    bb["groups"].append(dict(car))
    node = dict(car, children=[])
    keep = []
    for n in bb["outliner"]:
        if isinstance(n, dict) and n["name"] in DRAWN_ROOTS:
            node["children"].append(n)
        else:
            keep.append(n)
    assert len(node["children"]) == len(DRAWN_ROOTS), [n["name"] for n in node["children"]]
    bb["outliner"] = [node] + keep
    # the sensors: empty bones at the root
    for s, (x, z) in SENSORS.items():
        for lvl, y in LEVELS.items():
            g = {"name": f"sense_{s}{lvl}", "origin": [x, y, z], "rotation": [0, 0, 0], "color": 0,
                 "uuid": _uuid(f"{name}/group/sense_{s}{lvl}"), "export": True, "mirror_uv": False, "isOpen": False,
                 "locked": False, "visibility": True, "autouv": 0}
            bb["groups"].append(dict(g))
            bb["outliner"].append(dict(g, children=[]))
    # lift1: the whole car a block up, held
    frames = [{"channel": "position", "data_points": [{"x": 0, "y": 16.0, "z": 0}], "time": t, "color": -1,
               "uuid": _uuid(f"{name}/lift1/{t}"), "interpolation": "linear"} for t in (0, 0.05)]
    bb["animations"].append({"uuid": _uuid(f"{name}/anim/lift1"), "name": "lift1", "loop": "hold", "override": False,
                             "length": 0.05, "snapping": 20, "selected": False, "anim_time_update": "",
                             "blend_weight": "", "start_delay": "", "loop_delay": "",
                             "animators": {car["uuid"]: {"name": "car", "type": "bone", "keyframes": frames}}})
    # ground: the car bone held at road level, under lift1 (priority 8 to its 9). Only lift1 moves the car bone, and
    # BetterModel leaves a bone where its last clip put it: a lift removed while no other clip ran (the car stopped on a
    # step's edge, on snow or soul sand) left the car floating a block up for good. With ground always playing, removing
    # the lift brings the car down.
    # (0.1 units up, not 0: when the lift is removed BetterModel already counts the bone at rest but never sends it
    # there, and a clip holding the bone exactly at rest sends nothing either; 0.1 is a real change, invisible)
    frames = [{"channel": "position", "data_points": [{"x": 0, "y": 0.1, "z": 0}], "time": t, "color": -1,
               "uuid": _uuid(f"{name}/ground/{t}"), "interpolation": "linear"} for t in (0, 0.05)]
    bb["animations"].append({"uuid": _uuid(f"{name}/anim/ground"), "name": "ground", "loop": "hold", "override": True,
                             "length": 0.05, "snapping": 20, "selected": False, "anim_time_update": "",
                             "blend_weight": "", "start_delay": "", "loop_delay": "",
                             "animators": {car["uuid"]: {"name": "car", "type": "bone", "keyframes": frames}}})
    # the seat a little higher (the hoop below the driver's eye; racer_take2.check() still clean at this height)
    def raise_seat(nodes):
        for n in nodes:
            if isinstance(n, dict):
                if n["name"] == "p_seat":
                    n["origin"][1] += SEAT_RAISE
                    for e in bb["elements"]:
                        if e["uuid"] in n["children"]:
                            e["from"][1] += SEAT_RAISE
                            e["to"][1] += SEAT_RAISE
                            e["origin"][1] += SEAT_RAISE
                raise_seat(n.get("children", []))
    raise_seat(bb["outliner"])
    for g in bb["groups"]:
        if g["name"] == "p_seat":
            g["origin"][1] += SEAT_RAISE
    # every length over SCALE (BetterModel draws the model times the carrier's scale)
    k = 1.0 / SCALE
    for e in bb["elements"]:
        e["from"] = [v * k for v in e["from"]]
        e["to"] = [v * k for v in e["to"]]
        e["origin"] = [v * k for v in e["origin"]]

    def walk(nodes):
        for n in nodes:
            if isinstance(n, dict):
                n["origin"] = [v * k for v in n["origin"]]
                walk(n.get("children", []))
    walk(bb["outliner"])
    for g in bb["groups"]:
        g["origin"] = [v * k for v in g["origin"]]
    for a in bb["animations"]:
        # BetterModel gives every bone a clip doesn't animate a rest pose at the clip's priority unless the clip
        # overrides: without this, DRS (priority 2) or the lift (9) froze the rolling wheels
        a["override"] = True
        for an in a["animators"].values():
            for f in an["keyframes"]:
                if f["channel"] == "position":
                    for p in f["data_points"]:
                        for c in ("x", "y", "z"):
                            p[c] = round(float(p[c]) * k, 4)
    return name, bb


# ==== the Mythic pack ===================================================================================================

PASSABLE = ",".join([
    "#minecraft:replaceable", "#minecraft:flowers", "#minecraft:saplings", "#minecraft:wool_carpets",
    "#minecraft:buttons", "#minecraft:pressure_plates", "#minecraft:rails", "#minecraft:crops", "#minecraft:all_signs",
    "#minecraft:banners", "TORCH", "WALL_TORCH", "SOUL_TORCH", "SOUL_WALL_TORCH", "REDSTONE_TORCH",
    "REDSTONE_WALL_TORCH", "REDSTONE_WIRE", "LEVER", "TRIPWIRE", "TRIPWIRE_HOOK", "LILY_PAD", "SUGAR_CANE",
    "MOSS_CARPET", "PALE_MOSS_CARPET", "COBWEB", "SWEET_BERRY_BUSH", "LADDER", "SNOW",
])


def mob_yaml():
    out = ["# The F1 racers: a pig wearing each car's model (BetterModel racer_mount_<paint job>), made like the Subawu.",
           "# The skills are in ../Skills/Racer.yml. Spawn: /mm mobs spawn RACER_ECLIPSE (or RACER_SUNSET, RACER_ARCANE)",
           "# Remove: /mm mobs kill RACER_ECLIPSE (/kill doesn't work: they are invincible)", ""]
    for key, (mob, display, _) in CARS.items():
        P = mob
        out += [f"{mob}:",
                "  Type: PIG",
                f"  Display: '{display}'",
                "  Health: 40",
                "  Options:",
                "    Silent: true",
                "    Invincible: true",
                "    Despawn: false",
                "    Persistent: true",
                "    PreventOtherDrops: true",
                "    PreventRenaming: true",
                "    PreventLeashing: true",
                "    PreventTransformation: true",
                "    PreventKnockback: true",
                "    # can't be pushed by players or mobs (a pushed car rolled and made its driving sounds)",
                "    Collidable: false",
                "    KnockbackResistance: 1",
                "    # a box 1.62 blocks tall and wide (the pig's 0.9 times 1.8): it can't drive under a one-block gap,",
                "    # so the driver's head never ends up inside a block. The model is made for this scale: change both",
                f"    Scale: {SCALE}",
                "    # the speed ladder's reference (12 blocks a second): the skills set the speed with setspeed{s=..}",
                "    # (multiples of this), from 5 to 16 blocks a second; RUNGS in tools/art/mounts/racer_ship.py",
                f"    MovementSpeed: {MOVEMENT_SPEED}",
                "  # drives up full blocks by itself (a top-level key, not under Options); the skills lift the car early",
                "  StepHeight: 1.0",
                "  AIGoalSelectors:",
                "  - clear",
                "  AITargetSelectors:",
                "  - clear",
                "  Skills:",
                f"  - model{{m=racer_mount_{key}}} @self ~onSpawn",
                "  - bodyrotation{mh=30;mnh=-30;rde=0;rdu=1} @self ~onSpawn",
                f"  - attributeModifier{{attr=JUMP_STRENGTH;op=MULTIPLY_SCALAR_1;amount=-1;name={key}_no_jump}} @self ~onSpawn",
                f"  - skill{{s={P}_SETUP}} @self ~onSpawn",
                f"  - skill{{s={P}_SETUP}} @self ~onLoad",
                f"  - skill{{s={P}_PROTECT}} @self ~onSpawn",
                f"  - skill{{s={P}_PROTECT}} @self ~onLoad",
                f"  - skill{{s={P}_PROTECT}} @self ~onTimer:1200",
                f"  - skill{{s={P}_PARKED}} @self ~onTimer:1200",
                f"  - skill{{s={P}_CLICKED}} @trigger ~onInteract",
                f"  - skill{{s={P}_TICK}} @self ~onTimer:1",
                f"  - skill{{s={P}_BLINK}} @self ~onTimer:3",
                f"  - skill{{s={P}_ENGINE}} @self ~onTimer:30",
                f"  - skill{{s={P}_EXHAUST}} @self ~onTimer:6",
                ""]
    return "\n".join(out)


def skills_yaml():
    out = ["# The F1 racers' skills (mobs in ../Mobs/Racer.yml), one set per car (each names its own model).", ""]
    for key, (mob, _, compound) in CARS.items():
        P, M = mob, f"racer_mount_{key}"
        part = lambda p: f"@modelpart{{m={M};p={p}}}"          # noqa: E731
        brakes = lambda c: [f"  - tint{{m={M};p=glow_brake_{w};c={c}}} @self" for w in ("fl", "fr", "rl", "rr")]  # noqa
        out += [f"# ==== {key} ({mob}) " + "=" * (100 - len(key) - len(mob)), ""]
        # ---- riding -------------------------------------------------------------------------------------------
        out += [f"# Riding: a right-click anywhere on the car (its click box passes clicks to the pig) seats the player in",
                f"# the driver's seat when it is free. W/S drive and reverse (S also brakes), the car turns to where the",
                f"# driver looks, space opens and closes the rear wing's flap (DRS) while driving, sneak gets out.",
                "# Sneak + right-click on an empty car picks it up: the player gets its spawn egg (place it to spawn the",
                "# car again) and the car goes. Like the Orrery. Anyone can, but only while nobody sits in it.",
                f"{P}_PICKUP:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} false",
                "  TargetConditions:",
                "  - isplayer true",
                "  - crouching true",
                "  Skills:",
                f"  - command{{c=\"mm eggs give <target.name> {P} 1\"}}",
                "  - sound{s=block.iron_door.close;v=0.7;p=0.8} @self",
                f"  - particle{{p=cloud;a=12;hs=1.2;vs=0.3;s=0.02}} @self",
                "  - remove @self",
                f"{P}_CLICKED:",
                "  Skills:",
                "  - cancelevent",
                f"  - skill{{s={P}_SEATS}} @self",
                f"  - skill{{s={P}_PICKUP}}",
                f"  - skill{{s={P}_MOUNT}}",
                f"{P}_MOUNT:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} false",
                "  TargetConditions:",
                "  - isplayer true",
                "  - crouching false",
                "  - mounted false",
                "  Skills:",
                f"  - mountmodel{{mid={M};seat=seat;drive=true;mode=walking}}",
                "  - setvariable{var=target.rc_drives;value=<caster.uuid>;type=STRING}",
                "  - setvariable{var=caster.rc_driven;value=1;type=INTEGER} @self",
                "  - sound{s=block.piston.extend;v=0.8;p=0.6} @self",
                "  - delay 5",
                "  - sound{s=entity.firework_rocket.blast;v=0.7;p=0.5} @self",
                "  - sound{s=entity.bee.loop;v=0.8;p=1.1} @self",
                f"  - particle{{p=campfire_cosy_smoke;a=4;hs=0.1;vs=0.05;s=0.02}} {part('glow_rain')}",
                "# who drives: a seated player within 2.5 blocks who sat down in this car (rc_drives: its uuid)",
                f"{P}_SEATS:",
                "  Skills:",
                "  - setvariable{var=caster.rc_driven;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_SEAT_DRIVER}} @PlayersInRadius{{r=2.5}}",
                f"{P}_SEAT_DRIVER:",
                "  TargetConditions:",
                "  - mounted true",
                "  - stringequals{val1=<target.var.rc_drives>;val2=<caster.uuid>} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_driven;value=1;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_now;value=<target.l.yaw>;type=FLOAT} @self",
                "  - setvariable{var=caster.rc_back;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_fwd;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_KEY_BACK}}",
                f"  - skill{{s={P}_KEY_FWD}}",
                f"  - skill{{s={P}_KEY_DRS}}",
                f"{P}_KEY_BACK:",
                "  TargetConditions:",
                "  - input{key=backward} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_back;value=1;type=INTEGER} @self",
                f"{P}_KEY_FWD:",
                "  TargetConditions:",
                "  - input{key=forward} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_fwd;value=1;type=INTEGER} @self",
                f"{P}_KEY_DRS:",
                "  Cooldown: 0.6",
                "  TargetConditions:",
                "  - input{key=jump} true",
                "  Skills:",
                f"  - skill{{s={P}_REV}} @self",
                f"  - skill{{s={P}_DRS_TOGGLE}} @self",
                "# A rev: the whine climbing in four steps over the combustion, then the turbo's blow-off valve (pssh).",
                f"{P}_REV:",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.2} @self",
                "  - sound{s=entity.blaze.burn;v=0.8;p=0.7} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.5} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.8} @self",
                "  - sound{s=entity.breeze.whirl;v=0.6;p=1.8} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=2.0} @self",
                "  - sound{s=entity.blaze.burn;v=0.8;p=0.9} @self",
                "  - delay 5",
                "  - sound{s=block.fire.extinguish;v=0.6;p=1.6} @self",
                f"  - particle{{p=smoke;a=4;hs=0.1;vs=0.04;s=0.02}} {part('glow_rain')}",
                "",
                "# Entity clearers: the click box and seat are BetterModel hitbox entities; CLE_PROTECTED is the tag",
                "# ClearLaggEnhanced spares. Mythic's own tag mechanic, not /tag (a console command prints a line).",
                "# Only entities still without the tag are tagged: nothing is ever tagged twice, so nothing is printed even",
                "# where tags go through /tag (\"already has the tag\").",
                f"{P}_PROTECT:",
                "  Skills:",
                "  - delay 10",
                f"  - skill{{s={P}_PROTECT_SELF}} @self",
                f"  - skill{{s={P}_PROTECT_HITBOX}} @EntitiesInRadius{{r=8;livingonly=false;targetarmorstands=true;targetinvulnerable=true;targetmarkers=true}}",
                f"{P}_PROTECT_SELF:",
                "  Conditions:",
                "  - hastag{tag=CLE_PROTECTED} false",
                "  Skills:",
                "  - addtag{tag=CLE_PROTECTED} @self",
                f"{P}_PROTECT_HITBOX:",
                "  TargetConditions:",
                "  - entitytype{types=INTERACTION,ARMOR_STAND} true",
                "  - hastag{tag=CLE_PROTECTED} false",
                "  Skills:",
                "  - addtag{tag=CLE_PROTECTED}",
                "",
                "# ---- set up: variables, the parked clip, the tints (tyre compound, cold brakes, dim rain light) ----",
                f"{P}_SETUP:",
                "  Skills:",
                ] + [f"  - setvariable{{var=caster.{v};value=0;type={t}}} @self" for v, t in (
                    ("rc_gait", "INTEGER"), ("rc_still", "INTEGER"), ("rc_driven", "INTEGER"), ("rc_back", "INTEGER"),
                    ("rc_braking", "INTEGER"), ("rc_cool", "INTEGER"), ("rc_drs", "INTEGER"), ("rc_steer", "INTEGER"),
                    ("rc_lift", "INTEGER"), ("rc_want", "INTEGER"), ("rc_l", "INTEGER"), ("rc_hold", "INTEGER"),
                    ("rc_blink", "INTEGER"), ("rc_yaw", "FLOAT"), ("rc_now", "FLOAT"), ("rc_turn", "FLOAT"),
                    ("rc_dy", "FLOAT"), ("rc_calm", "INTEGER"), ("rc_fwd", "INTEGER"), ("rc_gear", "INTEGER"),
                    ("rc_up", "INTEGER"), ("rc_idle", "INTEGER"), ("rc_lifted", "INTEGER"), ("rc_rest", "INTEGER"))] + [
                f"  - skill{{s={P}_RUNG_0}} @self",
                "  - setvariable{var=caster.rc_py;value=<caster.l.y>;type=FLOAT} @self",
                "  - settrackedlocation @selflocation",
                f"  - skill{{s={P}_PARKED}} @self",
                f"{P}_PARKED:",
                "  Skills:",
                "  - delay 2",
                f"  - state{{m={M};s=park;p=0;li=4;lo=4}} @self",
                f"  - state{{m={M};s=ground;p=8;li=0;lo=0}} @self",
                ] + [f"  - tint{{m={M};p=tyre_{w};c={compound}}} @self" for w in ("fl", "fr", "rl", "rr")] + \
            brakes("2E282C") + [
                f"  - tint{{m={M};p=glow_rain;c=505050}} @self",
                ""]
        # ---- the tick ----------------------------------------------------------------------------------------
        out += [f"# Every tick: who drives, moving or not, the climb, steering, braking.",
                f"{P}_TICK:",
                "  Conditions:",
                "  - variableisset{var=caster.rc_py} true",
                "  Skills:",
                f"  - skill{{s={P}_SEATS}} @self",
                f"  - skill{{s={P}_CLIMB}} @self",
                f"  - skill{{s={P}_MOVING}} @self",
                f"  - skill{{s={P}_DRIVE}} @self",
                f"  - skill{{s={P}_STILL}} @self",
                f"  - skill{{s={P}_TURN}} @self",
                f"  - skill{{s={P}_BRAKES}} @self",
                f"  - skill{{s={P}_GEARS}} @self",
                "  - settrackedlocation @selflocation",
                "",
                "# Moving: more than 0.03 blocks in a tick. drive (the wheels rolling) starts at once, with the launch",
                "# when the car pulls away; it stops after 4 still ticks in a row (a single short check doesn't).",
                f"{P}_MOVING:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_still;value=0;type=INTEGER} @self",
                f"{P}_DRIVE:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} true",
                "  - variableequals{var=caster.rc_driven;value=1} true",
                "  - variableequals{var=caster.rc_gait;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=launch;p=3;li=1;lo=3}} @self",
                "  - setvariable{var=caster.rc_gait;value=1;type=INTEGER} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                f"  - skill{{s={P}_REV}} @self",
                f"  - particle{{p=campfire_cosy_smoke;a=6;hs=0.2;vs=0.05;s=0.03}} {part('glow_rain')}",
                f"{P}_STILL:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} false",
                "  - variableequals{var=caster.rc_gait;value=1} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_still;amount=1} @self",
                f"  - skill{{s={P}_STOP}} @self",
                f"{P}_STOP:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_still;value=4} true",
                "  Skills:",
                f"  - state{{m={M};s=drive;remove=true}} @self",
                "  - setvariable{var=caster.rc_gait;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_still;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_DRS_CLOSE}} @self",
                ""]
        # ---- the speed ladder ------------------------------------------------------------------------------------
        rungs = []
        for i, v in enumerate(RUNGS):
            rungs += [f"{P}_RUNG_{i}:",
                      "  Conditions:",
                      f"  - variableequals{{var=caster.rc_gear;value={i}}} true",
                      "  Skills:",
                      f"  - setspeed{{s={v / 12.0:.4f}}} @self",
                      f"  - skill{{s={P}_ROLL_{i}}} @self",
                      f"{P}_ROLL_{i}:",
                      "  Conditions:",
                      "  - variableequals{var=caster.rc_gait;value=1} true",
                      "  Skills:",
                      f"  - state{{m={M};s=drive;p=1;li=0;lo=3;sp={v / SPEED:.4f}}} @self"]
        out += ["# The speed ladder: rc_gear 0-%d (%s blocks a second). Holding W climbs a rung every %d ticks; S" % (
                    len(RUNGS) - 1, ", ".join(f"{v:g}" for v in RUNGS), RUNG_TICKS),
                "# (brake, reverse) drops to the bottom at once, and so do %d ticks without W. Each rung sets the speed" % IDLE_TICKS,
                "# and replays the drive clip at its own playback speed (the wheels roll, not slide).",
                f"{P}_GEARS:",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_HOLD}} @self",
                f"  - skill{{s={P}_GEAR_IDLE}} @self",
                f"  - skill{{s={P}_GEAR_BACK}} @self",
                f"  - skill{{s={P}_GEAR_GONE}} @self",
                f"{P}_GEAR_HOLD:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_fwd;value=1} true",
                "  - variableequals{var=caster.rc_back;value=0} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_idle;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.rc_up;amount=1} @self",
                f"  - skill{{s={P}_GEAR_UP}} @self",
                f"{P}_GEAR_UP:",
                "  Conditions:",
                f"  - variableinrange{{var=caster.rc_up;range={RUNG_TICKS}to99999}} true",
                f"  - variableinrange{{var=caster.rc_gear;range=0to{len(RUNGS) - 2}}} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_up;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.rc_gear;amount=1} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                f"  - skill{{s={P}_SHIFT}} @self",
                f"{P}_GEAR_IDLE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_fwd;value=0} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_up;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.rc_idle;amount=1} @self",
                f"  - skill{{s={P}_GEAR_RESET_IDLE}} @self",
                f"{P}_GEAR_RESET_IDLE:",
                "  Conditions:",
                f"  - variableinrange{{var=caster.rc_idle;range={IDLE_TICKS}to99999}} true",
                "  - variableequals{var=caster.rc_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_BACK:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_back;value=1} true",
                "  - variableequals{var=caster.rc_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_GONE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=0} true",
                "  - variableequals{var=caster.rc_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_ZERO:",
                "  Skills:",
                "  - setvariable{var=caster.rc_gear;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_up;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                "# a gear change: the whine a step higher and a little turbo flutter",
                f"{P}_SHIFT:",
                "  Skills:",
                "  - sound{s=entity.breeze.whirl;v=0.35;p=2.0} @self",
                f"{P}_RUNG:",
                "  Skills:",
                ] + [f"  - skill{{s={P}_RUNG_{i}}} @self" for i in range(len(RUNGS))] + rungs + [
                ""]
        # ---- climbing --------------------------------------------------------------------------------------------
        pts = []
        for s in SENSORS:
            pts += [f"{P}_PT_{s.upper()}:",
                    "  Skills:",
                    "  - setvariable{var=caster.rc_l;value=0;type=INTEGER} @self",
                    f"  - skill{{s={P}_LOW}} {part(f'sense_{s}0')}",
                    f"  - skill{{s={P}_HIGH}} {part(f'sense_{s}1')}",
                    f"  - skill{{s={P}_WANT}} @self"]
        out += ["# Climbing. The pig steps up by itself only when its own box meets the step, and the nose would",
                "# already be in it: so the ground under the sensors (ahead of the nose, behind the tail; see",
                "# tools/art/mounts/racer_ship.py) is read every tick. A sensor whose ground-level block is solid and",
                "# whose block above is free (a step, not a wall) asks for the lift; the car is lifted a block (lift1)",
                "# and held up 4 more ticks after the last ask. The tick the pig rises (it stepped up), the lift goes at",
                "# once; the tick it drops (off a ledge), the lift comes at once, so the car stays level while it falls.",
                f"{P}_CLIMB:",
                "  Skills:",
                "  - setvariable{var=caster.rc_dy;value=\"<caster.l.y> - <caster.var.rc_py>\";type=FLOAT} @self",
                "  - setvariable{var=caster.rc_py;value=<caster.l.y>;type=FLOAT} @self",
                "  - setvariable{var=caster.rc_want;value=0;type=INTEGER} @self",
                ] + [f"  - skill{{s={P}_PT_{s.upper()}}} @self" for s in SENSORS] + [
                f"  - skill{{s={P}_FALLING}} @self",
                f"  - skill{{s={P}_PARKED_LEVEL}} @self",
                f"  - skill{{s={P}_LIFT_REST}} @self",
                f"  - skill{{s={P}_HOLD}} @self",
                f"  - skill{{s={P}_DECAY}} @self",
                f"  - skill{{s={P}_ROSE}} @self",
                f"  - skill{{s={P}_UP}} @self",
                f"  - skill{{s={P}_DOWN}} @self",
                ] + pts + [
                f"{P}_LOW:",
                "  TargetConditions:",
                f"  - blocktype{{t={PASSABLE}}} false",
                "  Skills:",
                "  - setvariable{var=caster.rc_l;value=1;type=INTEGER} @self",
                f"{P}_HIGH:",
                "  TargetConditions:",
                f"  - blocktype{{t={PASSABLE}}} false",
                "  Skills:",
                "  - setvariable{var=caster.rc_l;value=0;type=INTEGER} @self",
                f"{P}_WANT:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_l;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_want;value=1;type=INTEGER} @self",
                f"{P}_FALLING:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_dy;range=-10to-0.12} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_want;value=1;type=INTEGER} @self",
                "# Parked (not rolling), a car never lifts: a step just ahead of a parked nose kept it up for good.",
                f"{P}_PARKED_LEVEL:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_gait;value=1} false",
                "  Skills:",
                "  - setvariable{var=caster.rc_want;value=0;type=INTEGER} @self",
                "# A lift that hasn't seen the car step up within 40 ticks drops, and no new lift comes for 20 ticks:",
                "# whatever the sensors read, the car is never left floating.",
                f"{P}_LIFT_REST:",
                "  Skills:",
                f"  - skill{{s={P}_LIFT_COUNT}} @self",
                f"  - skill{{s={P}_LIFT_TIMEOUT}} @self",
                f"  - skill{{s={P}_LIFT_RESTING}} @self",
                f"{P}_LIFT_COUNT:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_lift;value=1} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_lifted;amount=1} @self",
                f"{P}_LIFT_TIMEOUT:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_lifted;range=40to999999} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_lifted;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_rest;value=20;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_hold;value=0;type=INTEGER} @self",
                f"{P}_LIFT_RESTING:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_rest;range=1to99} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_rest;amount=-1} @self",
                "  - setvariable{var=caster.rc_want;value=0;type=INTEGER} @self",
                f"{P}_HOLD:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_want;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_hold;value=5;type=INTEGER} @self",
                f"{P}_DECAY:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_want;value=1} false",
                "  - variableinrange{var=caster.rc_hold;range=1to99} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_hold;amount=-1} @self",
                f"{P}_ROSE:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_dy;range=0.4to10} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_hold;value=0;type=INTEGER} @self",
                f"{P}_UP:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_hold;range=1to99} true",
                "  - variableequals{var=caster.rc_lift;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=lift1;p=9;li=2;lo=1}} @self",
                "  - setvariable{var=caster.rc_lift;value=1;type=INTEGER} @self",
                f"{P}_DOWN:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_hold;range=-99to0} true",
                "  - variableequals{var=caster.rc_lift;value=1} true",
                "  Skills:",
                f"  - state{{m={M};s=lift1;remove=true;lo=0}} @self",
                f"  - state{{m={M};s=ground;p=8;li=0;lo=0}} @self",
                "  - setvariable{var=caster.rc_lift;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_lifted;value=0;type=INTEGER} @self",
                ""]
        # ---- steering: the driver's turning (the car turns to where they look) -----------------------------------
        out += ["# Steering: how far the driver turned since the last tick (the car follows their look). Past 2 degrees",
                "# a tick the front wheels and the steering wheel turn that way; they straighten after 3 calm ticks.",
                "# A hard turn while driving (12 degrees a tick) puffs tyre smoke (no sound). The yaw wraps at +-180: both bands.",
                f"{P}_TURN:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_turn;value=\"<caster.var.rc_now> - <caster.var.rc_yaw>\";type=FLOAT} @self",
                "  - setvariable{var=caster.rc_yaw;value=<caster.var.rc_now>;type=FLOAT} @self",
                f"  - skill{{s={P}_STEER_R}} @self",
                f"  - skill{{s={P}_STEER_L}} @self",
                f"  - skill{{s={P}_STEER_0}} @self",
                f"  - skill{{s={P}_SQUEAL}} @self",
                f"{P}_STEER_R:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_turn;range=2to358} true",
                "  - variableequals{var=caster.rc_steer;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_left;remove=true}} @self",
                f"  - state{{m={M};s=steer_right;p=2;li=2;lo=3}} @self",
                "  - setvariable{var=caster.rc_steer;value=1;type=INTEGER} @self",
                f"{P}_STEER_L:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_turn;range=-358to-2} true",
                "  - variableequals{var=caster.rc_steer;value=-1} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_right;remove=true}} @self",
                f"  - state{{m={M};s=steer_left;p=2;li=2;lo=3}} @self",
                "  - setvariable{var=caster.rc_steer;value=-1;type=INTEGER} @self",
                f"{P}_STEER_0:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_turn;range=-2to2} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_calm;amount=1} @self",
                f"  - skill{{s={P}_STRAIGHT}} @self",
                f"{P}_STRAIGHT:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_calm;range=3to999999} true",
                "  - variableequals{var=caster.rc_steer;value=0} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_left;remove=true}} @self",
                f"  - state{{m={M};s=steer_right;remove=true}} @self",
                "  - setvariable{var=caster.rc_steer;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_calm;value=0;type=INTEGER} @self",
                f"{P}_SQUEAL:",
                "  Cooldown: 0.4",
                "  Conditions:",
                "  - variableequals{var=caster.rc_gait;value=1} true",
                "  - variableinrange{var=caster.rc_turn;range=12to348} true",
                "  Skills:",
                f"  - particle{{p=cloud;a=4;hs=0.4;vs=0.05;s=0.03}} {part('wheel_rl')}",
                f"  - particle{{p=cloud;a=4;hs=0.4;vs=0.05;s=0.03}} {part('wheel_rr')}",
                ""]
        # ---- braking and the brakes' glow ----------------------------------------------------------------------
        out += ["# Braking: the driver's S while the car moves. The nose dives, the flap closes, the brakes glow",
                "# white-hot; after letting go they glow warm for 30 ticks, then go cold.",
                f"{P}_BRAKES:",
                "  Skills:",
                f"  - skill{{s={P}_BRAKE_ON}} @self",
                f"  - skill{{s={P}_BRAKE_OFF}} @self",
                f"  - skill{{s={P}_COOLING}} @self",
                f"{P}_BRAKE_ON:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_back;value=1} true",
                "  - variableequals{var=caster.rc_gait;value=1} true",
                "  - variableequals{var=caster.rc_braking;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=brake;p=3;li=2;lo=3}} @self",
                ] + brakes("FFFFFF") + [
                "  - setvariable{var=caster.rc_braking;value=1;type=INTEGER} @self",
                "  - sound{s=block.fire.extinguish;v=0.5;p=1.7} @self",
                f"  - skill{{s={P}_DRS_CLOSE}} @self",
                f"{P}_BRAKE_OFF:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_braking;value=1} true",
                "  - variableequals{var=caster.rc_back;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=brake;remove=true}} @self",
                ] + brakes("BE785A") + [
                "  - setvariable{var=caster.rc_braking;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.rc_cool;value=30;type=INTEGER} @self",
                f"{P}_COOLING:",
                "  Conditions:",
                "  - variableinrange{var=caster.rc_cool;range=1to999} true",
                "  Skills:",
                "  - variableadd{var=caster.rc_cool;amount=-1} @self",
                f"  - skill{{s={P}_COLD}} @self",
                f"{P}_COLD:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_cool;value=0} true",
                "  Skills:",
                ] + brakes("2E282C") + [
                "",
                "# DRS: space while driving opens the rear wing's flap (and the front wing's), space again, braking or",
                "# stopping closes them.",
                f"{P}_DRS_TOGGLE:",
                "  Skills:",
                f"  - skill{{s={P}_DRS_OPEN}} @self",
                f"  - skill{{s={P}_DRS_CLOSE}} @self",
                f"{P}_DRS_OPEN:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_gait;value=1} true",
                "  - variableequals{var=caster.rc_drs;value=0} true",
                "  - variableequals{var=caster.rc_braking;value=0} true",
                "  Skills:",
                f"  - state{{m={M};s=drs_close;remove=true}} @self",
                f"  - state{{m={M};s=drs_open;p=2;li=1;lo=1}} @self",
                "  - setvariable{var=caster.rc_drs;value=2;type=INTEGER} @self",
                "  - sound{s=block.piston.contract;v=0.5;p=1.8} @self",
                f"{P}_DRS_CLOSE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_drs;value=1} true",
                "  Skills:",
                f"  - state{{m={M};s=drs_open;remove=true}} @self",
                f"  - state{{m={M};s=drs_close;p=2;li=1;lo=1}} @self",
                "  - setvariable{var=caster.rc_drs;value=0;type=INTEGER} @self",
                "  - sound{s=block.piston.extend;v=0.5;p=1.8} @self",
                ""]
        # ---- lights, engine -----------------------------------------------------------------------------------
        out += ["# The rain light blinks (bright and dim every 3 ticks) while someone drives; dim when nobody does.",
                f"{P}_BLINK:",
                "  Skills:",
                f"  - skill{{s={P}_DRS_SETTLE}} @self",
                f"  - skill{{s={P}_BLINK_ON}} @self",
                f"  - skill{{s={P}_BLINK_OFF}} @self",
                f"  - skill{{s={P}_BLINK_IDLE}} @self",
                f"  - skill{{s={P}_BLINK_PARK}} @self",
                f"{P}_BLINK_PARK:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} false",
                "  - variableequals{var=caster.rc_blink;value=0} false",
                "  Skills:",
                f"  - tint{{m={M};p=glow_rain;c=505050}} @self",
                "  - setvariable{var=caster.rc_blink;value=0;type=INTEGER} @self",
                "# a DRS toggle sets rc_drs 2 for the press itself; it reads as open (1) from the next blink on",
                f"{P}_DRS_SETTLE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_drs;value=2} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_drs;value=1;type=INTEGER} @self",
                f"{P}_BLINK_ON:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} true",
                "  - variableequals{var=caster.rc_blink;value=0} true",
                "  Skills:",
                f"  - tint{{m={M};p=glow_rain;c=FFFFFF}} @self",
                "  - setvariable{var=caster.rc_blink;value=2;type=INTEGER} @self",
                f"{P}_BLINK_OFF:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_blink;value=1} true",
                "  Skills:",
                f"  - tint{{m={M};p=glow_rain;c=505050}} @self",
                "  - setvariable{var=caster.rc_blink;value=0;type=INTEGER} @self",
                "# (2 -> 1 here, so ON and OFF alternate a blink apart)",
                f"{P}_BLINK_IDLE:",
                "  Skills:",
                f"  - skill{{s={P}_BLINK_STEP}} @self",
                f"{P}_BLINK_STEP:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_blink;value=2} true",
                "  Skills:",
                "  - setvariable{var=caster.rc_blink;value=1;type=INTEGER} @self",
                "",
                "# The engine, while someone drives (all vanilla sounds): an idle hum parked; driving, a high whine (a",
                "# sped-up bee's buzz), the combustion (a blaze's burning, slowed) and the turbo spooling (a breeze's",
                "# whirl, sped up).",
                f"{P}_ENGINE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} true",
                "  Skills:",
                f"  - skill{{s={P}_ENGINE_IDLE}} @self",
                f"  - skill{{s={P}_ENGINE_RUN}} @self",
                f"{P}_ENGINE_IDLE:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_gait;value=1} false",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=0.6;p=1.0} @self",
                "  - sound{s=entity.blaze.burn;v=0.4;p=0.5} @self",
                f"{P}_ENGINE_RUN:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_gait;value=1} true",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.9} @self",
                "  - sound{s=entity.blaze.burn;v=0.7;p=0.6} @self",
                "  - sound{s=entity.breeze.whirl;v=0.45;p=1.9} @self",
                f"{P}_EXHAUST:",
                "  Conditions:",
                "  - variableequals{var=caster.rc_driven;value=1} true",
                "  Skills:",
                f"  - particle{{p=smoke;a=1;hs=0.05;vs=0.02;s=0.01}} {part('glow_rain')}",
                ""]
    return "\n".join(out)


README = """F1 racers (MythicMobs 5.13 + BetterModel 3.5, no other plugins)

Three paint jobs of the same modern F1 car: Eclipse (#13, violet and gold), Sunset (#21, cream, magenta and orange)
and Arcane (#66, charcoal and cyan), with the Adults Night Out sponsor livery.

Install: there is no plugin jar; copy these files into the MythicMobs and BetterModel folders already on the server:
  plugins/MythicMobs/Packs/Racer/packinfo.yml
  plugins/MythicMobs/Packs/Racer/Mobs/Racer.yml
  plugins/MythicMobs/Packs/Racer/Skills/Racer.yml
  plugins/BetterModel/models/racer_mount_eclipse.bbmodel
  plugins/BetterModel/models/racer_mount_sunset.bbmodel
  plugins/BetterModel/models/racer_mount_arcane.bbmodel
then run /bm reload (rebuilds the resource pack with the models) and /mm reload, and spawn one.

Spawn:  /mm mobs spawn RACER_ECLIPSE    (or RACER_SUNSET, RACER_ARCANE)
Remove: /mm mobs kill RACER_ECLIPSE     (/kill doesn't work: they are invincible)
Pick up: sneak + right-click an empty car: you get its spawn egg and the car goes (anyone can; not while
someone sits in it). Place the egg on the ground to get the car back. Give eggs: /mm eggs give <player> RACER_ECLIPSE

Driving: right-click anywhere on the car to sit in the cockpit. W drives, S brakes and reverses, the car turns to face
where you look, space revs the engine (and opens and closes the rear wing's flap, DRS, while driving), sneak gets out. One seat.
Speed: the car speeds up while W is held, from {lo:g} to {hi:g} blocks a second in about {ramp:.1f} s (8 steps), and drops
back to {lo:g} at once on S, or after half a second without W (it can't coast: like every BetterModel mount it moves only
while a key is held). Reversing goes at a quarter of the current speed. The wheels roll at every step. The steps are
RUNGS in tools/art/mounts/racer_ship.py (Options.MovementSpeed 1.0 is the 12-blocks-a-second reference they multiply).
What you see: the wheels rolling (with glowing brake discs showing through the spokes), the front wheels and the
steering wheel turning, the nose diving under braking and lifting at a launch, the wing flaps opening, the rain light
blinking, exhaust and tyre smoke. Sounds are vanilla (no extra resource pack) and play only with someone in the driver's
seat: an idle hum, an engine whine with combustion and a spooling turbo while driving, a rev with a turbo blow-off on
space and when pulling away. No drift or squeal sounds. The cars can't be pushed.

Climbing: the car drives up full blocks, and no part of it goes into the step: when a step comes within reach of the
nose (or the tail, reversing) the whole car rises a block before it gets there, and settles once it is up. Walls two
blocks high or more are not climbed. Snow layers, slabs, soul sand and other low blocks are driven over without lifting, and a parked car
never lifts; a lift that hasn't carried the car up within two seconds always comes down. Off a ledge the car stays level while it drops.

Indestructible: the cars can't be hurt or killed (Invincible: no damage of any kind, no suffocation in walls, no fire,
lava, fall, explosion or drowning damage), never despawn, can't be pushed or knocked back, renamed, leashed, or turned
into another mob by lightning. Their box is 1.6 blocks tall, so they can't drive under a one-block gap and the driver's
head never ends up inside a block.

Players need BetterModel's resource pack with the models in it (rebuilt by /bm reload, then sent to players again):
without it every part shows as a purple-black cube.
Spawn cars once the server has finished starting: BetterModel builds its models in the first seconds, and a car spawned
before that stays a plain pig (kill it with /mm mobs kill and spawn it again). Cars already in the world keep their
model across restarts.
Entity clearers: the car's click box and seat are BetterModel hitbox entities (armour stands and interactions). The car
tags them and itself CLE_PROTECTED (ClearLaggEnhanced spares that tag) on spawn, on load and every minute; with a
different clearing plugin, exclude that tag or those entity types near the car.
It runs no console commands: everything uses MythicMobs' own mechanics, so it adds nothing to the console.
Ownership, despawning and how players get a car are up to you.
"""


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    (MYTHIC / "Mobs").mkdir(parents=True, exist_ok=True)
    (MYTHIC / "Skills").mkdir(parents=True, exist_ok=True)
    for key in CARS:
        name, bb = ship_model(key)
        (MODELS / f"{name}.bbmodel").write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    (MYTHIC / "packinfo.yml").write_text("Name: Racer\nVersion: 1.0.0\nAuthor: Occultech\nDescription: F1 racer mounts\n",
                                         encoding="utf-8")
    (MYTHIC / "Mobs" / "Racer.yml").write_text(mob_yaml(), encoding="utf-8")
    (MYTHIC / "Skills" / "Racer.yml").write_text(skills_yaml(), encoding="utf-8")
    (PACK / "README.txt").write_text(README.format(lo=RUNGS[0], hi=RUNGS[-1], ramp=(len(RUNGS) - 1) * RUNG_TICKS / 20),
                                     encoding="utf-8")
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(PACK.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(PACK).as_posix())
    print("models", [f.name for f in MODELS.iterdir()], "speeds", RUNGS)


if __name__ == "__main__":
    main()
