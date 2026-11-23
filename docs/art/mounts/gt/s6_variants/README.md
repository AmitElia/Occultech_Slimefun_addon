# GT convertible, session 6: variants and readability

Made by `python tools/art/mounts/gt_s6.py`, on session 5's paint.
- **Sheets:**
  - [paints.png](paints.png): three paint jobs, the taillights running and braking.
  - [readability.png](readability.png): each at night (front, and braking from behind) and from 20 blocks.
  - [ingame.png](ingame.png): all three in the real client, by day and at midnight.
- **Numbers:** [report.json](report.json).
- **Review models:** `gt_mount_rig_<green|black|grey>.bbmodel`, also on server b (review mobs
  `GT_REVIEW_GREEN`, `_BLACK`, `_GREY` in its `GtReview` pack).

## Three paint jobs

Each is its own model: the same geometry and layout, its own 1024 x 1024 texture.

| Key | Paint | Why |
|---|---|---|
| `green` | the deep metallic green of session 5 | the user's colour: the main car |
| `black` | matte black (no flake), with a red pinstripe along each sill and a red splitter lip | the user's first reference, a concept render in matte black with red accents |
| `grey` | light metallic grey | a quiet third choice |

The kidneys, trim, wheels, lights and interior are the same on all three.

## The lights

- **Brake lights:** the `glow_tail` bone holds the taillights' housings, light bars and wraps. BetterModel tints it at
  runtime, multiplying the paint:

  | State | Tint |
  |---|---|
  | running | (140, 140, 140) |
  | braking | (255, 255, 255) |

  Session 8's Mythic skills set it from the driving with `tint{m=..;p=glow_tail;c=8C8C8C}` / `FFFFFF`, as the racer
  sets its rain light.
- **Headlights:** the day-light brow, the legs and the blue accent are full-bright (`glow_head`), so the car reads lit
  at night. The lens stays dark. A switchable beam would need a second bone (+18 displays) and isn't worth it.

## Readability

- **At night** (light about 4: everything but the full-bright parts at 30%):
  - the white brows, both kidneys' outlines in the brows' light and the red taillights show;
  - the bodies fall back to their shapes;
  - the matte black's red lines just show.
- **In game at midnight:** all three show their brows; the grey stays the easiest to see.
- **From 20 blocks:** each reads by its colour, with the bronze wheels and the black grille.

## Cost

- **Displays:** 179 for each paint job. The paint jobs and tints add no displays.
- **Textures:** 1024 x 1024 each, about 0.2 MB a paint job in the pack.
- **On server b:** the pack builds with 191 files for each paint job.

## For session 7 (animation)

- **The wheels:** roll timed to the speed ladder.
- **Steering:** the front wheels and steering wheel follow the rider's turning, and the body rolls in corners.
- **Pitch:** the body pitches under braking and launch.
- **Brakes:** the brake lights tint on braking.
