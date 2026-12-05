# Gallus, session 8b: the fight's frame and the Ancestor

Plan: [../plan.md](../plan.md). Models and skills: [../s8a_models](../s8a_models/README.md). Effects: E1 (the
transformations) and E2 (the Ancestor) in [../../effects](../../effects/plan.md).

`boss/tier3/Gallus.java` is rewritten to docs/design.md's "Gate: Gallus". The old joust, unhorsing and hollowing are gone.

## The frame (`Gallus.java`)

- **One health pool over four forms.**
  - The shares are 35 / 30 / 23 / 12% (solo health 175 / 150 / 115 / 60).
  - Each form is its own boss part: `spawnBoss("ANCESTOR", ...)` wears `occultech_gallus_ancestor`.
  - Players' hits are cut to a twentieth (health attributes cap at 1024).
  - The boss bar reads the whole pool (`BossBehavior.healthFraction`, new): this form's share as its health stands, plus
    the forms still to come.
- **A form's share runs out on a hit:**
  - It holds at 1 health, and E1's feather ball swallows it: the old clip, `SWALLOWED`, the ball and the cloud churn.
  - The new form is swapped in inside the ball. The old body is retired (`BossFight.retireBoss`, new), not killed, so
    the fight doesn't count a victory.
  - The ball bursts and the new form's clip plays: `TAKEOFF`, `SPAWN`, then `POP`.
  - No hit counts while the ball is up.
- **A form killed outright** (an outside kill, the self-test) goes straight to the next without the ball. Only the Last
  Cluck's death wins.
- **Saved and resumed with its form.** The fight state carries `form=...;logic=...`. `BossBehavior.prepareResume` (new)
  reads it before the spawn, so a resumed fight spawns the form it was in, with the Ancestor's hat state.
- **Hits:**
  - Each hit knocks one to three feathers off the form's chest point (E6, sized to the form), at most every 10 ticks.
  - A free form flinches, at most once a second.
- **Forms 2-4 are stand-ins until 8c-8e.** They follow the nearest fighter and flinch.

## The Ancestor (`GallusAncestor.java`)

- **The arrival.** The fossil egg prop stands in the circle, and the mob's own `spawn` clip pops the Ancestor out of it.
  - At 0.55 s the shell bursts: crumbs, honeycomb flecks, a puff and the hatch sounds.
  - It can't be hit until the 2.6 s clip ends.
- **Driven movement and gaze.**
  - It walks at the nearest fighter (0.16 blocks a tick) and keeps 5 blocks off.
  - It faces them every tick.
  - During an attack it stands planted and its facing is locked where the attack aimed.
- **The Rider's signs** come with each clip's skill (8a).
- **Choosing an attack.** Every 1.5 s between attacks (1 s once low), by where the fighters stand:

  | Where the fighters are | Attack |
  |---|---|
  | someone on its back | the club |
  | someone behind | the tail whip |
  | two or more in front | the roar |
  | the target close and straight ahead | the peck |
  | the target near | the stomp |
  | the target far | the pebble |

  The same attack never comes twice in a row where there's another choice.

**The attacks.** Raw damage is graded against tier 3's benchmark gear by `/occultech balance`; all are in their band.

| Attack | Floor warning | When it lands | Raw |
|---|---|---|---|
| Stomp | 5-block ring at the real foot, orange, slam mark | 1.2 s | 52 |
| Its two shockwaves | wave decals, 1.5→11 blocks then 1.5→8 | the front passes | 44 |
| Roar | 70° fan, 10 blocks from 1.5 ahead, sky blue | 1.27 s, the tiny "bawk." | 44 |
| Jackhammer peck | lane 5 × 2.6, red, held through all five pecks | each of the five contacts | 46 |
| Tail whip | 120° fan behind, 30° to its left, yellow, held 4 ticks | the sweep, 0.8-1.0 s | 44 |
| The Rider's club | none (it's for climbers) | 0.42 s | 36 |
| The Rider's pebble | a small ring where the target stood, orange | flint on a real arc, 0.85 s in the air | 44 |

- **Stomp:**
  - A grounded fighter in the ring is squashed.
  - Each shockwave hits a grounded fighter as its front passes, so you jump it.
  - Effects: a dirt splash, a dust-pillar ring, crumbs of the real floor, a cloud burst, an explosion and three feathers.
- **Roar:** a real knockback down the cone. Effects: gust rows, a cloud jet from the beak, the "bawk." word and seven
  neck feathers.
- **Peck:** each peck hits within 1.8 blocks of its real beak point, at most twice per fighter per run. Each peck leaves
  a dark splash, crumbs, a puff and a chip of the floor block.
- **Tail whip:** the hit sweeps the fighters sideways. Effects: sweep particles at the tail tip each tick and feathers.
- **Club:** it clubs whoever stands on the back and knocks them off. Effects: crits.
- **Pebble:** on landing it hits within 1.6 blocks, with a splash, crumbs and a puff.

**The hat:**
- At 85% of the Ancestor's own health it cracks (the cracked hat shows, with shell crumbs).
- At 60% it flies off. It lands where the rig says and crumbles, and the Ancestor sits dazed for 2.8 s with stars
  circling its head: the big damage window.
- At 30% the low-health ruffles show and it sheds a burst of feathers.

**Seeds:**
- A fighter holding seeds draws a charge at 0.34 blocks a tick, for 3 s at most, and it ends in a stomp on them.
- Seeds dropped in the arena make it walk over and peck them for 3 s (`PECK_SEEDS`), a free damage window. The seeds
  are eaten.
- After either trick it grows wise for 30 s.

## Also changed

- `FloorDecals.lane` and `sector` take a `hold`, so a warning stays full while a hit crosses it.
- `GallusFx` carries the effects as display entities, moved by interpolation:
  - feathers that drift, land and linger;
  - thrown items and floor chips;
  - stars, the "bawk." word;
  - E1's feather ball.

## Checked

- **Unit tests:** 79 run, 0 failed (`FoliaSafetyTest`, `PlatformBoundaryTest` among them).
- **The self-test on Folia (`run-folia`):**
  - It starts as the Ancestor, a puppet driven in code.
  - It can be hit once it has arrived.
  - The feather ball goes up (over 50 displays) and the pool holds through the change.
  - It bursts into the Missing Link as one boss part, and the bar reads about 65%.
  - The ball's displays are all gone by 10 s after the burst.
  - A form killed outright goes to the next.
  - The fight ends in victory with full rewards, and leaves no summoned entities.
  - Every attack is declared and within its band.

## Open

- **Not seen in a client.** The pack isn't published until 8f, and the played fight is part of 8f.
- The fossil egg is still amber while the hat is tan (from 8a).
