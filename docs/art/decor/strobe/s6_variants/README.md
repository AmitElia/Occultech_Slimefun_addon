# Strobe, session 6: variants (the light colours)

Made by `python tools/art/decor/strobe_s6.py [install]` (from the repository root), on the session 5 paint.

- **Offline lineup:** [lineup.png](lineup.png): every variant three-quarter (top) and its beam side-on (bottom).
  Each variant's renders are in its own folder.
- **In game** (real 26.2 client on server b, night):
  - [ingame_lineup_wide.png](ingame_lineup_wide.png): all eleven floor variants in a row;
  - [ingame_lineup.png](ingame_lineup.png): wide, close and hung shots.
- **Numbers:** [variants_report.json](variants_report.json).

## The variants: one casing, different coloured lights

The user's direction (2026-11-23). Every variant is the same two models (floor and hung). The lens, the beam and
the glare are tinted.

| Variant | Light (tint) | Notes |
|---|---|---|
| white | 255, 255, 255 | the brightest beam (4.6 blocks readable at night) |
| red | 255, 92, 92 | lighter than a pure red: a tint can only darken the white beam |
| orange | 255, 150, 60 | |
| amber | 255, 200, 80 | |
| green | 90, 255, 120 | |
| cyan | 70, 230, 255 | |
| blue | 110, 150, 255 | a sky blue, since a deep blue barely reads |
| violet | 190, 120, 255 | |
| pink | 255, 110, 220 | |
| **party** | changes colour as it plays | through red, orange, amber, green, cyan, blue, violet, pink |

- **Party's timing is session 7's.** The test mob here picks a random colour every 1.5 s.
- **All nine colours read at least 3.8 blocks at night** (session 5's check).

## Off

There's no second model. The lava lamp needed off models because its wax glowed by its bones; the strobe doesn't:
- the beam bone (beam and glare) is hidden;
- the lens is tinted to dark glass (60, 60, 66; L* 26).

Off reads as an unlit fixture both offline and in game, on the floor and hung.

## How a variant ships (for session 8)

It's tint, not a model per colour, which keeps two models in total. BetterModel's API covers it, and Occultech's
`BetterModelVisuals` already wraps it:
- `Prop.tint(rgb, "lens", "beam")` (TrackerUpdateAction.tint);
- part hiding for off and for flashes (TrackerUpdateAction.togglePart).

The block code must apply them again whenever it draws the model, as the lava lamp does with its glass brightness.

## Checks

- **The lens against its bezel:** red, blue, violet and pink land at about the bezel face's grey (L* 61-68 against
  62). They still read, because session 5 painted a dark ring between the lens and the bezel, and the hue differs.
  White, amber, green and cyan are 21-38 apart. Off is 37 apart (darker).
- **In game:**
  - every colour shows on the lens and the beam together, the party strobe switches colours, and off is dark with
    no beam;
  - the hung red sweeps the floor, and the hung off hangs dark.

## Test-only findings

- **`Invincible: true` on a Mythic carrier blocks the right-click and `/kill` alike.** Invincible test strobes from
  sessions 3 and 5 survived every "kill" and piled up on the same spots (five, six and more of one model). They're
  now cleared, and the test packs no longer set it. The hung carriers are chickens, which fit under the ceiling.
- **`mm mobs killall` didn't see those old mobs** ("Removed 0") once Mythic had reloaded. Turning Invincible off in
  the packs, reloading and using `/kill` did.
- **Server b holds** `StrobeVariants` (a mob per variant) beside `StrobeTest` and `StrobePaint`.

## For session 7 (animation)

- The programs as clips: sweep, figure-eight, fan, slow drift, still. Tilt stays within 20 to 160 degrees.
- Flash and party colour changes come from code (part visibility, tint), at 3 flashes a second at most.
