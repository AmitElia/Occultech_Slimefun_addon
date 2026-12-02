# Christmas set, F7: the Nexo pack, tested in game

Made by `python tools/art/xmas/f7_nexo.py` (the export) and `python tools/art/xmas/f7_check.py` (renders exported
models back from their JSON), from the repository root.

- **The Nexo folder:** [Nexo/](Nexo/), laid out like `plugins/Nexo/`.
  - `items/christmas_furniture.yml`: the 59 furniture items;
  - `pack/assets/christmas_furniture/models/item/*.json`: one vanilla item model each;
  - `pack/assets/christmas_furniture/textures/item/*.png`: a square texture each, with `.mcmeta` on the animated ones.
- **Check:** [export_check.png](export_check.png): ten exported models rendered straight from their JSON (elements,
  rotations, UVs). All match the approved renders.
- **Textures:** [textures_sheet.png](textures_sheet.png). Numbers: [export_report.json](export_report.json).
- **In game:** [ingame/](ingame/): screenshots from the test below.

## The 59 items

| Items | Count | Nexo furniture |
|---|---|---|
| armchair, ottoman (red, green) | 4 | barrier, a seat |
| side table, coffee table, dining table (red, green) | 6 | barrier; the coffee and dining tables two barriers |
| tree | 1 | two barriers, a toggleable light above them, animated (twinkling) texture, model at half size shown at scale 2 |
| garland: straight, left and right end, left and right inside corner (plain, lit) | 10 | wall only, interaction hitbox; lit ones animated with a toggleable light; each fills its block to the joining edge (F8 fix) |
| wreath, stocking | 2 | wall only, interaction hitbox |
| string lights | 1 | wall only, two blocks, two toggleable lights, animated |
| snowman, snow cubes, candy cane, icicle snow cap | 4 | floor; the icicle cap sits on a block's top and hangs over its front |
| sleigh | 1 | three barriers, two seats |
| presents (5 shapes x 6 colours) | 30 | barrier |

**Common to all:**
- a plain right-click sits or switches the lights; **sneak + right-click** turns the piece a quarter turn
  (`rotatable: {rotatable: true, on_sneak: true}`, `restricted_rotation: VERY_STRICT`);
- `display_transform: NONE` for the placed piece;
- hand, inventory, item frame and ground transforms in each model (`display`), so the item is a normal size when held;
- each item's `limited_placing` sets floor or wall.

## How the export works

- **Same paint, same density.** Each piece is built by its session's own builder and painted by the same painters,
  at 16 texels a block, into one square texture per item (64 to 256 px).
- **Turns:** vanilla item models allow element turns of -45..45 degrees only. A box turned 67.5, 90, 112.5 or 135
  degrees is written as the box turned 90 degrees less with its two cross sides swapped, which is the same shape.
- **Bounds:**
  - elements stay within -16..32 units;
  - the tree (2.9 blocks tall) is written at half size and shown at scale 2;
  - a few edges a fraction over (the dining table's runner drops) are nudged in.
- **Twinkle:** lit pieces' textures hold three frames stacked, with `.mcmeta` frametime 8 (F3's twinkle).
- **Glow:** the star and the bulbs have `light_emission: 15` in their elements.
- **Seats:** Nexo lifts a rider's hips about 0.76 blocks above the seat point. A sitting player's thighs are
  centred on the hips, so each seat is written as the cushion's top plus 2 px minus 0.76 (`seat()` in the script),
  which rests the thighs on the cushion. The armchair seat is also 0.06 forward so the back meets the tartan pillow.
  (Fixed after F8: the first armchair seat used 0.47 for a cushion top of 0.625, sinking the thighs into it.)

## In-game test (2026-11-24)

A local Canvas server (the Folia fork ANO runs) with Nexo 1.29.1, the pack self-hosted, and a real 26.2 client.

| Check | Result |
|---|---|
| Every piece renders (tree at about 3 blocks, sleigh, presents, snowman, candy cane) | yes |
| Wall pieces (stocking, wreath, garlands, string lights) hang flush on the wall | yes |
| Pieces face the player who placed them | yes |
| Icicle cap on a block's top, icicles over the front ([icicle_cap](ingame/icicle_cap.png)) | yes |
| Sitting: armchair ([armchair_seated](ingame/armchair_seated.png)), sleigh front seat ([sleigh_seated](ingame/sleigh_seated.png)) | yes, after the seat fix |
| Lights on at placing, off and on by right-click: tree ([on](ingame/tree_light_on.png), [off](ingame/tree_light_off.png)), string lights ([on](ingame/string_lights_on.png), [off](ingame/string_lights_off.png)) | yes |
| Twinkle animates on the tree and the string lights | yes |
| Sneak + right-click turns a piece ([before](ingame/rotate_before.png), [after](ingame/rotate_after.png)) | yes |
| Breaking in survival gives the item back | yes |
| Held item a normal size ([held_item](ingame/held_item.png)) | yes, after the display fix |

**Fixed during the test:**
- **Hitboxes and lights had the wrong layout.** Nexo reads `hitbox: {barriers: [...], interactions: ["x,y,z w,h"]}`
  and `lights: {toggleable: true, lights: ["x,y,z level"]}`; the first export wrote them flat, so no hitbox, seat or
  light worked.
- **A light inside a barrier is dropped.** The tree's light moved from the middle barrier to the block above them
  (the tree keeps two barriers).
- **`rotatable: true` turns the piece on every right-click,** which beats sitting and the light switch. Rotation
  is now on sneak only.
- **Riders sat 0.76 blocks too high:** seats lowered (see Seats above).
- **Held items were drawn at full furniture size:** each model now has display transforms fitted to its size.

**Not tested:** WorldGuard-style protection (no region plugin on the test server).

**Test-harness notes** (not gameplay):
- Furniture removed with `/kill` leaves Nexo's record behind, and that spot refuses new furniture. Players break
  furniture normally, which doesn't do this.
- Placing while hovering in creative is refused; stand on the floor.
