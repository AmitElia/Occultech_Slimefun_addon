# Gallus effects, E2: the Ancestor's fight

Made by `python bosses/gallus_fx_e2.py [scene ...] [--keys] [--at=t1,t2 --check=dir]` (run from `tools/art`).
Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png), six beats of each scene.
- **GIFs:** [stomp](stomp.gif), [roar](roar.gif), [peck](peck.gif), [tail_whip](tail_whip.gif),
  [rider](rider.gif) (bonk and pebble), [hat](hat.gif) (crack and knock-off), [dazed](dazed.gif). Each has a player
  for scale.
- **Numbers:** [report.json](report.json), with the peak displays and particles per scene.

The Ancestor is the session 7 rig, read back from its `.bbmodel` and playing its real clips. Every effect starts at
the part that does it (the foot, the beak, the tail fan, the club, the hand, the hat), measured on the posed rig. The
Rider's sign shows during each tell, as Mythic will show it.

## The rules used

- **The floor warning is the real tell.** Every hit uses decals the plugin already has (`boss/FloorDecals`). They're
  drawn here from the pack's own textures and timed tick for tick the way FloorDecals animates them: the outline snaps
  out over 6 ticks, and the fill reaches the edge as the hit lands.
- **Vanilla does the impacts:** particles (cloud, explosion, gust, sweep, crit, block crumbs, dust pillars) and vanilla
  items on displays (feather, flint, nether star). Their sizes are vanilla's own. A gust or a sweep is about 2 blocks
  and reads at the Ancestor's scale; crumbs and crits are small and read up close.
- **Cost:** at most 8 displays per attack (decals, feathers, the pebble, the stars). Particles peak at about 80, in the
  stomp's first half second.

## The attacks

Times are in the clip's own seconds. Ticks are the FloorDecals `ticks` argument.

| Attack | Warning (at clip start) | At the hit |
|---|---|---|
| **stomp** (contact 1.2 s) | `warning` under the right foot's landing spot, radius 5, 24 ticks, orange, mark SLAM | Two `wave`s to jump over: 1.5 to 11 blocks over 18 ticks, then a second at 1.45 s, 1.5 to 8 blocks over 16 ticks. A `splash` of 2.6 in dirt brown. A ring of `DUST_PILLAR` (the mace smash's dust) at 2.2 blocks, 14 points. 24 `BLOCK` crumbs of the floor block. 16 `CLOUD` puffs pushed out low at 7 b/s. One `EXPLOSION` puff over the foot. 3 feathers shaken off the back that drift down. |
| **roar** (the bawk at 1.27 s) | `sector`, 70 degrees, 10 blocks, from 1.5 blocks in front of its centre, 25 ticks, sky blue | The joke: a small text display, "bawk.", pops out of the beak with an overshoot, rises and shrinks away (1.1 s). The real hit: 20 `GUST` particles in four rows from the beak down to the floor along the cone, each row 0.15 s after the one before, plus 24 `CLOUD` puffs blown down the cone at 14 b/s. 7 neck feathers blown forward at 11 b/s, drifting. |
| **peck** (contacts 0.73, 0.97, 1.21, 1.45, 1.69 s) | `lane` from 1 block ahead, 5 long and 2.6 wide, 15 ticks, red, **held** to the fifth peck | At each peck, under the beak tip: a small dark `splash` (0.7, the pock mark), 10 `BLOCK` crumbs popping up, 3 small `CLOUD` puffs and one chip of the floor block (a small block display, 0.32) flung up and bouncing. |
| **tail_whip** (sweep 0.8-1.0 s) | `sector`, 120 degrees, 9.5 blocks, centred 30 degrees left of straight behind, 16 ticks, yellow, **held** 4 ticks through the sweep | A `SWEEP_ATTACK` particle at the tail fan's tip every tick it moves, so the swoosh follows the real tail. `CLOUD` puffs kicked up on the floor under its path. 5 tail feathers flung off along the swing, drifting down. |
| **bonk** (contact 0.42 s) | none: it hits a player on its back | 20 `CRIT` particles off the club head. |
| **throw** (release 0.45 s) | `warning` (radius 1.3, no mark, orange) where the pebble will land, from the throw's start | A flint item display (0.8) leaves the Rider's hand on a real arc (0.85 s in the air), tumbling, with a puff of `CLOUD` behind it every tick. It lands with a `splash`, 12 crumbs and a puff, hops once, lies there and shrinks away. |

## The hat and the end of the phase

| Moment | Effect |
|---|---|
| **hat_crack** (0.1 s) | Shell crumbs: `ITEM` particles of `minecraft:egg` (cream, like the shell) off the hat, and a small puff. |
| **hat_off** (0.08 s) | The blow: an `EXPLOSION` puff and 14 shell crumbs where the hat leaves the head. A few crumbs trail it in flight. |
| hat lands (1.1 s) | A `splash`, a ring of `CLOUD` puffs, crumbs of the floor and of the shell. |
| hat_off ends (1.9 s) | Mythic hides the hat. It doesn't just vanish: it **crumbles**, with 26 shell crumbs, `CLOUD` puffs and an `EXPLOSION` puff. |
| **dazed** (the plop, 1.9 s) | A ring of `CLOUD` puffs pushed out low, crumbs, and a grey `wave` (2 to 7 blocks, 12 ticks). From 2.2 s, four nether stars (item displays, 1.5) pop in one after another with an overshoot and circle the lolling head: 2.2 blocks out, 2.4 up, one turn per 1.3 s, bobbing and turning. They stay until the transformation (E1) swallows the bird. |

## For the plugin (session 8)

- **Two small FloorDecals changes:** `lane` and `sector` need a `hold` argument like `wave` already has (the peck's
  lane stays through all five pecks; the whip's sector through the sweep).
- **The text display** for the bawk and the **block-display chips** are the only things that aren't particles or
  item displays already used.
- **The tail sweep** reads the tail fan's position from the model each tick (BetterModel bone position), not from
  a fixed arc.
- **Block crumbs and dust pillars use the block under the hit,** not dirt. The renders use coarse dirt so they show up
  on the grey test floor.

## Not checked yet

- Nobody has seen these in a real client. The GIFs draw each vanilla sprite at vanilla's size, but the motion of
  vanilla particles (their own drift and random spread) can only be steered, not set exactly.
- Sound: E6.
