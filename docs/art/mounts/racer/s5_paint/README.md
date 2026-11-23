# F1 racer, session 5: texture painting

Made by `python tools/art/mounts/racer_s5.py`. Decals live in `tools/art/mounts/racer_decals.py`; the server's mug
is `tools/art/mounts/source/ano_mug.png`, the user's own pixel art.
- **Side by side:** [compare.png](compare.png). One sheet each: [livery_eclipse.png](livery_eclipse.png),
  [livery_sunset.png](livery_sunset.png), [livery_arcane.png](livery_arcane.png). Each shows the hero, both sides,
  top, rear, the flank, the nose, the rear wing and the front wing.
- **Review models:** `racer_mount_rig_eclipse/_sunset/_arcane.bbmodel`, also in
  `run-mythic-b/plugins/BetterModel/models` (`/bm test racer_mount_rig_eclipse roll`).

## Rounds

1. **Three plain liveries to pick from** ([round1_compare.png](round1_compare.png)).
2. **The user asked:** keep all three as separate paint jobs of the same car, more detail, real-livery sponsors and
   the server's logo. Sponsor decals in a 3x5 font at 16 texels a block. The sidepods were made flatter so the
   lettering had flat panels.
3. **The user asked for a higher texture resolution** ("too pixelated"). Now **48 texels a block** (3 per model unit,
   3x vanilla) on one **1024 x 1024 atlas** per paint job.
   - **Lettering:** a 5x7 pixel font (bold), at one texel a font pixel.
   - **The mug:** the user's pixel art one to one (32 x 34 texels).
   - **Finer everywhere else:** the carbon weave, panel lines, rim lips and the dithered fades.

## The three paint jobs

| Paint job | Number | Ground | Lettering |
|---|---|---|---|
| **Eclipse** | 13 | Deep violet fading into exposed carbon, gold accents | gold OCCULTECH (ramps), "ADULTS NIGHT OUT" (nose), gold NOVA (rear wing), white VYNE (cover tail), ZEN (front wing) |
| **Sunset** | 21 | Warm cream, a magenta-to-orange sweep, exposed carbon below | OCCULTECH in black with a white sticker outline, magenta lettering, VEXO / SOLA / KOI |
| **Arcane** | 66 | Charcoal over exposed carbon, cyan accents | cyan OCCULTECH, QORA / SYLQ / ORB |

All three carry:
- **The server's logo:** the mug on both rear wing endplates, and "ANO" in its wordmark style (yellow over orange,
  dark outline) large on both sidepods and small on the front wing endplates.
- **The number:** on a plate on the engine cover.
- **The Occultech emblem:** a summoning circle on the airbox.
- **Accents:** rim lips, mirrors and wheel nuts in the accent colour.

No real brand is used. The invented sponsor names are short made-up words.

## How it's painted

- **Placement:**
  - Every texel knows where it sits on the car, so stripes, sweeps and decals are laid in car space.
  - Decals are projected like stickers (from the side, top or front) and tilted to their panel's texel rows.
  - Orientation was checked numerically.
- **Fades:** an ordered dither in 2-texel clusters.
- **Form only:** the game already shades faces by direction. Creases where parts meet are darkened (ambient
  occlusion, baked per model unit and spread over its 3x3 texels).
- **Transparency:** every texel is fully opaque.

## Checks

- **On server b:** all three build at 52 displays each with 1024 x 1024 textures, and the server loaded 37 models
  with no warnings.
- **The sidepod and cover change (round 2):** sessions 2-4 were rerun. The clip checks pass, the display count is
  still 52, nothing flickers and the value check is clean.

## For session 6

- **Three cars:** all three ship as separate models of the same car (three mobs in session 8).
- **Variants:** tyre compound (soft red, medium yellow, hard white), a blinking rain light, an optional brake glow,
  and a glowing cyan for Arcane.
- **Readability:** checked at night and at 20 blocks.
