# Doppelganger, session 7: animation

Made by `python tools/art/bosses/doppel_s7.py --server --steve <steve.png>`.

**Sheet:** [clips.png](clips.png) shows every clip in eight frames. There is one lit GIF per clip (`boss_*.gif`,
`echo_*.gif`, `ghost_*.gif`).

**Review models**, on both servers, with every clip:
- `occultech_doppelganger_rig`
- `occultech_doppelganger_echo_rig`
- `occultech_doppelganger_echo_ghost_rig`

**How the motion is made:** each clip is a function of time: key poses joined with eases, anticipation and overshoot,
plus procedural layers (the marionette sway, the slow spin, trembles). It is sampled into Catmull-Rom keys every 0.025
to 0.05 s.

**The strings are re-aimed on every key.** Each one's lower end stays pinned to its limb point (head, back, wrists,
knees), and the string points at a fixed spot in the sky. As the figure turns and sinks, they swing and twist like real
strings:
- **Snapping:** the loose end whips up and outward.
- **For the death and the tell:** they drop out of the sky onto their limb, then pull.

## The boss

| Clip | Length | What happens |
|---|---|---|
| `spawn` | 5.9 s, hold | **The descent.** The blank figure floats down from 4 blocks over 4.5 s at an even drift, easing only at the ends. It turns one full slow circle. Its limbs swing between two hangs as the strings tug, its head lolls, and one knee is lifted. It can't be hurt.<br>**Touchdown, 4.5 s:** the strings snap one by one, the head's last. It crumples onto bent knees, and your skin develops over it from the head down (4.8 to 5.2 s). Then the head snaps up with an overshoot and it stands. |
| `idle` | 4.0 s loop | Too still: a slight breath. Twice a cycle the head ticks over to one side, holds, and snaps back. |
| `walk` | 1.0 s loop | A player's walk, except the head stays dead level and locked forward. |
| `strike` | 1.0 s | **The tell:** a string drops onto the right wrist and yanks the arm overhead, with an overshoot (0 to 0.4 s). Then the slash sweeps down across the body, with a twist and a step. **The blow lands at 0.55 s**, and the string snaps away. |
| `bow` | 1.5 s | Raise, a long draw that trembles at full, **loose at 1.18 s**, recover. |
| `fire` | 1.0 s loop | Both arms thrust forward, trembling at 5 Hz. |
| `reflection` | 3.0 s, hold | Arms snap open, palms out, then it holds perfectly still. Only the head drifts, and the fingers quiver. |
| `shatter` | 1.2 s | Flung wide open, head thrown back, then it slumps. |
| `flinch` | 0.4 s | A jolt back. |
| `death` | 3.6 s, hold | It buckles. The skin drains back to porcelain from the feet up (0.55 to 0.95 s). The strings drop out of the sky onto its limbs, and from 1.4 s they haul it 2.5 blocks up by the wrists, limp, head lolled, legs dangling, slowly turning. |

**The fight's timings:** the blow at 0.55 s and the arrow at 1.18 s, in [contacts.json](contacts.json).

**What to show and hide:** [visibility.json](visibility.json) lists each clip's timed part-visibility events for the
strings and the shells, for the session 8 code. The review rig bakes them in as position keys.

## The echo and its afterimages

| Clip | Length | What happens |
|---|---|---|
| echo `rise` | 0.6 s | It claws up out of the floor at the start of the path. |
| echo `run` | 0.5 s loop | A hard sprint, leaning forward. |
| echo `strike` | 0.5 s | A swipe as it passes you, with a body twist. The blow lands at 0.25 s. |
| echo `sink` | 0.6 s, hold | It reaches up and sinks into the floor at the end of the path. |
| afterimage `fade_run`, `fade_run2`, `fade_strike` | 1.5 s, hold | A frozen pose, held 0.9 s while the fight steps its tint down, then it sinks away. |

## Not checked yet

- The clip blends in BetterModel.
- The walk's pace against the carrier's speed. The echo's run is 0.5 s a stride at 0.45 blocks a tick, so it will
  need tuning in game.
