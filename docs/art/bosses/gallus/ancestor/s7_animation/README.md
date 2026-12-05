# Gallus, the Ancestor (model 1), session 7: animation

Made by `python bosses/ancestor_s7.py [clip ...] [--server] [--gifs]` (run from `tools/art`), on top of the session 6
rig.
- **Sheet:** [sheet.png](sheet.png) shows six frames from every clip.
- **GIFs:** the lit, textured GIFs of each clip are in [lit/](lit/), for example [stomp.gif](lit/stomp.gif),
  [roar.gif](lit/roar.gif) and [hat_off.gif](lit/hat_off.gif).
- **Rig:** `occultech_gallus_ancestor_rig.bbmodel` is the session 6 rig with these clips in it, in place of the
  session 2 test poses.
- **Numbers:** [report.json](report.json).

## How it moves

The clips are authored as motion, not as poses blended in joint space.
- **Curves per channel.** Every channel follows its own eased curve: anticipation before a move, overshoot after it,
  then a settle. The timing is cartoon timing: slow in, snap, hold.
- **Planted feet.** Each leg is solved with two-bone IK in the leg's plane, with the bird's knee kept forward, so each
  foot lands where the clip puts it. The feet stay planted while the body bobs, crouches, rears and turns above them.
  - The walk and the run are real stance-and-swing cycles.
  - The toes droop in the swing, but only once they're clear of the floor.
- **Follow-through from springs.** In the one-shot clips, damped springs make the tail, the Rider and the hat lag
  behind the body, overshoot and wobble to rest. The loops use phase-lagged waves instead, so they repeat seamlessly.
- **A chicken's head.** At the walk, the head holds still in the world and snaps forward each step (a position key on
  `hi_head`). At rest, it glances in snaps and holds.

## Clips

The contact times are for session 8 to put the hits on.

| Clip | Length | What happens |
|---|---|---|
| idle | 3.2 s loop | It breathes. The head glances in snaps and cocks, the beak clacks once, a foot taps, the tail sways. The Rider looks the other way, tapping his club on his shoulder. |
| walk | 1.3 s loop | A high-stepping strut at about 2.8 blocks a second, the head bobbing like a chicken's. |
| run | 0.8 s loop | The charge at a seed-holder: long strides, leaning in, the head thrust forward, the tiny arms flapping, the Rider hanging on. About 8 blocks a second. |
| stomp | 2.3 s once | The sign goes up and the weight shifts. The right foot lifts high and trembles, then slams down at **1.2 s** (contact) with a squash. The Rider is bounced off the saddle. It settles and steps back. |
| roar | 2.6 s once | The sign, then a crouch. A huge breath rears it up and swells its chest, and it holds, trembling. At **1.27 s** (the cone) comes a tiny bawk, and the chest goes down like a balloon. Then an embarrassed head shake. The Rider covers his ears. |
| peck | 2.4 s once | The sign, then it rears back, beak up. Five jackhammer pecks go into the lane, beak first, 3 blocks ahead (contacts **0.73, 0.97, 1.21, 1.45, 1.69 s**). It comes up with a dizzy wobble. |
| tail_whip | 2.2 s once | The sign, then it winds up, looking back over its shoulder. The body whips round and the tail lashes after it (the sweep is **0.8-1.0 s**), overshoots and settles. |
| bonk | 0.9 s once | The Rider leans over and brings his club down on a climber (contact **0.42 s**). The Ancestor glances round, annoyed. |
| throw | 1.0 s once | The Rider winds up and throws a pebble overarm (release **0.45 s**). |
| peck_seeds | 1.0 s loop | Bent to the floor, pecking at seeds, tail wagging. The Rider is bored, chin in hand. |
| flinch | 0.45 s once | A hit: a jolt back, the head snapping aside. |
| hat_crack | 0.7 s once | The first warning hit (Mythic swaps in `hat_cracked`): a bigger jolt, the head shaking, the hat wobbling. |
| hat_off | 1.9 s once | The first big hit (revised in [r1_hat](../r1_hat/README.md)): the blow snaps the head aside and the hat comes off (0.08 s). The hat flies in world space on a real ballistic arc: thrown up and off to the bird's left, it tumbles half a turn and lands upside down on its dome about 7 blocks away, bounces twice and rocks to rest. The bird recoils, follows the hat with its eyes all the way down, glares at it with two indignant clacks and shakes it off. Mythic hides `hat` at the end. |
| spawn | 2.6 s once | Curled up small in the egg, it wriggles, then pops out: stretch, squash, settle. It shakes its head and puffs out its chest. The Rider pops up after it and waves his club. |
| dazed | 2.8 s hold | The end of the phase. It staggers, wobbles round in a circle, its legs give, and it plops down with its head lolling. The Rider topples sideways. |

The sign is shown only while the Rider holds it up: from 0 s until the arm comes down (1.3 s in the stomp, 0.85 s in
the roar, 0.75 s in the peck and the whip), and for the whole of dazed. The GIFs show it over the same windows.

**The crest (fixed after the effects review).** The crest stands in the hole in the top of the hat, 14 texels above
the head, so with the hat off it floated. It's now two bones on the head: `crest_hat`, the approved crest through the
hat, and `crest_bare` (hidden), the same tuft rooted on the crown. Mythic swaps them when the hat leaves the head
(0.08 s into `hat_off`) and keeps `crest_bare` for the rest of the phase. `dazed` shows it. The rig is now 92
displays.

## Checks

- **The feet:** they never go below the floor in any clip (no more than 0.02 blocks).
- **The body:** it stays above the floor. The lowest points are the beak in the peck (0.11 blocks, on purpose) and in
  the seed pecking (0.25), the curled-up spawn (0.56) and the dazed sit (0.43).
- **The IK:** a test checks that the solver puts the feet back exactly where they were built.
- **Fast moves:** the biggest turns between neighbouring keys (one thirtieth of a second apart) are deliberate snaps:
  - the Rider's throw, 85 degrees;
  - the spawn's club wave, 75 degrees;
  - his hands flying to his ears in the roar, 70 degrees.

  The Ancestor's own fastest bone is the peck's neck, at 48 degrees.
- **In BetterModel:** server b loaded the animated rig with no errors or warnings. The resource pack doesn't change,
  because the animations live on the server.
- **Not checked yet:** nobody has seen the clips in a real client. To try one: `/bm test occultech_gallus_ancestor_rig
  stomp` (or any clip name).

## For session 8

- Wire the Mythic mob, the clips, the contact times and the part swaps (the sign per tell, the cracked hat, the hat's
  hide, the ruffles at low health, the sign's full brightness).
- The effects: the stomp's rings, the roar's cone, a feather puff on each hit, the dazed stars.
- Movement speed matched to the walk (about 2.8 blocks a second) and the run (about 8).
- The real-client test.
