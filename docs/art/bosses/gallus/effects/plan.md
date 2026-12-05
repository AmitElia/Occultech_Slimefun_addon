# Gallus: the fight effects

The four models are done through session 7. This plan covers everything the fight shows that isn't the boss itself:
the changes between phases, the telegraphs, the impacts and the eggs. Session 8 (ship) builds the plugin side: [../ship/plan.md](../ship/plan.md).

## Rules

- **Vanilla first.** Feathers are vanilla's `minecraft:feather` item on item displays, and dust and puffs are vanilla
  particles (cloud, poof, white smoke, block dust). A player reads them at once and they cost no pack space. New art
  is only for what vanilla has no shape for (a yolk puddle, a shockwave ring, a sign-sized telegraph).
- **The real warning is on the floor.** Every attack that can hit has a floor telegraph (a decal or a particle line)
  timed to its clip; the Rider's sign is the joke and a second tell (docs/design.md).
- **The cartoon reads through motion:** effects squash, overshoot and drift like the models do. Nothing just appears
  or vanishes: it pops in with an overshoot, and it leaves by shrinking (never below 0.3 of its size) or settling.
- **Budget:** a transformation peaks at about 170 feather displays for a few seconds; a normal attack stays under 20
  displays. The plugin moves displays with client-side interpolation, one update every few ticks.
- **Every effect leaves the model's real part** (the foot, the beak, the hand), computed from the posed rig, never the
  carrier's eye (boss-ship checklist).

## Sessions

| # | Effects | Status |
|---|---|---|
| E1 | **The transformations:** the old form is swallowed by a spinning ball of ruffled vanilla feathers, which bursts and drifts down as the next form comes out. Three changes: Ancestor to Missing Link, Missing Link to Broiler, Broiler to Last Cluck (the ball collapses to a chicken's size: the poof and the pop). | [e1_transformations](e1_transformations/README.md), approved |
| E2 | **The Ancestor:** stomp (a squash ring of dust and a ground crack decal), the roar (a cone of ruffled air and feathers blown back, the tiny "bawk"), the jackhammer peck (the marked lane, a chip of dirt per peck), the tail whip (the marked arc, a swish of feathers), the eggshell hat cracking and flying off (shell shards), the Rider's pebbles. | [e2_ancestor](e2_ancestor/README.md), approved (the crest fix after review: `crest_bare` once the hat is off) |
| E3 | **The Missing Link:** the egg bombs' shadows growing on the floor, the egg splat and the yolk puddle, the swoop line, the screech (a ring of air), the crash landing (a skid trail of dust and feathers, the dazed stars circling its head). | [e3_missing_link](e3_missing_link/README.md), approved |
| E4 | **The Broiler:** the belly-flop shockwave ring (a jump-over ring), the slap's swoosh arc, the charge's dust trail, the egg lay, feathers knocked off by every hit. | [e4_broiler](e4_broiler/README.md), approved |
| E5 | **The Last Cluck and the eggs:** seeds thrown and pecked (vanilla wheat seeds), the flutter's vanilla feathers on top of the `puff` bone, the hatch eggs' crack and shell shards, the splat puddle's slow zone, the golden egg's sparkle and the last feather. | [e5_last_cluck](e5_last_cluck/README.md), approved |
| E6 | **Shared:** the hit feathers on every phase (one to three vanilla feathers knocked off by each hit, sized to the form), the low-health shed, sounds for every effect (vanilla chicken, egg and wing sounds, pitched to each form's size). | [e6_shared](e6_shared/README.md), approved |

Each session renders the effects in place with the posed models and a player for scale (lit GIFs and a sheet) and
writes the motion model as the plugin's spec. Each waits for approval before the next.
