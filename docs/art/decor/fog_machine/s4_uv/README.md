# Fog machine, session 4: rig, UV and material zones

Made by `python tools/art/decor/fog_s4.py` (from the repository root), on the stage fogger locked in session 3.

- **Sheet:** [sheet.png](sheet.png) shows six views in colour, then the same views in grey for the value check.
- **Atlas:** [fog_machine_rig.png](fog_machine_rig.png); grey version:
  [fog_machine_rig_grey.png](fog_machine_rig_grey.png).
- **Numbers:** [uv_report.json](uv_report.json).
- **Review model:** `fog_machine_rig.bbmodel` (with a `spin` clip that turns the fan once a second). It hasn't been
  looked at in the client yet; session 5 does, with the paint.

## The rig

| Bone | What | Moves |
|---|---|---|
| `body` | the box, lid, handle, feet, front panel and dial, vents, fluid window, back grille and socket, the nozzle | no |
| `fan` | five blades on a hub behind the back grille | spins about its own (front-to-back) axis |
| `glow_heater` | the ring round the nozzle | lights up (warm-up and fogging) |
| `glow_led` | the status light and the screen | lights up; their colours change with the machine's state |

- **Displays:** 4 per fogger, one per bone.
- **Cubes:** 61. Round parts are boxes turned about their own axis only (the strobe's lesson).
- **The fog sprites aren't part of the model.** They're item displays the block code spawns at the outlet (session
  2's textures in the pack).

## UVs

- **Density:** 3 texels per model unit, which is 48 per block, like the lava lamp and the strobe.
- **Atlas:** one 256 x 256 atlas, of which only 81 rows are used.
  - It holds 346 islands, one per visible face, each with a 1-pixel border against bleeding.
  - 10 buried faces are left out.
  - It could be halved to 256 x 128 when it ships.
- **Stretch:** the worst on a face two or more texels wide is 17% (the cable stub's side). It doesn't show on flat
  colour.
- **Half-clear texels:** the window's only (306 texels, alpha 140).

## Material zones

| Zone | Colour | Value (L*) | Cubes | Where |
|---|---|---|---|---|
| `casing` | near-black | 16 | 1 | the box |
| `casing_hi` | dark grey | 30 | 3 | the lid, the front panel, the socket |
| `trim` | mid-grey metal | 50 | 17 | feet, handle and its posts, grille bars, the window's frame, the nozzle's base |
| `chrome` | polished | 82 | 14 | the nozzle, the dial, the fan's blades and hub |
| `slot` | black | 3 | 19 | the vents, the grille's recess, the nozzle's mouth, the cable |
| `glass` | amber fog fluid, alpha 140 | 81 | 1 | the fluid window |
| `heater` | orange, full-bright | 68 | 4 | the ring round the nozzle |
| `led` | green, full-bright | 89 | 1 | the status light |
| `screen` | cyan, full-bright | 76 | 1 | the screen |

- **No two touching zones are closer than 12 in value.** The casing is slightly lighter than the strobe's (L* 16, not
  13), so the black vent slots (L* 3) still read in grey.
- **The window** shows the dark casing behind it through the half-clear amber, so it reads as a brownish panel.
  Session 5 paints a fluid level into it (fluid below, empty glass above) with a highlight.

## For session 5 (paint)

- **Casing:** edge highlights, the vents' depth, a maker's plate.
- **Front panel:** the screen's readout and the LED.
- **Heater ring:** a hot gradient.
- **Nozzle:** chrome with a soot-darkened mouth.
- **Fan:** blades with a highlight.
- **Fluid window:** a level, a bubble or two, and a glass highlight.
- **Also:** a first look in the client (the fan's spin and the glow).
