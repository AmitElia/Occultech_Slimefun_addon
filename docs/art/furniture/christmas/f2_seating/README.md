# Christmas set, F2: seating and tables

Made by `python tools/art/xmas/f2_seating.py` (from the repository root), on F1's approved look: the same painters,
ramps and vanilla room, at 16 texels a block.

- **Sheet:** [sheet.png](sheet.png): every piece in red (top row), green (middle row) and grey (the value check,
  bottom row).
- **Rooms:** [red/room_eye.png](red/room_eye.png), [green/room_eye.png](green/room_eye.png).

## The pieces

| Piece | Size (blocks, w x h x d) | Colours | What it is |
|---|---|---|---|
| **Armchair** | 1.04 x 1.56 x 0.97 | red, green | F1's approved wingback; green swaps the velvet ramp |
| **Ottoman** | 0.88 x 0.62 x 0.88 | red, green | Tufted velvet top piped in gold (buttons 6 texels apart), a gold rosette front and back, a wood rail and short legs |
| **Side table** | 0.75 x 0.81 x 0.75 | red, green doily | An octagonal dark wood top on a pedestal with a gold collar and cross feet; a felt doily with a gold rim |
| **Coffee table** | 1.99 x 0.58 x 0.94 | red, green runner | Two blocks long and low: a planked top, an apron, square legs, a felt runner with gold edges hanging over both ends |
| **Dining table** | 2.05 x 1.09 x 1.0 | red, green runner | Two blocks long, a block high: turned-look legs with knees and feet, an apron, a planked top, a runner over both ends, a holly centrepiece with berries |

- **Seats** (for Nexo, F7): armchair 0.63 blocks up, ottoman 0.63.
- **Within Nexo's limits:** every piece fits inside -16..32 units and turns about one axis in 22.5 degree steps (the
  octagons and the holly).
- **The two-block tables:**
  - each is one furniture item, its model spanning two blocks (allowed: -16..32);
  - F7 gives them a two-block barrier hitbox.

## How the colours work

The same models in each colour: the painter swaps the velvet and cloth ramps per piece (a `@green` tag on those
cubes). Green velvet runs from cool teal shadows to warm leaf highlights, like F1's red.

## Fixes on the way

- **The octagonal table top and doily** first came out as eight-pointed stars: each bar was twice the octagon's side.
  The bars' width is 2 x apothem x tan 22.5 degrees.
- **The doily's gold edge** was drawn per bar and crossed its middle. It's now drawn from the octagon's own
  distance, so it's a single rim.
- **At 4-texel spacing, the ottoman's wide top read as a checkerboard.** Its buttons are now 6 apart, and the cubes
  carry their own spacing.
- **The tufting buttons** were darkened to an antique gold, so they sit in the velvet rather than on it (this also
  applies to F1's armchair).

## Not done

- The Nexo files (F7, F8).
- An in-game look.
