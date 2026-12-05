# Gallus, session 5: texture painting

Made by `python tools/art/bosses/gallus_s5.py <client folder> [--server]`. It paints session 4's layout: the same
islands, one atlas per model.

**Sheets:**
- [sheet_hen.png](sheet_hen.png): the hen with the Rider seated;
- [sheet_rider.png](sheet_rider.png), [sheet_rooster.png](sheet_rooster.png), [sheet_hollow.png](sheet_hollow.png)
  (with a close-up of the ribs), [sheet_eggs.png](sheet_eggs.png) (the three Hollow Egg faces).

Each bird sheet has a "far" view at about 10 blocks, for readability.

**Painted rigs:** the six `occultech_gallus_*_rig.bbmodel` files, with session 3's clips. They're on server b, and
BetterModel reloaded them with no errors.

## How it's painted

- **Ramps** run from a cool violet-blue dark, through the zone's colour, to a warm light.
- **Form only:** the game shades by face direction, so the paint doesn't. Ambient occlusion is baked from the real
  geometry.
- **Clusters, not speckle.** Every texel is fully clear or fully opaque.
- **Vanilla's chicken and zombie pixels** (session 4) are untouched.

| Model | What's painted |
|---|---|
| **The hen** | The added detail is painted the way vanilla paints a chicken: 5 x 5 "vanilla pixels" on the world grid, so they line up with the real ones. It's mostly white with a few soft grey pixels, and each detail row is lit along its top. The violet cloth hangs in folds, the saddle leather is stitched, and the stirrups are steel. The binding and its seal glow. |
| **The rooster** | Red-brown body and wings, and the green breast, in rows of rounded feather tips. The gold mane is long hackle streaks with paler tips. The sickles have a lit shaft, a sheen band, darker edges and gilt tips. Scaly yellow legs; the comb and wattles are mottled; an eye with a catchlight on the red face. |
| **The hollow** | Blue-black feathers in rows of feather tips, with a faint cold sheen. The hanging feathers and the torn edges of the hole have ragged ends. The bone is old, with hairline cracks. The fire behind the ribs burns in tongues, brightest at the bottom. The skull's socket is dark, with the violet eye in it. |
| **The Rider** | Vanilla's zombie face on the head. Zombie colours on the shirt, trousers and arms. Steel with a highlight band and a few dents. The plume in strands, the lance with its grain, the banner's cloth. |
| **The eggs** | The plain egg is white with a few clustered speckles; the game tints it gold, shell or down. The Hollow Egg is near-black with a thin violet crack zigzagging down its front. Its three faces: the Elder of Ash's toad eyes with slit pupils and a flat mouth, the Archevoker's eye in an open gilded palm, and the Drowned Elder's one cyan eye. |

## Fixes made in this session

- **Feather rows:** the first feather pattern read as brickwork, so it became rows of rounded feather tips, each row
  offset by half a feather.
- **The hollow's ribs** slant back as they run down (a step back every few texels), so they read as ribs rather than
  cage bars.
- **The hollow's tucked thighs** are slimmer, so they no longer cover the open ribs.
- **Eyes:** the rooster's eyes and the hollow's socket, left out of the models as decals, are now painted onto the
  faces beneath them.
- **The Hollow Egg's cracks** are painted on the shell now. The old crack decal cube is gone.

## For session 6

- **Phase and state variants:**
  - the comb's three lit teeth (the countdown);
  - the binding breaking;
  - the hollow's fire and eyes per state.
- **The glows' tints:** the comb lit, the False Dawn.
- **Readability at night and under the red hit flash.**
