# Strobe, session 5: paint

Made by `python tools/art/decor/strobe_s5.py [install]` (from the repository root), on session 4's UVs and zones.

- **Sheet:** [sheet.png](sheet.png) shows six views in colour, then grey.
- **Atlas:** [strobe_rig.png](strobe_rig.png), shown 3x in [atlas_x3.png](atlas_x3.png).
- **Numbers:** [paint_report.json](paint_report.json).
- **In game** (real 26.2 client on server b, night):
  - [ingame_painted.png](ingame_painted.png): the painted strobe, six moments of its sweep;
  - [ingame_light_colours.png](ingame_light_colours.png): one strobe cycling through the proposed light colours.

## The user's direction: the variants are light colours

The strobe comes in different coloured lights (2026-11-23). So everything that carries the light (the lens, the
beam, and the new glare) is painted in white and greys only. The game tints it per variant from one model, as
session 3 proved. The casing stays one look for every variant.

## What's painted

Painted in model space, as the lava lamp was: each texel is mapped back to the point it shows on the model and given
that point's colour.

- **The beam** (white; the tint gives its colour):
  - Brighter core: alpha up to 235 near the lens (it was 170), from a soft body plus a hotter centre line.
  - It fades slowly over the first two blocks, then faster towards the end.
- **The glare (new geometry):** a flat disc in front of the lens, facing along the beam, 0.57 blocks across.
  - It has a soft round glow and a faint four-point glint.
  - Looking straight down a beam, its crossed plates are edge-on and vanish (session 3). The glare fills that view.
  - It lives in the beam's bone, so it tints and flashes with the beam.
- **The lens:** fresnel rings in white and light grey, with a hot centre.
- **The casing:**
  - near-black, with one-texel edge highlights;
  - vent slots in the base's sides and back;
  - a fan grille in the drum's back plate;
  - a groove down each arm and a panel line on the drum;
  - chrome with a gleam from above and screw heads on the arm knobs.
- **The front panel:**
  - four buttons: grey, green, amber and red;
  - a little lit display: a dark blue panel with a row of readout dots and a level meter.

## Checks

- **Half-clear texels:** none outside the beam and the glare.
- **The beam against the room** (session 4's check, with the new beam). The first number is how many of the 6
  blocks stay at least 15 L* apart from the room; the bracket is the gap at the lens.

**The proposed light colours** (lighter than session 4's tints, since a tint can only darken the white beam):

| Light | Night (L* 5) | Dark room (L* 20) | Mid (L* 45) | Daylight (L* 70) |
|---|---|---|---|---|
| white | 4.6 (80) | 4.4 (67) | 3.8 (46) | 2.7 (25) |
| red (255, 92, 92) | 3.8 (47) | 3.2 (34) | 0.0 (13) | 0.0 (8) |
| orange (255, 150, 60) | 4.2 (56) | 3.8 (43) | 2.3 (22) | 0.0 (1) |
| amber (255, 200, 80) | 4.4 (66) | 4.1 (53) | 3.2 (32) | 0.0 (11) |
| green (90, 255, 120) | 4.5 (71) | 4.2 (58) | 3.4 (36) | 0.4 (15) |
| cyan (70, 230, 255) | 4.4 (67) | 4.1 (54) | 3.2 (32) | 0.0 (11) |
| blue (110, 150, 255) | 4.0 (49) | 3.5 (36) | 0.2 (15) | 0.0 (6) |
| violet (190, 120, 255) | 3.9 (48) | 3.4 (36) | 0.0 (14) | 0.0 (6) |
| pink (255, 110, 220) | 4.0 (52) | 3.6 (39) | 1.5 (18) | 0.0 (3) |

- **Session 4 had white reading 3.8 blocks at night.** Every colour now reads 3.8 to 4.6 at night and 3.2 to 4.4
  in a dark room.
- **In a mid-lit room** red, blue and violet read by colour alone. They are darker than a mid-grey room, so no beam
  brightness can change that.
- **In daylight** the beams fade fast, like real stage lights. The old tints are in the report too.

## In game

- **The painted strobe reads well at night.** The beams are brighter, with a visible hot line down the middle. The
  lens is lit, and the screen and buttons read on the base.
- **Light colours work:** green, blue, pink and amber all showed on the beam and the lens together, from the one
  white texture.
- **A test-only gotcha:** `Invincible: true` on a Mythic carrier stopped it from receiving the right-click. Floor test
  carriers are now not invincible. Hung ones still are, since they could suffocate in the ceiling. The shipped block
  has no carrier.
- **Close-up limit:** when a beam passes right by the player's head, its flat plates can show as a faint wide
  rectangle. That's a limit of flat-plate beams, seen only up close.

## For session 6 (variants = light colours)

- Settle the light colour list (the nine above are a proposal) and whether there's a multi-colour program (colour
  fade) as well.
- Decide how a colour variant ships, and test it:
  - one model, with Occultech tinting the lens, beam and glare per item;
  - or a model per colour.
  - Tint is cheaper and session 3 proved it works. The block code needs a `tint` on the `Prop`.
- An off look (lens dark, no beam) for when it's switched off.
- **Server b holds** `strobe_paint`, `strobe_paint_ceiling` and the pack `StrobePaint`, beside session 3's test rigs.
