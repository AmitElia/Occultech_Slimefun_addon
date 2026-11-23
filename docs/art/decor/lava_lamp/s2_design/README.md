# Lava lamp, session 2: design lock and blockout

Made by `python tools/art/decor/lava_lamp_s2.py` (from the repository root). One sheet: [sheet.png](sheet.png).

The user picked take A (2026-11-22) with three changes: the base was too big, the lamp (the glass) should be larger,
and it may be square instead of round so the see-through sides look better. All three are in:

- **Square:** every part has four sides. The glass is four flat panes per band, so each side reads as one clean
  sheet of glass instead of eight narrow facets.
- **Smaller base:** 0.24 blocks tall (was 0.36) and 0.32 wide at the foot (was 0.5). It's now narrower than the
  glass.
- **Bigger glass:** 0.7 blocks of the lamp's 1.14 (was 0.47 of 1.0), widest at 0.38 blocks, and the widest part of
  the lamp.

## Two sizes of the same design

| Size | Blocks (w x h) | Notes |
|---|---|---|
| **Table** | 0.39 x 1.14 | Stands on the floor at knee-plus height, or on a table/slab without towering over it. |
| **Tall** | 0.5 x 1.48 | 1.3x: reads better on the floor across a room; about chest-high next to a player. |

Pick one, or keep both as two items.

## The wax

Three frames of the cycle, so the glass is judged with wax in it: **melting** (a dome swelling out of the pool over
the bulb), **rising** (a blob necking off the pool, one halfway up, one flattening under the cap), **cooling**
(a stretched blob mid-way, a cap of wax gathering at the top and a drip falling off it). The square glass keeps the
blobs round; they're kept a little off the panes.

## How it's built

- **Exact corners:** each face of a slanted band is a centre panel plus narrow strips turned in the face's own plane,
  whose outer edges run along the true corner line. No corner opens, nothing pokes out except ticks under half a
  texel where a band meets the next. The panel sits 0.03 deeper than the strips, so no two faces share a plane (no
  flicker in game).
- **Dropped on the way:** one ring per texel row (a stepped pagoda), corner rails (a lantern cage), a seam belt at
  the bulge and a lip under the cap (a belt and a hat brim).
- **Bones:** `base`, `glass`, `cap`, `wax` (the blobs get their own bones in session 3).
- **Size:** 141 cubes (table); about 50 distinct turns (base 13, glass 24, cap 13, wax 1). BetterModel needs one display
  per turn in a bone, so session 3 measures the real count in game. If it's too many, the fallback is fewer glass
  bands or panels only, with the corner strips painted.

## Known for session 3

- **See-through glass in game:** the strips overlap the panels near the corners, so the corners show a
  little denser, like thicker glass at the edges. Check this with real alpha; if it reads as stripes, the corner
  strips become opaque glass edges.
- **The darker band under the bulge** is real shading: those panes face down and away from the light.
- **The click box:** about 0.4 x 1.15 x 0.4 (table).
