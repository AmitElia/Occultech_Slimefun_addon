# Gallus, session 8e: the Last Cluck and the eggs

Plan: [../plan.md](../plan.md). Before: [../s8d_broiler](../s8d_broiler/README.md). Effects: E5 in
[../../effects/e5_last_cluck](../../effects/e5_last_cluck/README.md).

The last form gets its fight, in `boss/tier3/GallusLastCluck.java`. It's a real-size chicken jockey that never attacks:
it runs, drops eggs, and has to be caught. All four forms now run their own fights; the stand-in is gone.

## The chase

- **Speed by distance:**
  - It runs from the fighters at 5.4 blocks a second while anyone is within 6, just under a sprint.
  - It trots within 12.
  - It wanders when nobody is near.
- **It runs in loops.** It veers 35° to one side of straight away, so a chase goes round and round. The side flips now
  and then.
- **It never leaves the arena:** the centre pulls it harder the nearer it gets to the edge (on top of the fight's leash).
- **It doubles back:** with a chaser close behind it, now and then it turns on the spot (`double_back`) and dashes back
  past them.
- **It flutters off every hit:**
  - It hops away from the hitter (`flutter`).
  - 8 feathers burst from the puff bone, and a puff marks where it lands.
  - It doesn't flinch like the bigger forms.
- **At 30%** of its own health it shakes (`ruffled`): 14 feathers and the low-health look.
- **Clips:** BetterModel's `run`, `trot` and `idle` are played to match its speed.

## Seeds

- **Held:**
  - A fighter holding seeds within 14 blocks draws it in at a trot.
  - Within 3 blocks it chickens out: a hop away, 3 feathers, a puff, and a bolt for 2 s.
  - So one player baits and the others close in. It won't fall for it again for 10 s.
- **Dropped:**
  - Seeds on the arena floor make it walk over and peck for 3 s (`peck`), eating one seed at each peck. That's a free
    window.
  - Then it chickens out. It won't fall for it again for 20 s.
- **Being hit** while lured or pecking breaks it off.

## The eggs

Chicken-size eggs (the egg model), dropped behind it every 7 s while it's being chased. Splat and hatch eggs alternate.
A hatch egg is skipped while 3 hatch eggs lie or 6 chicks run.

- **Splat egg:**
  - It lands, then bursts with shell crumbs and a puff.
  - It shows the model's own yolk puddle with a small yellow splash. That puddle (radius 0.75, 8 s) slows whoever stands
    in it.
  - No floor decal is drawn here: the YOLK decal is too big for a chicken-size puddle (E5).
- **Hatch egg:**
  - It's breakable in one hit and wobbles under the hatch timer, a ring that fills over 3 s.
  - Shell chips come off on each bout of rocking, more each time.
  - **Broken in time:** it smashes with crits, crumbs and a puff.
  - **Left alone:** it cracks and a dino chick comes out wearing the top of the shell.
- **Dino chicks:**
  - Each is a baby chicken carrier wearing `occultech_gallus_chick`, with 12 health.
  - After its hatch clip the shell hat drops off.
  - The chicks run at the nearest fighter in a loose pack, keeping a little apart, and bite every second within reach.
    A bite is a `Dino chick bite`: 26 raw, an add's attack, inside the add band.
  - A killed chick puffs out.
- **The Broiler's eggs** stay splat eggs (8d). A giant egg hatching a chicken-size chick would look wrong, so hatching is
  the Last Cluck's.

## Caught

The last hit doesn't kill it. Its share is held at 1 and it's caught (the frame's "share spent" hook, as with the
Missing Link's landing):

| Moment | What happens |
|---|---|
| **Caught** (2.8 s) | It can't be hit any more. The chicks scatter and the hatch eggs vanish. |
| **The hen lays the golden egg** (2.6 s) | |
| **The golden egg is down** | The jockey's own egg goes and the egg model takes its place, playing `golden_idle`. The Rider sulks (`sulk`). Wax-on glints and their sound run while it waits. |
| **3.2 s later** | It cracks open (`crack_open`, `gold_burst`): 9 gold nuggets flung out, a burst of glints, a puff, the chime and the orb pickups. A single feather drifts down. |
| **2 s after that** | The fight is won, and the loot follows the victory as for every boss. |

The whole capture takes about 11 s.

## Also changed

- **`BossFight.FightObject`** can show and hide its model's bones, for the egg variants.
- **The frame:**
  - The Last Cluck's last hit goes through the same "share spent" path as the other forms. Its form logic catches it
    instead of the feather ball.
  - It doesn't flinch.
- **The self-test's Gallus run** now ends with a catch, not a kill. The win waits for the golden egg.

## Checked

- **Unit tests:** 79 run, 0 failed.
- **The self-test on Folia:** 631 passed, 0 failed. New checks:
  - the Last Cluck runs;
  - a hatch egg left alone hatches a dino chick;
  - the last hit catches it instead of killing it;
  - its chicks run off;
  - the fight waits for the golden egg;
  - then it ends in victory, with full rewards and nothing left behind.
- **The balance report:** the chick bite is inside the add band.
- **Mythic** logged no errors for any Gallus skill the four forms play.

## Not checked

- **The chase, seeds and chicks with real players.** The self-test has no players, so fleeing, the lure, pecking and
  biting only ran with no one there. It's all for 8f's played fight.
- **Nothing seen in a client:** the pack is published in 8f.
