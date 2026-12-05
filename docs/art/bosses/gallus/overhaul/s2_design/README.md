# Gallus, session 2: design lock

Made by `python tools/art/bosses/gallus_s2.py`. It builds on session 1's approved take 2
([s1_take2](../s1_take2/README.md)).

**Sheets:**
- **Bind pose** from the front, side and back, hitbox shaded red, a player for scale:
  [design_hen_rider.png](design_hen_rider.png) (with the Rider and the eggs) and
  [design_rooster_hollow.png](design_rooster_hollow.png).
- **Key poses:** [poses_hen.png](poses_hen.png) (with the Rider seated), [poses_rider.png](poses_rider.png),
  [poses_rooster.png](poses_rooster.png), [poses_hollow.png](poses_hollow.png).
- **Bone by bone:** [parts.md](parts.md). **Sizes:** [stats.json](stats.json). **Rigs** (Blockbench, flat colours):
  `design/`.

## Six models

| Model | Phase | Cubes | Bones | Size (blocks, w x h x d) | Hitbox (units) |
|---|---|---|---|---|---|
| `occultech_gallus_hen` | 1, the Joust | 63 | 15 | 3.0 x 5.3 x 4.4 | 32 x 58 x 48, the body and legs |
| `occultech_gallus_rooster` | 2, Unhorsed | 80 | 32 | 2.4 x 6.3 x 7.0 | 32 x 70 x 56 |
| `occultech_gallus_hollow` | 3, the Hollowing | 115 | 33 | 8.7 x 4.5 x 6.8 (wings spread) | 36 x 48 x 56, from 1.5 blocks up |
| `occultech_gallus_rider` | all | 28 | 10 | 1.6 tall to the plume (the lance makes it 4.3 long) | 10 x 27 x 10 |
| `occultech_gallus_egg` | eggs | 6 | 1 | 0.6 x 0.75 | 10 x 12 x 10 |
| `occultech_gallus_hollow_egg` | 3 | 10 | 5 | 1.1 x 1.4 | 18 x 22 x 18 |

- **The Last Cluck** needs no model: a vanilla chicken carries the Rider model at three quarters scale (vanilla's
  baby-zombie size).
- **Chick jockeys** are vanilla chickens and baby zombies, tagged by the fight.

## Decisions

- **Every cube is axis-aligned inside its bone.** An angle costs a bone, not a tilted cube, which keeps the display
  count down. The rooster's tail is five sickles of three bones each, so it can sway.
- **Cube sizes are whole texels.** Face patterns (the eyes, the bare skull's socket, the zombie face) are texture: they
  show in the previews but aren't in the .bbmodel files.
- **The hen is vanilla's chicken at 5x.** One vanilla pixel is 5 texels, so its face is vanilla's at a whole scale.
  Every bit of added detail is one texel proud:
  - flank rows, chest and rump tiers, a belly fringe, a neck ruff;
  - coverts and primaries on vanilla's wing;
  - a hen's tail in three steps;
  - a hock band and feathered thighs.
- **The Rider's size: his head is 8 units,** so vanilla's zombie face sits at exactly one texel per pixel. That makes
  him 1.5 blocks tall in baby proportions, between the 1.5x and 2x choices from session 1.
- **The Rider's origin is at his feet,** standing (he fights on foot in phase 2). Seated, his hips go to the saddle
  point (0, 58, 1) and follow the hen's `base` bone when it tilts.
- **The lance** comes out of the right fist and angles out 26 degrees, so it clears the hen's head when couched. It is
  two bones, each under the 48-unit limit of one item model.
- **The rooster and the hollow share bone names:**
  - `base` (tilted 20 degrees front-up), `neck` (leans forward), `h_head`, `beak`, `jaw`, `comb_1..3`;
  - `wing_*`, `tail`, `sickle_k_n`, `thigh_*` > `shank_*` > `foot_*`.

  So one clip set can drive both. The hollow adds `glow_core`, `glow_eyes` and the two wing tips.
- **The comb's three teeth are three bones** (`comb_1..3`) on every bird, so the countdown can light them one at a
  time. They're white-gold on the hen and rooster, violet on the hollow.
- **The hollow glides with its wings spread in its bind pose** (a slight upward V), legs tucked back with the toes
  curled in. It was reworked on 2026-11-28, after the user's review ("one of its wings is missing half of it, and the
  bones on the front don't make sense"):
  - **The front is all black breast feathers.** The old bars on the front were the tucked legs folding forward; now
    they trail back.
  - **The bones show only through one torn hole in the right flank:** five ribs arc from the spine down to a
    breastbone over the violet fire, with torn feathers round the edge.
  - **Both wings have the same span** (about 4.3 blocks each), arm then hand:
    - the right wing is black and ragged, with a secondary and a primary gone and one primary snapped;
    - the left wing is stripped to its humerus, radius, ulna and digit, with four feathers left.
  - **The mane is full but ragged,** with a gap on the right where two vertebrae show.
  - The right half of the skull is bare, and two sickles are snapped.
- **Hollow Eggs** have one hidden face bone per earlier gate boss (`glow_face_ash`, `glow_face_archevoker`,
  `glow_face_drowned`). The fight shows the one whose echo would hatch. The plain egg is painted white and tinted per
  kind: gold, shell, down.
- **Phase 3's glow is violet,** the take 2 default.

## Key poses

| The hen and the Rider | The Rider | The rooster | The hollow |
|---|---|---|---|
| idle | stand (bind): zombie arms out, lance couched | idle | glide (bind) |
| the Joust's charge | running back to remount | spur kick | the dive at an egg breaker |
| the third crow: rearing, comb lit | the lance thrust | wing buffet | the third crow (the False Dawn) |
| wing guard over the Rider | the Egg Storm's tell: banner up | the third crow (the Egg Storm) | laying a Hollow Egg |
| wing leap | the False Dawn's tell: pointing up | neck lunge | a wingbeat |
| egg barrage: tail up | knocked away | laying, tail up | |
| Unhorsed: the buck | | | |

## For later sessions

- **Session 3:**
  - Load all six in BetterModel and check the display counts.
  - Check the lance's and the banner's lengths in game.
  - Decide whether the comb teeth are `glow_` bones (always full-bright) or plain bones that are tinted when lit.
- **Session 4:**
  - Paint the hen's eyes, bill and wattle as vanilla's pattern at 5 texels a pixel.
  - Paint the Rider's face as vanilla's zombie face, one texel a pixel.
- **Session 7:**
  - The phase changes swap models: hen to rooster in a burst of feathers, rooster to hollow in a burst of black
    feathers.
  - The hen's wing guard and wing leap are its own clips.
- **Session 8:**
  - **Choking the crow** needs head hits told apart from body hits, either by the hit point against the `h_head` bone
    or by a second hitbox.
  - **The Rider rides on the hen as a passenger.** Folia re-sends passengers on every teleport, so the seat moves by
    velocity, as for the mounts.
