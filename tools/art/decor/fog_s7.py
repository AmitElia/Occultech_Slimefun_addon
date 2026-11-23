"""Fog machine, session 7: the warm-up, burst and pause cycle (plan: docs/art/decor/fog_machine/plan.md).

One cycle, CYCLE seconds, shared by the model's clip and the block code's fog timer (both start together):
- warm-up (0 to WARM): the heater ring heats from dull red to its painted orange, the LED is amber (not ready), the
  fan spins up;
- burst (WARM to BURST_END): fog pours out, the LED is green (its painted colour), the fan races;
- pause (BURST_END to CYCLE): no new fog, the cloud settles and hangs, the heater cools a little, the fan slows.
The fan is a clip (`cycle`, and `run` for the steady mode: always bursting); the heater and LED colours are tints
the block code sets (FAN, HEATER and LED below are the curves, sampled for the review sheet).

Fan keys are sampled every STEP from the integrated speed; the speeds are scaled a touch so a cycle turns the fan a
whole number of times (the loop closes).

Writes docs/art/decor/fog_machine/s7_cycle/ (curves.png, cycle_report.json). With `install`, writes the review model
fog_machine_cycle (session 5's paint, `idle` = the cycle) into run-mythic-b with a FOGGER_CYCLE test mob.
Run from the repository root: python tools/art/decor/fog_s7.py [install]
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "art"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosskit import sheet  # noqa: E402
from bosskit.bbmodel import _uuid  # noqa: E402
import fog_s4 as s4  # noqa: E402
import fog_s5 as s5  # noqa: E402

OUT = ROOT / "docs/art/decor/fog_machine/s7_cycle"
SERVER = ROOT / "run-mythic-b/plugins"
CYCLE, WARM, BURST_END = 15.0, 3.0, 8.0       # seconds; the same as the block code's
STEP = 0.1
RUN_SPEED = 2.0                               # turns a second while fogging


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def fan_speed(t):
    """Turns a second: spins up over the warm-up, races through the burst, slows over the pause to a lazy turn."""
    if t < WARM:
        return 0.35 + (RUN_SPEED - 0.35) * smooth(t / WARM)
    if t < BURST_END:
        return RUN_SPEED
    return 0.35 + (RUN_SPEED - 0.35) * (1 - smooth((t - BURST_END) / 3.0))


def heater(t):
    """The heater's tint, 0..1 of its painted heat: cools to 45% over the pause, heats back over the warm-up."""
    if t < WARM:
        return 0.45 + 0.55 * smooth(t / WARM)
    if t < BURST_END:
        return 1.0
    return 1.0 - 0.55 * smooth((t - BURST_END) / 4.0)


def led_ready(t):
    return WARM <= t < BURST_END


def fan_keys(name, loop, speed):
    times = [round(i * STEP, 4) for i in range(int(round(loop / STEP)) + 1)]
    fine = np.arange(0, loop, 0.001)
    total = float(np.sum([speed(t) for t in fine]) * 0.001)
    k = round(total) / total                       # a whole number of turns a loop
    angle, out, t_prev = 0.0, [], 0.0
    acc = 0.0
    j = 0
    for t in times:
        while j < len(fine) and fine[j] < t:
            acc += speed(fine[j]) * 0.001 * k
            j += 1
        out.append((t, -360.0 * acc))
    frames = [{"channel": "rotation", "data_points": [{"x": "0", "y": "0", "z": str(round(a, 3))}], "time": t,
               "color": -1, "interpolation": "linear", "uuid": _uuid(f"{name}/fan/{t}")} for t, a in out]
    return frames, round(total * k)


def clip(model, clip_name, loop, speed):
    frames, turns = fan_keys(f"{model}/{clip_name}", loop, speed)
    return {"uuid": _uuid(f"{model}/anim/{clip_name}"), "name": clip_name, "loop": "loop", "override": False,
            "length": loop, "snapping": 20, "selected": False, "anim_time_update": "", "blend_weight": "",
            "start_delay": "", "loop_delay": "",
            "animators": {_uuid(f"{model}/group/fan"): {"name": "fan", "type": "bone", "keyframes": frames}}}, turns


def curves(path):
    w, h, pad, top = 1200, 420, 40, 60
    img = Image.new("RGB", (w + 2 * pad, top + h + 80), sheet.BG)
    dr = ImageDraw.Draw(img)
    dr.text((pad, 14), "Fog machine, session 7: one cycle (15 s)", font=sheet._font(26), fill=sheet.INK)
    x = lambda t: pad + w * t / CYCLE  # noqa: E731
    for a, b, col, label in ((0, WARM, (70, 60, 40), "warm-up"), (WARM, BURST_END, (40, 70, 60), "burst"),
                             (BURST_END, CYCLE, (40, 44, 70), "pause")):
        dr.rectangle((x(a), top, x(b), top + h), fill=col)
        dr.text((x(a) + 8, top + 6), label, font=sheet._font(18), fill=sheet.INK)
    ts = np.linspace(0, CYCLE, 600)
    for f, col, scale, label, yoff in ((fan_speed, (200, 204, 212), RUN_SPEED, "fan speed", 0),
                                      (heater, (255, 140, 50), 1.0, "heater", 0)):
        pts = [(x(t), top + h - (h - 40) * f(t) / scale) for t in ts]
        dr.line(pts, fill=col, width=3)
    for t0 in np.arange(WARM, BURST_END, 0.1):                         # fog emitted
        dr.line((x(t0), top + h - 20, x(t0), top + h - 4), fill=(236, 240, 246), width=1)
    dr.rectangle((x(0), top + h + 10, x(WARM), top + h + 26), fill=(255, 170, 60))
    dr.rectangle((x(WARM), top + h + 10, x(BURST_END), top + h + 26), fill=(70, 235, 100))
    dr.rectangle((x(BURST_END), top + h + 10, x(CYCLE), top + h + 26), fill=(255, 170, 60))
    dr.text((pad, top + h + 34), "grey: fan speed (top = 2 turns a second)   orange: heater (painted heat = top)   "
            "white ticks: fog leaving   bar: LED (amber = not ready, green = fogging)", font=sheet._font(16), fill=sheet.DIM)
    img.save(path)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*"):
        if old.is_file() and old.name != "README.md" and not old.name.startswith("ingame"):
            old.unlink()
    curves(OUT / "curves.png")
    _, turns_cycle = clip("x", "cycle", CYCLE, fan_speed)
    _, turns_run = clip("x", "run", 1.0, lambda t: RUN_SPEED)
    report = {"cycle_s": CYCLE, "warm_up_s": WARM, "burst_s": BURST_END - WARM, "pause_s": CYCLE - BURST_END,
              "fan_turns_per_cycle": turns_cycle, "fan_turns_per_run_loop": turns_run}
    (OUT / "cycle_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(report)
    if "install" in argv:
        m = s4.rig("fog_machine_cycle")
        keys, _ = s4.island_keys(m)
        atlas, positions, used, height = s5.build_atlas(m, keys)
        path = OUT / "fog_machine_cycle.png"
        atlas.save(path)
        bb = s5.model("fog_machine_cycle", m, keys, positions, path, height)
        idle, _ = clip("fog_machine_cycle", "idle", CYCLE, fan_speed)
        bb["animations"] = [idle, clip("fog_machine_cycle", "cycle", CYCLE, fan_speed)[0],
                            clip("fog_machine_cycle", "run", 1.0, lambda t: RUN_SPEED)[0]]
        (SERVER / "BetterModel/models/fog_machine_cycle.bbmodel").write_text(
            json.dumps(bb, separators=(",", ":")) + "\n", encoding="utf-8")
        path.unlink()
        pack = SERVER / "MythicMobs/Packs/FogTest"
        mobs = (pack / "Mobs/FogTest.yml").read_text(encoding="utf-8").split("\nFOGGER_CYCLE:")[0].rstrip() + "\n"
        skills = (pack / "Skills/FogTest.yml").read_text(encoding="utf-8").split("\nFOGGER_CYCLE_PLACE:")[0].rstrip() + "\n"
        mobs += """
FOGGER_CYCLE:
  Type: COW
  Display: '&7Fog machine (cycle)'
  Health: 20
  Options:
    NoAI: true
    NoGravity: true
    Silent: true
    Despawn: false
    Persistent: true
    PreventOtherDrops: true
    Collidable: false
  Skills:
  - skill{s=FOGGER_CYCLE_PLACE} @self ~onSpawn
  - skill{s=FOGGER_CYCLE_SETUP} @self ~onLoad
"""
        skills += """
FOGGER_CYCLE_PLACE:
  Skills:
  - teleport @selflocation{centered=true}
  - skill{s=FOGGER_CYCLE_SETUP}
FOGGER_CYCLE_SETUP:
  Skills:
  - model{m=fog_machine_cycle;st=false} @self
"""
        (pack / "Mobs/FogTest.yml").write_text(mobs, encoding="utf-8")
        (pack / "Skills/FogTest.yml").write_text(skills, encoding="utf-8")
        print("installed fog_machine_cycle")


if __name__ == "__main__":
    main(sys.argv[1:])
