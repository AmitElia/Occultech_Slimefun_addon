# Gallus, the Broiler (model 3), session 5: texture painting

Made by `python bosses/broiler_s5.py [--server]` (run from `tools/art`), on [session 4](../s4_uv/README.md)'s layout:
one texel per model unit, a 1024 x 1024 atlas.

- **Sheet:** [sheet.png](sheet.png) shows three-quarter with a player, about 10 blocks away, side, back, the face, the
  Rider, the legs and the chest.
- **Atlas:** `occultech_gallus_broiler_rig.png`.

The renders use game shading (`ancestor_gameview.py`: unlit, each face darkened by the way it points, as Minecraft
draws a model).

## Repainted after review

The first paint (model 1's method: nine flat steps per zone, sparse marks on clean faces) was rejected as too plain,
and the zombie looked wrong. The Broiler is now painted in continuous tone, with far more detail.

**How it's painted.** Every texel gets a value between the zone's cool shadow and its warm light. The value is built
from three things:
- **The material's own detail:** feathers, scales, weave and grain.
- **The form:** each bone is lit from above, and ambient occlusion is baked in from the real geometry.
- **Soft 3D noise:** it's laid out in the bone's frame, so it runs on across faces and across the cut pieces of a
  big mass.

**Why the zombie looked wrong.**
- **Two sets of eyes:** session 2's eye and mouth marker cubes sat on top of vanilla's face. They're gone (3 cubes,
  same display count).
- **No hands:** the arms ended in blue sleeves.
- **A flat brown slab:** that was his hair.

| Part | Painted as |
|---|---|
| **Plumage** | Overlapping contour feathers, every one different. Each has its own width, drop and tone, so the rows never line up into tiles. Each has a rounded tip with a lit edge, a faint quill and fibrous barbs toward the tip, and casts a soft shadow on the feathers under it. Feathers are small on the head, medium on the neck, wings and drumsticks, and big on the chest and back. Broad clumps and dips run over the whole coat. |
| **Cream chest** | Soft down: small fluffy feathers with fine barbs and lighter shading. |
| **Tail and fists** | Flight feathers side by side, each rounded across, with a faint quill, barbs swept toward the tip, a soft parting between them and slightly darker tips. |
| **Legs** | Big overlapping scutes down the front of the shank and across the tops of the toes, with small netted scales on the sides and back. |
| **Claws** | Horn, dark at the root and pale at the tip. |
| **Comb and wattle** | Bumpy flesh: each bump lit, the creases between them darker, fine pores, darker at the base. The wattle hangs in soft folds. |
| **Beak** | Horn yellow, darker toward the face, with a lit ridge on top, a dark cutting edge between the bills, a nostril and fine grain. |
| **Chicken eyes** | Drawn where vanilla puts them: a dark lid ring, an amber iris, a black pupil and a glint. |
| **The zombie's face** | Vanilla's baby zombie as a soft guide: rotting green skin with darker patches and creases, sunken eye sockets with a dull glint. |
| **Hands** | Green zombie hands at the ends of the sleeves, with fingers and a cuff. |
| **Shirt** | Chambray twill, worn lighter in patches, with a placket and pearl snaps. |
| **Jeans** | Indigo twill, faded in patches, with orange outseam stitching. |
| **Vest, boots, reins, saddle** | Grained leather with scuffs and burnished edges. The vest and boots have a stitched seam inside the edges, the boots have shaft stitching and a darker sole, and the reins have a stitch line down the middle. |
| **Hat** | Braided straw: rows of chevron plaits, a straw colour per strand, sun-bleached on top. The crown and brim tops braid in rings around the crown. |
| **Hair** | Strands running back, with a dark underside. |
| **Bandana** | Red with white paisley teardrops and dotted rings, and soft folds. |
| **Laid egg** | Speckled brown. |
| **Sign** | Planks with grain and nail heads. The pictures come in session 6. |

## Self-review

- **Tiles:** the first continuous pass drew the feathers in even rows, which read as roof tiles (the "scallops read
  as fabric" lesson from model 1). Each feather now gets its own drop and width, the shadows are softer, and the
  barbs are fibrous noise instead of stripes.
- **Noise:** the legs' netted scales and the comb's pores were too noisy and read as sponge. They're now larger cells
  with softened creases.
- **The tail:** hard grooves read as corrugated card. Each feather is now rounded across, with a soft parting.
- **The Rider's details:** the pearl snaps first came out as a striped tie, and a concho on the hatband read as a grey
  box. The snaps are now spaced out, and the concho is gone.

## Checks

- **Draw cost:** 28 displays and 445 cubes (the 3 marker cubes went). There are no half-clear texels.
- **In BetterModel:** server b built the painted rig with no errors: 62 models loaded, with the new texture in this
  boot's `build.zip`.
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_broiler_rig flex` or
  `belly_flop`.

## For session 6

- **The sign's pictures:** one per telegraphed attack (the slap, the belly-flop, the charge, the egg) and a dazed bird
  for the damage window.
- **The damage look:** ruffled, missing feathers at low health.
- **Readability:** at night and under the hit tint. The white bird must not blow out under the red tint.
