# Gallus, the Ancestor (model 1), session 5: texture painting

Made by `python bosses/ancestor_s5.py [--server]` (run from `tools/art`), on session 4's layout: the same islands and
the same atlas size.
- **Sheet:** [sheet.png](sheet.png) shows three-quarter, about 10 blocks away, side, a player's eye, the back, the face,
  the Rider and the fossil egg.
- **Atlases:** `occultech_gallus_ancestor_rig.png` and `occultech_gallus_fossil_egg_rig.png`.

## How it's painted

- **Ramps:** nine close steps from a cool dark, through the zone's colour, to a warm light.
- **Form only:** the game already shades faces by direction. So the paint only lightens faces that point at the sky and
  darkens undersides. Ambient occlusion is baked in from the real geometry, where parts overlap.
- **Detail in clusters:** detail sits in clusters, never single-pixel speckle. It's sized to read at combat distance.
- **Kept from session 4:** vanilla's chicken face (6x) and the baby zombie's face and body (3x), pixel for pixel.

| Material | Painted as |
|---|---|
| **Plumage** (feather) | Calm cartoon white with a scattering of big feathers, each a darker U on its lower edge and a lit patch high up. About a third of them are drawn, so the white stays clean. They're laid out in world space, so the rows run on across neighbouring cubes. |
| **Feather planes** (hackle, fans, trousers) | A lit quill down the middle, darker edges, barbs every third texel. |
| **Dinosaur skin** (tail, shins, arms) | Pebbly scales: each 3 x 3 scale is lit at the top-left and dark at the bottom-right, with alternate rows offset. Broad cartoon dino stripes run across it, and the underside of the tail is cream. |
| **Feet** | Vanilla chicken orange in scute bands, with lit edges. |
| **Claws** | Dark, with lighter roots. |
| **Rooster tail** (sickle) | Green-black, with a sheen up each feather that turns from teal to violet toward the light. |
| **Eggshell hat** | Glossy amber with a glint band, a lit rim and a few long hairline cracks on the big faces. Its underside is the pale inner shell. |
| **The Rider's tunic and the saddle** | A leopard skin, a caveman classic: dark rosettes on tawny fur, with fur strokes. |
| **The Rider's hair** | Dark strands. |
| **The club and the hair bone** | Pale bone with lit edges. |
| **Reins** | Twisted vine. |
| **The sign** | A blank plank board with seams. The pictures are session 6's variants. |
| **Fossil egg** | Glassy amber with a few slow, darker swirls and a glint band. |

## Self-review

- **The plumage:**
  - The first pass covered every face in scallops and read as a striped fabric.
  - It's now mostly clean white, with fewer, bigger feathers.
- **The hat and the egg:**
  - The first pass had heavy speckle, so they read as cork and bread crust.
  - The hat is now glossy, with cracks only on its big faces.
  - The egg's swirls are slower and rarer.

## Checks

- **Draw cost:** 80 displays, the same as session 4. There are no half-clear texels.
- **In BetterModel:** server b built the painted rig with no errors or warnings. Try it in a real client with
  `/bm test occultech_gallus_ancestor_rig idle` or `roar`.

## For session 6

- **The sign's pictures**, one per tell: a foot (the stomp), an open beak (the roar), a beak and a line (the peck), a
  tail (the whip), a dazed bird.
- **The damage look:** the hat cracking before it flies off, and ruffled feathers at low health.
- **Readability:** at night and under the red hit tint.
