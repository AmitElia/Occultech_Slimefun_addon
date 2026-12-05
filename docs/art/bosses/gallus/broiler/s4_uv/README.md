# Gallus, the Broiler (model 3), session 4: UV and material zones

Made by `python bosses/broiler_s4.py [--server]` (run from `tools/art`), on top of the [session 3](../s3_rig/README.md)
rig. It uses model 1's packer and model 2's driver, and reads the vanilla skins straight from the 26.2 client jar.

- **Sheet:** [sheet.png](sheet.png), in colour and in grey. It has six views: three-quarter with a player for scale,
  front, side, back, the face, and the Rider.
- **Numbers:** [uv_report.json](uv_report.json).

## UVs

- **Density:** every visible face is mapped at one texel per model unit.
- **Atlas:** 1,596 islands on one 1024 x 1024 atlas, with 569 rows used at a fill of 0.78. Model 1's atlas is
  512 x 1024: the Broiler's masses are much bigger.
- **Buried faces:** the 1,092 faces that lie fully inside other cubes get no UV and are never drawn. Half-clear
  texels: none.
- **Draw cost:** 448 cubes and 28 displays, the same as session 3. Session 2's eye marks were removed (vanilla paints
  the eyes), so there are 4 fewer cubes.

**A stricter buried-face test.** The shared test only checks unrotated cubes. Each bevelled mass's 45-degree edge
plates have two faces inside the core boxes, and the shared test kept all of them.
- **The waste:** on the first pass, the atlas needed 512 x 4096, and half of it was faces nobody could see.
- **The new test:** a face is buried when sample points across it (one every 4 texels or closer, out to its edges)
  all lie strictly inside other cubes of the same bone, turned or not.
- **The check:** a render with the old test and one with the new test came out identical, so no visible face was
  dropped.

## The vanilla anchors, pixel for pixel

- **The chicken's face:** 26.2's `chicken_temperate.png` at exactly 6 pixels per vanilla texel, laid on the head box,
  the upper and lower bill (each takes half of vanilla's beak) and the wattle. Vanilla's texture paints the eyes, as
  on model 1.
- **The Rider:** `zombie_baby.png` at exactly 3, on his head (`rider_face`) and his body.
- **A check:** a vanilla face only goes on a cube whose sides weren't swapped by session 3's angle snapping.
- **Count:** 30 islands come straight from vanilla.

## Material zones (flat until session 5)

The colour idea: **a prize white farm broiler and a rodeo cowboy.**
- **The plumage** stays vanilla's chicken white, with a warm cream chest that catches the light.
- **The fists:** the bunched primaries are a warm grey, so the fists read against the white body.
- **The legs** are vanilla's orange.
- **The laid egg** is a brown farm egg, so it shows against the white bird.

| Zone | Colour | L* | Where |
|---|---|---|---|
| feather | 238 236 228 | 93 | the body, neck, head, wings, drumsticks, tail |
| belly | 232 216 180 | 87 | the cream chest |
| shade | 164 150 134 | 63 | the primaries bunched at the fists |
| leg, beak | 232 170 54 | 74 | the legs and feet (the bill comes from vanilla) |
| claw | 52 44 42 | 19 | the claws |
| comb, wattle | 204 38 44 | 45 | the comb |
| egg | 206 156 104 | 68 | the laid egg |
| zskin, zface | 78 130 62, 24 40 20 | 49, 14 | the Rider's skin and face (from vanilla) |
| shirt | 126 164 206 | 66 | a pale denim shirt |
| vest | 64 38 22 | 18 | a dark leather vest |
| jeans | 96 124 170 | 52 | faded denim |
| boot | 46 30 20 | 13 | the boots |
| bandana | 170 30 30 | 37 | the red bandana |
| hat, hatband | 200 156 100, 64 42 28 | 67, 19 | a light straw-tan hat with a dark band, and his hair |
| leather | 110 64 34 | 32 | the reins and the saddle |
| wood, sign | 110 74 42, 224 200 150 | 35, 81 | the picture sign |

**Value check:** every pair of neighbouring zones is at least 12 L* apart. I checked 26 pairs. The white against
the cream chest is left out on purpose, as on model 2: the chest should blend in.

Five pairs were too close on the first pass:
- the bandana against the green skin and against the vest;
- the vest against the jeans;
- the reins against the skin;
- the egg against the white bird.

To fix them, the jeans are now faded denim, the vest and the reins are darker, and the egg is brown.

## In game

The textured review rig replaces the session 3 one on server b, which built it with no errors or warnings (62
models). To check it in a real client: `/bm test occultech_gallus_broiler_rig idle`. Nobody has seen it in a real
client yet.

## For session 5 (paint)

- **The white plumage:** sparse big cartoon feathers, as on the Ancestor and the Missing Link. Clean faces, not
  full-coverage scallops.
- **The cream chest:** a soft breast-feather fluff, lighter where it puffs out.
- **The fists:** the primaries drawn as the folded feather tips of a fist.
- **The legs:** scaled shanks and toes, as on model 1.
- **The Rider:** denim weave on the shirt and jeans, worn leather with stitching, a straw-weave hat, a bandana with a
  print.
- **The bevel corners:** in strong light, the small pits where a bevelled mass's corners meet show dark. That was
  always in the shape. Session 5 paints the corner faces a step lighter so they read as fluff, not holes.
