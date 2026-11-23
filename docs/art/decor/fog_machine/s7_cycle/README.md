# Fog machine, session 7: the warm-up, burst and pause cycle

Made by `python tools/art/decor/fog_s7.py [install]` (the cycle, the fan clips, the review model) and
`debug/FogSpike` (the fog side: modes `cycle` and `steady`).

- **The cycle:** [curves.png](curves.png), and the numbers in [cycle_report.json](cycle_report.json).
- **In game** (server b at night, real 26.2 client):
  - [ingame_cycle.gif](ingame_cycle.gif): about 21 s, one whole cycle and the start of the next;
  - [ingame_cycle_strip.png](ingame_cycle_strip.png): six stills from it;
  - [ingame_old_vs_lean.png](ingame_old_vs_lean.png): session 2's sprite movement (left) beside the lean one (right).

## The cycle (15 s)

| Phase | Time | Fan | Heater ring | LED | Fog |
|---|---|---|---|---|---|
| warm-up | 0-3 s | spins up from a lazy turn to 2 turns a second | heats from 45% to its painted heat | amber (not ready) | none |
| burst | 3-8 s | races | full | green | pours out, a puff every 2 ticks |
| pause | 8-15 s | slows back to a lazy turn | cools to 45% | amber | none new; the cloud hangs, fades and clears about a second before the next burst |

- **The fan** is a model clip, `cycle`:
  - its keys come from the integrated speed, scaled so a cycle is exactly 18 turns (the loop closes);
  - `run` is the steady mode's clip (2 turns a second, 1 s loop).
- **The heater and the LED are tints** the block code sets (`Prop.tint`) from the same timeline. That isn't seen in
  game yet: session 8 does it.
- **The block code starts the fan clip and its fog timer together,** so they stay in step. In this test the review
  mob and the fog run were started by two console commands in a row, about a tick apart.

## Cheaper sprites (the lean way)

- **Session 2's sprites** moved every 5 ticks. Each puff now makes four long moves (at ticks 1, 10, 25 and 50 of
  its life, ending at 90): fast near the nozzle, slower as it settles.
  - Each move is one teleport and one transformation, and the client's interpolation smooths them.
  - Then the puff hangs where it settled until it's 6 s old, fading through its four strengths.
- **Measured in game,** the same 20 s run side by side:
  - session 2's way: 20.0 updates per puff;
  - the lean way: 7.0 updates per puff.
  - That's 65% fewer, and the lean puffs live 1.5 s longer.
  - The two look alike; the lean cloud is a little fuller because it hangs longer.
- **With the cycle,** the machine fogs 5 s of every 15. One fogger averages about 23 sprite updates a second,
  against about 200 for session 2's continuous jet: roughly a ninth.
- **`steady`** is the lean way without pauses, for a continuous mode.

## For session 8 (ship)

- **Modes from right-click:** cycle (the default), steady, off. Possibly a low setting with a shorter burst.
- **The block runs the cycle timer** on the region scheduler and starts the fan clip with it:
  - tints the heater and the LED from the timeline;
  - emits lean sprites from the real outlet in the placement facing;
  - uses the item's fog colour (session 6).
- **Sprites are never saved,** and only players within the view range see them.
- **Server b holds** `fog_machine_cycle` (`idle` = the cycle) and the `FOGGER_CYCLE` test mob, beside session 5's
  review model.
