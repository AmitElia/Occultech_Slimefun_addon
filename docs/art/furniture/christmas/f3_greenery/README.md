# Christmas set, F3: greenery and lights

Made by `python tools/art/xmas/f3_greenery.py` (from the repository root), on F1's approved look and leaf style, at 16
texels a block, in a vanilla room with a corner.

- **Sheet:** [sheet.png](sheet.png): the wall, the garland, the corner, the wreath, the string lights and the tree, in
  colour and in grey.
- **Twinkle GIFs** (the three animation frames, looping):
  - [twinkle_wall.gif](twinkle_wall.gif)
  - [twinkle_tree.gif](twinkle_tree.gif)
  - [twinkle_string.gif](twinkle_string.gif)

## The pieces

| Piece | Size (blocks, w x h x d) | What it is |
|---|---|---|
| **Garland, straight** | 1.0 x 0.49 x 0.37 | A thick rope of needle clumps for the top of a wall, with sprigs hanging below and tufts standing proud of the front. Its ends stay solid along the length, so pieces tile end to end with no gap. Plain or lit (bulbs along its front). |
| **Garland, corner** | 0.62 x 0.47 x 0.72 | An L round the corner where two walls meet, one arm along each wall. Plain or lit. |
| **Garland, end** | 0.76 x 0.46 x 0.35 | Half a block of garland finished with a red velvet bow (knot, two loops, two tails). Plain or lit. |
| **Wreath** | 0.98 x 1.16 x 0.29 | A round ring of 16 pine pieces in 22.5 degree steps, with holly berries and gold baubles round it and a red velvet bow at the bottom. |
| **String lights** | 2.03 x 0.37 x 0.07 | Two blocks of dark wire swagging (down 22.5 degrees, level, up 22.5 degrees) with a capped bulb every 4 texels. |
| **Tree** | F1's | F1's tree with its lights twinkling. |

## The leaves

The leaves are F1's style: 3 x 3 needle clumps lit on their top-left, see-through holes, and ragged top and bottom
edges, over a dark leafy core in its own bone, so the holes read as depth.

## The twinkle

- **In the pack,** each lit piece's texture is an animated texture:
  - three frames stacked, with a `.mcmeta` at frametime 8 (0.4 s);
  - the bulb colours take turns dimming: in each frame one colour in three is dark.
- **No server cost.** The client plays it; nothing extra is sent or stored, and the lights run even on decor nobody
  is clicking.
- **Rendered here** as three frames and checked: thousands of pixels change between frames in each view.

## Fixes on the way

- **The tree first stood in front of the garland and corner;** it moved to the far side of the room.
- **The first garland** was a thin dark strip. It's now 6 x 5 texels, with hanging sprigs and front tufts.
- **An eight-piece wreath** showed notches where its pieces met; 16 pieces at 22.5 degrees make it round.

## Not done

- The Nexo files (F7, F8). They'll include:
  - the animated textures with their `.mcmeta`;
  - light blocks for the lit pieces;
  - wall placement for the garland and wreath.
- An in-game look.
