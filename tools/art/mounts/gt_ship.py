"""The GT convertible mount, session 8: three rideable cars (MythicMobs + BetterModel, nothing else), made like the F1
racer (racer_ship.py) with the Subawu's passenger seats.

From session 7's three models (gt_s7.py: green, black, grey), this writes mounts/gt/:
- BetterModel/models/gt_mount_<paint job>.bbmodel: each session 7 model with
  - a `car` root bone holding everything that is drawn, so the `lift1` clip raises the whole car a block while its
    wheels and chassis keep their own clips;
  - sensor bones (empty) `sense_<n|nl|nr|t|tl|tr><0|1>` ahead of the nose (with a lead for the driving speed) and
    behind the tail, at ground level (0) and a block up (1), read through @modelpart; an `exhaust` bone at the pipes;
  - every length divided by SCALE (the carrier is a pig at Scale SCALE; BetterModel draws the model times it).
- MythicMobs/Packs/GT/: the mobs GT_GREEN, GT_BLACK, GT_GREY and their skills (generated below).
- README.txt, and the zip dist/gt-mount.zip (mounts/gt/ as it lands in plugins/).

Seats: four. The driver's (front left) and three passengers' (front right, rear left, rear right). BetterModel counts
a seat as taken only while its rider can steer, so the pack counts riders itself, as the Subawu does (players carry
gt_rides = the car's uuid and gt_seat = 1-4; the car keeps gt_takenN).

Climbing, steering, the speed ladder: as the racer (see racer_ship.py), retuned for a road car.

Run from the repository root: python tools/art/mounts/gt_ship.py
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(ROOT / "tools" / "art" / "mounts"))
from bosskit.bbmodel import _uuid  # noqa: E402
import gt_s7 as s7  # noqa: E402
import gt_take3 as t2  # noqa: E402
import racer_ship as rs  # noqa: E402

PACK = ROOT / "mounts/gt"
MODELS = PACK / "BetterModel/models"
MYTHIC = PACK / "MythicMobs/Packs/GT"
ZIP = ROOT / "dist/gt-mount.zip"
SCALE = 1.8                                    # the carrier pig's Scale: its box 0.9 x 1.8 = 1.62 blocks
SPEED = s7.SPEED                               # blocks a second the drive clip rolls the wheels for
# The speed ladder: a road car, a little gentler than the racer (12 blocks a second per point of MovementSpeed).
RUNGS = [4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0]
RUNG_TICKS = 5                                 # 7 steps x 5 ticks: the top in 1.75 s
IDLE_TICKS = 10
MOVEMENT_SPEED = 1.0
CARS = {   # paint job: (mob, display)
    "green": ("GT_GREEN", "&2&lGT &7Green"),
    "black": ("GT_BLACK", "&8&lGT &7Matte Black"),
    "grey": ("GT_GREY", "&7&lGT &fGrey"),
}
DRAWN_ROOTS = ("chassis", "steer_fl", "steer_fr", "wheel_rl", "wheel_rr")
U = t2.U
NOSE, TAIL, HALF = t2.ZNOSE * U, t2.ZTAIL * U, 18.0
LEAD = 40.0                                    # units ahead of the nose: 3 ticks at the top speed
SENSORS = {
    "n": (0.0, NOSE - LEAD), "nl": (-HALF, NOSE - LEAD), "nr": (HALF, NOSE - LEAD),
    "t": (0.0, TAIL + 8.0), "tl": (-HALF, TAIL + 8.0), "tr": (HALF, TAIL + 8.0),
}
LEVELS = {0: 14.4, 1: 30.4}                   # sensor heights (units): 0.9 of a block up, the ground-level block; 1.9 up, the block above it. 0.9, not 0.5: on a snow layer, a slab or soul sand a sensor half a block up read the car's own floor as a step and the lift never came down
EXHAUST = (0.0, t2.PIPE_Y * U, TAIL + 2.0)
PASSENGER_SEATS = (2, 3, 4)
TAIL_TINT = {"off": "404040", "running": "8C8C8C", "braking": "FFFFFF"}
HEAD_TINT = {"off": "505050", "on": "FFFFFF"}


# ==== the models ========================================================================================================

def _group(name, origin, model):
    return {"name": name, "origin": list(origin), "rotation": [0, 0, 0], "color": 0,
            "uuid": _uuid(f"{model}/group/{name}"), "export": True, "mirror_uv": False, "isOpen": False,
            "locked": False, "visibility": True, "autouv": 0}


def ship_model(key):
    bb = json.loads((s7.OUT / f"gt_mount_rig_{key}.bbmodel").read_text(encoding="utf-8"))
    name = f"gt_mount_{key}"
    bb["name"] = name
    for t in bb["textures"]:
        t["name"] = f"{name}.png"
    car = _group("car", (0, 0, 0), name)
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
    empties = [(f"sense_{s}{lvl}", (x, y, z)) for s, (x, z) in SENSORS.items() for lvl, y in LEVELS.items()]
    empties.append(("exhaust", EXHAUST))
    for nm, o in empties:
        g = _group(nm, o, name)
        bb["groups"].append(dict(g))
        bb["outliner"].append(dict(g, children=[]))
    frames = [{"channel": "position", "data_points": [{"x": 0, "y": 16.0, "z": 0}], "time": t, "color": -1,
               "uuid": _uuid(f"{name}/lift1/{t}"), "interpolation": "linear"} for t in (0, 0.05)]
    bb["animations"].append({"uuid": _uuid(f"{name}/anim/lift1"), "name": "lift1", "loop": "hold", "override": True,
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
        a["override"] = True                   # untouched bones freeze otherwise (the racer's lesson)
        for an in a["animators"].values():
            for f in an["keyframes"]:
                if f["channel"] == "position":
                    for p in f["data_points"]:
                        for c in ("x", "y", "z"):
                            p[c] = round(float(p[c]) * k, 4)
    return name, bb


# ==== the Mythic pack ===================================================================================================

def mob_yaml():
    out = ["# The GT convertibles: a pig wearing each car's model (BetterModel gt_mount_<paint job>), made like the F1",
           "# racer and the Subawu. Skills: ../Skills/GT.yml. Spawn: /mm mobs spawn GT_GREEN (or GT_BLACK, GT_GREY)",
           "# Remove: /mm mobs kill GT_GREEN (/kill doesn't work: they are invincible)", ""]
    for key, (mob, display) in CARS.items():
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
                "    # so no rider's head ends up inside a block. The model is made for this scale: change both",
                f"    Scale: {SCALE}",
                "    # the speed ladder's reference (12 blocks a second): the skills set the speed with setspeed{s=..}",
                f"    # (multiples of this), from {RUNGS[0]:g} to {RUNGS[-1]:g} blocks a second; RUNGS in tools/art/mounts/gt_ship.py",
                f"    MovementSpeed: {MOVEMENT_SPEED}",
                "  # drives up full blocks by itself (a top-level key, not under Options); the skills lift the car early",
                "  StepHeight: 1.0",
                "  AIGoalSelectors:",
                "  - clear",
                "  AITargetSelectors:",
                "  - clear",
                "  Skills:",
                f"  - model{{m=gt_mount_{key}}} @self ~onSpawn",
                "  - bodyrotation{mh=30;mnh=-30;rde=0;rdu=1} @self ~onSpawn",
                f"  - attributeModifier{{attr=JUMP_STRENGTH;op=MULTIPLY_SCALAR_1;amount=-1;name=gt_{key}_no_jump}} @self ~onSpawn",
                f"  - skill{{s={P}_SETUP}} @self ~onSpawn",
                f"  - skill{{s={P}_SETUP}} @self ~onLoad",
                f"  - skill{{s={P}_PROTECT}} @self ~onSpawn",
                f"  - skill{{s={P}_PROTECT}} @self ~onLoad",
                f"  - skill{{s={P}_PROTECT}} @self ~onTimer:1200",
                f"  - skill{{s={P}_PARKED}} @self ~onTimer:1200",
                f"  - skill{{s={P}_CLICKED}} @trigger ~onInteract",
                f"  - skill{{s={P}_TICK}} @self ~onTimer:1",
                f"  - skill{{s={P}_ENGINE}} @self ~onTimer:30",
                f"  - skill{{s={P}_EXHAUST}} @self ~onTimer:6",
                ""]
    return "\n".join(out)


def skills_yaml():
    out = ["# The GT convertibles' skills (mobs in ../Mobs/GT.yml), one set per car (each names its own model).", ""]
    for key, (mob, _) in CARS.items():
        P, M = mob, f"gt_mount_{key}"
        part = lambda p: f"@modelpart{{m={M};p={p}}}"          # noqa: E731
        tail = lambda s: f"  - tint{{m={M};p=glow_tail;c={TAIL_TINT[s]}}} @self"   # noqa: E731
        head = lambda s: f"  - tint{{m={M};p=glow_head;c={HEAD_TINT[s]}}} @self"   # noqa: E731
        out += [f"# ==== {key} ({mob}) " + "=" * (100 - len(key) - len(mob)), ""]
        # ---- riding: four seats ---------------------------------------------------------------------------------
        out += ["# Riding: a right-click anywhere on the car (its click box passes clicks to the pig) seats the player:",
                "# in the driver's seat (front left) when it is free, else in the first free passenger's seat (front",
                "# right, then the back row; nobody when all are full). W/S drive and reverse (S also brakes), the car",
                "# turns to where the driver looks, space revs the engine, sneak gets out. When the driver gets out the",
                "# passengers do too (with only passengers aboard BetterModel moves the pig by itself: the Subawu lesson).",
                "# Who sits where is counted by the pack (SEATS), not by BetterModel, which keeps a rider who got out.",
                "# Sneak + right-click on an empty car picks it up: the player gets its spawn egg (place it to spawn the",
                "# car again) and the car goes. Like the Orrery. Anyone can, but only while nobody sits in it.",
                f"{P}_PICKUP:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} false",
                "  - variableequals{var=caster.gt_carried;value=1} false",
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
                f"  - skill{{s={P}_MOUNT_PASSENGER}}",
                f"  - skill{{s={P}_MOUNT_DRIVER}}",
                f"{P}_MOUNT_PASSENGER:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  TargetConditions:",
                "  - isplayer true",
                "  - crouching false",
                "  - mounted false",
                "  Skills:",
                ] + [f"  - skill{{s={P}_SEAT{n}_TRY}}" for n in PASSENGER_SEATS]
        for n in PASSENGER_SEATS:
            out += [f"{P}_SEAT{n}_TRY:",
                    "  Conditions:",
                    f"  - variableequals{{var=caster.gt_taken{n};value=1}} false",
                    "  TargetConditions:",
                    "  - mounted false",
                    "  Skills:",
                    f"  - mountmodel{{mid={M};seat=seat{n};drive=false;mode=walking}}",
                    f"  - setvariable{{var=caster.gt_taken{n};value=1;type=INTEGER}} @self",
                    "  - setvariable{var=target.gt_rides;value=<caster.uuid>;type=STRING}",
                    f"  - setvariable{{var=target.gt_seat;value={n};type=INTEGER}}",
                    "  - setvariable{var=target.gt_drives;value=none;type=STRING}",
                    "  - sound{s=block.iron_door.close;v=0.5;p=1.5} @self"]
        out += [f"{P}_MOUNT_DRIVER:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} false",
                "  TargetConditions:",
                "  - isplayer true",
                "  - crouching false",
                "  - mounted false",
                "  Skills:",
                f"  - mountmodel{{mid={M};seat=seat;drive=true;mode=walking}}",
                "  - setvariable{var=target.gt_drives;value=<caster.uuid>;type=STRING}",
                "  - setvariable{var=target.gt_rides;value=<caster.uuid>;type=STRING}",
                "  - setvariable{var=target.gt_seat;value=1;type=INTEGER}",
                "  - setvariable{var=caster.gt_driven;value=1;type=INTEGER} @self",
                "  - sound{s=block.iron_door.close;v=0.6;p=1.3} @self",
                "  - delay 4",
                "  - sound{s=entity.minecart.riding;v=0.5;p=1.7} @self",
                "  - delay 6",
                "  - sound{s=entity.firework_rocket.blast;v=0.6;p=0.5} @self",
                "  - sound{s=entity.blaze.burn;v=0.8;p=0.5} @self",
                "  - sound{s=entity.bee.loop;v=0.6;p=0.8} @self",
                f"  - particle{{p=campfire_cosy_smoke;a=5;hs=0.1;vs=0.05;s=0.02}} {part('exhaust')}",
                "",
                "# Who is in the car: every seated player within 2.6 blocks of the pig who sat down in this car",
                "# (gt_rides: the car's uuid; gt_seat: 1 the driver's, 2-4 the passengers'). Every tick and click.",
                f"{P}_SEATS:",
                "  Skills:",
                "  - setvariable{var=caster.gt_driven;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_carried;value=0;type=INTEGER} @self",
                ] + [f"  - setvariable{{var=caster.gt_taken{n};value=0;type=INTEGER}} @self" for n in PASSENGER_SEATS] + [
                f"  - skill{{s={P}_SEAT_DRIVER}} @PlayersInRadius{{r=2.6}}",
                f"  - skill{{s={P}_SEAT_PASSENGER}} @PlayersInRadius{{r=2.6}}",
                f"  - skill{{s={P}_DRIVER_GONE}} @self",
                f"{P}_SEAT_DRIVER:",
                "  TargetConditions:",
                "  - mounted true",
                "  - stringequals{val1=<target.var.gt_drives>;val2=<caster.uuid>} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_driven;value=1;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_now;value=<target.l.yaw>;type=FLOAT} @self",
                "  - setvariable{var=caster.gt_back;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_fwd;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_KEY_BACK}}",
                f"  - skill{{s={P}_KEY_FWD}}",
                f"  - skill{{s={P}_KEY_REV}}",
                f"{P}_SEAT_PASSENGER:",
                "  TargetConditions:",
                "  - mounted true",
                "  - stringequals{val1=<target.var.gt_rides>;val2=<caster.uuid>} true",
                "  - stringequals{val1=<target.var.gt_drives>;val2=<caster.uuid>} false",
                "  Skills:",
                "  - setvariable{var=caster.gt_carried;value=1;type=INTEGER} @self",
                ] + [f"  - skill{{s={P}_TAKEN{n}}}" for n in PASSENGER_SEATS]
        for n in PASSENGER_SEATS:
            out += [f"{P}_TAKEN{n}:",
                    "  TargetConditions:",
                    f"  - variableequals{{var=target.gt_seat;value={n}}} true",
                    "  Skills:",
                    f"  - setvariable{{var=caster.gt_taken{n};value=1;type=INTEGER}} @self"]
        out += [f"{P}_DRIVER_GONE:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} false",
                "  - variableequals{var=caster.gt_carried;value=1} true",
                "  Skills:",
                "  - dismountallmodel{seat=" + ",".join(f"seat{n}" for n in PASSENGER_SEATS) + "} @self",
                f"{P}_KEY_BACK:",
                "  TargetConditions:",
                "  - input{key=backward} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_back;value=1;type=INTEGER} @self",
                f"{P}_KEY_FWD:",
                "  TargetConditions:",
                "  - input{key=forward} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_fwd;value=1;type=INTEGER} @self",
                f"{P}_KEY_REV:",
                "  Cooldown: 0.8",
                "  TargetConditions:",
                "  - input{key=jump} true",
                "  Skills:",
                f"  - skill{{s={P}_REV}} @self",
                "# A rev: the V8 climbing in four steps over its burble, then the turbos' blow-off.",
                f"{P}_REV:",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=1.0;p=0.9} @self",
                "  - sound{s=entity.blaze.burn;v=0.9;p=0.5} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.1} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.35} @self",
                "  - sound{s=entity.breeze.whirl;v=0.5;p=1.5} @self",
                "  - delay 2",
                "  - sound{s=entity.bee.loop;v=1.0;p=1.55} @self",
                "  - sound{s=entity.blaze.burn;v=0.9;p=0.65} @self",
                "  - delay 5",
                "  - sound{s=block.fire.extinguish;v=0.6;p=1.5} @self",
                f"  - particle{{p=smoke;a=5;hs=0.1;vs=0.04;s=0.02}} {part('exhaust')}",
                "",
                "# Entity clearers: the click box and seats are BetterModel hitbox entities; CLE_PROTECTED is the tag",
                "# ClearLaggEnhanced spares. Mythic's own tag mechanic (silent), and only on what isn't tagged yet.",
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
                "# ---- set up: variables, the parked clip, the lights off ----",
                f"{P}_SETUP:",
                "  Skills:",
                ] + [f"  - setvariable{{var=caster.{v};value=0;type={t}}} @self" for v, t in (
                    ("gt_gait", "INTEGER"), ("gt_still", "INTEGER"), ("gt_driven", "INTEGER"), ("gt_carried", "INTEGER"),
                    ("gt_back", "INTEGER"), ("gt_braking", "INTEGER"), ("gt_steer", "INTEGER"), ("gt_lift", "INTEGER"),
                    ("gt_want", "INTEGER"), ("gt_l", "INTEGER"), ("gt_hold", "INTEGER"), ("gt_lit", "INTEGER"),
                    ("gt_yaw", "FLOAT"), ("gt_now", "FLOAT"), ("gt_turn", "FLOAT"), ("gt_dy", "FLOAT"),
                    ("gt_calm", "INTEGER"), ("gt_fwd", "INTEGER"), ("gt_gear", "INTEGER"), ("gt_up", "INTEGER"),
                    ("gt_idle", "INTEGER"), ("gt_lifted", "INTEGER"), ("gt_rest", "INTEGER"))] + [
                f"  - setvariable{{var=caster.gt_taken{n};value=0;type=INTEGER}} @self" for n in PASSENGER_SEATS] + [
                f"  - skill{{s={P}_RUNG_0}} @self",
                "  - setvariable{var=caster.gt_py;value=<caster.l.y>;type=FLOAT} @self",
                "  - settrackedlocation @selflocation",
                f"  - skill{{s={P}_PARKED}} @self",
                f"{P}_PARKED:",
                "  Skills:",
                "  - delay 2",
                f"  - state{{m={M};s=park;p=0;li=4;lo=4}} @self",
                f"  - state{{m={M};s=ground;p=8;li=0;lo=0}} @self",
                f"  - skill{{s={P}_LIGHTS_OFF_NOW}} @self",
                f"{P}_LIGHTS_OFF_NOW:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} false",
                "  Skills:",
                tail("off"), head("off"),
                "  - setvariable{var=caster.gt_lit;value=0;type=INTEGER} @self",
                ""]
        # ---- the tick -----------------------------------------------------------------------------------------
        out += ["# Every tick: who rides, the lights, moving or not, the climb, steering, braking, the gears.",
                f"{P}_TICK:",
                "  Conditions:",
                "  - variableisset{var=caster.gt_py} true",
                "  Skills:",
                f"  - skill{{s={P}_SEATS}} @self",
                f"  - skill{{s={P}_LIGHTS}} @self",
                f"  - skill{{s={P}_CLIMB}} @self",
                f"  - skill{{s={P}_MOVING}} @self",
                f"  - skill{{s={P}_DRIVE}} @self",
                f"  - skill{{s={P}_STILL}} @self",
                f"  - skill{{s={P}_TURN}} @self",
                f"  - skill{{s={P}_BRAKES}} @self",
                f"  - skill{{s={P}_GEARS}} @self",
                "  - settrackedlocation @selflocation",
                "",
                "# The lights: the day-light brows and the taillights come on with a driver and go off without one",
                "# (tinted only when that changes).",
                f"{P}_LIGHTS:",
                "  Skills:",
                f"  - skill{{s={P}_LIGHTS_ON}} @self",
                f"  - skill{{s={P}_LIGHTS_OFF}} @self",
                f"{P}_LIGHTS_ON:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  - variableequals{var=caster.gt_lit;value=0} true",
                "  Skills:",
                tail("running"), head("on"),
                "  - setvariable{var=caster.gt_lit;value=1;type=INTEGER} @self",
                f"{P}_LIGHTS_OFF:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} false",
                "  - variableequals{var=caster.gt_lit;value=1} true",
                "  Skills:",
                tail("off"), head("off"),
                "  - setvariable{var=caster.gt_lit;value=0;type=INTEGER} @self",
                "",
                "# Moving: more than 0.03 blocks in a tick. drive starts at once, with the launch when the car pulls",
                "# away; it stops after 4 still ticks in a row.",
                f"{P}_MOVING:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_still;value=0;type=INTEGER} @self",
                f"{P}_DRIVE:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} true",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  - variableequals{var=caster.gt_gait;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=launch;p=3;li=1;lo=3}} @self",
                "  - setvariable{var=caster.gt_gait;value=1;type=INTEGER} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                f"  - skill{{s={P}_REV}} @self",
                f"{P}_STILL:",
                "  Conditions:",
                "  - distancefromtrackedlocation{d=>0.03} false",
                "  - variableequals{var=caster.gt_gait;value=1} true",
                "  Skills:",
                "  - variableadd{var=caster.gt_still;amount=1} @self",
                f"  - skill{{s={P}_STOP}} @self",
                f"{P}_STOP:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_still;value=4} true",
                "  Skills:",
                f"  - state{{m={M};s=drive;remove=true}} @self",
                "  - setvariable{var=caster.gt_gait;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_still;value=0;type=INTEGER} @self",
                ""]
        # ---- the speed ladder ---------------------------------------------------------------------------------
        rungs = []
        for i, v in enumerate(RUNGS):
            rungs += [f"{P}_RUNG_{i}:",
                      "  Conditions:",
                      f"  - variableequals{{var=caster.gt_gear;value={i}}} true",
                      "  Skills:",
                      f"  - setspeed{{s={v / 12.0:.4f}}} @self",
                      f"  - skill{{s={P}_ROLL_{i}}} @self",
                      f"{P}_ROLL_{i}:",
                      "  Conditions:",
                      "  - variableequals{var=caster.gt_gait;value=1} true",
                      "  Skills:",
                      f"  - state{{m={M};s=drive;p=1;li=0;lo=3;sp={v / SPEED:.4f}}} @self"]
        out += ["# The speed ladder: gt_gear 0-%d (%s blocks a second). Holding W climbs a rung every %d ticks; S" % (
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
                "  - variableequals{var=caster.gt_fwd;value=1} true",
                "  - variableequals{var=caster.gt_back;value=0} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_idle;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.gt_up;amount=1} @self",
                f"  - skill{{s={P}_GEAR_UP}} @self",
                f"{P}_GEAR_UP:",
                "  Conditions:",
                f"  - variableinrange{{var=caster.gt_up;range={RUNG_TICKS}to99999}} true",
                f"  - variableinrange{{var=caster.gt_gear;range=0to{len(RUNGS) - 2}}} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_up;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.gt_gear;amount=1} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                f"  - skill{{s={P}_SHIFT}} @self",
                f"{P}_GEAR_IDLE:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_fwd;value=0} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_up;value=0;type=INTEGER} @self",
                "  - variableadd{var=caster.gt_idle;amount=1} @self",
                f"  - skill{{s={P}_GEAR_RESET_IDLE}} @self",
                f"{P}_GEAR_RESET_IDLE:",
                "  Conditions:",
                f"  - variableinrange{{var=caster.gt_idle;range={IDLE_TICKS}to99999}} true",
                "  - variableequals{var=caster.gt_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_BACK:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_back;value=1} true",
                "  - variableequals{var=caster.gt_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_GONE:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=0} true",
                "  - variableequals{var=caster.gt_gear;value=0} false",
                "  Skills:",
                f"  - skill{{s={P}_GEAR_ZERO}} @self",
                f"{P}_GEAR_ZERO:",
                "  Skills:",
                "  - setvariable{var=caster.gt_gear;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_up;value=0;type=INTEGER} @self",
                f"  - skill{{s={P}_RUNG}} @self",
                "# a gear change: the turbo's flutter",
                f"{P}_SHIFT:",
                "  Skills:",
                "  - sound{s=entity.breeze.whirl;v=0.3;p=1.6} @self",
                f"{P}_RUNG:",
                "  Skills:",
                ] + [f"  - skill{{s={P}_RUNG_{i}}} @self" for i in range(len(RUNGS))] + rungs + [
                ""]
        # ---- climbing (as the racer) ------------------------------------------------------------------------------
        pts = []
        for s in SENSORS:
            pts += [f"{P}_PT_{s.upper()}:",
                    "  Skills:",
                    "  - setvariable{var=caster.gt_l;value=0;type=INTEGER} @self",
                    f"  - skill{{s={P}_LOW}} {part(f'sense_{s}0')}",
                    f"  - skill{{s={P}_HIGH}} {part(f'sense_{s}1')}",
                    f"  - skill{{s={P}_WANT}} @self"]
        out += ["# Climbing: as the F1 racer (tools/art/mounts/racer_ship.py). A sensor ahead of the nose or behind the",
                "# tail whose ground-level block is solid and whose block above is free asks for the lift; the car rises a",
                "# block (lift1) before it gets there and settles the tick the pig has stepped up; off a ledge it stays",
                "# level while it drops.",
                f"{P}_CLIMB:",
                "  Skills:",
                "  - setvariable{var=caster.gt_dy;value=\"<caster.l.y> - <caster.var.gt_py>\";type=FLOAT} @self",
                "  - setvariable{var=caster.gt_py;value=<caster.l.y>;type=FLOAT} @self",
                "  - setvariable{var=caster.gt_want;value=0;type=INTEGER} @self",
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
                f"  - blocktype{{t={rs.PASSABLE}}} false",
                "  Skills:",
                "  - setvariable{var=caster.gt_l;value=1;type=INTEGER} @self",
                f"{P}_HIGH:",
                "  TargetConditions:",
                f"  - blocktype{{t={rs.PASSABLE}}} false",
                "  Skills:",
                "  - setvariable{var=caster.gt_l;value=0;type=INTEGER} @self",
                f"{P}_WANT:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_l;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_want;value=1;type=INTEGER} @self",
                f"{P}_FALLING:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_dy;range=-10to-0.12} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_want;value=1;type=INTEGER} @self",
                "# Parked (not rolling), a car never lifts: a step just ahead of a parked nose kept it up for good.",
                f"{P}_PARKED_LEVEL:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_gait;value=1} false",
                "  Skills:",
                "  - setvariable{var=caster.gt_want;value=0;type=INTEGER} @self",
                "# A lift that hasn't seen the car step up within 40 ticks drops, and no new lift comes for 20 ticks:",
                "# whatever the sensors read, the car is never left floating.",
                f"{P}_LIFT_REST:",
                "  Skills:",
                f"  - skill{{s={P}_LIFT_COUNT}} @self",
                f"  - skill{{s={P}_LIFT_TIMEOUT}} @self",
                f"  - skill{{s={P}_LIFT_RESTING}} @self",
                f"{P}_LIFT_COUNT:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_lift;value=1} true",
                "  Skills:",
                "  - variableadd{var=caster.gt_lifted;amount=1} @self",
                f"{P}_LIFT_TIMEOUT:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_lifted;range=40to999999} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_lifted;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_rest;value=20;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_hold;value=0;type=INTEGER} @self",
                f"{P}_LIFT_RESTING:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_rest;range=1to99} true",
                "  Skills:",
                "  - variableadd{var=caster.gt_rest;amount=-1} @self",
                "  - setvariable{var=caster.gt_want;value=0;type=INTEGER} @self",
                f"{P}_HOLD:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_want;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_hold;value=5;type=INTEGER} @self",
                f"{P}_DECAY:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_want;value=1} false",
                "  - variableinrange{var=caster.gt_hold;range=1to99} true",
                "  Skills:",
                "  - variableadd{var=caster.gt_hold;amount=-1} @self",
                f"{P}_ROSE:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_dy;range=0.4to10} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_hold;value=0;type=INTEGER} @self",
                f"{P}_UP:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_hold;range=1to99} true",
                "  - variableequals{var=caster.gt_lift;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=lift1;p=9;li=2;lo=1}} @self",
                "  - setvariable{var=caster.gt_lift;value=1;type=INTEGER} @self",
                f"{P}_DOWN:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_hold;range=-99to0} true",
                "  - variableequals{var=caster.gt_lift;value=1} true",
                "  Skills:",
                f"  - state{{m={M};s=lift1;remove=true;lo=0}} @self",
                f"  - state{{m={M};s=ground;p=8;li=0;lo=0}} @self",
                "  - setvariable{var=caster.gt_lift;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_lifted;value=0;type=INTEGER} @self",
                ""]
        # ---- steering -------------------------------------------------------------------------------------------
        out += ["# Steering: how far the driver turned since the last tick (the car follows their look). Past 2 degrees",
                "# a tick the front wheels and the steering wheel turn that way; they straighten after 3 calm ticks. A",
                "# hard turn while driving puffs tyre smoke (no sound). The yaw wraps at +-180: both bands.",
                f"{P}_TURN:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  Skills:",
                "  - setvariable{var=caster.gt_turn;value=\"<caster.var.gt_now> - <caster.var.gt_yaw>\";type=FLOAT} @self",
                "  - setvariable{var=caster.gt_yaw;value=<caster.var.gt_now>;type=FLOAT} @self",
                f"  - skill{{s={P}_STEER_R}} @self",
                f"  - skill{{s={P}_STEER_L}} @self",
                f"  - skill{{s={P}_STEER_0}} @self",
                f"  - skill{{s={P}_SMOKE}} @self",
                f"{P}_STEER_R:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_turn;range=2to358} true",
                "  - variableequals{var=caster.gt_steer;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_left;remove=true}} @self",
                f"  - state{{m={M};s=steer_right;p=2;li=2;lo=3}} @self",
                "  - setvariable{var=caster.gt_steer;value=1;type=INTEGER} @self",
                f"{P}_STEER_L:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_turn;range=-358to-2} true",
                "  - variableequals{var=caster.gt_steer;value=-1} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_right;remove=true}} @self",
                f"  - state{{m={M};s=steer_left;p=2;li=2;lo=3}} @self",
                "  - setvariable{var=caster.gt_steer;value=-1;type=INTEGER} @self",
                f"{P}_STEER_0:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_turn;range=-2to2} true",
                "  Skills:",
                "  - variableadd{var=caster.gt_calm;amount=1} @self",
                f"  - skill{{s={P}_STRAIGHT}} @self",
                f"{P}_STRAIGHT:",
                "  Conditions:",
                "  - variableinrange{var=caster.gt_calm;range=3to999999} true",
                "  - variableequals{var=caster.gt_steer;value=0} false",
                "  Skills:",
                f"  - state{{m={M};s=steer_left;remove=true}} @self",
                f"  - state{{m={M};s=steer_right;remove=true}} @self",
                "  - setvariable{var=caster.gt_steer;value=0;type=INTEGER} @self",
                "  - setvariable{var=caster.gt_calm;value=0;type=INTEGER} @self",
                f"{P}_SMOKE:",
                "  Cooldown: 0.4",
                "  Conditions:",
                "  - variableequals{var=caster.gt_gait;value=1} true",
                "  - variableinrange{var=caster.gt_turn;range=12to348} true",
                "  Skills:",
                f"  - particle{{p=cloud;a=4;hs=0.4;vs=0.05;s=0.03}} {part('wheel_rl')}",
                f"  - particle{{p=cloud;a=4;hs=0.4;vs=0.05;s=0.03}} {part('wheel_rr')}",
                ""]
        # ---- braking: the nose dives, the brake lights come on ----------------------------------------------------
        out += ["# Braking: the driver's S while the car moves. The nose dives and the brake lights come on.",
                f"{P}_BRAKES:",
                "  Skills:",
                f"  - skill{{s={P}_BRAKE_ON}} @self",
                f"  - skill{{s={P}_BRAKE_OFF}} @self",
                f"{P}_BRAKE_ON:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_back;value=1} true",
                "  - variableequals{var=caster.gt_gait;value=1} true",
                "  - variableequals{var=caster.gt_braking;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=brake;p=3;li=2;lo=3}} @self",
                tail("braking"),
                "  - setvariable{var=caster.gt_braking;value=1;type=INTEGER} @self",
                f"{P}_BRAKE_OFF:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_braking;value=1} true",
                "  - variableequals{var=caster.gt_back;value=1} false",
                "  Skills:",
                f"  - state{{m={M};s=brake;remove=true}} @self",
                tail("running"),
                "  - setvariable{var=caster.gt_braking;value=0;type=INTEGER} @self",
                "",
                "# The engine, while someone drives (all vanilla sounds): a V8's burble parked (a slowed bee's buzz under",
                "# a blaze's burning); driving, the note higher with the turbos spooling (a breeze's whirl).",
                f"{P}_ENGINE:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  Skills:",
                f"  - skill{{s={P}_ENGINE_IDLE}} @self",
                f"  - skill{{s={P}_ENGINE_RUN}} @self",
                f"{P}_ENGINE_IDLE:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_gait;value=1} false",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=0.5;p=0.75} @self",
                "  - sound{s=entity.blaze.burn;v=0.5;p=0.5} @self",
                f"{P}_ENGINE_RUN:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_gait;value=1} true",
                "  Skills:",
                "  - sound{s=entity.bee.loop;v=0.9;p=1.35} @self",
                "  - sound{s=entity.blaze.burn;v=0.7;p=0.55} @self",
                "  - sound{s=entity.breeze.whirl;v=0.35;p=1.5} @self",
                f"{P}_EXHAUST:",
                "  Conditions:",
                "  - variableequals{var=caster.gt_driven;value=1} true",
                "  Skills:",
                f"  - particle{{p=smoke;a=1;hs=0.05;vs=0.02;s=0.01}} {part('exhaust')}",
                ""]
    return "\n".join(out)


README = """GT convertibles (MythicMobs 5.13 + BetterModel 3.5, no other plugins)

Three paint jobs of the same grand-tourer convertible: Green (the main car), Matte Black (red accent lines) and Grey.

Install: there is no plugin jar; copy these files into the MythicMobs and BetterModel folders already on the server:
  plugins/MythicMobs/Packs/GT/packinfo.yml
  plugins/MythicMobs/Packs/GT/Mobs/GT.yml
  plugins/MythicMobs/Packs/GT/Skills/GT.yml
  plugins/BetterModel/models/gt_mount_green.bbmodel
  plugins/BetterModel/models/gt_mount_black.bbmodel
  plugins/BetterModel/models/gt_mount_grey.bbmodel
then run /bm reload (rebuilds the resource pack with the models) and /mm reload, and spawn one.

Spawn:  /mm mobs spawn GT_GREEN    (or GT_BLACK, GT_GREY)
Remove: /mm mobs kill GT_GREEN     (/kill doesn't work: they are invincible)
Pick up: sneak + right-click an empty car: you get its spawn egg and the car goes (anyone can; not while
someone sits in it). Place the egg on the ground to get the car back. Give eggs: /mm eggs give <player> GT_GREEN

Seats: four. Right-click anywhere on the car: the first player takes the driver's seat (front left), the next ones the
front passenger's seat, then the back row. Sneak gets out. When the driver gets out, the passengers do too.
Driving: W drives, S brakes and reverses, the car turns to face where the driver looks, space revs the engine.
Speed: the car speeds up while W is held, from {lo:g} to {hi:g} blocks a second in about {ramp:.2f} s (8 steps), and
drops back to {lo:g} at once on S, or after half a second without W (it can't coast: like every BetterModel mount it
moves only while a key is held). The wheels roll at every step. The steps are RUNGS in tools/art/mounts/gt_ship.py.
What you see: the wheels rolling, the front wheels and the steering wheel turning, the nose diving under braking and
lifting at a launch, the headlights' day lights and the taillights on while someone drives, the brake lights under
braking, exhaust and tyre smoke. Sounds are vanilla and play only with someone in the driver's seat: a V8 burble, the
engine note with spooling turbos while driving, a rev with a blow-off on space and when pulling away.

Climbing: the car drives up full blocks, and no part of it goes into the step: when a step comes within reach of the
nose (or the tail, reversing) the whole car rises a block before it gets there. Walls two blocks high or more are not
climbed. Snow layers, slabs, soul sand and other low blocks are driven over without lifting, and a parked car
never lifts; a lift that hasn't carried the car up within two seconds always comes down. Off a ledge the car stays level while it drops.

Indestructible: the cars can't be hurt or killed (no damage of any kind, no suffocation in walls), never despawn, can't
be pushed or knocked back, renamed, leashed, or turned into another mob by lightning. Their box is 1.6 blocks tall, so
they can't drive under a one-block gap and no rider's head ends up inside a block.

Players need BetterModel's resource pack with the models in it (rebuilt by /bm reload, then sent to players again).
Spawn cars once the server has finished starting (a car spawned before BetterModel has built its models stays a plain
pig: kill it with /mm mobs kill and spawn it again). Cars already in the world keep their model across restarts.
Entity clearers: the car's click box and seats are BetterModel hitbox entities (armour stands and interactions). The
car tags them and itself CLE_PROTECTED (ClearLaggEnhanced spares that tag) on spawn, on load and every minute.
It runs no console commands: everything uses MythicMobs' own mechanics, so it adds nothing to the console.
"""


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    (MYTHIC / "Mobs").mkdir(parents=True, exist_ok=True)
    (MYTHIC / "Skills").mkdir(parents=True, exist_ok=True)
    for key in CARS:
        name, bb = ship_model(key)
        (MODELS / f"{name}.bbmodel").write_text(json.dumps(bb, indent=1) + "\n", encoding="utf-8")
    (MYTHIC / "packinfo.yml").write_text("Name: GT\nVersion: 1.0.0\nAuthor: Occultech\nDescription: GT convertible mounts\n",
                                         encoding="utf-8")
    (MYTHIC / "Mobs" / "GT.yml").write_text(mob_yaml(), encoding="utf-8")
    (MYTHIC / "Skills" / "GT.yml").write_text(skills_yaml(), encoding="utf-8")
    (PACK / "README.txt").write_text(README.format(lo=RUNGS[0], hi=RUNGS[-1], ramp=(len(RUNGS) - 1) * RUNG_TICKS / 20),
                                     encoding="utf-8")
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(PACK.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(PACK).as_posix())
    print("models", sorted(f.name for f in MODELS.iterdir()), "speeds", RUNGS)


if __name__ == "__main__":
    main()
