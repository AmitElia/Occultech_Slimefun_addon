# GT convertible, session 4: UV and material zones

Made by `python tools/art/mounts/gt_s4.py`, on the session 3 rig.
- **Sheets:**
  - [sheet.png](sheet.png): colour, then the grey value check, from eight views.
  - [ingame.png](ingame.png): the textured model in the real client; full shots in [ingame/](ingame/).
- **Atlas:** [gt_mount_rig.png](gt_mount_rig.png); grey version [gt_mount_rig_grey.png](gt_mount_rig_grey.png).
- **Numbers:** [uv_report.json](uv_report.json).
- **Review model:** `gt_mount_rig.bbmodel`, also in `run-mythic-b/plugins/BetterModel/models`.

## UVs

- **Density:** 3 texels per model unit (48 a block, the racer's final density) on every face. No face is stretched:
  every cube size is whole texels.
  - Session 3's shared turns had refitted panels to any size, so the rig is snapped to thirds of a unit again before
    mapping.
  - The display count is unchanged at 149, and the flicker resolver runs after the snap.
- **Atlas:** one 1024 x 1024 atlas holds 5330 islands, each with a 1-pixel border against bleeding (71% of the rows
  used). The 62 faces buried inside other cubes get no texture and are never drawn.
- **Glass:** keeps its alpha, so it's see-through in game. Its 9278 texels, borders included, are the only half-clear
  texels in the atlas.
- **Built in BetterModel on server b (2026-11-22):** the pack's texture for `gt_mount_rig` is the new 1024 x 1024
  atlas. In the client, every face is textured (no missing-texture faces), the windscreen is clear, and the chrome
  kidneys, the dark lenses with their blue accent, the red taillights and the tan seats all read.

## Material zones

The paint (session 5) goes over these zones, so they're split by what it needs.

| Zone | Colour | Value (L*) | Where |
|---|---|---|---|
| `paint` | mid grey | 64 | the livery's ground: the whole lofted body, the blades in the intakes |
| `carbon` | carbon | 18 | splitter, spoiler lip, diffuser |
| `trim` | dark grey | 31 | intake frames, shut line, diffuser fins, A-pillars and header, floor, wheel wells, door scoop |
| `grille` | near black | 3 | kidney and intake mesh, side gill, pipe bores |
| `chrome` | bright | 86 | kidney frames, gill bar, tailpipes |
| `rim` | alloy | 65 | rims |
| `tyre` | rubber | 11 | tyres |
| `lens` | smoked | 17 | the headlight lenses |
| `head` | white, full-bright | 95 | the L-shaped day lights |
| `laser` | blue, full-bright | 55 | the headlights' accent |
| `tail_dark` | smoked red | 22 | the taillight housings, the wraps, the reflectors |
| `tail` | red, full-bright | 49 | the L-shaped light bars |
| `leather` | tan | 55 | the seats |
| `seat` | dark cushion | 36 | the seat pads |
| `cabin` | near black | 15 | floor and dash |
| `steering` | black | 9 | the steering wheel |
| `cover` | dark grey | 26 | the tonneau and the plate recess |
| `glass` | blue-grey, see-through | 72 | the windscreen |

**Value check:**
- No two touching zones are closer than 12 in value.
- Paint and chrome were 8 apart at first, so the paint went down to a mid grey.
- Carbon and the diffuser's fins were too close, so the fins went into `trim`, which was lightened.
- The grey row shows the car still reads: a mid body, dark openings and lenses, bright chrome and lights.

## For session 5 (paint)

- **Paint scheme:** the first candidate is the user's own picture: matte black with red accent lines on the splitter,
  sill and intakes, and a red-and-black interior. Other original colourways can come later as variants.
- **Glass and surfaces:**
  - glass: a faint gradient;
  - carbon: a weave;
  - grille: a honeycomb in the intakes and the double slats in the kidneys;
  - tyres: sidewalls;
  - rims: star spokes.
- **Lights:** the lights' segments (two L-shaped modules a side, the L bars in the taillights).
- **Decals:** our own badges on the boot and the grille (no BMW marks) and the ANO / Occultech sponsor art if the user
  wants it.
- **Panel lines:** the doors, bonnet, boot and fuel flap.
