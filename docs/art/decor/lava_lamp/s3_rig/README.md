# Lava lamp, session 3: rig and in-game spike

Made by `python tools/art/decor/lava_lamp_s3.py [install]` (from the repository root). The table lamp (1.14 blocks,
approved in session 2) rigged for BetterModel, loaded on test server b and looked at with a real 26.2 client
(2026-11-23). The colours are flat placeholders; painting is sessions 4-5.

Shots: [ingame_day.png](ingame_day.png), [ingame_close.png](ingame_close.png), [ingame_night.png](ingame_night.png),
[ingame_light_compare.png](ingame_light_compare.png) (night: top without the light blocks, bottom with them).

## The rig

| Bone | What | Turns |
|---|---|---|
| `base` | foot, square cone, collar | 13 |
| `glass` | the liquid-filled glass, two bands up, one down | 24 |
| `cap` | cap and lid | 13 |
| `glow_wax_pool`, `glow_wax_neck`, `glow_wax_rise`, `glow_wax_high`, `glow_wax_top` | one bone per blob, pivot at its centre, so each can move on its own in session 7 | 1 each |

Origin: the lamp's foot, on the block it stands on. Click box: the lamp's own bounds (0.39 x 1.14 x 0.39 blocks).

## What the game showed

- **Display cost: 8 per lamp.** BetterModel makes one display per bone. A bone's differently turned pieces become
  sub-models of one composite item (checked in its build.zip), so the corner strips cost nothing extra in entities.
- **See-through glass works.** Half-clear liquid (alpha 110) on item displays: the wax shows cleanly through it,
  the panes read as glass, and frames taken 0.3 s apart are identical (no flicker). The corner strips show as
  slightly denser glass along the edges, which reads as glass thickness. **Chosen: half-clear.**
- **Dithered glass is out.** A glass where each texel is either clear or solid (the checklist's flicker-proof
  method) reads as a checkerboard, from close and far.
- **The wax glows by itself.** `glow_` bones stay fully lit: in the dark the wax is bright orange while the copper
  goes dark.
- **The glass needs its own brightness.** Without it the glass goes grey at night. `brightness{p=glass;b=15;s=15}`
  keeps it bright yellow, so the lamp looks lit from inside.
- **Real light works.** The setup skill puts a `light[level=12]` block in the lamp's own block space (only if that
  space is air). The floor around it measured 2.5x brighter at night. Picking the lamp up removes the light only if
  it's still a light block.
- **A gotcha:** Mythic's `command` mechanic runs a tick late, after `remove @self`, so `execute at <caster.uuid>`
  found nothing and the light stayed behind. The skills now use `setblocktype ... @selflocation` with a
  `blocktype` condition, which acts at once.
- **Size:** right on the floor and right on a table (the table shot).

## For later sessions

- **Session 7:** recheck the half-clear glass for flicker once the wax moves (moving bones change draw order).
  The wax is opaque, so it should hold.
- **Session 8:**
  - Restart and chunk-reload survival: BetterModel rebuilds the model after Mythic's load skills, so
    brightness is put back on a timer, as the Orrery does.
  - Folia/Canvas check of `setblocktype`.
  - Sneak + right-click pick-up.
- **Server b holds the test rigs** (`lava_lamp_t1`, `lava_lamp_t2`, pack `LavaLampTest`). Remove them before
  b's build.zip is used for the Occultech pack.
