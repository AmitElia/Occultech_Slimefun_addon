# Gallus, the Missing Link (model 2), session 5: texture painting

Made by `python bosses/missing_link_s5.py [--server]` (run from `tools/art`), on session 4's layout: the same islands
and the same 512 x 512 atlas.

- **Sheet:** [sheet.png](sheet.png) shows three-quarter, about 10 blocks away, side, a player's view from below, from
  above, the face and the Rider.
- **Atlas:** `occultech_gallus_missing_link_rig.png`.

The renders use game shading (`ancestor_gameview.py`: unlit, each face darkened by the way it points, as Minecraft
draws a model), lifted 3 blocks. The Blender review lights aim at the floor and would light it from below.

## How it's painted

Model 1's method (`ancestor_s5.py`), with the same painters for the parts the two models share, so the phases match:
- **Ramps:** nine close steps from a cool dark, through the zone's colour, to a warm light.
- **Form only:** sky faces are a step lighter and undersides darker. Ambient occlusion is baked in from the real
  geometry.
- **Hidden props:** the hidden sign and the egg in the Rider's hand shade nothing.
- **Kept from session 4:** vanilla's chicken face at 5x and the baby zombie at 3x, pixel for pixel.

| Material | Painted as |
|---|---|
| **Plumage** | Model 1's clean cartoon white with a scattering of big feathers. The coverts (planes) get a lit quill. |
| **Flight feathers and the tail's frond** | Archaeopteryx-style: a quill a step lighter down each feather, fading out toward the tip, faint broken bars across, the tip third a step darker. The undersides are two steps lighter than the tops, so the wing reads against the sky from below. |
| **The bony tail, the shins, the fingers** | Model 1's pebbly scales and cartoon dino stripes. |
| **Feet and claws** | Model 1's scutes and dark claws. |
| **Teeth** | Plain white with a lit edge. |
| **The Rider's leather** (jacket, cap, boots, saddle, reins) | A calm hide with a few soft patches, worn lighter edges, a dashed stitched seam two texels in. |
| **Goggles** | Glass with a dark rim and a glint across it. |
| **Scarf** | Knitted ribs along it. |
| **Basket** | Woven wicker, over and under in 2-texel strands. |
| **Rope rim** | Twisted. |
| **Eggs** | Smooth, with a soft glint and a few freckles. |

## Self-review

- **The flight feathers:** the first pass gave every feather a bright quill and dark edges, and the wings read as
  piano keys.
  - The quill is now one step lighter and fades toward the tip.
  - The bars are faint and broken.
  - The edges aren't darkened, so the feathers merge into a wing.
- **The leather:** heavy speckle read as cork, model 1's amber lesson again. It's now a calm hide with a dashed seam.

## Checks

Revised after review: the body, neck and wings were rebuilt ([../r1_shape](../r1_shape/README.md)). This folder now holds the repainted model, at 34 displays.

- **Draw cost:** 38 displays (34 after the revision), the same as session 4. There are no half-clear texels.
- **In BetterModel:** server b built the painted rig with no errors or warnings.
- **Not checked yet:** nobody has seen it in a real client. To try it: `/bm test occultech_gallus_missing_link_rig
  glide` or `swoop`.

## For session 6

- **The sign's pictures:** an egg with falling lines (the bombing run), a diving bird (the swoop), an open beak (the
  screech), and the dizzy bird for the crash.
- **The damage look:** ruffled and missing flight feathers at low health.
- **Readability:** at night and under the hit tint, from below against a bright or dark sky.
