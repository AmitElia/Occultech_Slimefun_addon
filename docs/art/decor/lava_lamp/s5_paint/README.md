# Lava lamp, session 5: paint

Made by `python tools/art/decor/lava_lamp_s5.py [install]` (from the repository root), on the session 4 UVs and zones.

- **Sheet:** [sheet.png](sheet.png) shows six views in colour, then the same views in grey.
- **Atlas:** [lava_lamp_rig.png](lava_lamp_rig.png), plus a 4x enlargement, [atlas_x4.png](atlas_x4.png).
- **In game (2026-11-23, real 26.2 client on server b):**
  - [ingame_compare.png](ingame_compare.png): the flat session 3 lamp on the left, the painted one on the right.
  - [ingame_day.png](ingame_day.png) and [ingame_night.png](ingame_night.png): the full shots.
- **Numbers:** [paint_report.json](paint_report.json).

## How it's painted

Each texel of each island is mapped back to the point of the lamp it shows: its centre, through the cube's own
transform, in Minecraft's face orientation. It's then given that point's colour. A pane and its corner strips are
painted by the same function, so nothing shows where they meet, whatever the islands' sizes.

- **Wax** is full-bright, so the game adds no shading and the paint is all of it. Each blob is shaded as seen
  from the side, by its distance from the centre across the view:

  | Band | Colour | Value (L*) |
  |---|---|---|
  | core | hot orange, set a little low because the bulb is below | 71 |
  | middle | red-orange | 57 |
  | outer | deep red | 43 |
  | rim | dark red, at the silhouette | 27 |

  Undersides never show the core.
- **Glass:**
  - The liquid is a shade brighter near the bulb and deeper toward the cap.
  - On each pane's outer face there's a straight two-texel reflection streak and a fainter one beside it. Both sit
    inside the centre panels, so they stay on the texel grid.
  - A one-texel paler, denser line runs along each true corner: the thick edge of the glass.
  - The inner faces (seen through the front) are plain.
- **Copper:** a soft gleam, brightest where the base meets the collar and where the cap meets the glass. The rings
  and the lid are darker, with a one-texel highlight on top.
- **Atlas:** every empty texel takes its nearest island's colour, so blurring at a distance can't pull in clear
  space.

## The value check, repainted

How far apart the wax and the room behind the lamp are in value (L*), both seen through the glass, against a wall of
value 30, 50 or 70:

| Wax band | Dark wall | Mid wall | Light wall |
|---|---|---|---|
| core | 8 | 2 | 4 |
| middle | 1 | 7 | 13 |
| outer | 10 | 15 | 21 |
| rim | 17 | 23 | 29 |

The rim and the outer band carry the shape in value against any wall, and the core and middle carry the glow and
the hue. In the grey renders every blob now reads as a ringed ball. In session 4 they vanished.

## Tried and dropped

- **Brushed copper rows and a bright rim line at the cap's foot.** Any texel-sized feature steps where the slanted
  corner strips cross the texel grid. The rows read as a staircase and the rim line broke into teeth.
- **Streaks that follow the lamp's profile.** They zigzag across texel rows. Straight streaks read cleaner, like a
  reflection.
- **Strips painted apart from the panes (paler, denser).** The strips' stepped shapes showed as a staircase at every
  corner.
- **Copper's inward faces painted brighter to hide the specks below.** It only turned some dark specks light.

## Geometry fix: overlapping corners

In game, single dark pixels sparkled along the copper corners, on session 3's flat lamp too. Some were the seam where
two faces' corner strips met edge to edge. `lava_lamp_s2.frustum4` now carries the first strip 0.03 units (1/533 of a
block) past the corner line, so the faces overlap there. That cleared the corner line itself.

**Known, left for now:** a faint column of dark specks remains just inside each copper corner, visible only up close
([ingame_corner_specks.png](ingame_corner_specks.png): before on the left, after on the right). The likely cause is
session 2's flicker guard: each face's centre panel sits 0.03 units deeper than its strips, so the strips' thin
inner sides stand proud of the panel by that much. They catch the game's shading as sub-pixel walls.
Fixing it means a geometry trade-off against flicker, so it's for the user to decide:

- the panel only 0.01 deeper;
- the strips' side faces left untextured (never drawn).

## For session 6 (variants)

- **Colourways:** wax / liquid pairs, each run through the same see-through table. From session 4:
  - yellow wax on red liquid scores best;
  - orange on amber scores worst.
- **Off / warming / on looks:**
  - **off:** wax solid and dull, not glow_, pooled at the bottom;
  - **warming:** a dimmer core;
  - **on:** this paint.
