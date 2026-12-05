# Gallus effects, E3: the Missing Link's fight

Made by `python bosses/gallus_fx_e3.py [scene ...] [--keys] [--at=t1,t2 --check=dir]` (run from `tools/art`, on
E2's toolkit). Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png), six beats of each scene.
- **GIFs:** [bomb_run](bomb_run.gif), [swoop](swoop.gif), [screech](screech.gif), [crash](crash.gif) (into
  dazed), [takeoff](takeoff.gif). Each has a player for scale.
- **Numbers:** [report.json](report.json).

The rules are E2's ([../e2_ancestor/README.md](../e2_ancestor/README.md)):
- **Floor warnings:** each hit has one, from `FloorDecals`, timed tick for tick.
- **Impacts:** vanilla particles and items at vanilla's sizes, starting from the model's real parts.

The flier adds one thing: each scene moves the entity along the path the plugin will fly it, and the clip plays on top
of that.

## The attacks

Times are in the clip's own seconds.

| Attack | Flight | Warning | Effect |
|---|---|---|---|
| **bomb_run** (release 1.95 s) | gliding over at 9 blocks, 4 blocks a second | **The egg's shadow:** a `warning` (radius 2.2, mark TARGET, yellow) on the landing spot, from the moment he holds the egg up (1.2 s), full as it lands. The plugin knows the spot at the release: the egg keeps the bird's speed. | At the release Mythic hides `rider_egg` and the plugin drops a vanilla egg (item display, 1.5) from its place: a real fall (about 1 s from 9 blocks) with a lazy tumble and a puff behind it every 2 ticks. **The splat:** a yellow `splash` (2.4), 26 shell crumbs (`ITEM` of `minecraft:egg`), a puff, and the **yolk puddle**, `zone` YOLK (radius 2.3, 6 s): the slow zone. |
| **swoop** (dive 1.1-1.8 s) | in at 8 blocks; it dives at 16 blocks a second, skims at 1.2 blocks, then climbs out | `lane` along its line, 16 long, 3 wide, red, full as the dive starts and **held** to the climb-out. | **Vapour trails:** a `CLOUD` puff left at each wingtip every tick of the dive, read from the hand bones, so they trace the real wing. **Where it skims, the floor blows out** sideways (clouds and crumbs). 4 feathers torn off. |
| **screech** (1.0 s, the hiccup at 1.68 s) | hovering 5 blocks up | `warning` under it (radius 9, mark WIND, sky blue), full at the screech. | **A ring of 16 `GUST`s** blown out round its head, a ring of clouds over the floor, and a `wave` (1 to 12 blocks over 14 ticks): the shockwave. **The hiccup:** "hic!", a small text display popping out of the beak, like the Ancestor's "bawk.". |

## The crash and the takeoff

| Moment | Effect |
|---|---|
| **crash**: the stall (0.25-0.8 s) | It flaps frantically 3 blocks up and loses feathers from its forearms. |
| the hit (1.15 s) | An `EXPLOSION` puff, a dirt-brown `splash` (3), a grey `wave` (2 to 7 blocks), clouds blown out low, 22 crumbs, and 8 feathers knocked loose. |
| the skid (1.2-1.7 s) | Dust left under its lowest point as it slides into the sprawl. |
| the Rider lands (1.85 s) | A small puff where he thumps down. |
| stars (from 1.7 s, through `dazed`) | Four nether stars (item displays) pop in one after another and circle its head, as in the Ancestor's dazed. They follow the lolling head and stay until it takes off. |
| **takeoff**: the jump (0.65 s) and three beats | The downdraft: a ring of clouds blown out over the floor on the jump and on each beat, weaker each time, a grey `wave` and crumbs on the jump. |

**Cost:** at most 17 displays, in the crash: the decals, 12 feathers and the four stars. Particles peak at about 100,
in the swoop's skim.

## For the plugin (session 8)

- **The egg:** the plugin drops it from `rider_egg`'s position at the release and knows where it will land. The shadow
  starts at the grab (1.2 s).
- **The skim dust and the wingtip trails** read bone positions each tick (BetterModel), as the tail sweep does in E2.
- **`lane` with a `hold`**, as E2 needs.
- **The yolk zone** is FloorDecals' animated YOLK texture. It's drawn here with its first frame.

## Not checked yet

- Nobody has seen these in a real client.
- Sound: E6.
