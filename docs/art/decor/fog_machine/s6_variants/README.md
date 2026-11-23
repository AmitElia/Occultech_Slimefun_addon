# Fog machine, session 6: variants (the fog colours)

Made by `python tools/art/decor/fog_s6.py` (palette and value check) and tried in game with
`/occultech fogtest sprites <seconds> at <x> <y> <z> <facing> <colour>`.

- **Palette:** [palette.png](palette.png), each colour's cloud over a night floor, a dark room and a mid room. The
  numbers are in [palette_report.json](palette_report.json).
- **In game** (server b at night, real 26.2 client, ten foggers in a row):
  - [ingame_lineup.png](ingame_lineup.png): the row;
  - [ingame_lineup_close.png](ingame_lineup_close.png): white, pink, red and orange; cyan, blue and violet;
  - [ingame_party.png](ingame_party.png): the party fogger 1.6 s apart.

## The variants: one fogger, different fog colours

Like the strobe's light colours: one model, and the fog is tinted.

- **The puffs are tintable.** Their faces carry tint index 0, and each puff's item definition reads the tint from
  the item's custom model data colour (white if it has none; `tools/art/build_pack.py`).
- **The block code** sets the colour on each puff (Paper's `CUSTOM_MODEL_DATA` component, `addColor`).
- **The casing stays one look.**

| Variant | Tint | At night | Dark room | Mid room |
|---|---|---|---|---|
| white | #E2ECFF (a little cool, against the warm light the fog is lit by) | 53 | 43 | 26 |
| pink | #FFAADC | 44 | 34 | 17 |
| red | #FF7A78 | 36 | 26 | 9 |
| orange | #FFAA64 | 43 | 32 | 16 |
| yellow | #FFE682 | 52 | 41 | 25 |
| green | #8CFFA0 | 52 | 41 | 24 |
| cyan | #82F0FF | 50 | 40 | 23 |
| blue | #8CAAFF | 39 | 29 | 12 |
| violet | #C896FF | 39 | 28 | 12 |
| **party** | steps through pink, red, orange, yellow, green, cyan, blue and violet, 1.5 s each | | | |

- **The numbers:** how far a cloud's core (two puffs overlapping) stays from the room in value. 15 or more reads.
- **Tints are pale** because a tint can only darken the near-white puffs.
- **At night and in dark rooms every colour reads** (26 to 53).
- **In a mid-lit room** red, blue and violet read by colour alone (9 to 12), like real coloured haze.

## In game

- **Every colour shows,** each cloud leaving its own nozzle. Side by side the row reads as a rainbow of low fog.
- **Party:** each puff keeps the colour it left with, so its cloud trails a soft gradient as the colour steps.
- **With the strobes:** the hung cyan strobe's beam runs behind the coloured clouds.

## Notes

- **The spike runs any number of foggers at once** (`FogSpike` runs). `fogtest ... stop` stops them all.
- **The shipping pack (`src/main/pack`) wasn't rebuilt.** The client pack for this test was built separately and the
  shipping pack restored, because b's build holds review models.
  - `build_pack.py` now writes the tinted puffs, so the next clean build (session 8) ships them.
  - The deployed test jar on b carries the test pack; session 8 rebuilds it.
- **Server b holds** `fog_machine_paint` and the pack `FogTest`.
