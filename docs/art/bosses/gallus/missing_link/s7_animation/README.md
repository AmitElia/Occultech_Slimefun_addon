# Gallus, the Missing Link (model 2), session 7: animation

Made by `python bosses/missing_link_s7.py [clip ...] [--server] [--gifs] [--floor]` (run from `tools/art`, after
`missing_link_s6.py`).

- **Clips:** 13 clips in `occultech_gallus_missing_link_rig.bbmodel`. Test one with
  `/bm test occultech_gallus_missing_link_rig <clip>`.
- **Review:** [sheet.png](sheet.png) shows six frames of every clip. `lit/<clip>.gif` and `lit/<clip>_strip.png` hold
  each clip on its own.
- **Server b:** `bm reload` loaded all 61 models with no errors. Animations play from the server, so the resource
  pack didn't change ("zipping is skipped").
- **Report:** [report.json](report.json) gives the largest step per frame and the lowest point for each clip.

## How it moves

This uses model 1's toolkit (`ancestor_s7.py`): an eased curve per channel, damped springs and decays. The flier adds
two things of its own.

**A real wing beat.**
- **The joints:** the arm, the forearm and the hand swing on the same beat, each a step later than the one before. The
  tip trails and whips.
- **The strokes:** on the upstroke the hand folds back to slip through the air. On the downstroke it opens wide and the
  arm swings forward.
- **Body and head:** the body rises on each downstroke. The head stays steadier than the body, as a bird's does.
- **Followers:** the tail and the Rider follow the beat late, and the scarf streams on its own two waves.
- **Near the floor:** the downstroke is shallower, so the wingtips never go through it. Real birds' first beats off the
  ground are shallow too.

**One altitude rule.**
- **Flight clips:** the entity flies and the model sits at its origin.
- **Floor clips** (crash, dazed, takeoff, spawn): the entity is on the floor.
  - The crash starts 3 blocks up and falls.
  - Takeoff and spawn end 3 blocks up.
  - Session 8 has Mythic move the entity those 3 blocks in the same tick it switches clips, so nothing jumps.

## Clips

| Clip | Length | Contact | What happens |
|---|---|---|---|
| glide | 3.0 s loop | | Wings held, the tips flexing; a slow rise and fall. The head glances in snaps and the Rider looks round. |
| fly | 0.9 s loop | | Full wing beats with trailing tips. The body bobs on the downstroke, and the scarf and tail flutter. |
| bank_left, bank_right | 2.0 s loop | | Rolled 28 degrees into the turn. The head is held level, the tail steers, and the Rider leans against the turn. |
| bomb_run | 2.6 s once | release 1.95 s | The bomb sign. He reaches back into the basket and holds the egg up to show it off. He leans out and drops it, then watches it fall. |
| swoop | 2.8 s once | dive 1.1-1.8 s | The swoop sign. It pulls up, claws forward, trembling. It tucks and dives while the Rider ducks, then pulls out with two big beats. |
| screech | 2.4 s once | 1.0 s | The screech sign. A huge breath rears it up and swells the chest. The beak trembles wide while the Rider covers his ears. It cracks into a hiccup. |
| flinch | 0.45 s once | | A hit in the air: a jolt, the wings jerk up and the head snaps aside. |
| feathers_lost | 0.9 s once | 0.08 s | The low-health hit: a bigger jolt and a wing shudder. Two feathers go out of each wing and the ruffles show. |
| crash | 2.8 s hold | impact 1.15 s | It stalls and flaps frantically, then falls 3 blocks. It hits, bounces and sprawls. The Rider is thrown off in a tumbling arc and holds the dazed sign up from the floor. |
| dazed | 2.4 s loop | | The damage window: sprawled, the head lolling in circles, a wing twitching, the Rider dizzy with his sign up. |
| takeoff | 1.8 s once | jump 0.65 s | It scrambles up and the Rider hops back on. A crouch, a jump and three big beats carry it up 3 blocks while the legs tuck. |
| spawn | 2.6 s once | | Hunched with its wings folded along its sides, it shivers. The wings fling open with a squawk. The Rider pops up and salutes, and it leaps into the air. |

**Shown with each clip:**
- The sign tells show `rider_sign` plus that clip's picture.
- bomb_run shows `rider_egg` from the grab to the release.
- feathers_lost hides `loose_<side>` and shows the ruffles, and they stay that way after the clip.
- crash and dazed show the dazed sign.

## Checks

**Steps per frame.** Every channel moves less than about 55 degrees per 30th of a second. The fast ones are deliberate
snaps: the wings flinging open in the spawn, the Rider's arm in the egg throw and in the crash.

**The thrown Rider** lands out in front of the bird, in sight of the players, not under its wing.

**Floor clips.** The lowest point stays at the floor, with three exceptions:
- **The reins:** they're part of the Rider's arm, so when he's thrown off they lie into the floor. This reads as a
  loose rein on the ground.
- **The scramble:** for one frame of the scramble up, the toes dig in about 5 texels.
- **The spawn crouch:** the chest brushes the floor by a texel.
