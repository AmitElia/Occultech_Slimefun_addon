# Gallus effects, E4: the Broiler's fight

Made by `python bosses/gallus_fx_e4.py [scene ...] [--keys] [--at=t1,t2 --check=dir]` (run from `tools/art`, on
E2's toolkit and E3's renderer). Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png), six beats of each scene.
- **GIFs:** [belly_flop](belly_flop.gif), [slap](slap.gif), [charge](charge.gif), [lay_egg](lay_egg.gif),
  [hits](hits.gif), [winded](winded.gif) (into dazed). Each has a player for scale.
- **Numbers:** [report.json](report.json).

Same rules as E2 and E3:
- **Floor warnings:** each hit has one, from `FloorDecals`, timed tick for tick.
- **Impacts:** vanilla particles and items, starting from the model's real parts.

The Broiler is the heavy one, so everything it does lands with weight: more dust, wider shockwaves, and feathers on
everything. Its knocked-off feathers are 1.9 blocks long, sized to the form.

## The attacks

| Attack | Warning (from the clip's start) | Effect |
|---|---|---|
| **belly_flop** (jump 0.9 s, splat 1.5 s) | `warning` under it, radius 7, 30 ticks, orange, mark SLAM: full at the splat. | **The jump:** a dust puff pushed out from its feet. **The splat:** four `EXPLOSION` puffs round the body, a brown `splash` (5), 26 clouds and 30 crumbs blown out low. Two shockwaves to jump: `wave` 3 to 15 blocks over 20 ticks, and a second at 1.8 s, 3 to 11 blocks. 8 feathers bounce off with the jiggle. |
| **slap** (swat 1.0-1.1 s) | `sector`, 120 degrees, 9 blocks, to its right, 20 ticks, yellow, **held** 3 ticks through the swat. | **The swoosh:** `SWEEP_ATTACK` particles along the right wing's real tip as it moves, and the wind of the swat blown out over the floor along its path (clouds). 4 feathers flung off the wing. |
| **charge** (sets off at 0.8 s, 9 blocks a second) | `lane`, 16 long, 5 wide, red, full as it sets off, **held** while it runs. | **Every footfall** (found from the clip, where each foot comes down) leaves a dust puff and grit. Feathers shake loose now and then. |

## The rest

| Moment | Effect |
|---|---|
| **lay_egg**: three pushes (1.0, 1.35, 1.7 s) | A little dust under it and a feather off the rump on each push. |
| the egg lands (1.98 s) | **The plop:** a puff (`EXPLOSION`, small), a ring of clouds, crumbs and a pale `splash` under the egg. |
| **hits**: each `flinch` | 3 feathers knocked off the chest, and a small puff. (E6 makes this the rule for every form, sized to each.) |
| `feathers_lost` (the shake, 0.25-0.75 s) | The shake throws 14 feathers out in a ring, plus a puff. |
| **winded**: the drop onto its hocks (1.0 s) | The thump: clouds blown out low, crumbs, a grey `wave` (3 to 9 blocks), 5 feathers. The Rider's slide ends in a puff. |
| dazed (from 1.6 s) | Four nether stars, sized up for the Broiler, circle its hanging head, as with the other forms. |

**Cost:** at most 20 displays, in the shake: its feathers plus the earlier hits' still drifting. The belly-flop peaks
at 11 displays and about 70 particles.

## For the plugin (session 8)

- **Footfall dust:** read each foot bone each tick and puff when it comes down. That's more reliable than fixed times
  while the clip loops.
- **`sector` and `lane` with a `hold`,** as E2 and E3 need.

## Not checked yet

- Nobody has seen these in a real client.
- Sound: E6.
