# Lava lamp, session 7: the wax loop

Made by `python tools/art/decor/lava_lamp_s7.py [install] [nogif]` (from the repository root).

**Review:**
- Lit GIFs of the whole 28 s loop, at real speed and at 3x:
  - classic: [loop_classic.gif](loop_classic.gif), [loop_classic_3x.gif](loop_classic_3x.gif);
  - soul: [loop_soul.gif](loop_soul.gif), [loop_soul_3x.gif](loop_soul_3x.gif).
- Stills from the loop: [loop_classic_strip.png](loop_classic_strip.png) (8 moments) and
  [pinch_sequence.png](pinch_sequence.png) (a blob swelling out of the pool and pinching off).
- In game (2026-11-23, real 26.2 client on server b): [ingame_sequence.png](ingame_sequence.png), the classic lamp
  every 2 s.
- Numbers: [anim_report.json](anim_report.json).

## The motion

The wax is the pool on the bulb plus four blobs (bones `glow_wax_b1`..`b4`). Each blob runs one life cycle per loop:

1. **In the pool:** a speck hidden inside the pool.
2. **Swell:** a dome grows out of the pool, and the pool heaves with it.
3. **Neck:** the dome stretches up and thins at its base.
4. **Pinch:** it snaps free and round, overshooting a little, then settles.
5. **Rise:** slowly, a little stretched while it moves fastest, wobbling side to side.
6. **Cool:** it flattens under the cap. The small blob instead stops about two-thirds of the way up and turns back.
7. **Sink:** slowly at first, stretched downward.
8. **Merge:** it squashes into the pool, which bulges as it swallows it.

**How the blobs differ:**

| | b1 | b2 | b3 | b4 |
|---|---|---|---|---|
| Size | 1.0 | 0.78 | 1.18 | 0.9 |
| Phase (fraction of the loop) | 0 | 0.27 | 0.51 | 0.76 |
| Side of the glass | 30° | 150° | 240° | 320° |

- Rising blobs keep to one side of their path and sinking ones to the other, so they pass each other. Near the top
  they drift to the middle, where the glass narrows.
- **Loop:** 28 s. A blob takes about 8 s to rise, in the range of a real lamp's 10-20 s across a taller glass.
- **Kept inside the glass:** where the glass narrows, a blob gets thinner and taller with its volume kept (at most
  1.35x its height). Over the whole loop every blob stays at least 0.026 blocks inside the glass and 0.006 under the
  cap.
- **One clip, `idle`:**
  - BetterModel plays one clip per model, so the whole wax is a single looping clip.
  - BetterModel plays `idle` by itself and restarts it when it rebuilds the model.
  - Keys every 0.1 s, linear. The worst gap between the keys and the motion is 0.005 blocks.

## In game

- **It plays and survives a restart.** The session 6 test lamps had been placed before the server restarted. They
  came back with the new models and were animating with no command.
- **No glass flicker with moving wax** (session 3's open question): the half-clear glass and the opaque wax hold.
- **The stretched blobs show their slabs.** A blob is six stacked slabs, so it reads a little like a barrel or a
  stack when stretched (the neck and the sink). That's the voxel look of the model. More slabs would smooth it, at
  no display cost (still one display per bone).
- **Display count unchanged:** 8 per lamp.

## Built

All seven colourways now carry the clip: `models/lava_lamp_<colourway>.bbmodel`. They're copied into
`run-mythic-b`, where the session 6 test mobs show them. The off model (session 6) has no clip: its wax lies still.

## For session 8

- **The Mythic pack:**
  - egg place and pick-up;
  - the light block;
  - glass brightness reapplied on a timer (it's lost when the model rebuilds);
  - click to switch on/off: swap to the off model and remove the light;
  - all seven colourways as eggs.
- **Clean server b of the test rigs.**
- **Folia/Canvas check** of `setblocktype`.
