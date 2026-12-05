# Gallus restart, session 2: design lock

Made by `python tools/art/bosses/gallus_r2.py`. It builds on the takes picked from session 1
([../s1_concepts](../s1_concepts/README.md)): **hen A, rooster C, rotted B**.

**Sheets:**
- **Bind pose**, one sheet per form: [design_hen.png](design_hen.png) (with the Rider and the eggs),
  [design_rooster.png](design_rooster.png), [design_hollow.png](design_hollow.png). Each sheet shows:
  - the side and front silhouettes;
  - a three-quarter view;
  - side, front and back views, with the hitbox in red;
  - a low view from behind;
  - a bone map, with one colour per bone.
- **Key poses:** [poses_hen.png](poses_hen.png) (with the Rider seated), [poses_rooster.png](poses_rooster.png),
  [poses_hollow.png](poses_hollow.png).
- **Bone by bone:** [parts.md](parts.md). **Sizes:** [stats.json](stats.json). **Rigs** (Blockbench, flat colours):
  `design/`.

## Six models

| Model | Phase | Cubes | Bones = displays | Size (blocks, w x h x d) | Hitbox (units) |
|---|---|---|---|---|---|
| `occultech_gallus_hen` | 1, the Joust | 49 | 12 | 2.7 x 5.3 x 4.3 | 32 x 58 x 48 |
| `occultech_gallus_rooster` | 2, Unhorsed | 248 | 48 | 3.1 x 6.3 x 9.0 (tail included) | 36 x 70 x 54 |
| `occultech_gallus_hollow` | 3, the Hollowing | 286 | 47 | 12.2 x 6.3 x 9.0 (wings spread) | 40 x 50 x 54, from 1.25 blocks up |
| `occultech_gallus_rider` | all | 28 | 10 | unchanged from the first attempt | 10 x 27 x 10 |
| `occultech_gallus_egg` | eggs | 36 | 1 | 0.6 x 0.8 | 10 x 12 x 10 |
| `occultech_gallus_hollow_egg` | 3 | 39 | 4 | 1.0 x 1.5 | 16 x 24 x 16 |

**Each model needs exactly one display per bone**, with none extra for odd cube angles. That is lighter than any shipped
boss: the Dread Riders use 142, and Tempest 215.

## How the concepts became rigs

- **Every angle lives on a bone.** A bone carries its rest rotation. Inside a bone, a cube is either axis-aligned or
  turned about one axis by a multiple of 22.5 degrees, which BetterModel keeps in the bone's single item model. So:
  - **A sickle is one bone (two for the longest, so the tip can sway).** Its segments step round in 22.5-degree turns,
    which gives a smoother arc than session 1's: 7 segments for the longest, 5 for the shortest.
  - **The hackle cape is 11 bones,** one per pair of feathers, each angled out and down from the neck.
  - **A rib is an arc of four bars in one plane** across the body, spine to keel, all inside the body bone.
  - **The spread wing's primaries fan in 22.5-degree steps** inside the hand bone.
- **Feathers are true planes:** zero thickness, as on Mojang's cold chicken.
  - Each feather is two pieces in the same plane: the body, and a tip half as wide.
  - Session 4's texture cuts the point and the ragged edges.
  - The previews draw them half a texel thick so they show up.
- **Sizes are whole texels**, so session 4 can map one texel per unit with no mixels. Positions may sit on half units.
- **Round masses are chamfered prisms inside one bone:** the rooster's egg body, the thighs, the neck, the wing slabs.
  There are no stacked slabs and no stairs.
- **The face is texture.** The eyes, the red face and the earlobes are drawn in the previews but left out of the
  .bbmodel files. The vanilla hen's face pixels land at 5 texels each.

## Decisions

- **The hollow is built on rooster C's body,** not A's as in session 1, so phases 2 and 3 are the same bird.
  - Everything else is take B: the right side bone, the left still feathered.
  - It uses the rooster's bone names, so most clips carry over. Its own extras are:
    - `glow_core` (the fire under the ribs);
    - `glow_eyes`;
    - `wing_*_fore` and `wing_*_tip`.
- **The hollow's spread wings are rolled 30 degrees, trailing edge down.** Flat, the feathers vanished edge-on from
  the side and from below, which is where players see a gliding boss from. The bare wing has elbow and wrist knobs, so
  it reads as bones and not as poles.
- **The hen keeps vanilla's boxes at 5x** (one vanilla pixel is 5 texels):
  - its body's long edges are softened;
  - the tail is three planes (Mojang's cold-chicken fin, made a tuft);
  - each wing has three layered primaries;
  - the legs are real legs.
- **The bill splits into `beak` and `jaw`** on every bird, so the crow opens it. The hen's wattle hangs from the jaw.
- **The comb's three teeth are three bones** (`comb_1..3`) on every bird, so the countdown can light them one at a time.
- **The Rider and his seat are unchanged** from the first attempt: an 8-unit head, the steel helmet with the red plume,
  the lance in two bones and the hidden banner. He rides at the same saddle point.
- **The eggs are chamfered sections** narrowing to the top. They replace the first attempt's stacked slabs. Hollow Eggs
  keep one hidden face bone per earlier gate boss.
- **Pose turns apply in each bone's own frame** (rest first, then the turn). Session 3 turns them into BetterModel
  keyframes.

## Key poses

| The hen and the Rider | The rooster | The hollow |
|---|---|---|
| idle | idle | bind (session 1's look) |
| the Joust's charge | spur kick | gliding, legs trailing |
| the third crow: rearing, comb lit | wing buffet | the dive at an egg breaker |
| wing guard over the Rider | the third crow (the Egg Storm) | the third crow (the False Dawn) |
| wing leap | neck lunge | laying a Hollow Egg |
| egg barrage: tail up | laying, tail up | a wingbeat |
| Unhorsed: the buck | | |

## For later sessions

- **Session 3:**
  - Load all six models in BetterModel on server b.
  - Check that zero-thickness planes draw from both sides.
  - Split cubes longer than 46 units (the longest tail-fan feathers and the folded wing).
  - Run the flicker resolver on the overlapping planes of the cape and the tail.
- **Session 4:** cut the feather points and ragged edges into the texture.
- **Watch in the neck lunge:** the cape bones ride on `neck`, so they swing up with it. Session 7 may need a counter
  turn on the cape during the lunge.
