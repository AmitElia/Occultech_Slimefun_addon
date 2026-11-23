# Lava lamp, session 4: UV and material zones

Made by `python tools/art/decor/lava_lamp_s4.py [install]` (from the repository root), on the session 3 rig.

- **Sheet:** [sheet.png](sheet.png) shows six views in colour, then the same views in grey for the value check.
- **Atlas:** [lava_lamp_rig.png](lava_lamp_rig.png); grey version: [lava_lamp_rig_grey.png](lava_lamp_rig_grey.png).
- **Numbers:** [uv_report.json](uv_report.json).
- **Review model:** `lava_lamp_rig.bbmodel`, also copied to `run-mythic-b/plugins/BetterModel/models`. It has not been
  looked at in the client yet. The UV path is the same one session 3 checked in game: per-face islands and
  half-clear glass.

## UVs

- **Density:** 3 texels per model unit, which is 48 per block (the same as the mounts).
- **Atlas:** one 256 x 128 atlas holding 846 islands, one per visible face. Each island has a 1-pixel border so colours
  don't bleed. No face is buried, so none is left out.
- **The geometry is not snapped to the texel grid.**
  - Snapping would open the corner strips' exact edges (from session 2).
  - Instead, each island is its face's size rounded to whole texels (at least 1).
  - The worst stretch on a face two or more texels wide is 13%, on a cap corner strip. It doesn't show on flat colour.
  - Session 5 paints in model space: a colour for each point on the lamp, sampled at each texel's centre. So a
    highlight runs across a pane and its corner strips with no seam.
- **Glass:** keeps its alpha (110), so it's see-through. Its 16,376 texels, borders included, are the only half-clear
  texels in the atlas.
- **Displays:** still 8, one per bone.

## Material zones

| Zone | Colour | Value (L*) | Cubes | Where |
|---|---|---|---|---|
| `shell` | polished copper | 66 | 40 | the slanted base and cap |
| `ring` | dark copper | 36 | 2 | the foot and the collar |
| `lid` | darkest copper | 27 | 1 | the cap's top |
| `glass` | yellow liquid, alpha 110 | 89 | 12 | the panes (centre panels) |
| `glass_edge` | paler yellow, alpha 110 | 93 | 56 | the corner strips: in session 5 they get the thick-glass edge highlight |
| `wax` | red, full-bright | 54 | 30 | the five blobs |

- **Copper went lighter, from L* 54 to 66.** At 54 the shell had the same value as the red wax, and the top blob sits
  right under the cap.
- **No two touching zones are closer than 12 in value.** The two glass zones are excepted, since they're one material.

## What the grey row found: the wax disappears in value

In grey, the wax is gone behind the glass. The flat value check passes (glass 89, wax 54), but it can't see this,
because half-clear glass mixes its own value into everything behind it. The report's new see-through check compares:

- the wax seen through one pane, with
- the room seen through the front and back panes,

against a wall of value 30, 50 or 70.

| Wall behind the lamp | Wax through glass | Room through glass | Apart |
|---|---|---|---|
| dark (L* 30) | 67 | 71 | 4 |
| mid (L* 50) | 67 | 77 | 10 |
| light (L* 70) | 67 | 83 | 16 |

The red-on-yellow lamp reads by **hue** alone. That works in colour, as session 3's in-game shots show, but it's
weak against dark rooms. Making the wax brighter doesn't help: a hot orange or yellow wax lands on the glass's own
value.

**What does help is a dark-red skin at the blob's edge** (about L* 30): it stays 13-28 apart from the room against
every wall. So in session 5 the wax gets:

- a **dark-red rim** around each blob's silhouette, which carries the read in value;
- a **hot orange core**, which carries the glow and the hue.

Other colourway pairs (session 6), measured the same way, apart against walls of L* 30 / 50 / 70:

| Wax / liquid | Apart |
|---|---|
| yellow wax / red liquid | 22 / 19 / 15 |
| pink / purple | 18 / 14 / 10 |
| orange / blue | 15 / 11 / 6 |
| orange / amber | 9 / 5 / 1 |

Orange / amber is out unless the rim trick also works for it.

## For session 5 (paint)

- **Wax:** the dark rim and the hot core, plus a lighter top where the blob catches the lamp's light from below.
- **Glass:**
  - a soft vertical highlight on each pane;
  - the corner strips brighter, like the thick edges of real glass;
  - the liquid a shade deeper toward the top (cooler).
- **Copper:**
  - brushed horizontal streaks on the shell;
  - a bright edge where the base meets the collar;
  - the ring and lid darker with a thin highlight line.
- **Then** recheck the see-through value table with the painted wax, and look at it in the client on server b.
