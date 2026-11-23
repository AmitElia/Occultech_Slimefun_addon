# F1 racer, session 4: UV and material zones

Made by `python tools/art/mounts/racer_s4.py`, on the session 3 rig. Sheet: [sheet.png](sheet.png) (colour, then the
grey value check, from seven views). Atlas: [racer_mount_rig.png](racer_mount_rig.png) (grey:
[racer_mount_rig_grey.png](racer_mount_rig_grey.png)). Numbers: [uv_report.json](uv_report.json). Review model:
`racer_mount_rig.bbmodel`, also in `run-mythic-b/plugins/BetterModel/models`.

## UVs

- **Density:** one texel per model unit (16 a block, vanilla's density) on every face. No face is stretched: every
  cube size is whole texels.
- **Atlas:** one 512 x 256 atlas holds 1274 islands, each with a 1-pixel border against bleeding (53% full). The 10
  faces buried inside other cubes get no texture and are never drawn.
- **Tyres:** the de-flicker step from session 3 now slides each tyre bar 0.05 units along the axle instead of
  narrowing it, so the faces stay whole texels. No pair of faces shares a plane, and the display count is still 52.
- **Built in BetterModel on server b:** 33 of 33 models loaded, 52 parts for the racer, and the pack's racer texture
  is the new 512 x 256 atlas.

## Material zones

The livery (session 5) is painted over these zones, so they're split by what the paint needs.

| Zone | Colour | Value (L*) | Where |
|---|---|---|---|
| `body` | light grey | 81 | the livery's ground: tub, nose, sidepods, airbox, engine cover |
| `wing` | carbon, a touch lighter | 25 | the front and rear wings; the livery's accents go on endplates and flap edges |
| `carbon` | carbon | 16 | floor, cockpit floor, diffuser, crash structure, mirrors, hubs |
| `susp` | darkest carbon | 10 | wishbones and pushrods |
| `halo` | titanium | 40 | the halo |
| `inlet` | near black | 3 | sidepod and airbox inlets |
| `body_dark` (the plank) | wood | 49 | the skid block under the floor |
| `tyre` | rubber | 11 | tyres |
| `rim` | machined alloy | 65 | rims |
| `light` | red, full-bright | 51 | the rain light |
| `seat` | dark cushion | 36 | the seat pad |

**Value check:**
- No two touching zones are closer than 12 in value. The seat was lightened after it came out 9 from the carbon.
- No half-clear texels.
- The grey row shows the car still reads: a light body over dark aero and tyres, the rims and halo in between.

## For session 5 (painting)

- **Cockpit:** its inside walls are in the body zone. Real cockpits are dark inside, so the inner faces get carbon.
- **Livery:** pick one of 2-3 original liveries (no real team's scheme). The car is painted over the zones:
  - body colour and accent stripes;
  - carbon weave on the aero;
  - tyre sidewall lettering and a compound stripe on the tyre's side ring;
  - panel lines, the number board on the nose and airbox, and the rain light's segments.
