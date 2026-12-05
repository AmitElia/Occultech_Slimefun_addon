# Gallus, session 8d: the Broiler

Plan: [../plan.md](../plan.md). Before: [../s8c_missing_link](../s8c_missing_link/README.md). Effects: E4 in
[../../effects/e4_broiler](../../effects/e4_broiler/README.md).

The third form gets its fight, in `boss/tier3/GallusBroiler.java`. The Broiler is the heavy one: it stays on the
floor, and everything it does lands with weight.

## Movement

- It waddles after the nearest fighter at 2 blocks a second and keeps 4 blocks off. BetterModel plays `waddle` by itself
  while it moves.
- During an attack it stands planted, its facing locked where the attack aimed.

## The attacks

It picks one every 1.5 s between attacks (1.1 s once low):
- a fighter on its right gets the slap;
- two or more close, or the target within 5, get the belly flop;
- a target 7-16 blocks away gets the charge;
- every 12 s or so it lays an egg instead (at most 3 lying at once).

| Attack | Floor warning | When it hits | Raw |
|---|---|---|---|
| **Belly flop** | a 7-block ring under its belly, orange, slam mark, full at the splat (1.5 s) | a squash under the belly at the splat | 54 |
| Its two shockwaves | wave decals, 3→15 blocks, then 3→11 at 1.8 s | the front passes a fighter on the floor (jump it) | 44 |
| **Charge** | a lane 16 × 5, red, full as it sets off (0.8 s), held while it runs | anyone in front of it as it runs past, thrown ahead | 48 |
| **Wing slap** | a 120° fan on its right, 9 blocks, yellow, held 3 ticks through the swat | the swat (0.95-1.15 s), thrown to the side | 46 |

- **Belly flop effects:**
  - The jump pushes a dust puff out from its feet.
  - The splat: four explosion puffs round the body, a 5-block dirt splash, 26 clouds and 30 crumbs blown out low,
    8 feathers.
- **Charge:**
  - It runs 16 blocks at 9 blocks a second.
  - Every 7 ticks a footfall leaves dust and grit, with a ravager step. Feathers shake loose as it runs.
  - Hitting a fighter thumps (goat ram).
  - A charge stopped by a wall (it stops moving for 3 ticks) ends in a ram thump and leaves it **winded**.
- **Slap effects:** sweep particles at the real right wingtip each tick of the swat (`GallusRig.BROILER_SLAP`), the
  wind of it blown over the floor, and 4 feathers.

## The eggs

- **Laying** (3 s): three pushes, each with dust and a feather off the rump, and the plop at 1.98 s (a small puff, a
  ring of clouds, crumbs and a pale splash).
- **The laid egg becomes a breakable egg.** When the clip ends, the model's own egg (`laid_egg`) goes
  (`_LOOK_RESET`), and a fight object takes its place:
  - It's a vanilla egg the laid egg's size (1.9 blocks), as the Missing Link's bombs are, and one hit breaks it.
  - It's needed because the model's egg would walk off with the Broiler.
- **A splat egg:**
  - A yellow ring round it fills over 2 s.
  - **Broken in time:** it cracks harmlessly (shell crumbs, crits, a puff).
  - **Left alone:** it bursts into a yolk splash and a yolk puddle (radius 2.3, 8 s) that slows.
- **Hatch eggs and their chicks are 8e**, with the chick pack, as the plan's 8e row has them.

## Winded: the damage window

- **What winds it:** every second belly flop, and a charge into a wall.
- **The sequence:**
  - It sits down hard (the thump at 1.0 s: low clouds, crumbs, a grey wave from 3 to 9 blocks, 5 feathers).
  - The Rider's slide ends in a puff.
  - Stars circle its hanging head (sized up for the Broiler).
  - It stays dazed for 5 s, then gets up (1.9 s).
- **At 30%** of its own health the low-health ruffles show and it sheds a burst of feathers.

## Also changed

- **`BossFight.FightObject.quiet()`**: an object that breaks without the generic crit, purple soul burst and amethyst
  sounds, so its `onBreak` draws its own break (the egg's crack).
- **The self-test's Gallus run** now goes through all three feather balls: Ancestor → Missing Link → Broiler → Last
  Cluck. Then it kills the Last Cluck for the win.

## Checked

- **Unit tests:** 79 run, 0 failed.
- **The self-test on Folia:** 626 passed, 0 failed. New Broiler checks:
  - it lands on the floor;
  - it lays a splat egg you can break;
  - an egg left alone bursts;
  - winded, it lies dazed, then gets up and waddles on;
  - its feather ball pops out the Last Cluck, with the pool at the Last Cluck's 12%.
- **The balance report:** the belly flop, its shockwave, the charge and the slap sit in tier 3's band.

## Open

- **The laid-egg swap** (the model's egg to the vanilla item egg) hasn't been seen in a client yet. If the item reads
  wrong next to the model, the egg needs its own Broiler-sized model.
- **The attacks with real players** and anything in a client wait for 8f (the played fight, the pack).
- **No damage-based stagger.** The Broiler gets winded by its own flops and by walls, not by damage taken.
