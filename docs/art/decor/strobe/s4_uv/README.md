# Strobe, session 4: UV and material zones

Made by `python tools/art/decor/strobe_s4.py [install]` (from the repository root), on the session 3 rig (with the
one-axis octagons).

- **Sheet:** [sheet.png](sheet.png) shows six views in colour, then the same views in grey for the value check.
- **Atlas:** [strobe_rig.png](strobe_rig.png); grey version: [strobe_rig_grey.png](strobe_rig_grey.png).
- **Numbers:** [uv_report.json](uv_report.json).
- **Review model:** `strobe_rig.bbmodel` (`install` copies it to server b). It hasn't been looked at in the client;
  the UV path is the one session 3 checked in game.

## UVs

- **Density:** 3 texels per model unit, which is 48 per block, like the lava lamp.
- **Atlas:** one 256 x 256 atlas.
  - It holds 404 casing islands, one per visible face, each with a 1-pixel border so colours don't bleed.
  - 16 buried faces are left out.
  - The beam's two wedge strips and a clear swatch for the plates' thin sides are packed in with the islands.
- **The beam is a strip, not islands.** Per-face islands for a 6-block beam would be huge. Each plate face points at
  one of two copies of the same white wedge:
  - one with its length down the rows (for the flat plate's top and bottom);
  - one with its length along the columns (for the upright plate's sides).
  - The lens end sits at the lens on every face, as in session 3.
- **Stretch:** the geometry is not snapped to the texel grid. The worst stretch on a face two or more texels wide is
  17% (the yoke crossbar's front). It doesn't show on flat colour.
- **Half-clear texels:** none outside the beam strips.
- **Displays:** still 6, one per bone.

## Material zones

| Zone | Colour | Value (L*) | Cubes | Where |
|---|---|---|---|---|
| `casing` | near-black | 13 | 5 | the base box and the head's drum: the big masses |
| `casing_hi` | dark grey | 31 | 24 | the base's bevel, the yoke (crossbar, arms, hubs), the drum's ribs and back plate |
| `trim` | mid-grey metal | 52 | 22 | feet, buttons, grips, the bezel round the lens, the tilt motors |
| `chrome` | polished | 83 | 14 | the pan bearing, the arm knobs, the plugs at the back |
| `screen` | cyan, full-bright | 82 | 1 | the display on the base |
| `lens` | near-white, full-bright | 97 | 4 | the lens (tinted with the beam in game) |
| beam strips | white, half-clear | - | 2 plates | tinted in game |

- **No two touching zones are closer than 12 in value.** In grey the four casing tones read as four clear steps.
- The drum is the darkest mass, so the lit lens and its grey bezel stand out against it from any side.
- These are the black-casing placeholders. Session 6 adds other casings (white, chrome).

## The beam against the room

The beam is half-clear, so in game it mixes with whatever is behind it. The report measures the core of one plate,
tinted, over a grey room of four brightnesses:
- **First number:** how many of the beam's 6 blocks stay at least 15 L* apart from the room.
- **In brackets:** the L* gap right at the lens.

| Tint | Night (L* 5) | Dark room (L* 20) | Mid (L* 45) | Daylight (L* 70) |
|---|---|---|---|---|
| white | 3.8 (65) | 3.5 (54) | 2.6 (36) | 0.8 (20) |
| red | 2.2 (33) | 0.9 (22) | 0.0 (4) | 0.0 (13) |
| green | 3.6 (56) | 3.0 (45) | 1.7 (28) | 0.0 (10) |
| blue | 1.8 (28) | 0.4 (17) | 0.0 (0) | 0.3 (16) |
| magenta | 2.6 (39) | 1.6 (27) | 0.0 (9) | 0.0 (7) |
| amber | 3.3 (49) | 2.7 (38) | 1.0 (21) | 0.0 (4) |

**What this says:**
- **At night and in dark rooms** the white, green and amber beams read for half their length or more. That matches
  session 3's in-game shots.
- **Red, blue and magenta are dark tints.**
  - In a dark room they read for only a block or two.
  - In a mid-lit room they read by hue alone (0 blocks in value).
  - This is the same lesson as the lava lamp: hue alone is weak.
- **In daylight every beam fades within a block,** like a real stage light. That's expected, not a flaw. Strobes are
  for dark rooms and night.
- **The real game looks a bit better than these numbers.** The check uses one plate. Where the two crossed plates
  overlap (the beam's core, seen from most angles), the beam is denser.

**For session 5 (paint):**
- **Raise the beam's core.** It peaks at alpha 170 now. Something like 220-235 near the lens, with a hotter centre
  line, keeps the soft edge and the fade.
- **Fade slower** over the first two blocks.
- **Session 6 picks lighter tints,** for example red (255, 96, 96) rather than (255, 48, 48), and a sky blue rather
  than a deep blue. That's because a tint can only darken the white beam.
- **Add the lens glare** from session 3's notes.
