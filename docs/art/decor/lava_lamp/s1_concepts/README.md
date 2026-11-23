# Lava lamp, session 1: concept and silhouette

Made by `python tools/art/decor/lava_lamp_concepts.py` (from the repository root). Each take is shown from five views:
three-quarter, side silhouette, clay next to a player, unlit colours (how the glowing parts read at night) and from a
standing player's eye 3 blocks away. The wax is one still frame: a pool over the bulb, a blob necking off it, one
rising and one flattening under the cap.

Side by side: [compare.png](compare.png). One sheet each: [take_A.png](take_A.png), [take_B.png](take_B.png),
[take_C.png](take_C.png).

| Take | Size (blocks, w x h) | What it is |
|---|---|---|
| **A, Classic rocket** | 0.5 x 1.0 | The 1960s hourglass: a copper cone base narrowing to a collar, a glass bottle bulging low and tapering up, a small cone cap. Red wax in yellow liquid. One block tall, so it stands on the floor or on a table. |
| **B, Floor column** | 0.75 x 2.0 | A floor lamp as tall as a player: disc foot, short cone, a tall, gently tapering glass column, chrome bands. Six blobs at once. Magenta wax in violet liquid, black metal. |
| **C, Globe** | 0.64 x 1.0 | A glass ball on a squat silver drum: the wax tumbles round a sphere. Lime wax in blue liquid. |

Colours are only placeholders; colourways come in session 6, whichever shape wins.

## How it's built

- **No terraces:** straight-sided parts are octagonal rings; every slanted or curved part is eight tilted plates
  (an 8-sided frustum), one band per change of slope. A first try stacked one ring per texel row and read as a
  stepped pagoda, so it was dropped.
- **Glass is a single shell** of plates, with the wax inside it.
- **Cubes:** A 191, B 278, C 196. The display count (what costs in BetterModel) is measured in session 3.

## Known for session 2

- **Plate seams:** where the 8 plates meet, small teeth (under a quarter of a texel) show in close renders.
  Session 2 tidies the seams on the chosen take.
- **Faceted glass:** 8 sides read slightly as a lantern up close. Session 2 compares 8 and 12 sides against the
  display budget.
- **The horizontal stripes in the glass** are the offline renderer layering see-through plates; the real glass is
  textured in session 4.
