# Strobe light: plan

The second moving decor piece, after the [lava lamp](../lava_lamp/plan.md). It shipped (session 8) the way the lamp
did: an Occultech block whose model BetterModel draws (no MythicMobs). It stands on a floor or hangs upside down from a
ceiling.

Working id: `strobe`. Generator: `tools/art/decor/strobe_*.py`.

## What makes a party light read

1. **The beam, not the box.** From across a room you see a shaft of coloured light first and the fixture second.
   Beams need to be see-through, full-bright and long (several blocks), and fade towards their ends.
2. **Motion.** The light turns: it pans, tilts, sweeps or spins. A still beam reads as a prop.
3. **Flash.** The strobe itself: short bright pulses, the lens and beam blinking together.
4. **Colour.** The variants are different coloured lights (the user's choice, 2026-11-23): one casing, the lens,
   beam and glare tinted per variant.
5. **Where it hangs.** On a floor it shines up; on a ceiling it hangs upside down and shines down onto the floor.
   The beam always faces away from the surface it's mounted on (the user's rule, 2026-11-23): the head's tilt stays
   between 20 and 160 degrees above the base, so it sweeps over the top and never into the floor or ceiling.

## Technical questions to settle (session 3)

- **Beams in BetterModel.** A box can't taper, so a beam is a few crossed flat plates. In session 1 they step like a
  saw. The game version needs a texture with soft alpha (a wedge that fades along and across), checked against the
  lamp's half-clear glass findings.
- **Beams go through walls.** A model has no idea what's in front of it. Beam length is a design choice (a fixed
  length per model, or short/long variants); session 3 sees how far they can reach before they look wrong.
- **Ceiling mount.** Placing the item against the underside of a block picks the hanging model, either a separate
  model built upside down or the same model turned half a turn. That only affects the block code (session 8),
  not the model.
- **Flash and colour.** Flashing as scale keys in a clip, or a model swap, versus BetterModel's tint per bone for
  colour. Also whether the real light block can flash without block-update spam (probably not; the light stays
  steady).
- **Safety.** Flashing stays at or below 3 flashes a second (the usual photosensitivity limit), and players can
  switch the light off.
- **Display budget.** Every bone with a different turn costs a display; beams are their own bones.

## Sessions

| # | Session | Delivers | Status |
|---|---|---|---|
| 1 | Concept and silhouette | 3 takes as blockouts, on a floor and on a ceiling, beams on, size next to a player | approved 2026-11-23: take A, the moving head ([s1_concepts](s1_concepts/README.md)) |
| 2 | Design lock and blockout | the chosen take refined: proportions, pivots for pan/tilt/spin, beam shape and length, the click box | done 2026-11-23: fits one block in every pose, yoke pans and head tilts all the way round, beam 6 blocks at 4 degrees ([s2_design](s2_design/README.md)) |
| 3 | Rig and in-game spike | bones; loads in BetterModel on server b; beam texture alpha, glow, length, the ceiling model | done 2026-11-23: 6 displays; soft half-clear beam chosen (dither reads as dots), no cut-outs seen; tint and part-visibility flash work; beam always faces away from its surface (user's rule); lens-behind-beam export bug fixed (one-axis octagons); tilt keys are negated in BetterModel ([s3_rig](s3_rig/README.md)) |
| 4 | UV and materials | atlas, metal/lens/beam zones, value check (beams against a dark and a lit room) | done 2026-11-23: 48 a block, 256x256 atlas, six casing zones (four clear value steps) + the beam as two wedge strips; beams read at night, dark tints (red, blue, magenta) only by hue in lit rooms, so session 5 raises the core and session 6 picks lighter tints ([s4_uv](s4_uv/README.md)) |
| 5 | Paint | casing, lens, beam falloff | done 2026-11-23: light parts white (tinted per variant), brighter beam core, new lens glare, painted casing; every proposed light colour reads 3.8-4.6 blocks at night; colours checked in game ([s5_paint](s5_paint/README.md)) |
| 6 | Variants | the light colours (the user's choice, 2026-11-23: variants are different coloured lights; one casing), an off look, how a colour ships (tint vs model) | done 2026-11-23: nine colours + party, off = beam hidden and lens dark (no extra model), shipped by tint on two models (floor, hung); lineup checked in game ([s6_variants](s6_variants/README.md)) |
| 7 | Animation | programs (sweep, spin, flash, colour), authored as motion, lit GIF review | done 2026-11-23: seven programs (sweep, circle, figure8, scan, ballyhoo, drift, still) as clips on the shipping pair, all within 20-160 degrees, loops close, in-game GIF ([s7_animation](s7_animation/README.md)) |
| 8 | Ship (in Occultech) | floor/ceiling placement, pick-up, right-click to cycle programs, light, survives restart, real client | done 2026-11-23: an Occultech block (barrier + BetterModel prop + light), 10 light items, two models tinted per light, right-click through 7 programs and off, flash and party from code; survival placement, programs, re-show, restart and pick-up checked; self-test 600/0 ([s8_ship](s8_ship/README.md)) |
