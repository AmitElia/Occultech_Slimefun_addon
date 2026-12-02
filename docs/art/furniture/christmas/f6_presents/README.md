# Christmas set, F6: presents

Made by `python tools/art/xmas/f6_presents.py` (from the repository root), on F1's approved present and its paper
painter, at 16 texels a block. (The script clears this folder when it runs; rewrite this README after a rerun.)

- **Sheet:** [sheet.png](sheet.png): the room, the shapes, the colours, a heap under the tree; colour and grey.
- **The heap:** [colour/heap.png](colour/heap.png).

## Five shapes

| Shape | Size (blocks, w x h x d) |
|---|---|
| flat | 1.0 x 0.49 x 0.75 |
| long | 1.5 x 0.55 x 0.62 |
| cube (F1's) | 0.88 x 0.91 x 0.88 |
| tall | 0.62 x 1.12 x 0.62 |
| stacked (a smaller box on top, turned 22.5 degrees) | 0.88 x 1.17 x 0.88 |

Each shape has a lid one texel wider each way and a bow, scaled down on the smaller shapes.

## Six colour schemes (paper / ribbon)

red / gold (F1's), green / red, blue / silver, white / red, gold / green, purple / gold. Each scheme is a paper ramp
and a ribbon ramp. Every one keeps F1's depth:
- per-face light;
- a raised ribbon with its shadow;
- embossed stars;
- the lid's shadow;
- end folds.

That's 30 shape-colour items, as 5 models with a texture per colour.

## Fixes on the way

- **The first heap** had presents intersecting each other; it's spaced out now.
- **The heap camera** sat just in front of the row of shapes and cut through it; it moved behind the rows.

## Not done

- The Nexo files (F7, F8).
- An in-game look.
