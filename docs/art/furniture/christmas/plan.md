# Christmas furniture set: plan

A set of Christmas furniture in vanilla's chunky 16-pixel look, shipped as **Nexo furniture only** (the user's
decision, 2026-11-22: BetterModel only for blocks that move or have effects). Each piece is one Nexo furniture item:
an item model shown by an item display, with barriers or an interaction box to click, seats where you sit, light
blocks where it glows, rotation, and Nexo's protection-aware pick-up.

Generators: `tools/art/xmas/`. Our own models and textures: the user's reference images (a marketplace furniture pack
and two decorated rooms) give the mood and the level of detail, never shapes or pixels to copy.

## What the references say about the look

- **Vanilla density:** 16 texels a block, so pieces sit naturally beside vanilla blocks.
- **Chunky, slightly soft forms:** quilted velvet armchairs with rolled arms and dark wood legs; presents with a
  ribbon cross and a bow; a full, tiered tree with baubles, a garland of lights and a star.
- **A tight palette:** Christmas red, deep green, gold, white, dark wood.
- **The house rules apply:** light from the top-left with real volume, hue-shifted ramps, bevelled edges in the
  object's own tones, no flat fills (docs/art/STYLE.md).
- **What moves:** string lights and the tree's lights twinkle by animated textures (`.mcmeta`), drawn by the client
  at no server cost.

## Technical limits of Nexo furniture (vanilla item models)

- **Model bounds:** elements must lie within -16..32 units of the block on each axis, so 3 x 2 x 3 blocks around it
  (2 blocks tall above the floor). A taller piece (the tree, about 2.75 blocks) is built at half size and scaled x2
  by its display, keeping 16 texels a block.
- **Turns:** each element may turn about one axis only, in 22.5 degree steps.
- **Each furniture item** is one display: cheap, whatever the detail.

## Sessions

| # | Session | Delivers | Status |
|---|---|---|---|
| F1 | Style lock | three hero pieces (armchair, present, tree), painted, rendered beside vanilla blocks; the set's look approved | round 3, 2026-11-23: flush gold-piped wingback, tartan cushion seated, cut-out leafy tree, deeper present texture; approved by the user ([f1_style](f1_style/README.md)) |
| F2 | Seating and tables | armchair, ottoman, side table, dining table, coffee table, in red, green and wood; seats | done 2026-11-23: five pieces in red and green on F1's look, seats at 0.63 ([f2_seating](f2_seating/README.md)); approved |
| F3 | Greenery and lights | modular garland (straight, corner, end; plain and lit), wreath, string lights, the tree with lights | done 2026-11-23: garland pieces that tile, a round wreath, swagging string lights, a twinkling tree; the twinkle is a 3-frame animated texture ([f3_greenery](f3_greenery/README.md)); approved |
| F4 | Winter pieces | snowman, snowball pile, candy cane, icicle / snow cap, stocking | done 2026-11-23: all five on F1's look, snowman and snowballs made of cubes on request ([f4_winter](f4_winter/README.md)); approved |
| F5 | Sled | the red and gold sleigh, two seats | done 2026-11-24: red lacquer and gold, swan-neck runners, green velvet benches, tartan blanket, 2.4 blocks long ([f5_sled](f5_sled/README.md)); approved |
| F6 | Presents | a grid of shapes (flat, long, cube, tall, stacked) in 5-6 colours | done 2026-11-24: five shapes in six paper / ribbon schemes on F1's present ([f6_presents](f6_presents/README.md)); approved |
| F7 | Interactions | sitting, lights on/off, rotation, pick-up, on a Nexo test server (Folia/Canvas-safe) | done 2026-11-24: tested on Canvas + Nexo 1.29.1 in a real client; seats, lights, rotation (sneak), pick-up all work after fixes to the hitbox/light layout, seat heights and held-item size ([f7_nexo](f7_nexo/README.md)) |
| F8 | Ship | in-game review and the packaged Nexo pack | done 2026-11-24: dist/christmas-furniture-nexo.zip (59 items, install notes), installed from the zip alone on Canvas + Nexo; all pieces reviewed in one showroom by day and night; garland ends and corners redone (full-length, left/right) so runs join ([f8_ship](f8_ship/README.md)); approved by the user |
