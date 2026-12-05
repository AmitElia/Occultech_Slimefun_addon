# Gallus effects, E5: the Last Cluck and the eggs

Made by `python bosses/gallus_fx_e5.py [scene ...] [--keys] [--at=t1,t2 --check=dir]` (run from `tools/art`).
Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png), six beats of each scene.
- **GIFs:** [seeds](seeds.gif), [flutter](flutter.gif), [hatch](hatch.gif), [splat](splat.gif), [smash](smash.gif),
  [golden](golden.gif). Each has a player for scale, standing to the side.
- **Numbers:** [report.json](report.json).

The last phase is a real-size chicken jockey, so vanilla's particles are at home: a puff is as big as its head and a
feather is the size of a real one (0.45 blocks). Three rigs play together (the jockey, the eggs, the chick). Each shows
and hides its variant bones as its session 7 clips say.

| Scene | What happens | Effects |
|---|---|---|
| **seeds** | A player tosses seeds (0.1 s); the hen pecks them up (from 0.6 s, three pecks a loop), then chickens out (3.0 s). | Vanilla wheat seeds on item displays (0.35) on real arcs. Each lies where it lands until a peck takes it: it shrinks away on the peck's contact. The chicken-out's flap knocks off 3 feathers and a puff. |
| **flutter** | A hit (0 s) and the flutter. Then the low-health hit (1.6 s) and the shake. | **The hit:** crits. **The flutter:** 8 vanilla feathers burst out over the `puff` bone and drift down, and a puff where it lands. **The shake:** 14 feathers and a puff. |
| **hatch** | A hatch egg wobbles (3 s), then the chick hatches out of it. | **The hatch timer:** a `warning` ring round the egg (radius 1, 60 ticks), full as it hatches. It tells you how long you have to break it. Shell chips come off on each bout of rocking, more each time. **The crack** (the swap to the chick): shell crumbs and a puff. A small puff where the hat lands. |
| **splat** | A splat egg lands (0.6 s) and bursts. | Shell crumbs (`ITEM` of `minecraft:egg`), a puff and a yellow `splash` round the model's own yolk puddle. The puddle is the slow zone. |
| **smash** | A hatch egg hit before it hatches (1.0 s). | Crits, shell crumbs and a puff. |
| **golden** | The hen lays the golden egg (1.55 s). The loot egg sits glinting, then cracks open (5.82 s). | **Glints:** vanilla `WAX_ON` sparkles (its own orange-gold) round the egg from the moment it's laid. **The burst:** 9 gold nuggets (item displays, 0.3) flung out on arcs, landing and shrinking away, 14 sparkles and a small puff. The loot follows (session 8). |

## For the plugin (session 8)

- **The hatch ring** is the timer the players read. Start it with `wobble`; it's full as the chick is swapped in.
- **The golden egg:** `golden_egg` on the jockey from 1.55 s, then the egg rig in its place, playing `golden_idle`. The
  glints run the whole time it waits.
- **The slow zone** is the size of the model's yolk puddle. No floor decal is used here: `FloorDecals`' square YOLK
  zone doesn't fit a chicken-sized puddle. E3's egg bombs keep the YOLK decal, which suits their bigger puddle.

## Not checked yet

- Nobody has seen these in a real client.
- Sound: E6.
