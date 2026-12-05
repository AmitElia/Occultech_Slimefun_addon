# Gallus, session 3: rig and pose test

Made by `python tools/art/bosses/gallus_s3.py [--no-server]`. It builds on the approved session 2 design lock
([s2_design](../s2_design/README.md)). The look is unchanged; the poses as previews are session 2's sheets.

## Review rigs

Six review models, here and in `run-mythic-b/plugins/BetterModel/models`. They are never shipped:

| Model | What it is | Clips (its key poses) |
|---|---|---|
| `occultech_gallus_hen_rig` | phase 1 | `idle`, `charge`, `crow`, `guard`, `leap`, `lay`, `buck` |
| `occultech_gallus_rider_rig` | the Rider, origin at his feet | `stand`, `run`, `thrust`, `banner`, `point`, `knocked`, plus the hen's seven names (seated) |
| `occultech_gallus_rooster_rig` | phase 2 | `idle`, `kick`, `buffet`, `crow`, `peck`, `lay` |
| `occultech_gallus_hollow_rig` | phase 3 | `glide`, `dive`, `crow`, `lay`, `flap` |
| `occultech_gallus_egg_rig` | the plain egg | `idle` |
| `occultech_gallus_hollow_egg_rig` | a Hollow Egg | `idle`, `face_ash` (its face bones start hidden) |

- **Colours:** one flat colour per material. The glows are full-bright: the binding and its seal, the violet fire,
  the eyes and the cracks.
- **The comb teeth show lit only in session 2's previews.** On the rigs they stay red. Lighting them is a session 6
  state.
- **To see a pose in game:**

  ```
  /bm test occultech_gallus_hen_rig crow
  /bm test occultech_gallus_rider_rig crow
  ```

  The Rider has every hen pose under the same name, seated. A test spawns the two apart; in the fight he sits on the
  hen's saddle (session 8).

## Counts and checks

| Check | Hen | Rider | Rooster | Hollow | Egg | Hollow Egg |
|---|---|---|---|---|---|---|
| Cubes | 63 | 28 | 80 | 110 | 6 | 10 |
| Displays | 15 | 10 | 32 | 33 | 1 | 4 (1 shown) |
| Faces that would flicker | 0 (7 nudges) | 0 (4) | 0 (4) | 0 (2) | 0 | 0 |
| Longest cube (limit 48) | 40 | 43 (the banner pole) | 38 | 36 | 10 | 18 |
| BetterModel tags | `h_head`, `glow_binding`, `ob_hitbox` | `h_head`, `ob_hitbox` | `h_head`, `ob_hitbox` | `h_head`, `glow_core`, `glow_eyes`, `ob_hitbox` | `ob_hitbox` | three `glow_face_*`, `ob_hitbox` |
| Hitbox (blocks) | 2.0 x 3.6 x 3.0 | 0.6 x 1.7 x 0.6 | 2.0 x 4.4 x 3.5 | 2.25 x 3.0 x 3.5 | 0.6 x 0.75 x 0.6 | 1.1 x 1.4 x 1.1 |

- **Every cube is axis-aligned in its bone, so each bone is exactly one display.** In phase 1, the hen and the Rider
  come to 25 displays together; the Dread Riders' pair is 175.
- **Nothing needed splitting for length.** The lance is two bones of 30.
- **Shared faces fixed in the design lock** (session 2's sheets don't change visibly):
  - the hen's legs now stand on their toes, and the Rider's legs on his boots;
  - the Rider's pauldrons reach inside his shoulders;
  - the rooster's belly is one texel narrower, and its primaries sit one texel out;
  - the three Hollow Egg faces are each a texel deeper than the last. They never show together.
- **Pivots flagged:** `glow_binding` and `glow_eyes` never turn on their own. The hollow's `base` pivot sits in the
  open flank, where there are no cubes. `wing_right_tip` is at the wrist. All are as intended.
- **The Hollow Egg's cracks are texture,** so the empty `glow_cracks` bone was dropped.

## On the server

BetterModel 3.5 on server b built all six with no errors: 56 models in the build, the Gallus rigs among them. The
in-game look is yours to check with the commands above.

**Before b's `build.zip` is used for a pack,** take the six `_rig` files out of b's models folder again.

## For later sessions

- **Session 4:**
  - The hen is painted at 5 texels a vanilla pixel: its face, bill and wattle are vanilla's pattern, scaled.
  - The Rider's face is vanilla's zombie face at one texel a pixel.
- **Session 6:** the comb's lit state and the glows' tints per state.
- **Session 8:**
  - the Rider's seat on the hen;
  - head hits for choking the crow;
  - the phase changes, which swap models.
