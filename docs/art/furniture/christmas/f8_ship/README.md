# Christmas set, F8: ship

**The package:** `dist/christmas-furniture-nexo.zip` (346 KB, 132 files), made by `python tools/art/xmas/f8_ship.py`
after `python tools/art/xmas/f7_nexo.py`, from the repository root. `dist/` is gitignored.

- **What's inside:**
  - `Nexo/items/christmas_furniture.yml`: the 59 furniture items;
  - `Nexo/pack/assets/christmas_furniture/...`: their models, textures and animation files;
  - `README.txt`: how to install, give and use the pieces, and the full item list.
- **Install:** copy `Nexo/` over `plugins/Nexo/` (it only adds files), then run `/nexo reload all`. Needs Nexo
  only, nothing else.
- **Checked:** on the Canvas + Nexo 1.29.1 test server, the earlier copy was removed, the pack was installed from the
  zip alone and reloaded. It loaded with no warnings, and every item placed.

## In-game review

All pieces were placed by a real 26.2 client in one showroom: a spruce wall, a dark oak floor, the icicle cap
on a block by the wall. All 61 placements (some pieces repeat on the wall) landed where planned.

| View | |
|---|---|
| [showroom_all](showroom_all.png) | the whole room from above |
| [showroom_living](showroom_living.png) | seating and tables, tree, snowman, candy cane, icicle cap, wall pieces |
| [showroom_wall](showroom_wall.png) | lit garland run (seven pieces, bows on the ends), plain garland and corners, string lights, stocking, wreath |
| [showroom_sleigh](showroom_sleigh.png) | the sleigh beside the icicle cap |
| [showroom_presents](showroom_presents.png) | all 30 presents: five shapes by six colours |
| [showroom_night](showroom_night.png) | at night: the lights brighten the wall around the lit garland and the tree; bulbs and star glow |

**What the review shows:**
- the garland did *not* join properly: see "Garland joins" below (fixed);
- the wreath, stocking and string lights hang flush;
- every piece sits on the floor at vanilla scale beside the blocks;
- the tree is about three blocks tall;
- the light blocks light the room at night.

**What it doesn't cover:**
- **Region protection** (WorldGuard and the like), because the test server has no region plugin.

## Garland joins (fixed after the review)

The user saw that the garland pieces didn't join into one run. Confirmed in close-ups, and fixed:

| Fault | Fix |
|---|---|
| The end piece was 8 texels long, centred in its block, so a 4-texel gap opened on both sides. | The end's leaves run from the joining edge of its block to the bow (11 texels), with the straight piece's sprigs so the join matches. |
| Only one end model (bow on the +x side). A wall piece can't be turned to face the other way, so one end of every run showed its bow on the inside, leaves sticking past it. | Two ends: **left** (bow on the left as you face the wall) and **right**. |
| The corner's arms were 10 and 8 texels long, so they stopped short of the next piece on both walls. | The back-wall arm fills the whole block, the side-wall arm runs to the block's front edge. Two corners: **left** and **right** (which side the side wall is on). Lit corners carry bulbs down both arms. |
| Lit ends had bulbs out of step with the straights. | All bulbs sit 4 texels apart across every join. |

Items went from 55 to 59 (`xmas_garland_end` and `xmas_garland_corner`, plain and lit, became `_left` / `_right`).

Rechecked in game, at an inside corner: [garland_runs](garland_runs.png) (a lit run from the corner and a plain run,
bows on the outside), [garland_corner](garland_corner.png) (the lit run turning the corner without a break),
[garland_join_close](garland_join_close.png) (a plain run close up: one continuous garland).

The showroom shots above were taken before this fix, so their garland still shows the old pieces.
The F3 review renders (f3_greenery) also show the old pieces; `f3_greenery.py`'s scene was moved to fit the new
lengths but not re-rendered.

## Notes

- The showroom was built by a harness script that drives the test client: it gives items in rounds, one hotbar slot per
  distinct item, then places from those slots. It isn't shipped.
- **Harness trap:** giving the same item several times in a row stacks it into one slot. A harness that assumes one
  slot per give then places the wrong pieces. Map slots per distinct item, as the script now does.

## Showcase frame

[showcase_s4murai.png](showcase_s4murai.png) (and the close-up [showcase_s4murai_close.png](showcase_s4murai_close.png)):
the set dressed into one room, with S4MURAI in the red armchair in the middle, arms thrown up in a wide V. Made by
`python tools/art/xmas/showcase.py <skin.png> <name>` after `f7_nexo.py`. It renders the exported item models
themselves (the shipped JSON and textures), and stops if any piece other than the presents is missing. A dozen
presents show every shape and colour at least once; the full range is in showroom_presents.png. The player sits
exactly where Nexo seats you (see the seat fix in f7_nexo). The skin is read from the given file and not stored in
the repository.

## Crafting recipes

Every piece is craftable from vanilla materials. The recipes are in tools/art/xmas/f8_recipes.py, and
f7_nexo.py writes them to Nexo/recipes/shaped and Nexo/recipes/shapeless (it stops if any piece has no recipe).
70 recipes for the 59 pieces. They were tested on the Canvas + Nexo server by crafting every one in a vanilla
crafter from the console and checking the item and amount that came out: 70 / 70 pass. Repeated ingredients in
shapeless recipes are listed one per letter, because Nexo's `amount` means a stack in a single slot.

| Piece | Recipe | Makes |
|---|---|---|
| armchair_red | `WGW` / `WWW` / `S S` (W = red_wool, G = gold_nugget, S = stick) | 1 |
| ottoman_red | `WWW` / `S S` (W = red_wool, S = stick) | 1 |
| side_table_red | `C` / `L` / `S` (C = red_carpet, L = spruce_slab, S = stick) | 1 |
| coffee_table_red | `CCC` / `LLL` (C = red_carpet, L = spruce_slab) | 1 |
| dining_table_red | `CCC` / `LLL` / `S S` (C = red_carpet, L = spruce_slab, S = stick) | 1 |
| armchair_green | `WGW` / `WWW` / `S S` (W = green_wool, G = gold_nugget, S = stick) | 1 |
| ottoman_green | `WWW` / `S S` (W = green_wool, S = stick) | 1 |
| side_table_green | `C` / `L` / `S` (C = green_carpet, L = spruce_slab, S = stick) | 1 |
| coffee_table_green | `CCC` / `LLL` (C = green_carpet, L = spruce_slab) | 1 |
| dining_table_green | `CCC` / `LLL` / `S S` (C = green_carpet, L = spruce_slab, S = stick) | 1 |
| tree | ` G ` / `LBL` / `LPL` (G = gold_ingot, L = spruce_leaves, B = glowstone_dust, P = flower_pot) | 1 |
| garland | `LSL` (L = spruce_leaves, S = string) | 3 |
| wreath | `LLL` / `L L` / `LRL` (L = spruce_leaves, R = red_wool) | 1 |
| string_lights | `SBS` (S = string, B = glowstone_dust) | 2 |
| snowman | ` K ` / `SNS` / ` N ` (K = black_wool, S = stick, N = snow_block) | 1 |
| candy_cane | `SR` / `R ` / `S ` (S = sugar, R = red_dye) | 2 |
| icicles | `WWW` / `I I` (W = snow, I = ice) | 3 |
| stocking | ` W` / ` R` / `RR` (W = white_wool, R = red_wool) | 1 |
| sleigh | `RGR` / `RVR` / `GGG` (R = red_concrete, G = gold_ingot, V = green_wool) | 1 |
| present_flat_red | `PG` / `RP` (P = paper, G = gold_nugget, R = red_dye) | 1 |
| present_long_red | `PGP` / `PRP` (P = paper, G = gold_nugget, R = red_dye) | 1 |
| present_cube_red | `PGP` / `PRP` / `PPP` (P = paper, G = gold_nugget, R = red_dye) | 1 |
| present_tall_red | `PG` / `PR` / `PP` (P = paper, G = gold_nugget, R = red_dye) | 1 |
| snow_cubes | shapeless: 3 x snowball | 1 |
| garland_end_left | shapeless: garland + red_wool | 1 |
| garland_corner_right | shapeless: 2 x garland | 1 |
| garland_lit | shapeless: garland + glowstone_dust | 1 |
| garland_end_left_lit | shapeless: garland_end_left + glowstone_dust | 1 |
| garland_end_right_lit | shapeless: garland_end_right + glowstone_dust | 1 |
| garland_corner_left_lit | shapeless: garland_corner_left + glowstone_dust | 1 |
| garland_corner_right_lit | shapeless: garland_corner_right + glowstone_dust | 1 |
| present_stacked_red | shapeless: present_cube_red + present_flat_red | 1 |
| present_stacked_green | shapeless: present_cube_green + present_flat_green | 1 |
| present_stacked_blue | shapeless: present_cube_blue + present_flat_blue | 1 |
| present_stacked_white | shapeless: present_cube_white + present_flat_white | 1 |
| present_stacked_gold | shapeless: present_cube_gold + present_flat_gold | 1 |
| present_stacked_purple | shapeless: present_cube_purple + present_flat_purple | 1 |
| end / corner, left <-> right | shapeless: the piece on its own (plain or lit) | 1 |
| present, other colours | shapeless: the red present of that shape + paper dye + ribbon (green: green + red dye; blue: blue dye + iron nugget; white: white + red dye; gold: yellow + green dye; purple: purple dye + gold nugget) | 1 |

The recipe sheet: [recipes.png](recipes.png), made by `python tools/art/xmas/f8_recipe_sheet.py` (each piece rendered
from its exported model, ingredients from the 26.2 client's textures). Families that repeat one pattern (left / right
flips, lit garland pieces, re-dyed presents, stacked presents) are shown once, with a caption.

## Overlapping textures (fixed 2026-12-02)

Reported in game: flickering, overlapping textures on the side table tops, the candy cane's hook, the armchair backs,
the sleigh's curved runners and the joining ends of every garland piece. Cause: z-fighting, two elements with faces in
the same plane facing the same way. `tools/art/xmas/f9_zfight.py` finds them in the exported models; it found 402
pairs across 31 items (also the wreath, stocking, dining tables, icicle cap, snowman, string lights, cube presents).
Fix, in `f7_nexo.separate_faces`: the smaller face of each pair moves 0.04 units (1/400 block), into its element when
that element sits inside the other (leaf cores, stripes), out of it otherwise (doilies, trim); at the 32-unit model
limit it moves in instead. The export now stops if any pair is left: 0 remain.

The sleigh's runner curls were also detached: they started a step ahead of the runner bar and ended in the air in front
of the body. The curl now has one more piece at each end, flowing out of the bar and back into the body
([sleigh_runners_fixed](sleigh_runners_fixed.png)).

## Presents as storage, garlands in the air (2026-12-03)

**Presents hold things.** Every present is Nexo `storage` of type `SHULKER`: right-click opens it, and breaking it
keeps the contents in the item (fill one and give it away). Every present has one row of 9 slots. (The user first
asked for 1 slot, 2 for tall and stacked. Nexo can't do that: its storage size is `rows` only and it builds the screen
as `createInventory(holder, rows * 9, title)`, so the smallest is 9. A companion plugin could, but the set stays
Nexo-only.) The screen is drawn by `tools/art/xmas/f10_present_gui.py`: a 256 x 256 glyph texture
(`pack/assets/christmas_furniture/textures/gui/present_1.png`, glyph `xmas_present_gui_1` in
`Nexo/glyphs/christmas_furniture.yml`, ascent 13). It can still draw the 2- and 3-row screens if presents ever grow. The storage title shifts to the screen's edge, draws the glyph and
shifts back for the title text. The glyph covers exactly the pixels of the vanilla chest screen of that size (the
shape is rebuilt from the client's generic_54.png), so no grey shows. The look: red wrapping paper with snowflakes, a
candy-cane border, snow, string lights and holly along the top, a gold ribbon and bow over a cream inventory panel,
where the dark "Inventory" label stays readable.

Tested on the Canvas + Nexo server with the 26.2 client: [present_gui_ingame_1row](present_gui_ingame_1row.png) and
[present_gui_ingame_3rows](present_gui_ingame_3rows.png) (from before presents were all one row) line up with the
slots. Diamonds put in a flat present
came back in the item when it was broken (a `nexo:storage` entry), and were inside again when it was placed:
[present_keeps_contents](present_keeps_contents.png). The design is [present_gui](present_gui.png) (its lettering
is a stand-in font). After the change to one row, the pack was loaded on the test server again with no errors.

Not covered: Nexo doesn't stop a filled present going inside another one (vanilla stops shulker boxes doing this).
Nesting presents keeps every level's contents in one item.

**Garlands and string lights in the air.** Their hitbox is now a barrier (string lights: two), not an interaction.
Nexo lets a furniture item be placed against the side of a barrier hitbox, and it turns a wall piece to face the
player, so a run carries on past the end of a wall. Tested: a run of six lit and plain garland pieces, three on a
three-block wall and three in the air beyond it, with no gap ([garland_air_chain](garland_air_chain.png)). String
lights chain the same way, to the player's right only (a set runs one block to the right of its own block).

What we learned from Nexo 1.29.1 doing this:
- On a piece that can be interacted with, right-click does the interaction and sneak + right-click rotates it, so
  nothing can be placed against it. So **the lights on garlands and string lights no longer switch** (they're always
  on); only the tree keeps its switch.
- Nexo drops a light that's inside a barrier, so lit pieces light the block under them.
- `VERY_STRICT` rotation rounds a diagonal look down to the previous quarter turn, not the nearest one. Clicking the
  side edge from 30-40 degrees off can turn the new piece sideways. Standing in front of the gap works.
- Clicking a piece's front face puts the next piece one block out from the wall.
- Barriers are solid: a garland hung at head height in a walkway blocks walking, as a block would.
