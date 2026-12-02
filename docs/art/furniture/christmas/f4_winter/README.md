# Christmas set, F4: winter pieces

Made by `python tools/art/xmas/f4_winter.py` (from the repository root), on F1's approved look, at 16 texels a
block, in a vanilla room.

- **Sheet:** [sheet.png](sheet.png): the room and each piece, in colour and in grey.
- **Close-ups:** [colour/snowman.png](colour/snowman.png), [colour/snowballs.png](colour/snowballs.png),
  [colour/stocking.png](colour/stocking.png).

| Piece | Size (blocks, w x h x d) | What it is |
|---|---|---|
| **Snowman** | 1.44 x 1.79 x 0.74 | Built from cubes like stacked snow blocks: a 10-texel base, an 8-texel body, a 7-texel head, and a cube top hat with a red band and a holly sprig. Coal eyes, mouth and buttons; a carrot nose; a red knitted scarf with green stripes and a hanging end; stick arms with twigs. Under Nexo's 2-block limit. |
| **Snow cube pile** | 0.9 x 0.53 x 0.77 | Small snow cubes in mixed sizes heaped up, a few turned 22.5 degrees, one tumbled away. |
| **Candy cane** | 0.82 x 1.85 x 0.24 | A square shaft and a hook of nine short segments in 22.5 degree steps. Red and white stripes spiral round it, continuing across its faces. A lit edge makes it read round. A green ribbon bow. |
| **Icicle snow cap** | 1.03 x 0.72 x 1.08 | A lumpy snow layer on top of a block, overhanging its front, with ten icicles of mixed lengths (lit edges, pale blue) hanging down that front. |
| **Stocking** | 0.54 x 1.09 x 0.16 | Hung on the wall: red knit with white stripes, a white knitted cuff, green knit heel and toe, a gold loop. |

## How they're painted

- **Snow:** packed like a snow block. It's near white with soft blue-grey speckles, a lit bevel along each top
  edge, and shading that turns bluer towards the foot. A rare sparkle texel.
- **Knitting:** rows of little V stitches (lit left half, shaded right) with a dark line between rows.
- **Ice:** pale blue with a lit edge down each icicle.
- **The rest:** coal, carrot, sticks and the hat have their own ramps, lit from the top-left like the rest of the set.

## The user's notes, round 2

The user wanted the snowman less round, made of cubes, and didn't like the round snowballs. Both are now cubes, and
the snow got bevels and speckles so the cubes read as packed snow.

## Fixes on the way

- **The first stick arms** were thin and hardly read. They're now longer and thicker, with two twigs each.
- **The stocking's red** had the same value as the spruce wall and vanished in grey. White knit stripes and a
  brighter red fixed it.

## Not done

- **The Nexo files (F7, F8):**
  - the icicle cap is a furniture item placed on top of a block;
  - the stocking is a wall item;
  - the candy cane and snowman are floor items.
- **An in-game look.**

Note: the script clears this folder when it runs, so this README has to be rewritten (or kept outside the folder)
after a rerun.
