# Gallus, session 8c: the Missing Link

Plan: [../plan.md](../plan.md). The frame and the Ancestor: [../s8b_ancestor](../s8b_ancestor/README.md). Effects: E3
in [../../effects/e3_missing_link](../../effects/e3_missing_link/README.md).

The second form gets its fight, in `boss/tier3/GallusMissingLink.java`. It's a flier, so it attacks from the air; when
it comes down, that's the damage window.

## Flight

- **The carrier** is the invisible chicken with gravity off. Its velocity is set every tick, and it faces along its
  heading.
- **Two kinds of clips:**
  - **Floor clips** (crash, dazed, takeoff) run with the carrier on the floor.
  - **Flight clips** run with it in the air.
  - **The handover:** session 7 put the two 3 blocks apart. When the takeoff ends, the carrier goes up 3 blocks in one
    tick as the fly loop starts. When the crash starts, it drops 3 blocks as the crash clip begins, so the model doesn't
    jump.
- **Cruising:**
  - It flies 9 blocks up at 5 blocks a second, between waypoints on a ring round the arena's middle.
  - It turns at most 3° a tick.
  - It glides on the straights and banks left or right in hard turns. A clip choice is held 6 ticks before it changes,
    so the clips don't flicker.
  - The fly loop flaps (`ender_dragon.flap`) on each downbeat.
- **After a flinch** it puts its loop clip back.

## The attacks

Every 2.5 s of cruising, in a fixed cycle: bomb, swoop, bomb, screech, swoop, screech. Each picks a fighter in the
arena.

| Attack | Flight | Floor warning | When it hits | Raw |
|---|---|---|---|---|
| **Egg bomb** | glides over at 9 blocks, 4 blocks a second, straight | the egg's shadow: a 2.2 ring (yellow, target mark) where it will land, from the grab (1.2 s) until it lands | the egg lands, within 2.2 | 46 |
| **Swoop** | in at 8 blocks, then a dive at 16 blocks a second down to 1.2, a skim, and a climb back out (E3's path) | a lane 16 × 3 from 6 ahead, red, full as the dive starts and held through the skim | passing over a fighter while skimming, within 2 | 46 |
| **Screech** | flies to hover 5 blocks over the middle of the fighters | a 9-block ring under it (sky blue, wind mark) | at 1.0 s, everyone on the floor within 9, knocked outward | 44 |

- **Lining up a run:** for a bomb or a swoop it turns until the target is within 12° ahead and 10-17 blocks away. If
  they're too close, it flies away first. After 12 s it gives up.
- **The egg:**
  - It drops from the Rider's real hand (`GallusRig.MISSING_LINK_EGG`) with the bird's speed, tossed a little up, and
    falls with real gravity. A puff trails it.
  - The warning is placed where that fall will land, worked out when the run starts, since the run is a straight line
    at a fixed speed.
  - On landing:
    - a yolk splash, shell crumbs and a puff;
    - the egg-break sound, then the honey slide;
    - a yolk puddle (`FloorDecals.Zone.YOLK`, radius 2.3, 6 s) that slows whoever stands in it. The puddle does no
      damage.
- **Swoop effects:**
  - Vapour trails come off both real wingtips every tick of the dive (`MISSING_LINK_WINGTIPS`).
  - While it skims, the floor blows out to both sides in clouds and crumbs.
  - Four feathers tear off.
- **Screech effects:**
  - Two rings of gusts blow out round the head.
  - A cloud ring spreads over the floor and the shockwave wave runs 1 to 12 blocks.
  - "hic!" pops out of the beak at 1.68 s.

## Coming down: the crash, dazed, takeoff

- **When it comes down:**
  - **Hit while low:** damage taken while it's under 6 blocks (skimming or hovering) adds up. At 12% of the form's own
    health it loses its wind and comes down.
  - **Tired:** after 45 s in the air without a crash, it comes down anyway, so a fight without ranged weapons still
    gets windows.
- **The descent:** it glides to open floor near the middle and drops to 3 blocks up.
- **The crash** (2.8 s):
  - The carrier drops to the floor as the clip starts.
  - **The stall:** feathers come off.
  - **The hit at 1.15 s:** an explosion puff, a dirt splash, a grey wave, low clouds, crumbs and 8 feathers.
  - **The skid:** dust and rooted-dirt scrapes.
  - **The Rider lands:** a puff and a thump.
  - **The stars:** four of them start circling the dazed head.
- **Dazed** for 6 s: the big damage window.
- **The takeoff** (1.8 s): the downdraft (a dust ring on the jump and each beat, weaker each time, with crumbs and a
  grey wave on the jump), then the handover up into flight.
- **The crash does no damage.** E3 gives it no warning, so it's purely the window.

## Its share running out in the air

The pool's share can't run out mid-air. The frame (`Gallus.java`) gained a way for a form to wait until it can change:

- When a hit would empty the share, the form holds at 1 health and `forceLand()` sends the Missing Link down.
- At 3 blocks over the floor it waits (`readyToChange`), and the feather ball takes it there.
  - The old clip is E1's `CRASH`, and the carrier drops to the floor with it, as in a normal crash.
  - If it was already down (crashed or dazed), the ball takes it as it lies (`DAZED`).
- The ball and the Broiler's spot are on the floor (`Gallus.floorY`).

## Also changed

- **`Gallus.floorY`** finds the floor up to 40 blocks below. `Abyss.groundY` only looks 8 down, which put the
  Ancestor's pebble landing (thrown from 11 up) and every flier height wrong. All Gallus code uses `floorY` now.
- **The frame's hooks for a form:**
  - `onHit` now gets the damage;
  - new: `flinched`, `readyToChange`, `forceLand`, `changeClip`, `resumed`.
- **A resumed fight** in this form takes off from where it stands.

## Checked

- **Unit tests:** 79 run, 0 failed.
- **The self-test on Folia:** 621 passed, 0 failed. New Missing Link checks:
  - it flies after its takeoff;
  - crash-landed, it lies dazed on the floor;
  - it takes off again after the daze and flies;
  - with its share spent in the air it comes down;
  - the ball there bursts into the Broiler, standing on the floor.
- **The balance report:** the egg bomb, swoop and screech sit in tier 3's band.
- **The "Timer-0" warning** in every run is MythicMobs' own statistics timer, which uses the Bukkit scheduler that
  Folia refuses. It isn't from Occultech.

## Not checked

- **The attacks with real players.** The self-test has no players, so the bomb run, the swoop and the screech (which
  aim at a fighter) only ran their code paths in review, not in play. The played fight is part of 8f.
- **Nothing seen in a client:** the pack is published in 8f.
