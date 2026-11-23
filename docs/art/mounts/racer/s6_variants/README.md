# F1 racer, session 6: variants and readability

Made by `python tools/art/mounts/racer_s6.py`, on session 5's three paint jobs.
- **Sheets:** [states_eclipse.png](states_eclipse.png), [states_sunset.png](states_sunset.png) and
  [states_arcane.png](states_arcane.png) show every tint state (hero, a wheel, the rear).
  [readability.png](readability.png) shows each car at night and from 20 blocks.
- **Numbers:** [report.json](report.json).
- **Review models:** `racer_mount_rig_<paint job>.bbmodel`, also on server b.

## The parts that change while driving

Each has a bone of its own, so BetterModel's per-bone tint sets it at runtime. One model per paint job serves every
moment, with no texture swaps.

| Bone | What it is | Tints (multiplied over the paint) |
|---|---|---|
| `tyre_<fl/fr/rl/rr>` | A plane just off each tyre's outer sidewall carrying the compound ring (painted white). It rolls with the tyre. | soft (232, 44, 44) red, medium (244, 206, 44) yellow, hard (246, 246, 246) white |
| `glow_brake_<wheel>` | A plane just off each rim, full-bright. The windows between the five spokes are painted glowing orange, hottest toward the hub; the spokes are clear. It rolls with the wheel, so the glow turns with the spokes. | cold (46, 40, 44), warm (190, 120, 90), hot (255, 255, 255) |
| `glow_rain` | The rain light | dim (80, 80, 80), on (255, 255, 255): its blink |
| `glow_halo` (Arcane only) | The cyan halo, full-bright, so it glows at night | none |

**The planes:**
- Each has zero thickness and sits halfway between the faces it covers: the ring between the tyre and the rim, the
  brake windows between the rim and the hub. Nothing shares a plane, so nothing flickers.
- Their texels are fully clear or fully opaque, never half-clear.

**States (session 8 sets these from the driving):**

| State | Compound | Brakes | Rain light |
|---|---|---|---|
| parked | medium | cold | dim |
| racing | soft | cold | on |
| braking | soft | hot | on |
| cooling (just after braking) | soft | warm | on |
| hard tyres (a variant) | hard | cold | dim |

The compound could also be fixed per car, or picked when the car is spawned.

## Readability

- **At night** (light level about 4: everything but the full-bright parts at 30%):
  - the braking discs glow orange through the spokes, and the rain light glows;
  - Arcane's halo glows cyan;
  - the liveries fall back to their shapes, as they should.
- **From 20 blocks** (a player's view at fov 70): each paint job reads by its colours, violet and gold, cream and
  magenta, or charcoal and cyan. The tyre rings and the halo still show.

## Cost

- **Displays:** 60 for Eclipse and Sunset, 61 for Arcane (52 + 4 compound rings + 4 brake planes, plus Arcane's
  halo).
- **Textures:** 1024 x 1024 each.
- **On server b:** 37 of 37 models loaded with no warnings, and the new bones are in the pack.

## For session 7 (animation)

- **Driving:** the wheels' roll timed to the driving speed; the front wheels and steering wheel turned by the
  rider's turning; the chassis rumbling; the flaps opening above a speed.
- **Tints over time:** the rain light blinking; the brakes going hot under braking and cooling after.
