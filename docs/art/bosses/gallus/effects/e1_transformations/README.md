# Gallus effects, E1: the transformations

Made by `python bosses/gallus_fx_e1.py [t1 t2 t3] [--keys]` (run from `tools/art`). Plan: [../plan.md](../plan.md).

- **Sheet:** [sheet.png](sheet.png) shows each change in six beats: before, shedding, the ball, the burst, the drift,
  and the feathers settling.
- **GIFs:** [t1_ancestor_to_missing_link.gif](t1_ancestor_to_missing_link.gif),
  [t2_missing_link_to_broiler.gif](t2_missing_link_to_broiler.gif) and
  [t3_broiler_to_last_cluck.gif](t3_broiler_to_last_cluck.gif), with a player for scale.
- **Numbers:** [report.json](report.json).

The models are the session 7 rigs as they'll ship, read back from their `.bbmodel` files and playing their real clips.

## The idea

**The old form vanishes into a big ball of ruffled feathers, which bursts, and the next form comes out.** Every feather
is vanilla's own `minecraft:feather` item on an item display, drawn exactly as the game draws it: the 16 × 16 sprite
extruded one pixel thick.

**Four beats, the same for every change:**
1. **Shedding.** The old form plays its hit clip while feathers tear off its body one after another, are flung out,
   and spiral onto the surface of a ball round it.
2. **The ball.** A dense spinning ball in two layers, each feather tilted at its own angle, so it reads as ruffled, not
   tiled. It breathes, then draws in just before the burst (the anticipation). Inside, a churn of vanilla cloud
   particles hides the model swap, made 0.1 s after the ball closes.
3. **The burst.** The feathers blast outward, tumbling, with a puff of cloud, and the next form comes out in its
   arrival clip.
4. **The drift.** Each feather slows into a falling-leaf drift, swaying side to side and rocking with the sway. It
   lands flat, lies a moment, shrinks to 0.3 and is removed.

| Change | At | The old form | The ball | The new form |
|---|---|---|---|---|
| t1 | 65% | the Ancestor flinches and is swallowed | 16 blocks across, 147 feathers | the Missing Link takes off out of the burst |
| t2 | 35% | the Missing Link crashes, and the ball swallows the crash | 17 blocks, 166 feathers | the Broiler is thrown up by the burst and drops into its crouch (its spawn clip) |
| t3 | 12% | the Broiler sits down winded | 14 blocks, collapsing to 3 blocks with the feathers shrinking: the poof | the pop: the Last Cluck, among chicken-sized feathers |

## For the plugin (session 8)

The motion is a few rules with seeded numbers per feather, so the plugin can run it as written here
(`Storm` in the script):
- **The ball:** feathers on a Fibonacci sphere, every third one on an inner layer at 0.8 of the radius. The ball turns
  at 2.2 rad/s, breathes ±3% and squeezes 14% in the 0.4 s before the burst. Each feather is tilted 15-37 degrees off
  flat, with a little wobble.
- **Shedding:** each feather leaves a point on the old form's body at a staggered time (most leave early), is flung out
  by a third of the radius, and is pulled onto its place on the ball. It starts at 0.6 of its size.
- **The burst and the drift:** one rule, v' = -2.6 (v - wind) plus a fading pull down. The burst speed is 13 blocks/s
  outward (15 for t3) plus 3.5 up. The wind is a slow fall (0.4 × the ball's radius in blocks per second, at least 1.6)
  that sways every 0.9-1.6 s. The feather's spin fades as it slows, and it eases into the rocking drift.
- **Cost:** the peak is the feather count (123-166 displays) for about 2-3 s, then fewer as they land. All are gone 8-11
  s after the change starts. One transformation update per feather every 2-3 ticks, with client interpolation.
- **Particles:** cloud particles churning inside the ball from just before it closes until the burst, and a poof ring
  at the burst.

## Not checked yet

- Nobody has seen it in a real client. The look of vanilla's feather on a display at 3 blocks long is checked here
  only by drawing its sprite the way the game does.
- Sound: E6 (a big wing flutter and a pop pitched to each form's size).
