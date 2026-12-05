# Gallus, the Missing Link (model 2), session 4: UV and material zones

Made by `python bosses/missing_link_s4.py [--server]` (run from `tools/art`), on top of the
[session 3](../s3_rig/README.md) rig. It uses model 1's packer and reads the vanilla skins straight from the 26.2
client jar.

- **Sheet:** [sheet.png](sheet.png), in colour and in grey. It has seven views: three-quarter, front, side, a player's
  view from below (where it's seen during the bombing runs), from above, the face, and the Rider. The renders lift it 3
  blocks off the floor.
- **Numbers:** [uv_report.json](uv_report.json).

## UVs

- **Density:** every visible face is mapped at one texel per model unit.
- **Atlas:** 1,255 islands on one 512 x 512 atlas. 366 rows are used, at a fill of 0.65.
- **Buried faces:** the 23 faces that lie fully inside other cubes get no UV and are never drawn.
- **Half-clear texels:** none.
- **Draw cost:** 213 cubes and 38 displays, the same as session 3.

## The vanilla anchors, pixel for pixel

- **The chicken's face:** 26.2's `chicken_temperate.png` at exactly 5 pixels per vanilla texel, laid on the head box,
  the upper and lower bill (each takes half of vanilla's beak) and the wattle. Vanilla paints the eyes.
- **The Rider:** `zombie_baby.png` at exactly 3, on his head (`rider_face`) and his body.
- **A check:** a vanilla face only goes on a cube whose sides weren't swapped by session 3's angle snapping.
- **Count:** 32 islands come straight from vanilla.

## Material zones (flat until session 5)

The colour idea: **a white chicken that has grown dark flight feathers.**
- The plumage stays vanilla's chicken white, as on the Ancestor.
- The flight feathers and the tail's frond are a dark warm slate, so the wings read against the sky from below.
- The bony tail, the shins and the fingers keep model 1's ochre dinosaur skin.
- The feet are vanilla's orange.

| Zone | Colour | L* | Where |
|---|---|---|---|
| feather | 236 234 226 | 93 | the body, neck, head, coverts, thighs |
| wing | 96 86 82 | 37 | the flight feathers, the tail's frond and fan |
| belly | 206 184 140 | 76 | the underside |
| skin | 176 118 72 | 55 | the bony tail, the shins, the fingers |
| leg | 232 170 54 | 74 | the feet |
| claw | 52 44 42 | 19 | the claws |
| comb | 204 38 44 | 45 | the crest tuft |
| tooth | 250 248 240 | 98 | the teeth on the bill |
| zskin | 78 130 62 | 49 | the Rider's skin |
| leather, leather_dk | 100 62 34, 52 34 22 | 30, 15 | the jacket, the cap, the boots, the reins, the saddle |
| goggle | 240 186 70 | 79 | the goggles' glass |
| scarf | 206 50 44 | 46 | the scarf |
| egg | 246 240 222 | 95 | the eggs |
| wicker, rope | 192 146 82, 130 100 66 | 64, 45 | the basket and its rim |
| wood, sign | 110 74 42, 224 200 150 | 35, 81 | the picture sign |

**Value check:** every pair of neighbouring zones is at least 12 L* apart. I checked 24 pairs.
- Three pairs were too close on the first pass: the leather against the Rider's green skin, the leather against his
  red scarf, and the wicker against the rope.
- The leathers and the rope are now darker.

## In game

The textured review rig replaces the session 3 one on server b, which built it with no errors or warnings. To check it
in a real client: `/bm test occultech_gallus_missing_link_rig glide`. Nobody has seen it in a real client yet.

## For session 5 (paint)

- **The flight feathers:** a pale quill, darker tips, barring across each feather (archaeopteryx-style).
- **The tail:** the frond's feathers painted as one row running on from feather to feather.
- **The white body:** sparse cartoon feathers, as on the Ancestor.
- **The skin:** pebbly scales on the bony tail and the shins.
- **The Rider:** stitched leather with worn edges, glassy goggles, a knitted scarf.
- **The load:** woven wicker and speckled eggs.
