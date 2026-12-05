# Gallus, the Last Cluck (model 4), session 4: UV and material zones

Made by `python bosses/last_cluck_s4.py [--server]` (run from `tools/art`), on the [session 3](../s3_rig/README.md)
rigs. It uses the UV tools of models 1-3 (`ancestor_s4.py`, `broiler_s4.py`).

**Sheets:** each one shows the textured model in colour, with a grey copy below for the value check:
- the jockey: [cluck/sheet.png](cluck/sheet.png)
- the chick: [chick/sheet.png](chick/sheet.png)
- the eggs: [egg/sheet.png](egg/sheet.png)

**Files:** for each rig, an atlas (`occultech_gallus_<rig>_uv.png` plus a `_grey` copy) and a textured review model
(`.bbmodel`). Numbers: [uv_report.json](uv_report.json).

## The colour idea

**A white hen and a little zombie king.**
- **The hen** is vanilla's chicken white, with vanilla's orange legs and bill and a red comb and wattle. The primaries
  are a warm grey, so the folded wing reads against the body.
- **The Rider** wears vanilla's baby zombie teal shirt and indigo trousers, so he reads at once as a chicken jockey.
  His crown is a warm gold with a darker gold for the points and a red jewel at the front.
- **The chick** is butter yellow in a cream shell, with darker wings and tail and sage-green spines.
- **The fight eggs** are cream. The loot egg is a deep gold, and the yolk puddle a strong yolk yellow.

## How it's mapped

- **One texel per model unit**, on one packed atlas per rig: 256 × 64 for the jockey and the chick, 256 × 128 for the
  eggs. Faces buried inside other cubes of the same bone get no UV (200, 157 and 335 faces left out).
- **The vanilla anchors, pixel for pixel at 1x:**
  - The hen's head, bill and wattle come from 26.2's `chicken_temperate.png`, so the eyes are vanilla's.
  - The Rider's head, torso, arms and legs come from `zombie_baby.png`.
  - That's 59 faces straight from vanilla.

**I had to fix the Rider's body to do this.** Vanilla's baby zombie is a 4 × 5 × 2 torso, 2 × 5 × 2 arms and
2 × 4 × 2 legs. I'd built him a texel taller everywhere, so `last_cluck_s2.py` now builds him box for box with
vanilla's, and the rigs were rebuilt. The pose renders look the same, just a texel shorter.

**What's too small to be a cube at 1x is now texture.** A cube thinner than a texel can't hold a texel of texture, so
these left the geometry:
- **The chick's eyes:** painted here on its face, two eyes each 2 texels tall. The chick's head is now a plain 5 × 5 box
  (it was bevelled), so the whole front is a 5 × 5 face.
- **The crown's jewel:** painted here on the band.
- **Session 5 paints the rest:** the chick's two teeth (a light notch on its lip), the hatch egg's speckle and crack,
  and the golden egg's shine.

## Checks

| Rig | Cubes | Displays | Faces from vanilla or painted |
|---|---|---|---|
| The jockey | 177 | 22 | 59 |
| The chick | 143 | 10 | 1 (its face) |
| The eggs | 199 | 4 | - |

- **Every face lies on the texel grid,** and no zone is missing a colour.
- **Values:** in the grey copies, the hen and the Rider, the crown and the head, the wing and the body, and the shell
  and the legs all stand apart.
- **Two pairs are close in value but far apart in hue:**
  - the chick's yellow and the cream shell (9);
  - the yellow and the orange beak (10).
  - The shell reads by its rim and its cut-off shape, so I kept them. Session 5's shading on the shell (darker
    inside the rim, speckle) separates them further.
- **In BetterModel:** server b built all three textured models, and the rebuilt rigs, with no errors: 67 models
  loaded. Nobody has seen them in a real client yet.

## For session 5 (paint)

- **The hen:** layered feathers at 1x (a pixel or two per feather) in vanilla's style, the scaled legs, and a darker
  underside to the primaries.
- **The Rider:** vanilla's skin as it is. Paint the crown: a lit top edge, a shadowed inside, the jewel's highlight.
- **The chick:** fluff texture, a glint in each eye, the two teeth, and the shell's speckle and shading inside the rim.
- **The eggs:** the hatch egg's crack and speckle, the golden egg's shine, and the yolk puddle's gloss.
