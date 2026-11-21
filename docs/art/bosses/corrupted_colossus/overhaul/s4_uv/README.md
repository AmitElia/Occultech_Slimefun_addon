# Corrupted Colossus, session 4: UV and material zones

Made by `python tools/art/bosses/colossus_s4.py <client folder> [--server]`, on top of the session 3 rig. The client
folder holds `assets/` from the 26.2 client jar, where the iron golem skin comes from.

- **Sheet:** [sheet.png](sheet.png) shows colour and grey: three-quarter, front, side, a player's eye, the back from
  above, the face and the fist.
- **Atlas:** `occultech_corrupted_colossus_rig.png`, with the grey version alongside.
- **Numbers:** [uv_report.json](uv_report.json).

## UVs

- **Density:** every visible face is mapped at one texel per model unit.
- **Atlas:** 3,185 islands on one 512 x 1024 atlas. About 610 rows are used, so session 5 can trim it to 1024 x 512.
- **Buried faces:** faces fully inside other cubes have no UV and are never drawn.
- **Half-clear texels:** none. The solid faces are fully opaque, and a decal's clear texels are fully clear.

## The face: vanilla's golem, in netherite

- **The cranium:** vanilla's iron golem head box at exactly 2 pixels per vanilla texel.
  - Vanilla's values are laid onto a four-step netherite ramp. The main iron tone becomes the netherite colour, the
    highlights go one step up, and the shading and the eye sockets take the two dark steps.
  - The brow line, the dark sockets, the shadow under the eyes and the shading on the crown all sit where vanilla has
    them.
- **The nose:** vanilla's nose box on a copper ramp.
- **The features sit on vanilla's rows,** so geometry and pixels line up:
  - The nose hangs one texel below the head, as vanilla's does.
  - The copper brow ridge sits on vanilla's brow line and is shorter than the face, so it doesn't read as a headband.
  - Only the pupils glow: small cubes on vanilla's red pixels at the outer bottom corner of each eye. Whole glowing
    eyes read as goggles.
  - Below each pupil, a redstone tear drips down: a decal, wider at the eye and ending in a drop.
  - A forked violet crack lies on the forehead above the brow, and a small sculk growth sits on the left temple.

## Detail as painted decals

The user, after the first look: "the sculk pieces and the redstone lines are too simple and straight in lines. A lot of
it belongs in the texturing session. Fix some of them to look better, also on the head."

**Decals:** a decal is a paper-thin plate lying just above a surface. Its painted, cut-out pattern is the detail. The
glowing decals ride in the glow bones, so only their painted pixels glow. Session 5 paints them properly, along with
everything else.

| Decal | Pattern | Where |
|---|---|---|
| Redstone dust | wire that wanders, with bright nodes, short spurs and a dark edge | the front of the upper arms and thighs (the copper pipes cover the outer faces), the outside of the lower forearms |
| Circuit | right-angled traces between pads | the back's board, under the machine |
| Crack | forked violet lightning with a bright middle | the left ribs, the hump, the right flank, the forehead |
| Sculk veins | veins spreading out from a dark root, with lighter specks | around every sculk growth |
| Tears | a drip from each pupil | the cheeks |

**Sculk growths:** each growth is
- a lumpy stepped mound: two crossed slabs, a smaller layer and a knob;
- violet nubs at its edges;
- sculk-sensor tendrils clustered on top, each a thick base, a thinner stalk and a glowing tip as wide as the stalk;
- the vein decal spreading out over the netherite around it.

**Cost:** 545 cubes, 95 displays (session 3: 100).

## Material zones (flat until session 5)

| Zone | Colour | L* | Where |
|---|---|---|---|
| netherite | 72 64 70 | 28 | the body, the limbs, the shell |
| netherite_dark | 40 34 40 | 14 | the belly, the neck, the fingers, the feet |
| copper | 222 118 70 | 61 | conduits, sleeves, knuckle caps, the brow, the nose |
| copper_dark | 164 78 46 | 44 | clamps, the crest, bulb frames, pauldron rims |
| stone | 182 182 178 | 74 | repeaters, comparator, piston bodies, bracers |
| wood | 132 98 62 | 44 | piston heads |
| observer, observer_face | 112 112 116, 58 58 62 | 47, 25 | the spine |
| board | 10 8 12 | 3 | the cavity inside the back |
| sculk, sculk_dark | 54 22 76, 18 4 26 | 16, 3 | the infection: purple-black, darker than the netherite it grows on |

**The glows** are judged by hue and emission, not value, because they are full-bright in game:

| Glow | Colour |
|---|---|
| redstone | 226 34 26 |
| eye | 255 72 56 |
| redblock | 176 26 22 |
| lamp | 255 210 120 |
| bulb | 255 150 72 |
| corrupt | 182 70 240 |

**Value check:** every pair of neighbouring zones is at least 12 L* apart. Seventeen pairs are checked, including sculk
on netherite and sculk on the cavity board.

## In game

The textured review rig replaces the session 3 one on both servers. To check the pixel size in game:
`/bm test occultech_corrupted_colossus_rig idle`. Nobody has viewed it in a real client yet.
