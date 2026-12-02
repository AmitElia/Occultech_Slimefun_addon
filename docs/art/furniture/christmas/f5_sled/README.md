# Christmas set, F5: the sleigh

Made by `python tools/art/xmas/f5_sled.py` (from the repository root), on F1's approved look, at 16 texels a
block, on a vanilla snow floor. (The script clears this folder when it runs; rewrite this README after a rerun.)

- **Sheet:** [sheet.png](sheet.png): three-quarter, side, back, above, the seats, and next to a player; colour and
  grey.

## The sleigh

**Size:** 1.23 wide x 1.31 tall x 2.37 long (blocks), inside Nexo's item model limits (-16..32 units each way). 51
cubes, every turn about one axis in 22.5 degree steps. The front is -z, so it faces the way the player places it.

- **Runners:** gold bars along both sides, curling up at the front in a swan neck (seven short segments turned about
  x), joined to the body by three gold posts each side.
- **Body:** red lacquer.
  - a floor, and side panels that step up towards the back;
  - a back wall;
  - a dash at the front that rises and then leans forward (to 135 degrees);
  - gold trim along every top edge;
  - on the outer sides and the back, gold pinstripes inset one texel and a pair of facing gold C-scrolls;
  - the lacquer is lit from above with a glossy band.
- **Two seats** (for Nexo, F7):
  - front bench 0.53 blocks up, with its own backrest;
  - back bench 0.59 up, against the back wall's tufted panel.
  - Both are green velvet with gold buttons and gold-piped backs.
- **Extras:**
  - a red-and-green tartan blanket draped over the back seat and down its side;
  - a holly sprig on the dash.

## Fixes on the way

- **The dash's last step at 157.5 degrees** stuck out almost flat, like a plank; it now stops at 135.
- **The spruce logs** moved out of the back view.

## Not done

- **The Nexo files (F7, F8):**
  - two seats;
  - a hitbox about 3 blocks long (barriers or an interaction box);
  - rotation on placement.
- **An in-game look.**
